import re, json, os
s=open('site/index.html',encoding='utf-8').read()
s=s.replace('<title>고속도로 사고 지도 데모</title>','<title>고속도로 사고 위성지도 데모</title>')
s=re.sub(r'<meta name="claude:search"[^>]*>\n','',s)
s=s.replace('<link rel="preconnect" href="https://fonts.googleapis.com">','<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@5.24.2/dist/maplibre-gl.css">\n<link rel="preconnect" href="https://fonts.googleapis.com">')
s=s.replace("#map{position:relative;height:min(74vh,700px);min-height:440px;background:linear-gradient(180deg,light-dark(#8fb8e6,#060b14) 0%,light-dark(#cfe2f3,#0c1626) 30%,var(--sea) 52%);",
            "#map{position:relative;height:min(78vh,760px);min-height:460px;background:#14263a;")
s=s.replace("#map.navmode{background:linear-gradient(180deg,#bcd6ee 0%,#e3edf5 16%,#b7d1ea 17%)}", open('sat_css.txt',encoding='utf-8').read())
s=s.replace('.hint{position:absolute;bottom:8px;left:10px;right:10px;z-index:3;font-size:12px;color:var(--ink);opacity:.75;pointer-events:none;text-shadow:0 0 4px var(--bg)}',
            '.hint{position:absolute;bottom:6px;left:10px;right:150px;z-index:3;font-size:12px;color:#fff;opacity:.9;pointer-events:none;text-shadow:0 0 3px #000,0 0 6px #000}')
s=s.replace('aria-label="전국 고속도로 사고 다발 구간 3D 지도">\n      <canvas id="fx" aria-hidden="true"></canvas>',
            'aria-label="전국 고속도로 사고 다발 구간 3D 위성지도">\n      <div id="gl"></div>\n      <canvas id="fx" aria-hidden="true"></canvas>')
