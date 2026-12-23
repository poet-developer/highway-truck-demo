# 고속도로 화물차 사고 × 날씨 × 교통량 데모 — 소스

`index.html`(완성본)은 이 폴더의 조각들을 `build_sat.py`가 하나로 합쳐 만든 결과물입니다.
수정은 이 폴더에서 하고, 다시 빌드해서 새 `index.html`을 만드세요. 완성본을 직접 고치면 다음 빌드 때 덮어써집니다.

## 다시 만드는 법
```
cd 위성지도_데모_소스
python3 build_sat.py        # → sat/index.html 생성
```
만든 `sat/index.html`을 `위성지도_데모/index.html`로 복사한 뒤, `위성지도_데모/키_넣기.command`로 브이월드 키를 다시 넣으세요(빌드하면 키가 빠집니다).

## 파일 구성
| 파일 | 내용 |
| --- | --- |
| build_sat.py | 빌드 스크립트. 화면 문구·버튼·섹션을 기본 페이지에 끼워 넣고 데이터 JSON을 페이지 안에 넣음 |
| site/index.html | 기본 페이지(필터·다발구간·산업안전보건 카드·차트의 원본 코드) |
| sat_map.js | 위성지도(MapLibre)·브이월드 영상·레이어·사고 점·정보창 |
| sat_wx.js | 전국 날씨(관측소 아이콘, 강수·기온·시정 색칠), 3D 날씨 효과 |
| sat_date.js | 월·날짜 필터, 날짜별 사고 그래프, 피해(사망·부상) 필터 |
| sat_traffic.js | 화물차 통행량(AVC) 지점·정보창·필터·결과 그래프 |
| sat_drive.js, sat_drawdrive.js | 주행(내비) 모드 |
| sat_css.txt | 추가 화면 스타일 |
| sat_keybox.txt, sat_src.txt, sat_trfsec.txt | 키 입력 칸, 출처 문구, "화물차 통행량과 사고" 섹션 문구 |
| site/data/*.json | 데모에 들어가는 데이터(사고+관측 날씨, 고속도로, 휴게소, 행정경계, 사고 시각 전국 날씨, 화물차 통행량) |
| update_headlines.py | 무료 Gemini Flash-Lite + 사고·기상·AVC 요약으로 정적 대화체 안전 헤드라인 100개 생성 |
| site/data/headlines.json | GitHub Actions가 갱신하는 100개 정적 헤드라인 풀 |

헤드라인을 로컬에서 갱신하려면 저장소 루트 `.env`에 `GEMINI_API_KEY`를 설정하고 `python 소스/update_headlines.py`를 실행하세요. 실제 뉴스 검색 없이 기존 데이터로만 생성하며, JSON과 루트 `index.html`을 함께 갱신합니다. Actions에서는 `GEMINI_API_KEY` 저장소 Secret을 사용하며 키는 빌드 결과나 브라우저에 포함되지 않습니다.

## 데이터를 처음부터 다시 만들 때 (원자료는 `예방의학교실_교통량` 폴더)
1. 기상청: `기상자료_받기.command` → `기상청_ASOS/합치기.py` → `사고_기상결합_2023_2025.csv`
2. 도로공사 AVC: `도로공사_교통량_받기.command` → `도로공사_교통량/통행량_결합.py` → `사고_기상_통행량결합_2023_2025.csv`, `demo_traffic.json`(= site/data/traffic.json)
3. 인증키(기상청·도로공사)는 각자 발급해서 쓰세요. 키 파일은 공유하지 않습니다.

## 출처
한국도로공사 사고 이정별 좌표 및 기상(공공데이터포털 15164206) · 기상청 API허브 ASOS 시간자료 · 한국도로공사 고속도로 공공데이터 포털 AVC 15분 교통량 · 국토교통부 브이월드 영상 · AWS Terrain Tiles · OpenStreetMap(ODbL)
