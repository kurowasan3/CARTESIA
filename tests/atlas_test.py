#!/usr/bin/env python3
"""図鑑（tools/atlas.py）の単体テスト：検査（Schema・参照先・前提の循環・ID の台帳・ツールの開き先）と逆引き（links.json）"""
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import atlas as AT  # noqa: E402

passed = failed = 0


def ok(c, m):
    global passed, failed
    if c:
        passed += 1
    else:
        failed += 1
        print('  FAIL ' + m)


def item(i, kind, **kw):
    base = {'id': i, 'kind': kind, 'name': i, 'aliases': [], 'field': 'TH-06', 'summary': 's', 'tex': '', 'conditions': [], 'derivation': [],
            'facts': {}, 'links': {}, 'calc': [], 'sim': [], 'misconceptions': [], 'cards': 'auto', 'reviewed': False, 'sources': []}
    base.update(kw)
    return base


def make(items, tools=None):
    d = Path(tempfile.mkdtemp())
    (d / 'atlas').mkdir()
    (d / 'atlas' / 'physchem.json').write_text(json.dumps({'schema': 'cartesia.atlas/1', 'section': 'physchem', 'name': '物理化学', 'items': items},
                                                          ensure_ascii=False), encoding='utf-8')
    (d / 'tools.json').write_text(json.dumps({'schema': 'cartesia.tools/1', 'tools': tools or []}, ensure_ascii=False), encoding='utf-8')
    return AT.load(d)


good = [
    item('con.chemical-potential', 'concept', aliases=['化学ポテンシャル']),
    item('law.dg-k', 'law', links={'requires': ['con.chemical-potential']}, calc=['calc.drill.thermo']),
    item('law.van-t-hoff', 'law', aliases=['ファントホッフの式'], links={'requires': ['law.dg-k'], 'contrasts': ['law.arrhenius']},
         derivation=[{'step': 'ln K = −ΔG°/RT', 'why': 'law.dg-k'}]),
    item('law.arrhenius', 'law', field='KI-03', aliases=['アレニウスの式'], sim=['sim.preset.arrhenius']),
]
tools = [{'id': 'calc.drill.thermo', 'kind': 'calc', 'name': '熱力学', 'open': {'drill': 'thermo'}},
         {'id': 'sim.preset.arrhenius', 'kind': 'sim', 'name': 'アレニウス', 'open': {'preset': 'アレニウスプロット', 'mode': '2d'}}]
A = make(good, tools)
FIELDS = {'TH-06', 'KI-03'}
ok(AT.check(A, {}, {}, FIELDS) == [], f'正しいデータは誤りなし {AT.check(A, {}, {}, FIELDS)}')
ok(AT.schema_errors(A) == [], f'正しいデータは Schema に合う {AT.schema_errors(A)}')

# ---- 参照先の存在
bad = copy.deepcopy(good)
bad[2]['links']['related'] = ['law.nothing']
ok(any('law.nothing' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), '無い項目への links を見つける')
bad = copy.deepcopy(good)
bad[1]['calc'] = ['calc.nothing']
ok(any('calc.nothing' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), 'tools.json に無い計算を見つける')
bad = copy.deepcopy(good)
bad[2]['derivation'][0]['why'] = 'law.nothing'
ok(any('導出の根拠' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), '導出の根拠の参照切れを見つける')
ok(any('「図鑑」列' in e for e in AT.check(A, {'TH-06-001': ['law.nothing']}, {}, FIELDS)), '問題の「図鑑」列の参照切れを見つける')
ok(any('分野' in e for e in AT.check(A, {}, {}, {'TH-06'})), 'taxonomy に無い分野を見つける')
bad = copy.deepcopy(good)
bad[0]['kind'] = 'law'
ok(any('で始める' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), '種類と ID の接頭辞の食い違いを見つける')
bad = copy.deepcopy(good) + [item('law.dg-k', 'law')]
ok(any('重複' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), 'ID の重複を見つける')

# ---- 前提の循環
bad = copy.deepcopy(good)
bad[0]['links'] = {'requires': ['law.van-t-hoff']}
errs = AT.check(make(bad, tools), {}, {}, FIELDS)
ok(any('循環' in e and 'con.chemical-potential' in e for e in errs), f'requires の循環を見つける {errs}')

# ---- ツールの開き先（js/drill.js の種目・js/app.js のグラフの例）
bt = copy.deepcopy(tools)
bt[0]['open'] = {'drill': 'nothing'}
bt[1]['open'] = {'preset': '球と平面', 'mode': '3d'}
errs = AT.check(make(good, bt), {}, {}, FIELDS)
ok(any('種目 nothing' in e for e in errs) and any('球と平面' in e for e in errs), f'無い計算の種目・外した数学の例を開き先にすると誤り {errs}')

# ---- Schema（links の種類は5つだけ・必須の項目）
bad = copy.deepcopy(good)
bad[0]['links'] = {'seeAlso': ['law.dg-k']}
del bad[1]['summary']
se = AT.schema_errors(make(bad, tools))
ok(any('seeAlso' in e for e in se) and any('summary' in e for e in se), f'Schema：決めていない links の種類・必須の項目の欠け {se}')

