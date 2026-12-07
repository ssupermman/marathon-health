"""매주 내 전용 웹사이트(marathon-health)와 지인용(marathon-share)을 최신으로 다시 만든다.

사용:
  python3 weekly.py status --health REPO_DIR
      → 지금 사이트에 들어 있는 건강·러닝 기록의 마지막 날짜를 JSON으로 출력
  python3 weekly.py build --health REPO_DIR --share REPO_DIR --index 앱index.html --data 앱data.json
                          [--races races.json] [--routes routes.json] [--new new.json]
      new.json = {"health":[[13칸]...], "runs":[[9칸]...], "docs":{"컬렉션":{"문서id":{...}}}}
      → 두 저장소 폴더의 파일을 새로 쓰고, 결과 요약을 JSON으로 출력 (git 커밋·푸시는 하지 않음)
"""
import json, os, sys, subprocess, shutil, argparse, datetime, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sitekit

PW = open(os.path.join(HERE, 'pw.txt'), encoding='utf-8').read().strip()

def node(script, *args):
    subprocess.run(['node', os.path.join(HERE, script), *args], check=True)

def decrypt(path):
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as t: out = t.name
    try:
        node('dec.js', PW, path, out)
        return json.load(open(out, encoding='utf-8'))
    finally:
        os.remove(out)

def encrypt(obj, path):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as t:
        json.dump(obj, t, ensure_ascii=False); src = t.name
    try:
        node('enc.js', PW, src, path)
    finally:
        os.remove(src)

def rows_of(data, prefix):
    out = []
    for k, v in data.items():
        if k.startswith(prefix) and isinstance(v, dict):
            out += v.get('rows', [])
    return out

def through(data):
    h = [r[0] for r in rows_of(data, 'health-') if r and r[0]]
    r = [x[0] for x in rows_of(data, 'runs-') if x and x[0]]
    return (max(h) if h else ''), (max(r) if r else '')

def merge(base, extra_h, extra_r):
    """base(앱 data.json)에 더 최근 행을 더한다. 같은 날짜 건강 행은 빈 칸만 채운다."""
    d = json.loads(json.dumps(base))
    hmap = {}
    for k in [k for k in d if k.startswith('health-')]:
        for r in d[k]['rows']: hmap[r[0]] = r
    added_h = set()
    for r in extra_h:
        if not r or not r[0]: continue
        o = hmap.get(r[0])
        if o is None:
            hmap[r[0]] = list(r); added_h.add(r[0])
        else:
            for i in range(1, min(len(o), len(r))):
                if (o[i] is None or o[i] == '') and r[i] not in (None, ''): o[i] = r[i]
    for k in [k for k in d if k.startswith('health-')]: del d[k]
    for dt in sorted(hmap):
        d.setdefault('health-' + dt[:4], {'rows': []})['rows'].append(hmap[dt])
    seen = {(r[0], round(float(r[2] or 0), 1)) for r in rows_of(d, 'runs-')}
    new_runs = 0
    for r in extra_r:
        if not r or not r[0]: continue
        key = (r[0], round(float(r[2] or 0), 1))
        if key in seen: continue
        seen.add(key); new_runs += 1
        d.setdefault('runs-' + r[0][:4], {'rows': []})['rows'].append(list(r))
    for k in [k for k in d if k.startswith('runs-')]:
        d[k]['rows'].sort(key=lambda x: x[0])
    ht, rt = through(d)
    d.setdefault('meta', {})
    d['meta']['healthThrough'] = ht; d['meta']['runsThrough'] = rt
    d['meta']['updated'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d')
    return d, len(added_h), new_runs

def cmd_status(a):
    old = decrypt(os.path.join(a.health, 'vault.json'))
    ht, rt = through(old['data'])
    print(json.dumps({'healthThrough': ht, 'runsThrough': rt, 'seedVer': old.get('seedVer'),
                      'docs': {c: len(v) for c, v in (old.get('seed') or {}).items()}}, ensure_ascii=False))

def cmd_build(a):
    rep = {'notes': []}
    old = decrypt(os.path.join(a.health, 'vault.json'))
    base = sitekit.clean_base(open(a.index, encoding='utf-8').read())
    appdata = json.load(open(a.data, encoding='utf-8'))
    new = json.load(open(a.new, encoding='utf-8')) if a.new else {}
    # 1) 화면: 앱이 바뀌었으면 새로 만들고, 바꾸기에 실패하면 지난주 화면을 그대로 둔다
    try:
        index_html, body, app = sitekit.make_personal(base)
        open(os.path.join(a.health, 'index.html'), 'w', encoding='utf-8').write(index_html)
        rep['personalScreen'] = 'updated'
    except AssertionError as e:
        body, app = old['body'], old['app']
        rep['personalScreen'] = 'kept'; rep['notes'].append('내 전용 화면 갱신 실패(지난 화면 유지): ' + str(e))
    # 2) 기록: 앱 data.json + 지난 사이트에만 있던 최근 행 + 이번에 받은 새 행
    oh, orr = rows_of(old['data'], 'health-'), rows_of(old['data'], 'runs-')
    data, nh, nr = merge(appdata, oh + (new.get('health') or []), orr + (new.get('runs') or []))
    # 3) 앱 저장소 문서: 지난 것 + 새 것(같은 id는 새 것으로)
    seed = json.loads(json.dumps(old.get('seed') or {}))
    for c, docs in (new.get('docs') or {}).items():
        seed.setdefault(c, {}).update(docs)
    ver = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%dT%H:%M')
    encrypt({'body': body, 'app': app, 'data': data, 'seed': seed, 'seedVer': ver}, os.path.join(a.health, 'vault.json'))
    # 4) 지인용 화면
    courses = (seed.get('runtrip', {}).get('log') or {}).get('courses') or []
    if courses:
        try:
            open(os.path.join(a.share, 'index.html'), 'w', encoding='utf-8').write(sitekit.make_share(base, courses))
            rep['shareScreen'] = 'updated'
        except AssertionError as e:
            rep['shareScreen'] = 'kept'; rep['notes'].append('지인용 화면 갱신 실패(지난 화면 유지): ' + str(e))
    else:
        rep['shareScreen'] = 'kept'; rep['notes'].append('둘레길 코스 목록이 없어 지인용 화면은 그대로 둠')
    for f, dst in ((a.races, 'races.json'), (a.routes, 'routes.json')):
        if f:
            json.load(open(f, encoding='utf-8'))
            for repo in (a.health, a.share): shutil.copy(f, os.path.join(repo, dst))
    ht, rt = through(data)
    rep.update({'healthThrough': ht, 'runsThrough': rt, 'newHealthDays': nh, 'newRuns': nr,
                'docs': {c: len(v) for c, v in seed.items()}})
    # 5) 검증: 다시 풀어서 열리는지 확인
    chk = decrypt(os.path.join(a.health, 'vault.json'))
    assert chk['seedVer'] == ver and through(chk['data']) == (ht, rt)
    rep['verified'] = True
    print(json.dumps(rep, ensure_ascii=False))

if __name__ == '__main__':
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('status'); s.add_argument('--health', required=True)
    b = sp.add_parser('build')
    for k in ('health', 'share', 'index', 'data'): b.add_argument('--' + k, required=True)
    for k in ('races', 'routes', 'new'): b.add_argument('--' + k)
    a = p.parse_args()
    cmd_status(a) if a.cmd == 'status' else cmd_build(a)
