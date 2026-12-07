"""마라톤 앱(claude.ai) index.html을 독립 웹사이트용으로 바꾸는 함수 모음"""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
SHIM = open(os.path.join(HERE, 'shim.js'), encoding='utf-8').read()

def rep(s, old, new, count=1):
    assert s.count(old) >= 1, ('missing', old[:60])
    return s.replace(old, new, count)

def clean_base(raw):
    """서버가 감싼 앞부분이 있으면 떼고, 그 앞부분 스타일(둘레길 창)은 본문 스타일로 옮긴다"""
    k = raw.find('<!DOCTYPE html>')
    if k <= 0:
        return raw
    pre = raw[:k]
    a = pre.find('dialog.rtd{'); b = pre.find('</style>', a)
    css = pre[a:b] if a >= 0 and b > a else ''
    real = raw[k:].rstrip()
    if real.count('</html>') > 1 and real.endswith('</body></html>'):
        real = real[:-len('</body></html>')].rstrip() + '\n'
    if css and 'dialog.rtd{' not in real:
        i = real.find('</style>'); real = real[:i] + css + '\n' + real[i:]
    return real

# ---------- 공통 수정 ----------
def common(s):
    # 실시간 허용 버튼 숨김, 백업 버튼 추가
    s = rep(s, '<button class="btn" id="allow" type="button" hidden>실시간 데이터 허용</button>',
        '<button class="btn" id="allow" type="button" hidden>실시간 데이터 허용</button><button class="btn sm" id="mhBak" type="button">백업 내보내기</button><button class="btn sm" id="mhRes" type="button">백업 불러오기</button><input type="file" id="mhResF" accept=".json,application/json" hidden><span class="muted" id="mhBakMsg" aria-live="polite"></span>')
    # 사진 읽기 빼고 직접 입력만
    s = rep(s, '<h3>2. 사진 올리기</h3>', '<h3>2. 입력하기</h3><p class="muted" style="margin-top:-4px">이 웹사이트에서는 직접 입력해요. 아래 버튼을 눌러 칸을 채워 주세요.</p>')
    s = rep(s, '<button class="drop" type="button" id="adPick"', '<button class="drop" type="button" id="adPick" hidden')
    s = rep(s, '<button class="btn pri" id="adRead" type="button" disabled>Claude로 읽기</button>', '<button class="btn pri" id="adRead" type="button" disabled hidden>Claude로 읽기</button>')
    s = rep(s, '<p class="muted" style="margin-top:-4px">Claude가 읽은 값이에요. 틀린 칸은 고치고, 필요 없는 묶음은 빼 주세요.</p>',
        '<p class="muted" style="margin-top:-4px">칸을 채우고 저장하세요. 필요 없는 묶음은 빼 주세요.</p>')
    # 둘레길 완주 기록 입력 (이 기기에 저장)
    s = rep(s, '+how+', '+rtForm(c)+how+')
    s = s.replace("$('#rtDClose').onclick=()=>d.close();", "$('#rtDClose').onclick=()=>d.close();rtFormBind(c);")
    s = rep(s, "<div class=\"empty\" style=\"margin-top:12px\">이 코스는 아직 확인된 경로 자료가 없어요. 지도 자료(OpenStreetMap)에 새 ${esc(c.no)}코스 경로가 따로 없어서, GPX를 만들 수 없어요.</div>`+close",
        "<div class=\"empty\" style=\"margin-top:12px\">이 코스는 아직 확인된 경로 자료가 없어요. 지도 자료(OpenStreetMap)에 새 ${esc(c.no)}코스 경로가 따로 없어서, GPX를 만들 수 없어요.</div>`+rtForm(c)+close")
    s = rep(s, '</style>', '.note>details{flex:1 1 200px;min-width:0}.note>.acts{flex-wrap:wrap}\n</style>')
    s = re.sub(r'기록은 <a [^>]*>서울 투어 → 런트립 2027</a>에서 남기고, 매일 아침 이 화면으로 복사돼요\.', '코스 이름을 누르면 경로를 보고, 가민용 GPX를 저장하고, 완주 기록을 남길 수 있어요.', s, count=1)
    extra = r"""
function rtForm(c){return `<h4 style="margin:16px 0 4px">완주 기록 남기기</h4><div class="ctrl" style="margin:0"><label>날짜<input type="date" id="rtFD" value="${today()}"></label><label>기록 (시:분:초)<input id="rtFT" placeholder="1:05:30" inputmode="numeric" autocomplete="off"></label><button class="btn" type="button" id="rtFS" style="align-self:flex-end">완주 저장</button></div><p class="muted" id="rtFM" aria-live="polite" style="margin:4px 0 0">이 기기에만 저장돼요.</p>`}
function rtFormBind(c){const b=$('#rtFS');if(!b)return;b.onclick=async()=>{const m=$('#rtFM'),dt=$('#rtFD').value,t=$('#rtFT').value.trim();
  if(!/^\d{4}-\d{2}-\d{2}$/.test(dt)){m.textContent='날짜를 넣어 주세요.';return}
  let sec=null;if(t){const p=t.split(':').map(Number);if(p.some(isNaN)||p.length>3){m.textContent='기록은 1:05:30처럼 넣어 주세요.';return}sec=p.reduce((a,x)=>a*60+x,0)}
  const T=S.rt||{year:2027,courses:[],runs:{}},R={...(T.runs||{})};R[c.L]=[...(Array.isArray(R[c.L])?R[c.L]:[]),{date:dt,sec,km:c.km}];
  try{await db.doc('runtrip/log').set({...T,runs:R,updatedAt:Date.now()});m.textContent='완주 기록을 저장했어요.'}catch(e){m.textContent='저장하지 못했어요. 브라우저 저장 공간을 확인해 주세요.'}}}
"""
    s = rep(s, 'const R_={runtrip:renderRuntrip', extra + 'const R_={runtrip:renderRuntrip')
    return s