# ---- ID の台帳
with tempfile.TemporaryDirectory() as d:
    g = Path(d) / 'atlas.txt'
    ok(AT.write_golden(A, g) == 6, '台帳に ID を書く（図鑑4・ツール2）')
    ok(AT.golden_errors(A, g) == [], '台帳と同じなら誤りなし')
    less = make(good[:3], tools)
    ok(any('law.arrhenius' in e for e in AT.golden_errors(less, g)), '台帳にある ID が消えたら誤り')
    renamed = copy.deepcopy(good)
    renamed[3]['id'] = 'law.arrhenius-equation'
    renamed[3]['former'] = ['law.arrhenius']
    ok(AT.golden_errors(make(renamed, tools), g) == [], '改名して former に旧 ID を書けば消失にならない')
    AT.write_golden(less, g)
    ok('law.arrhenius' in g.read_text(), '台帳は消えた ID も残す（書き足すだけ）')

# ---- 図（figs/ にあるか・代替テキスト）
bad = copy.deepcopy(good)
bad[0]['figure'] = {'id': 'no-such-figure', 'caption': 'c'}
ok(any('no-such-figure' in e for e in AT.check(make(bad, tools), {}, {}, FIELDS)), 'figs/ に無い図を見つける')

# ---- 逆引き（明示の指定だけ。v0.3.3 でタグからの自動をやめた：広いタグが、その法則を使わない問題も拾うため）
L, D = AT.links(A, [{'id': 'TH-06-001', 'atlas': None, 'tg': ['ファントホッフの式'], 'lv': 1},
                    {'id': 'KI-03-002', 'atlas': ['law.arrhenius', 'law.dg-k'], 'tg': ['ファントホッフの式'], 'lv': 0}],
                [{'id': 'eq-ice', 'tags': ['化学ポテンシャル']}, {'id': 'th-mu', 'atlas': ['con.chemical-potential']}], 'v1', {})
N = L['nodes']
ok(not N['law.van-t-hoff'].get('problems') and 'TH-06-001' not in L['problems'], 'タグが一致しても、指定の無い問題は結ばない')
ok(L['problems']['KI-03-002'] == {'a': ['law.arrhenius', 'law.dg-k']}, '明示の指定のとおりに結ぶ')
ok(AT.infer(['ファントホッフの式'], AT.tag_index(A, {})) == ['law.van-t-hoff'], 'タグの一致は候補として出せる')
ok(N['law.dg-k']['requiredBy'] == ['law.van-t-hoff'] and N['con.chemical-potential']['requiredBy'] == ['law.dg-k'], 'requires の逆向き')
ok(N['law.arrhenius']['contrasts'] == ['law.van-t-hoff'], '向きのない関係（contrasts）は両側に')
ok(N['calc.drill.thermo']['atlas'] == ['law.dg-k'] and N['sim.preset.arrhenius']['atlas'] == ['law.arrhenius'], '計算・シミュレーターから図鑑へ')
ok(N['con.chemical-potential']['techniques'] == ['th-mu'] and L['techniques'] == {'th-mu': ['con.chemical-potential']}, '解法カードも明示の指定だけで結ぶ')
ok(D['items']['law.van-t-hoff']['derivation'][0]['why'] == 'law.dg-k' and '_file' not in D['items']['law.van-t-hoff'], '表示用の atlas.json に内部の項目を入れない')

# ---- 本物のデータ
R = AT.load()
ok(AT.schema_errors(R) == [], f'content/atlas と tools.json が Schema に合う {AT.schema_errors(R)[:3]}')
ok(AT.golden_errors(R) == [], f'台帳 tests/golden/atlas.txt の ID がすべてある {AT.golden_errors(R)[:3]}')
ok({'law.van-t-hoff', 'con.chemical-potential'} <= set(R['items']), 'サンプル項目（ファントホッフの式・化学ポテンシャル）がある')

LK = json.loads((AT.ROOT / 'data' / 'links.json').read_text(encoding='utf-8'))
AD = json.loads((AT.ROOT / 'data' / 'atlas.json').read_text(encoding='utf-8'))
WRONG = [('law.mass-action', 'KI-04-001'), ('law.mass-action', 'SF-02-002'), ('law.henderson-hasselbalch', 'OR-03-001'),
         ('law.henderson-hasselbalch', 'OR-03-002'), ('law.henderson-hasselbalch', 'OR-03-003'), ('law.henderson-hasselbalch', 'OR-03-005'),
         ('law.arrhenius', 'KI-02-006')]
back = [w for w in WRONG if w[1] in LK['nodes'][w[0]].get('problems', [])]
ok(not back, f'主題の違う結びつき（issues.md A-7）が戻っていない {back}')
ok(not any('auto' in v for v in LK['problems'].values()), '公開データに自動の結びつきが無い')
ok({s['section'] for s in AD['sections']} == {k for k, _ in AT.SECTIONS}, '6部門すべてに項目がある')
noalt = [i for i, it in AD['items'].items() if it.get('figure') and not it['figure'].get('alt')]
ok(not noalt, f'図鑑の図すべてに代替テキストがある {noalt}')
mark = [i for i, it in R['items'].items() for x in [it['summary'], *[c['text'] for c in it['conditions']], *[y for m in it['misconceptions'] for y in m.values()], *[s['step'] for s in it['derivation']]] if '$' in x or '\\' in x]
ok(not mark, f'式を描かない欄（要約・条件・導出・誤解）に TeX を書いていない {mark}')

print(f'図鑑の検査と逆引き：{passed} 件合格' + (f'，{failed} 件失敗' if failed else ''))
sys.exit(1 if failed else 0)
