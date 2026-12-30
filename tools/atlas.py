#!/usr/bin/env python3
"""図鑑（content/atlas/*.json）と計算・シミュレーターの台帳（content/tools.json）の読み込み・検査・逆引き。

    python3 tools/atlas.py                 検査（Schema・ID の重複と接頭辞・参照先・前提の循環・ID の台帳・ツールの開き先）
    python3 tools/atlas.py --candidates    図鑑の指定が無い問題と、タグが一致する項目の一覧（候補。人が中身を見て new/*.json の atlas に書く）
    python3 tools/atlas.py --write-golden  ID の台帳 tests/golden/atlas.txt に今の ID を足す（消えた ID は残す）

build_app_data.py は build() から load()・check()・links() を呼び、data/atlas.json と data/links.json を書く。

共通 ID（接頭辞で種類が決まる。公開した ID は変えない・消さない。改名したら新しい項目の former に旧 ID を書く）
  con. 概念   law. 法則・式   mol. 分子   rx. 反応   mech. 反応機構   spec. 分光の特徴   xtal. 結晶構造の型
  pg. 点群   poly. 高分子   bio. 生体分子   tech. 解法カード   calc. 計算   sim. シミュレーター   問題は今の ID（OR-08-006 など）
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tags as TG  # noqa: E402

GOLDEN = ROOT / 'tests' / 'golden' / 'atlas.txt'
SECTIONS = [  # 部門（表示の順）
    ('physchem', '物理化学'), ('reactions', '化学反応・反応機構'), ('molecules', '分子・化学構造'),
    ('spectroscopy', '分光・分析'), ('inorganic', '無機・固体化学'), ('biopoly', '生化学・高分子'),
]
KIND_PREFIX = {'concept': 'con', 'law': 'law', 'molecule': 'mol', 'reaction': 'rx', 'mechanism': 'mech', 'spectral': 'spec',
               'crystal': 'xtal', 'pointgroup': 'pg', 'polymer': 'poly', 'biomolecule': 'bio'}
LINK_KINDS = ('requires', 'uses', 'related', 'contrasts', 'example')
PROBLEM_ID = re.compile(r'^[A-Z]{2,3}-[0-9]{2}-[0-9]{3}$')


def figure_alt(fid, root=ROOT):
    """図の代替テキスト（figs/<名前>.svg の <title>。tools/figsrc.py が書く）。無ければ None"""
    f = root / 'figs' / f'{fid}.svg'
    m = re.search(r'<title>(.*?)</title>', f.read_text(encoding='utf-8'), re.S) if f.exists() else None
    return html.unescape(m.group(1)) if m else None


def load(content=ROOT / 'content'):
    """戻り値：{'sections': [{section, name, desc, order, ids}], 'items': {id: item}, 'tools': {id: tool}, 'files': [Path]}"""
    content = Path(content)
    out = {'sections': [], 'items': {}, 'tools': {}, 'files': [], 'dups': []}
    adir = content / 'atlas'
    for f in sorted(adir.glob('*.json')) if adir.exists() else []:
        doc = json.loads(f.read_text(encoding='utf-8'))
        out['files'].append(f)
        out['sections'].append({'section': doc.get('section'), 'name': doc.get('name', ''), 'desc': doc.get('desc', ''),
                                'order': doc.get('order', 99), 'ids': [it.get('id') for it in doc.get('items', [])], '_doc': doc, '_file': f.name})
        for it in doc.get('items', []):
            if it.get('id') in out['items']:
                out['dups'].append(f'{f.name}: ID {it.get("id")} が重複しています')
            out['items'][it.get('id')] = {**it, '_section': doc.get('section'), '_file': f.name}
    tpath = content / 'tools.json'
    if tpath.exists():
        out['files'].append(tpath)
        tdoc = json.loads(tpath.read_text(encoding='utf-8'))
        out['_tools_doc'] = tdoc
        for t in tdoc.get('tools', []):
            if t.get('id') in out['tools'] or t.get('id') in out['items']:
                out['dups'].append(f'tools.json: ID {t.get("id")} が重複しています')
            out['tools'][t.get('id')] = t
    out['sections'].sort(key=lambda s: (s['order'], s['section'] or ''))
    return out


def all_ids(A):
    return set(A['items']) | set(A['tools'])


def former_ids(A):
    return {x for d in (A['items'], A['tools']) for v in d.values() for x in v.get('former', [])}


def schema_errors(A):
    """JSON Schema（tools/schema/atlas・tools）に合うか。jsonschema が無ければ空（CI では入っている）"""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return []
    S = ROOT / 'tools' / 'schema'
    errs = []
    import quality as Q   # 品質の共通の定義への参照（status・review）を解決する
    av = Q.schema_validator('atlas', ROOT)
    for s in A['sections']:
        for e in av.iter_errors(s['_doc']):
            errs.append(f'atlas/{s["_file"]} {"/".join(map(str, e.path))}: {e.message[:160]}')
    if '_tools_doc' in A:
        tv = Draft202012Validator(json.loads((S / 'tools.schema.json').read_text(encoding='utf-8')))
        for e in tv.iter_errors(A['_tools_doc']):
            errs.append(f'tools.json {"/".join(map(str, e.path))}: {e.message[:160]}')
    return errs


def find_cycle(items):
    """links.requires の循環を1つ返す（無ければ None）"""
    state, stack = {}, []

    def visit(i):
        state[i] = 1
        stack.append(i)
        for r in items[i].get('links', {}).get('requires', []):
            if r not in items:
                continue
            if state.get(r) == 1:
                return stack[stack.index(r):] + [r]
            if not state.get(r):
                c = visit(r)
                if c:
                    return c
        stack.pop()
        state[i] = 2
        return None
    for i in items:
        if not state.get(i):
            c = visit(i)
            if c:
                return c
    return None


def tool_targets(root=ROOT):
    """ツールの開き先として使える名前：計算トレーニングの種目（js/drill.js の TOPICS）とグラフの例（js/app.js の化学の例）"""
    drill = set(re.findall(r"\{ id: '([a-z]+)', name:", (root / 'js' / 'drill.js').read_text(encoding='utf-8')))
    app = (root / 'js' / 'app.js').read_text(encoding='utf-8')
    presets = {}
    for const, mode in (('PRESETS', '2d'), ('PRESETS3', '3d')):
        m = re.search(r'\nconst ' + const + r' = \[(.*?)\n\];', app, re.S)
        for name in re.findall(r"name: '([^']+)'", m.group(1) if m else ''):
            presets[name] = mode
    return drill, presets


def check(A, problems=None, techniques=None, fields=None, root=ROOT):
    """誤りの一覧を返す。problems = {問題ID: [図鑑ID…]}（明示の指定だけ）、techniques = {解法ID: [図鑑ID…]}、fields = 分野の key の集合"""
    errs = list(A['dups'])
    items, tools = A['items'], A['tools']
    ids = all_ids(A)
    for s in A['sections']:
        if s['section'] not in dict(SECTIONS):
            errs.append(f'atlas/{s["_file"]}: 部門 {s["section"]} がありません（{"・".join(k for k, _ in SECTIONS)}）')
    if len({s['section'] for s in A['sections']}) != len(A['sections']):
        errs.append('同じ部門のファイルが2つあります')
    for i, it in items.items():
        w = f'atlas/{it["_file"]} {i}'
        pre = KIND_PREFIX.get(it.get('kind'))
        if pre and not str(i).startswith(pre + '.'):
            errs.append(f'{w}: 種類 {it.get("kind")} の ID は {pre}. で始める')
        if fields is not None and it.get('field') not in fields:
            errs.append(f'{w}: 分野 {it.get("field")} が taxonomy.json にありません')
        for k, refs in (it.get('links') or {}).items():
            for r in refs:
                if r == i:
                    errs.append(f'{w}: links.{k} に自分自身')
                elif k == 'example' and PROBLEM_ID.match(r):
                    if problems is not None and r not in problems:
                        errs.append(f'{w}: links.example の問題 {r} がありません')
                elif r not in items:
                    errs.append(f'{w}: links.{k} の {r} が図鑑にありません')
        for k in ('calc', 'sim'):
            for r in it.get(k, []):
                if r not in tools or tools[r]['kind'] != k:
                    errs.append(f'{w}: {k} の {r} が tools.json にありません')
        if it.get('figure') and not (root / 'figs' / f'{it["figure"]["id"]}.svg').exists():
            errs.append(f'{w}: 図 figs/{it["figure"]["id"]}.svg がありません')
        for d in it.get('derivation', []):
            why = d.get('why')
            if why and why not in ids and not (PROBLEM_ID.match(why) and (problems is None or why in problems)):
                errs.append(f'{w}: 導出の根拠 {why} がありません')
        for x in it.get('former', []):
            if x in ids:
                errs.append(f'{w}: 旧 ID {x} が今も使われています')
    c = find_cycle(items)
    if c:
        errs.append('前提（links.requires）が循環しています：' + ' → '.join(c))
    drill, presets = tool_targets(root)
    for t in tools.values():
        o = t.get('open', {})
        if 'drill' in o and o['drill'] not in drill:
            errs.append(f'tools.json {t["id"]}: 計算トレーニングの種目 {o["drill"]} が js/drill.js にありません')
        if 'preset' in o:
            if o['preset'] not in presets:
                errs.append(f'tools.json {t["id"]}: グラフの例「{o["preset"]}」が js/app.js にありません')
            elif presets[o['preset']] != o.get('mode', '2d'):
                errs.append(f'tools.json {t["id"]}: グラフの例「{o["preset"]}」のモードは {presets[o["preset"]]}')
    for pid, refs in (problems or {}).items():
        for r in refs or []:
            if r not in items:
                errs.append(f'{pid}: 「図鑑」列の {r} が図鑑にありません')
    for tid, refs in (techniques or {}).items():
        for r in refs or []:
            if r not in items:
                errs.append(f'解法カード {tid}: atlas の {r} が図鑑にありません')
    return errs


def tag_index(A, cmap):
    """タグ（正規化した文字列）→ 図鑑 ID。項目の名前・別名（タグ辞書の正規名にそろえる）から作る"""
    idx = {}
    for i, it in A['items'].items():
        for w in [it['name'], *it.get('aliases', [])]:
            idx.setdefault(TG.norm(TG.to_canonical(w, cmap)), []).append(i)
    return idx


def infer(tags, tidx):
    """タグから図鑑 ID の候補を出す（タグの並び順、重複なし）。広いタグ（pKa・平衡定数など）は、その法則を使わない問題も拾うので、
    問題の結びつきには使わない（v0.3.3。候補の一覧 --candidates だけ）"""
    out = []
    for t in tags or []:
        for i in tidx.get(TG.norm(t), []):
            if i not in out:
                out.append(i)
    return out


def links(A, problems, techniques=None, version='', cmap=None):
    """逆引き（双方向）の索引。problems = [{id, atlas: [..] | None, tg: [正規名…], lv}]、techniques = [{id, atlas?, tags}]
    戻り値：(links.json の dict, atlas.json の dict)"""
    items, tools = A['items'], A['tools']
    tidx = tag_index(A, cmap or {})
    nodes = {i: {k: [] for k in ('problems', 'techniques', 'calc', 'sim', 'requires', 'requiredBy', 'uses', 'usedBy',
                                 'related', 'contrasts', 'example', 'exampleOf')} for i in items}
    for t in tools:
        nodes[t] = {'atlas': []}
    add = lambda i, k, v: (v not in nodes[i][k]) and nodes[i][k].append(v)  # noqa: E731
    for i, it in items.items():
        L = it.get('links', {})
        for r in L.get('requires', []):
            add(i, 'requires', r); add(r, 'requiredBy', i)
        for r in L.get('uses', []):
            add(i, 'uses', r); add(r, 'usedBy', i)
        for k in ('related', 'contrasts'):       # 向きのない関係は両側に
            for r in L.get(k, []):
                add(i, k, r); add(r, k, i)
        for r in L.get('example', []):
            add(i, 'example', r)
            if r in items:
                add(r, 'exampleOf', i)
        for k in ('calc', 'sim'):
            for r in it.get(k, []):
                add(i, k, r); add(r, 'atlas', i)
    by_problem = {}
    lv = {p['id']: p.get('lv', 0) for p in problems}
    for p in problems:
        ids = list(p.get('atlas') or [])    # 明示の指定だけ（タグからの自動はしない）
        if not ids:
            continue
        by_problem[p['id']] = {'a': ids}
        for i in ids:
            add(i, 'problems', p['id'])
    by_tech = {}
    for t in techniques or []:
        ids = list(t.get('atlas') or [])
        if ids:
            by_tech[t['id']] = ids
            for i in ids:
                add(i, 'techniques', t['id'])
    for n in nodes.values():
        if 'problems' in n:
            n['problems'].sort(key=lambda x: (lv.get(x, 0), x))
    # 空の配列は書かない（ファイルを小さく）
    nodes = {i: {k: v for k, v in n.items() if v} for i, n in nodes.items()}
    L = {'dataVersion': version, 'format': 'cartesia.links/1', 'nodes': nodes, 'problems': by_problem, 'techniques': by_tech}
    import quality as Q

    def strip(it):
        # 品質の記録（status・review・旧記録 reviewed）は配信しない。表示用の reviewed は記録から計算する（第2.4版 5節）
        out = {}
        for k, v in it.items():
            if k.startswith('_') or k in ('status', 'review'):
                continue
            out[k] = Q.expert_reviewed(it, 'atlas') if k == 'reviewed' else v
        if out.get('figure'):
            out['figure'] = {**out['figure'], 'alt': figure_alt(out['figure']['id']) or ''}
        if 'review' in it and 'reviewed' not in it:
            keys = list(out)
            pos = keys.index('sources') if 'sources' in keys else len(keys)
            out = {**{k: out[k] for k in keys[:pos]}, 'reviewed': Q.expert_reviewed(it, 'atlas'), **{k: out[k] for k in keys[pos:]}}
        return out
    AT = {'dataVersion': version, 'format': 'cartesia.atlas-data/1',
          'sections': [{'section': s['section'], 'name': s['name'], 'desc': s['desc'], 'ids': s['ids']} for s in A['sections']],
          'items': {i: strip(it) for i, it in items.items()},
          'tools': {i: {k: v for k, v in t.items() if k != 'former'} for i, t in tools.items()}}
    return L, AT


def golden_errors(A, path=GOLDEN):
    if not path.exists():
        return [f'ID の台帳 {path.relative_to(ROOT)} がありません（--write-golden で作る）']
    have, former = all_ids(A), former_ids(A)
    gone = [x for x in path.read_text(encoding='utf-8').split() if x not in have and x not in former]
    return [f'図鑑・ツールの ID が消えた: {x}（台帳 tests/golden/atlas.txt にある。改名なら新しい項目の former に書く）' for x in gone]


def write_golden(A, path=GOLDEN):
    old = set(path.read_text(encoding='utf-8').split()) if path.exists() else set()
    new = sorted(old | all_ids(A))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(new) + '\n', encoding='utf-8')
    return len(new) - len(old)


def main():
    argv = sys.argv[1:]
    content = ROOT / 'content'
    A = load(content)
    if '--write-golden' in argv:
        print(f'台帳に {write_golden(A)} 件を足しました')
    import build_app_data as BA
    tax, _, problems, _ = BA.load_content(content)
    pmap = {p['id']: p.get('atlas') for p in problems}
    if '--candidates' in argv:
        cmap = TG.canonical_map(TG.load(content))
        tidx, n = tag_index(A, cmap), 0
        for p in problems:
            if p.get('atlas') or p['quality']['status'] != 'published':
                continue
            c = infer([TG.to_canonical(t, cmap) for t in p.get('tags', [])], tidx)
            if c:
                n += 1
                print(p['id'], p['theme'], '→', '、'.join(c))
        print(f'候補のある問題 {n}問（中身を見て、使うものだけを new/*.json の atlas に書く）')
        return
    tpath = content / 'techniques.json'
    techs = json.loads(tpath.read_text(encoding='utf-8'))['techniques'] if tpath.exists() else []
    errs = schema_errors(A) + check(A, pmap, {t['id']: t.get('atlas') for t in techs}, {f['key'] for f in tax['fields']}) + golden_errors(A)
    print(f'図鑑 {len(A["items"])}項目（{len(A["sections"])}部門）・ツール {len(A["tools"])}件を検査、誤り {len(errs)}件')
    for e in errs[:60]:
        print(' ', e)
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