s=re.sub(r'<div class="mapbar">.*?</div>\n','<div class="mapbar"><button id="v3d" aria-pressed="true">3D</button><button id="vtop" aria-pressed="false">평면</button><button id="vfx" aria-pressed="true">날씨 효과</button><button id="vex">지형 ×1.5</button><button id="vtrk" aria-pressed="true">화물차 통행량</button><button id="vwx">전국 날씨</button><button id="vsrc">영상 키 넣기</button><button id="vhome">전국 보기</button><button id="vdrive" class="go">▶ 주행 모드</button></div>\n',s,count=1,flags=re.S)
s=re.sub(r'<div class="hint" id="hint">.*?</div>','<div class="wxp" id="wxp" hidden><div class="wxh"><span>전국 날씨 <small>기상청 ASOS</small></span><b id="wxT"></b><button id="wxPrev" aria-label="이전 사고 시각">◀</button><button id="wxNext" aria-label="다음 사고 시각">▶</button><button id="wxClose" aria-label="닫기">✕</button></div><div class="wxm"><button data-m="rain">강수</button><button data-m="temp">기온</button><button data-m="vis">시정</button><button data-m="off">색 끔</button><button id="wxIcon" aria-pressed="true">아이콘</button></div><div class="wxleg" id="wxLeg"></div><div class="wxa" id="wxA"></div></div>\n      <div class="nokey" id="nokey" hidden><b>위성영상을 켜려면 브이월드 인증키가 필요합니다</b>지도 아래 칸에 키를 넣고 적용을 누르세요.</div>\n      <div class="hint" id="hint">지형 높이 1.5배 · 드래그 이동, 오른쪽 드래그(두 손가락)로 회전·기울이기 · 점에 올리면 사고 정보 · 노선을 고르고 ▶ 주행 모드</div>',s,count=1,flags=re.S)
s=s.replace('<div class="legend" id="legend"></div>', open('sat_keybox.txt',encoding='utf-8').read())
s=s.replace('<div class="f"><h3>연도</h3><div class="chips" id="f-year"></div></div>', '<div class="f"><h3>연도</h3><div class="chips" id="f-year"></div></div>\n    <div class="f"><h3>월</h3><div class="chips sm" id="f-month"></div></div>\n    <div class="f"><h3>날짜 <button class="reset" id="f-dclear" style="min-height:0;font-size:13px;margin-left:6px">날짜 지우기</button></h3><div class="row2"><input type="date" id="f-d0" min="2023-01-01" max="2025-12-31" aria-label="시작 날짜"><input type="date" id="f-d1" min="2023-01-01" max="2025-12-31" aria-label="끝 날짜"></div></div>')
s=s.replace('<div class="f"><h3>화물차 단서</h3>', '<div class="f"><h3>피해</h3><div class="chips" id="f-sev"></div></div>\n    <div class="f"><h3>화물차 통행 (도로공사 AVC, 사고 시각)</h3><div class="chips" id="f-trf"></div></div>\n    <div class="f"><h3>화물차 단서</h3>')
s=s.replace('<section class="wrap charts">', '<section class="wrap daily"><h2>날짜별 사고</h2><p>막대 하나가 하루입니다. 빨간 막대는 사망자가 난 날. 막대를 누르면 그날 사고만 보고, 지도는 그날 첫 사고 시각의 전국 날씨로 바뀝니다.</p><canvas id="daily" aria-label="2023~2025 날짜별 사고 건수"></canvas><div id="dailyTip" aria-live="polite"></div></section>\n<section class="wrap charts">')
s=s.replace('<div class="f"><h3>날씨</h3><div class="chips" id="f-weather"></div></div>', '<div class="f"><h3>날씨 (사고 기록)</h3><div class="chips" id="f-weather"></div></div>\n    <div class="f"><h3>관측 날씨 (기상청 ASOS, 사고 시각)</h3><div class="chips" id="f-obs"></div></div>')
s=re.sub(r'<li>출처: .*?</li>', open('sat_src.txt',encoding='utf-8').read().strip(), s,count=1,flags=re.S)
s=s.replace('<section class="wrap charts">', open('sat_trfsec.txt',encoding='utf-8').read() + '<section class="wrap charts">')
assert 'class="wrap tsec"' in s
head, rest = s.split('<script src="https://unpkg.com/deck.gl@9.2.5/dist.min.js"></script>',1)
feed_path = 'site/data/headlines.json'
feed = json.load(open(feed_path,encoding='utf-8')) if os.path.exists(feed_path) else None
if feed is not None and (len(feed.get('headlines', [])) != 100 or not feed.get('generated_at')):
    raise ValueError('site/data/headlines.json must contain 100 generated headlines')
