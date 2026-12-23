import json
import os
import re
import shutil
import sys
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "소스"
DATA_DIR = SOURCE / "site" / "data"
OUTPUT = DATA_DIR / "headlines.json"
KST = timezone(timedelta(hours=9))
MODEL = "gemini-3.5-flash-lite"


def load_local_env(path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or not key or key.startswith("#") or key in os.environ:
            continue
        os.environ[key] = value.strip().strip("\"'")


def build_context(accident_data, traffic_data, now=None):
    rows = accident_data["rows"]
    observations = accident_data.get("obs", [])
    start_date = min(row[0] for row in rows)
    end_date = max(row[0] for row in rows)
    by_season = {}
    by_hour = {"심야(00~05시)": 0, "오전(06~11시)": 0, "오후(12~17시)": 0, "저녁(18~23시)": 0}
    by_cause = {}
    deaths = 0
    injuries = 0
    fatal_crashes = 0

    for row in rows:
        month = int(row[0][5:7])
        season = "겨울" if month in (12, 1, 2) else "봄" if month in (3, 4, 5) else "여름" if month in (6, 7, 8) else "가을"
        season_stats = by_season.setdefault(season, {"사고": 0, "사망": 0, "부상": 0})
        season_stats["사고"] += 1
        season_stats["사망"] += row[8]
        season_stats["부상"] += row[9]
        deaths += row[8]
        injuries += row[9]
        fatal_crashes += row[8] > 0
        hour = row[1]
        band = "심야(00~05시)" if hour <= 5 else "오전(06~11시)" if hour <= 11 else "오후(12~17시)" if hour <= 17 else "저녁(18~23시)"
        by_hour[band] += 1
        cause = accident_data["dict"]["cause"][row[10]]
        by_cause[cause] = by_cause.get(cause, 0) + 1

    weather = {"관측 표본": 0, "강수 중 사고": 0, "시정 1km 미만": 0, "지면 0℃ 이하": 0, "적설 관측": 0}
    for observation in observations:
        if not observation or observation[0] is None:
            continue
        weather["관측 표본"] += 1
        rain, visibility, surface_temp, snow = observation[2], observation[3], observation[5], observation[6]
        weather["강수 중 사고"] += rain is not None and rain > 0
        weather["시정 1km 미만"] += visibility is not None and visibility < 1
        weather["지면 0℃ 이하"] += surface_temp is not None and surface_temp <= 0
        weather["적설 관측"] += snow is not None and snow > 0

    sites = traffic_data.get("sites", [])
    shares = [site[7] for site in sites if len(site) > 7 and isinstance(site[7], (int, float))]
    now = now or datetime.now(KST)
    data_period = f"{start_date}~{end_date}"
    evidence = [
        {
            "id": "overall",
            "fact": f"{data_period} 전체 사고 {len(rows)}건, 사망사고 {fatal_crashes}건, 사망자 {deaths}명, 부상자 {injuries}명",
        }
    ]
    for season in ("봄", "여름", "가을", "겨울"):
        stats = by_season.get(season)
        if stats:
            evidence.append({
                "id": f"season_{season}",
                "fact": f"{data_period} {season} 사고 {stats['사고']}건, 사망자 {stats['사망']}명, 부상자 {stats['부상']}명",
            })
    for band, count in by_hour.items():
        evidence.append({"id": f"hour_{band[:2]}", "fact": f"{data_period} {band} 사고 {count}건"})
    for key, count in list(weather.items())[1:]:
        evidence.append({
            "id": f"weather_{len(evidence)}",
            "fact": f"{data_period} 사고 시각 ASOS 관측 표본 {weather['관측 표본']}건 중 {key} {count}건 (현재 날씨 아님)",
        })
    for index, (cause, count) in enumerate(sorted(by_cause.items(), key=lambda item: item[1], reverse=True)[:5]):
        evidence.append({"id": f"cause_{index}", "fact": f"{data_period} 사고 기록 원인 '{cause}' {count}건"})
    evidence.append({
        "id": "avc",
        "fact": f"한국도로공사 AVC 화물차 통행 관측 지점 {len(sites)}곳"
        + (f", 지점별 화물차 비율 평균 {sum(shares) / len(shares):.1%}" if shares else ""),
    })
    return {
        "현재시각_KST": now.astimezone(KST).isoformat(timespec="minutes"),
        "계절": "겨울" if now.month in (12, 1, 2) else "봄" if now.month in (3, 4, 5) else "여름" if now.month in (6, 7, 8) else "가을",
        "사고자료기간": data_period,
        "자료주의": "사고·ASOS 관측·AVC 자료는 과거 기록이며 실시간 교통·기상 정보가 아님",
        "사고건수": len(rows),
        "사망사고건수": fatal_crashes,
        "사망자수": deaths,
        "부상자수": injuries,
        "시간대별사고건수": by_hour,
        "계절별사고·피해": by_season,
        "사고원인상위5": sorted(by_cause.items(), key=lambda item: item[1], reverse=True)[:5],
        "기상청_ASOS_사고시각관측": weather,
        "근거목록": evidence,
        "AVC_화물차통행량": {
            "관측지점수": len(sites),
            "지점별화물차비율평균": round(sum(shares) / len(shares), 3) if shares else None,
        },
    }


def make_prompt(
    context,
    count=10,
    excluded_titles=(),
    focus_evidence=None,
    batch_style=None,
):
    return (
        f"한국 고속도로 화물차 운전자용 뉴스형 안전 헤드라인 {count}개와 짧은 안전 안내를 한국어로 작성하세요. "
        "제목은 운전자에게 직접 말을 건네는 자연스러운 대화체 카피라이팅으로 쓰세요. "
        "질문형으로만 쓰지 말고, 질문형은 최대 1개로 제한하세요. "
        "질문형 외에도 편하게 권하는 제안형, 기억에 남는 짧은 문장형, 수치로 시작하는 강조형, "
        "대비·요점을 짚는 설명형 등 여러 카피 형식을 고르게 섞으세요. "
        "같은 문장 구조나 어미가 이어지지 않게 하고, 제목은 보고서처럼 딱딱하지 않게 쓰세요. "
        "근거에 담긴 숫자·시간대·계절 가운데 하나를 제목에 자연스럽게 녹이세요. "
        "설명도 운전자에게 말하듯 쉽게 쓰되, 과장하거나 겁주지 마세요. "
        "실제 기사·보도·사건을 검색하거나 인용하지 마세요. 이 결과는 뉴스가 아니라, "
        "제공된 데이터에 기반해 LLM이 새로 쓰는 안전 브리핑입니다. "
        f"정확히 {count}개를 JSON으로 반환하세요. 제목은 모두 서로 다르게 쓰고, 근거 id는 여러 번 재사용해도 됩니다: "
        '{"headlines":[{"evidence_id":"근거목록의 id","title":"짧고 명료한 뉴스형 제목",'
        '"summary":"근거에 충실한 2문장 이내 설명","safety_action":"운전자가 취할 행동"}]}\n'
        "각 헤드라인을 근거목록의 실제 evidence_id 하나와 연결하세요. "
        "100개 모두 제목·설명·안전 행동이 서로 구별되게 표현을 다양하게 바꾸세요. "
        "선택한 근거에 직접 쓰여 있는 수치와 사실만 설명에 사용하고, 원인·인과관계·현황을 추론하지 마세요. "
        "사고 자료는 차량 종류를 구분하지 않으므로 '화물차 사고' 또는 '화물차 사고율'이라고 표현하지 마세요. "
        "제목도 대화체로 간결하고 흥미롭게 쓰되, 근거를 과장하거나 공포를 조장하지 마세요. "
        "사고·ASOS·AVC는 과거 자료이므로 오늘의 실시간 사고나 현재 날씨처럼 표현하지 마세요. "
        "현재 시각과 계절은 안전 행동을 정하는 데만 참고하세요. 출력은 JSON만 작성하세요.\n\n"
        "현재 시각·계절 및 검증된 데이터 요약:\n"
        + json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        + (
            f"\n이번 묶음은 '{focus_evidence['id']}' 근거만 사용하세요: "
            f"{focus_evidence['fact']}"
            if focus_evidence else ""
        )
        + (f"\n이번 묶음의 편집 방향: {batch_style}." if batch_style else "")
        + ("\n이미 작성된 제목과 겹치지 마세요:\n" + json.dumps(list(excluded_titles), ensure_ascii=False)
           if excluded_titles else "")
    )


def get_candidate_text(response):
    candidates = response.get("candidates", [])
    if not candidates:
        raise ValueError("Gemini 응답에 생성 결과가 없습니다.")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "\n".join(part["text"] for part in parts if isinstance(part.get("text"), str))
    decoder = json.JSONDecoder()
    for match in re.finditer(r"[\[{]", text):
        try:
            payload, _ = decoder.raw_decode(text[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and isinstance(payload.get("headlines"), list):
            return payload
        if isinstance(payload, list) and all(
            isinstance(item, dict) and "evidence_id" in item and "title" in item
            for item in payload
        ):
            return {"headlines": payload}
    reason = candidates[0].get("finishReason", "unknown")
    raise ValueError(
        f"Gemini response had no complete headline JSON "
        f"(finishReason={reason}, outputChars={len(text)}, tail={ascii(text[-240:])})"
    )


def validate_headlines(payload, evidence, generated_at, data_period):
    headlines = payload.get("headlines")
    if not isinstance(headlines, list) or len(headlines) != 100:
        raise ValueError("Gemini 응답은 정확히 100개 헤드라인을 포함해야 합니다.")

    evidence_by_id = {item["id"]: item["fact"] for item in evidence}
    normalized = []
    used_titles = set()
    question_titles = 0
    for index, item in enumerate(headlines, 1):
        if not isinstance(item, dict):
            raise ValueError(f"{index}번 헤드라인 형식이 올바르지 않습니다.")
        required = ("evidence_id", "title", "summary", "safety_action")
        if any(not isinstance(item.get(field), str) or not item[field].strip() for field in required):
            raise ValueError(f"{index}번 헤드라인에 근거·제목·요약·안전 행동이 필요합니다.")
        if "화물차 사고" in item["title"] or "화물차 사고" in item["summary"]:
            raise ValueError(f"{index}번 헤드라인이 전체 사고를 화물차 사고로 잘못 표현합니다.")
        evidence_id = item["evidence_id"].strip()
        if evidence_id not in evidence_by_id:
            raise ValueError(f"{index}번 헤드라인의 데이터 근거가 없습니다.")
        title_key = item["title"].strip().casefold()
        if title_key in used_titles:
            raise ValueError(f"{index}번 헤드라인 제목이 중복됩니다.")
        used_titles.add(title_key)
        question_titles += item["title"].rstrip().endswith(("?", "？"))
        normalized.append({
            "type": "safety",
            "evidence_id": evidence_id,
            "basis": evidence_by_id[evidence_id],
            "title": item["title"].strip()[:140],
            "summary": item["summary"].strip()[:400],
            "safety_action": item["safety_action"].strip()[:240],
        })

    if question_titles > 15:
        raise ValueError("질문형 헤드라인은 15개를 넘을 수 없습니다.")

    return {
        "generated_at": generated_at.isoformat(timespec="seconds"),
        "data_period": data_period,
        "headlines": normalized,
    }


def generate(api_key, context):
    model = os.environ.get("GEMINI_MODEL", MODEL)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    generated_at = datetime.now(KST)
    headlines = []
    batch_styles = (
        "수치로 시작하는 강조형",
        "운전자에게 건네는 짧은 제안형",
        "기억에 남는 짧은 문장형",
        "두 상황을 대비하는 설명형",
        "부드러운 대화체 권유형",
        "운전자가 바로 실행할 행동 중심",
        "짧고 단호한 안전 메시지형",
        "핵심을 먼저 짚는 안내형",
        "계절감 있는 생활 카피형",
        "차분하게 되새기는 마무리형",
    )
    for batch_number in range(10):
        excluded_titles = [item["title"] for item in headlines]
        batch = None
        for attempt in range(3):
            body = {
                "contents": [{
                    "parts": [{
                        "text": make_prompt(
                            context,
                            count=10,
                            excluded_titles=excluded_titles,
                            focus_evidence=context["근거목록"][
                                batch_number % len(context["근거목록"])
                            ],
                            batch_style=batch_styles[
                                (batch_number + attempt) % len(batch_styles)
                            ],
                        )
                    }]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "responseMimeType": "application/json",
                    "maxOutputTokens": 4000,
                },
            }
            request = Request(
                url,
                data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                method="POST",
            )
            for request_attempt in range(4):
                try:
                    with urlopen(request, timeout=120) as response:
                        result = json.loads(response.read().decode("utf-8"))
                    break
                except HTTPError as error:
                    if error.code in (429, 500, 502, 503, 504) and request_attempt < 3:
                        retry_after = error.headers.get("Retry-After", "")
                        delay = float(retry_after) if retry_after.isdigit() else 5 * (request_attempt + 1)
                        print(
                            f"Gemini HTTP {error.code}; {delay:g}초 후 요청 재시도 "
                            f"({request_attempt + 1}/3)",
                            file=sys.stderr,
                        )
                        time.sleep(delay)
                        continue
                    detail = error.read().decode("utf-8", errors="replace")[:1000]
                    raise RuntimeError(f"Gemini API HTTP {error.code}: {detail}") from error
                except URLError as error:
                    raise RuntimeError(f"Gemini API 연결 실패: {error.reason}") from error

            payload = get_candidate_text(result)
            candidate_batch = payload.get("headlines")
            if not isinstance(candidate_batch, list) or len(candidate_batch) != 10:
                count = len(candidate_batch) if isinstance(candidate_batch, list) else 0
                raise ValueError(
                    f"Gemini {batch_number + 1}번째 응답은 헤드라인 10개가 필요하지만 {count}개를 반환했습니다."
                )

            titles = [
                item["title"].strip().casefold()
                for item in candidate_batch
                if isinstance(item, dict) and isinstance(item.get("title"), str)
            ]
            if len(titles) == 10 and len(set(titles)) == 10 and not set(titles).intersection(
                title.strip().casefold() for title in excluded_titles
            ):
                batch = candidate_batch
                break

            excluded_titles.extend(
                item["title"]
                for item in candidate_batch
                if isinstance(item, dict) and isinstance(item.get("title"), str)
            )

        if batch is None:
            raise ValueError(
                f"Gemini {batch_number + 1}번째 응답에서 중복 제목을 제거하지 못했습니다."
            )
        headlines.extend(batch)

    period = f"{context['사고자료기간']} (사고·관측 과거자료)"
    return validate_headlines(
        {"headlines": headlines},
        context["근거목록"],
        generated_at,
        period,
    )


def main():
    load_local_env(ROOT / ".env")
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY가 없습니다. 새 키를 루트 .env 또는 GitHub Actions Secret에 설정하세요.")

    with (DATA_DIR / "accidents_obs.json").open(encoding="utf-8") as source:
        accident_data = json.load(source)
    with (DATA_DIR / "traffic.json").open(encoding="utf-8") as source:
        traffic_data = json.load(source)

    context = build_context(accident_data, traffic_data)
    output = generate(api_key, context)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as temp:
        json.dump(output, temp, ensure_ascii=False, indent=2)
        temp.write("\n")
        temp_path = Path(temp.name)
    temp_path.replace(OUTPUT)
    subprocess.run([sys.executable, "build_sat.py"], cwd=SOURCE, check=True)
    shutil.copyfile(SOURCE / "sat" / "index.html", ROOT / "index.html")
    print(f"안전 헤드라인 100개 생성 및 index.html 갱신 완료 ({output['generated_at']})")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, IndexError, subprocess.CalledProcessError) as error:
        print(f"헤드라인 갱신 실패: {error}", file=sys.stderr)
        sys.exit(1)