BAK_JS = r"""
<script>
(function(){const $=q=>document.querySelector(q),msg=t=>{const m=$('#mhBakMsg');if(m)m.textContent=t};
document.addEventListener('click',async e=>{
  if(e.target.id==='mhBak'){const o=MH_backup(),b=new Blob([JSON.stringify(o)],{type:'application/json'});const d=new Date().toISOString().slice(0,10);
    await window.claude.use('downloads').then(x=>x.save({filename:`마라톤기록_백업_${d}.json`,data:b}));msg('백업 파일을 저장했어요.')}
  if(e.target.id==='mhRes')$('#mhResF').click()});
document.addEventListener('change',async e=>{if(e.target.id!=='mhResF')return;const f=e.target.files[0];if(!f)return;
  try{const n=MH_restore(JSON.parse(await f.text()));msg(`기록 ${n}건을 불러왔어요.`)}catch(err){msg('불러오지 못했어요. 이 앱에서 내보낸 백업 파일인지 확인해 주세요.')}e.target.value=''});
})();
</script>
"""

def split_app(s):
    """앱 본문 <script>…</script> (마지막 인라인 스크립트)를 찾아 돌려준다"""
    i = s.rfind('<script>')
    j = s.find('</script>', i)
    return s[:i], s[i+8:j], s[j+9:]


def make_personal(B):
    """돌려줌: (공개 index.html, 암호화할 body, 암호화할 app)"""
    P = common(B)
    pre, app, post = split_app(P)
    gate = r"""
    <div id="gate" style="position:fixed;inset:0;z-index:99;background:var(--bg);display:flex;align-items:center;justify-content:center;padding:20px">
     <form id="gateF" class="card" style="width:min(380px,100%)">
      <h2 style="margin:0 0 6px">마라톤 × 건강 관리</h2>
      <p class="muted" style="margin:0 0 14px">비밀번호를 넣으면 기록이 열려요.</p>
      <label style="display:block">비밀번호<input id="gateP" type="password" inputmode="numeric" autocomplete="current-password" style="display:block;width:100%;margin-top:6px;font-size:18px;padding:10px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink)"></label>
      <label style="display:flex;gap:8px;align-items:center;margin:12px 0"><input type="checkbox" id="gateR"> 이 기기에서 기억하기</label>
      <button class="btn" type="submit" style="width:100%;justify-content:center;background:var(--blue);color:#fff;border-color:var(--blue)">열기</button>
      <p class="muted" id="gateM" aria-live="polite" style="margin:10px 0 0"></p>
     </form>
    </div>
    """
    gate_js = r"""
    <script>
    (function(){
    const $=q=>document.querySelector(q),K='mh:pw',b64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
    async function open(pw){const v=await (await fetch('vault.json',{cache:'no-cache'})).json();
      const km=await crypto.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveKey']);
      const key=await crypto.subtle.deriveKey({name:'PBKDF2',salt:b64(v.salt),iterations:v.iter,hash:'SHA-256'},km,{name:'AES-GCM',length:256},false,['decrypt']);
      const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:b64(v.iv)},key,b64(v.ct));return JSON.parse(new TextDecoder().decode(pt))}
    async function start(pw,remember){const m=$('#gateM');m.textContent='여는 중이에요…';
      let B;try{B=await open(pw)}catch(e){m.textContent='비밀번호가 맞지 않아요.';try{localStorage.removeItem(K)}catch(_){}return}
      try{if(remember)localStorage.setItem(K,pw);else localStorage.removeItem(K)}catch(_){}
      MH_seed(B.seed,B.seedVer);const of=window.fetch.bind(window);
      window.fetch=(u,o)=>String(u).split('?')[0].endsWith('data.json')?Promise.resolve(new Response(JSON.stringify(B.data),{headers:{'Content-Type':'application/json'}})):of(u,o);
      $('#appbody').outerHTML=B.body;const s=document.createElement('script');s.textContent=B.app;document.body.appendChild(s);$('#gate').remove()}
    $('#gateF').addEventListener('submit',e=>{e.preventDefault();start($('#gateP').value,$('#gateR').checked)});
    let saved=null;try{saved=localStorage.getItem(K)}catch(_){}if(saved){$('#gateR').checked=true;start(saved,true)}else $('#gateP').focus();
    })();
    </script>
    """
    bi = pre.find('<body>') + 6
    head, body = pre[:bi], pre[bi:]
    P = head + '<script>window.MH_PREFIX="mh:";\n' + SHIM + '</script>\n<div id="appbody"></div>\n' + gate + gate_js + BAK_JS + '\n</body>\n</html>\n'
    P = P.replace('<title>', '<meta name="robots" content="noindex,nofollow">\n<title>', 1)
    return P, body, app

