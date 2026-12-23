# 고속도로 화물차 사고 × 날씨 × 교통량 데모

국가과제 발표용 데모 페이지입니다. 2023–2025년 고속도로 사고를 위성지도(브이월드) 위에 표시하고, 사고 시각의 관측 날씨(기상청 ASOS)와 화물차 통행량(한국도로공사 AVC)을 함께 보여 줍니다.

- **보는 주소**: https://007yong.github.io/highway-truck-demo/
- `index.html` — 완성본(데이터 포함). GitHub Pages가 이 파일을 보여 줍니다.
- `소스/` — 수정용 원본 조각과 빌드 스크립트. 고치는 법은 `소스/README.md`.
- `로컬실행/` — 인터넷 주소 없이 내 컴퓨터에서 열 때 쓰는 실행 파일(맥 `.command`, 윈도우 `.bat`). `index.html`과 같은 폴더에 두고 실행하세요.

## 수정해서 다시 올리는 순서
1. `소스/`에서 고친 뒤 `python3 build_sat.py` 실행 → `소스/sat/index.html` 생성
2. 브이월드 키를 넣은 뒤(빌드 결과에는 키가 빠져 있음) 루트의 `index.html`로 교체
3. 커밋·푸시하면 1–2분 뒤 위 주소에 반영됩니다.

기상청·도로공사 인증키는 이 저장소에 넣지 않습니다.

## 화물차 안전 톱헤드라인
- Gemini가 현재 시각·계절과 사고·기상·AVC 과거 데이터로 대화체 안전 헤드라인 100개를 작성합니다. 페이지에는 무작위 10개씩 표시하고 10초마다 다음 그룹으로 교체합니다. 수치는 검증된 데이터 근거와 함께 보여주며 과거 사고 자료(2023~2025)는 실시간 정보처럼 취급하지 않습니다.
- 로컬 갱신: 새 Gemini API 키를 루트 `.env`의 `GEMINI_API_KEY=`에 설정한 뒤 `python 소스/update_headlines.py` 실행. 생성 JSON과 루트 `index.html`이 함께 갱신됩니다.
- GitHub Pages 자동 갱신: 저장소 **Settings → Secrets and variables → Actions**에서 `GEMINI_API_KEY` Secret을 추가하세요. `main`에 push되거나 6시간마다 Actions가 JSON과 최신 생성본이 포함된 `index.html`을 재생성해 결과를 커밋합니다. 브라우저는 정적 JSON을 30분마다 다시 확인하고 마지막 결과를 로컬 캐시합니다.
