#!/usr/bin/env python3
"""입력 페이지가 올린 대기 카드(data/add.json)를 자정 동기화에 넘기는 도구.

  python3 tools/bake_add.py extract <저장소> <docs.json>
      add.json의 카드 이미지(data URL)를 _blob/<sha256 앞 32자>로 저장하고 img를 '/_blob/…'로 바꾼 뒤,
      sync.py가 읽는 형식({"cards":[{id,data}], "packs":[…]})으로 docs.json을 쓴다. add.json은 건드리지 않는다.
      (2026-12-09) 이미지는 data/addimg/<id>.txt(data URL 글)로 따로 올라오고 카드에는 imf(그 경로)·th(작은 미리보기)만 있다.
      imf를 읽어 img로 쓰고, imf·th는 docs.json에서 뺀다. 예전처럼 img에 data URL이 바로 있어도 된다.
  python3 tools/bake_add.py clear <저장소> <id,id,…>
      add.json에서 굳혀 넣은 id만 뺀다(그 사이 새로 들어온 카드는 남김). push 직전에 최신 add.json에 대고 돌린다.
      data/addimg/에서 남은 add.json이 가리키지 않는 이미지 파일을 지우고 git에 지움을 올려 둔다(git add -A data/addimg).
  python3 tools/bake_add.py packs <저장소>
      index.html의 ITEMS로 data/packs.json(입력 페이지의 팩 목록·기존 번호 확인용)과 data/pc/<팩 id>.json(기존 값 불러오기용)을 다시 만든다.
"""
import base64, hashlib, json, os, re, sys

cmd, repo = sys.argv[1], sys.argv[2]
addp = os.path.join(repo, 'data', 'add.json')

def load_add():
    d = json.load(open(addp, encoding='utf-8'))
    d.setdefault('cards', []); d.setdefault('packs', [])
    return d

if cmd == 'extract':
    d = load_add()
    os.makedirs(os.path.join(repo, '_blob'), exist_ok=True)
    n = 0
    for doc in d['cards']:
        # 카드와, 일러스트가 여러 장이면 그 하나하나(il) — 2026-12-25
        for data in [doc.get('data') or {}] + list((doc.get('data') or {}).get('il') or []):
            imf = data.pop('imf', None); data.pop('th', None)
            if imf and not data.get('img'):
                fp = os.path.join(repo, imf)
                if os.path.isfile(fp): data['img'] = open(fp, encoding='utf-8').read().strip()
                else: print(f'이미지 파일 없음: {imf}')
            m = re.match(r'data:image/[\w.+-]+;base64,(.*)$', data.get('img') or '', re.S)
            if m:
                raw = base64.b64decode(m.group(1))
                h = hashlib.sha256(raw).hexdigest()[:32]
                open(os.path.join(repo, '_blob', h), 'wb').write(raw)
                data['img'] = '/_blob/' + h
                n += 1
    json.dump(d, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'대기 카드 {len(d["cards"])}장, 팩 {len(d["packs"])}개, 이미지 {n}장 저장')
elif cmd == 'clear':
    ids = set(x for x in sys.argv[3].split(',') if x)
    d = load_add()
    before = len(d['cards']) + len(d['packs'])
    d['cards'] = [x for x in d['cards'] if x.get('id') not in ids]
    d['packs'] = [x for x in d['packs'] if x.get('id') not in ids]
    json.dump(d, open(addp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'add.json: {before} → {len(d["cards"]) + len(d["packs"])}')
    # 남은 대기 카드가 가리키지 않는 이미지 파일 지우기(굳힌 카드·빼거나 바꾼 카드의 것)
    keep = set(os.path.normpath(y.get('imf') or '') for x in d['cards'] for y in [x.get('data') or {}] + list((x.get('data') or {}).get('il') or []))
    ad = os.path.join(repo, 'data', 'addimg'); gone = 0
    if os.path.isdir(ad):
        for f in os.listdir(ad):
            if os.path.normpath('data/addimg/' + f) not in keep:
                os.remove(os.path.join(ad, f)); gone += 1
        if gone:
            import subprocess
            subprocess.run(['git', '-C', repo, 'add', '-A', 'data/addimg'], check=False)
            print(f'data/addimg: 이미지 파일 {gone}개 지움')
elif cmd == 'packs':
    s = open(os.path.join(repo, 'index.html'), encoding='utf-8').read()
    line = next(l for l in s.split('\n') if l.startswith('var ITEMS='))
    items = json.loads(line[len('var ITEMS='):].rstrip().rstrip(';'))
    # 일러스트 구성(il: 레어도 r, 자리 그림 ph)과 그림이 있는지(hi) — 입력 페이지의 '일러스트 추가'용 (2026-12-25)
    def ils(c):
        o = {}
        if c.get('im') or c.get('img'): o['hi'] = 1
        if len(c.get('il') or []) > 1: o['il'] = [dict({'r': x.get('r') or '?'}, **({'ph': 1} if x.get('ph') else {})) for x in c['il']]
        return o
    out = [{'id': p['id'], 'code': p.get('code', ''), 'name': p.get('name', ''), 'kind': p.get('kind', ''),
            'sec': bool(p.get('sec')), 'wp': bool(p.get('wp')), 'sx': p.get('sx', ''),
            'cards': [dict({k: c.get(k) for k in ('c', 'n', 'on', 'nw', 'r', 'k') if c.get(k) not in (None, '')}, **ils(c)) for c in p['cards']]}
           for p in items]
    json.dump(out, open(os.path.join(repo, 'data', 'packs.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 팩별 카드 전체 값(입력 페이지의 '기존 값 불러오기'용). 이미지는 있는지(hi)만
    pc = os.path.join(repo, 'data', 'pc')
    os.makedirs(pc, exist_ok=True)
    for f in os.listdir(pc):
        if f.endswith('.json'): os.remove(os.path.join(pc, f))
    K = ('c', 'n', 'on', 'or', 'nw', 'r', 'k', 'at', 'lv', 'mk', 'rc', 'sub', 'ps', 'pe', 'e', 'atk', 'def', 'pr', 'pd', 'rv')
    for p in items:
        cs = []
        for c in p['cards']:
            o = {k: c.get(k) for k in K if c.get(k) not in (None, '')}
            o.update(ils(c))
            cs.append(o)
        txt = json.dumps(cs, ensure_ascii=False, separators=(',', ':'))
        open(os.path.join(pc, p['id'] + '.json'), 'w', encoding='utf-8').write(txt)
        # packs.json에 pc 파일 지문(h). pc가 커밋되지 않아 낡았으면 입력 페이지가 알아채고 packs.json 값만 씀
        next(o for o in out if o['id'] == p['id'])['h'] = hashlib.sha256(txt.encode('utf-8')).hexdigest()[:12]
    json.dump(out, open(os.path.join(repo, 'data', 'packs.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'packs.json: 팩 {len(out)}개, data/pc/ {len(items)}개')