feed_json = json.dumps(feed,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
marker = '<script>\n{\n  const list = document.getElementById(\'headline-list\');'
assert marker in head
head = head.replace(marker, '<script>window.HEADLINES='+feed_json+'</script>\n'+marker, 1)
js = rest.split('<script>\n{\n',1)[1].rsplit('}\n</script>',1)[0]
def cut(a,b):
    i=js.index(a); j=js.index(b,i) if b else len(js); return js[i:j]
A=cut('const $ = id','function boot(saved)').replace("load: false});","load: false, obs: [], months: [], sev: [], trf: [], d0: '', d1: ''});")
B=cut('function chipGroup','// ---- 내비 주행')
for o_, n_ in [("&& (!st.load || r.cause === LOAD()));", "&& (!st.load || r.cause === LOAD()) && st.obs.every(k => OBSF[k](r)));"),
               ("  chipGroup($('f-weather'), W_ORDER.filter(w => D.dict.weather.includes(w)), 'weather');", "  chipGroup($('f-weather'), W_ORDER.filter(w => D.dict.weather.includes(w)), 'weather');\n  chipGroup($('f-obs'), Object.keys(OBSF), 'obs');"),
               ("  document.querySelectorAll('#f-weather .chip').forEach(b => b.setAttribute('aria-pressed', st.weather.includes(b.dataset.v)));", "  document.querySelectorAll('#f-weather .chip').forEach(b => b.setAttribute('aria-pressed', st.weather.includes(b.dataset.v)));\n  document.querySelectorAll('#f-obs .chip').forEach(b => b.setAttribute('aria-pressed', st.obs.includes(b.dataset.v)));"),
               ("const wet = rows.filter(r => r.w === '비' || r.w === '눈').length;", "const wet = rows.filter(r => r.o.rn > 0).length;"),
               ("'비·눈 오는 중 사고'", "'관측상 비·눈 중 사고'"),
               ('</p><div class="bars" id="dw"></div>', '</p>${obsLine(rs)}${trfLine(rs)}<div class="bars" id="dw"></div>'),
               ("  render();\n  if (fly && innerWidth < 900)", "  render(); wxFromBin(b);\n  if (fly && innerWidth < 900)"),
               ("function filtered() {", "function filtered(skipDate) {"),
               ("  return R.filter(r => (!st.years.length", "  return R.filter(r => (skipDate || inDate(r)) && inSev(r) && (!st.years.length"),
               ("  chipGroup($('f-year'), ['2023', '2024', '2025'], 'years');", "  chipGroup($('f-year'), ['2023', '2024', '2025'], 'years');\n  chipGroup($('f-month'), MONTHS, 'months');\n  chipGroup($('f-sev'), Object.keys(SEVF), 'sev');\n  chipGroup($('f-trf'), Object.keys(TRFF), 'trf');\n  initDaily();"),
               ("  document.querySelectorAll('#f-year .chip').forEach(b => b.setAttribute('aria-pressed', st.years.includes(b.dataset.v)));", "  document.querySelectorAll('#f-year .chip').forEach(b => b.setAttribute('aria-pressed', st.years.includes(b.dataset.v)));\n  document.querySelectorAll('#f-month .chip').forEach(b => b.setAttribute('aria-pressed', st.months.includes(b.dataset.v)));\n  document.querySelectorAll('#f-sev .chip').forEach(b => b.setAttribute('aria-pressed', st.sev.includes(b.dataset.v)));\n  document.querySelectorAll('#f-trf .chip').forEach(b => b.setAttribute('aria-pressed', st.trf.includes(b.dataset.v)));\n  $('f-d0').value = st.d0; $('f-d1').value = st.d1;"),
               ("  drawRisks(rows);", "  drawRisks(rows); drawDaily();")]:
    assert o_ in B, o_[:50]; B = B.replace(o_, n_, 1)
C=cut('// ---- 내비 주행','let NAVL')
E=cut('const reduceMo','function startDrive')
F=cut('const fmtD','// colored route ahead')
F=re.sub(r"  if \(drive\.ez == null\).*?deck_\.setProps\(\{initialViewState: vs\}\);\n","  map.jumpTo({center: [c[0], c[1]], zoom: navZ(), pitch: 62, bearing: brg});\n",F,flags=re.S)
T=cut("addEventListener('claude:export'",None).split('const h = window.claude?.hot;')[0]+'boot();\n'
M=open('sat_map.js',encoding='utf-8').read().replace("  initFilters();\n  initMap();\n}","  initFilters();\n  initMap();\n  render();\n}",1)
newjs=A+open('sat_traffic.js',encoding='utf-8').read()+'\n'+M+'\n'+open('sat_date.js',encoding='utf-8').read()+'\n'+open('sat_wx.js',encoding='utf-8').read()+'\n'+B+C+E+open('sat_drive.js',encoding='utf-8').read()+F+open('sat_drawdrive.js',encoding='utf-8').read()+'\n'+T
for bad in ['deck_','deck.','NAVL','loadDem','zoomB']:
    assert bad not in newjs, bad
d=lambda f: open('site/data/'+f,encoding='utf-8').read().strip()
data='{"acc":%s,"hw":%s,"poi":%s,"nav":%s,"sido":%s,"wx":%s,"trf":%s}'%(d('accidents_obs.json'),d('hw.json'),d('poi.json'),d('nav.json'),d('sido.json'),d('wx_hours.json'),d('traffic.json'))
json.loads(data); data=data.replace('</','<\\/')
out=head+'<script src="https://unpkg.com/maplibre-gl@5.24.2/dist/maplibre-gl.js"></script>\n<script src="vworld_key.js"></script>\n<script>window.DATA='+data+';</script>\n<script>\n{\n'+newjs+'}\n</script>\n</body>\n</html>\n'
os.makedirs('sat',exist_ok=True); open('sat/index.html','w',encoding='utf-8').write(out); print(len(out))