def make_share(B, courses):
    F = common(B)
    F = rep(F, '<title>마라톤 건강 관리</title>', '<title>마라톤 기록 관리</title>')
    F = rep(F, '<h1>마라톤 × 건강 관리</h1>\n  <p>러닝 기록 · 회복 지표 · 체성분</p>', '<h1>마라톤 기록 관리</h1>\n  <p>러닝 기록 · 대회 · 서울둘레길</p>')
    F = re.sub(r'<div class="grp"><b>개요</b>.*?</div></div>', '<div class="grp"><b>기록</b><div class="tabs"><a class="tab" href="#add" data-v="add">＋ 기록 추가</a></div></div>', F, count=1, flags=re.S)
    F = re.sub(r'\s*<div class="grp"><b>건강</b>.*?</div></div>', '', F, count=1, flags=re.S)
    F = re.sub(r'\s*<div class="grp"><b>바로가기</b>.*?</div></div>', '', F, count=1, flags=re.S)
    F = rep(F, "function view(){return (location.hash.slice(1)||'home') in R_?(location.hash.slice(1)||'home'):'home'}",
            "['home','recovery','inbody','ans','log','med','meds','checkup','report'].forEach(k=>delete R_[k]);\nfunction view(){return (location.hash.slice(1)||'runs') in R_?(location.hash.slice(1)||'runs'):'runs'}")
    F = re.sub(r'<div class="acts" id="adType">.*?</div>', '<div class="acts" id="adType"><button class="btn" type="button" data-t="run">🏃 러닝</button></div>', F, count=1, flags=re.S)
    F = rep(F, '<p class="sub">휴대폰 화면 캡처나 결과지 사진을 올리면 Claude가 읽어서 칸을 채워요. 확인하고 고친 다음 저장하면 해당 탭에 바로 반영돼요.</p>',
            '<p class="sub">달린 기록을 직접 넣어요. 저장하면 러닝 기록과 대회 화면에 바로 반영돼요. 기록은 이 휴대폰 브라우저에만 저장되니, 가끔 위쪽 \'백업 내보내기\'로 파일을 받아 두세요.</p>')
    F = rep(F, '<p class="sub">가민에 기록된 러닝을 한 번에 한 줄씩 보여 줘요. 시계 없이 뛴 날은 <a href="#add" data-goto="run">＋ 러닝 추가</a>에서 캡처나 직접 입력으로 넣을 수 있어요.</p>',
            '<p class="sub">직접 넣은 러닝을 한 번에 한 줄씩 보여 줘요. <a href="#add" data-goto="run">＋ 러닝 추가</a>에서 기록을 넣을 수 있어요.</p>')
    F = rep(F, '☆를 눌러 중요 대회로 표시하면 접수 시작 3일 전과 마감 2일 전에 휴대폰 알림이 와요.', '☆를 눌러 중요 대회로 표시하면 위쪽에 모아 보여 줘요.')
    F = rep(F, "'시트 기록 기준'+(dbt?' · '+dbt:'')", "'이 기기에 저장된 기록'")
    F = rep(F, '가민·삼성헬스·인바디 기록', '이 기기에 저장된 기록')
    pre, app, post = split_app(F)
    seed_js = '<script>MH_seed(' + json.dumps({'runtrip': {'log': {'courses': courses, 'runs': {}, 'year': 2027}}}, ensure_ascii=False) + ',"share-1");</script>\n'
    return pre + '<script>window.MH_PREFIX="ms:";\n' + SHIM + '</script>\n' + seed_js + '<script>' + app + '</script>' + BAK_JS + post
