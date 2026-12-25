#!/usr/bin/env python3
"""品質の判定の関数（tools/quality.py）のテスト：CARTESIA Phase 1-A・1-B0

仕様：docs/improvement/quality-standards.md 第2.4版。33〜36 は第2.4版で足したもの（33：scope（D2）、34：欄の構成（D3）、35：経過措置の関門（5.1.7節）、36：記録の欄の規則（D4））。
1〜25 は docs/improvement/phase1a-instructions.md のテストの番号。
26〜32 は最終監査（2026-12-21）で見つかったテストの不足を埋めたもの（26：X4、27：X16、28：X15b、29：X22、30：X21、31：X23 の根拠、32：M1）。
規則を壊したときにこれらが失敗することは tests/quality_mutation.test.py が確かめる。
作り物のデータ（tests/fixtures/quality/）だけを使う。content/ は 25 番（読むだけの報告）で読むだけ。
"""
import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import quality as Q  # noqa: E402

FIX = ROOT / 'tests' / 'fixtures' / 'quality'
REV_A, REV_B = 'aaaaaaaaaaaa', 'bbbbbbbbbbbb'
passed, failed = 0, []


def load(name):
    return json.loads((FIX / name).read_text(encoding='utf-8'))


def check(cond, label):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(label)
        print('FAIL', label)


FULL_SCOPE = ['correctness', 'explanation', 'difficulty', 'pedagogy']
# 欄の構成（2.2.1節）：数値だけ・数値なし・混ざった
NUM, QUAL, MIX = {'l1': 1, 'other': 0}, {'l1': 0, 'other': 1}, {'l1': 2, 'other': 1}


def rec(rid, rev, result, *, date='2026-12-10', follows=None, corrects=None, track='expert', reviewer='専門家A', model='model-x', notes='', scope=None):
    r = {'id': rid, 'date': date, 'rev': rev, 'scope': list(scope or FULL_SCOPE), 'result': result, 'notes': notes}
    if follows:
        r['follows'] = follows
    if corrects:
        r.update({'corrects': corrects, 'corrected_on': '2026-12-15', 'correction_note': '書き間違いの訂正'})
    if track == 'expert':
        r['reviewer'] = reviewer
    else:
        r['model'] = model
    return r


def with_tracks(obj, kind, ai=(), expert=()):
    """obj の深いコピーに確認の記録を入れる（3.3節の置き場所）"""
    o = copy.deepcopy(obj)
    box = o['quality'] if kind in ('problem', 'sim') else o['review']
    box['ai'] = [copy.deepcopy(r) for r in ai]
    box['expert'] = [copy.deepcopy(r) for r in expert]
    return o


SIM = {'id': 'sim.zz', 'model': {'eq': 'dA/dt=-kA'}, 'defaults': {'k': 1.0}, 'ranges': {'k': [0.001, 1000]},
       'quality': {'status': 'draft', 'ai': [], 'expert': []}}
SIM_FIELDS = ('model', 'defaults', 'ranges')
SIM_KW = {'fields': SIM_FIELDS, 'code_rev': 'code-v1'}


def r1_r5(kind='atlas', track='expert'):
    base = load('atlas_item.json') if kind == 'atlas' else load('problem.json')
    cur = Q.compute_rev(base, kind)
    revs = {'A': REV_A, 'B': REV_B, 'C': cur}
    recs = []
    for r in load('r1_r5.json')['records']:
        x = rec(r['id'], revs[r['rev']], r['result'], date=r['date'], follows=r.get('follows'), track=track)
        recs.append(x)
    return base, cur, recs


# ------------------------------------------------------------------ 1. 4.1節の例（R1〜R5）
def t01():
    base, cur, recs = r1_r5()
    exp = load('r1_r5.json')['expected']
    fs = Q.findings(recs, cur)
    ok = set(Q.valid_ok(recs, cur))
    for rid, e in exp.items():
        check((rid in fs) == e['finding'], f'1:{rid} は指摘か')
        if e['finding']:
            check(fs[rid]['resolved'] == e['resolved'], f'1:{rid} の解決の状態')
            check(fs[rid]['by'] == e['by'], f'1:{rid} を解決した記録')
        check((rid in ok) == e['valid_ok'], f'1:{rid} は今の版の有効な合格か')
    # 警告・拒否：未解決は R5 だけ。問題なら警告、図鑑なら拒否
    ai_ok = [rec('A1', cur, 'ok', track='ai')]
    g = Q.gate(with_tracks(base, 'atlas', ai_ok, recs), 'atlas', 'pass', None, None)
    check('OPEN_FINDING_EXPERT' in g['reasons'] and not g['allowed'], '1:図鑑では R5 で拒否')
    check('L3_MISSING' not in g['reasons'], '1:図鑑の L3 は R4 で満たす')
    pb, pcur, precs = r1_r5('problem')
    g = Q.gate(with_tracks(pb, 'problem', [], precs), 'problem', 'pass', 'pass', NUM)
    check(g['allowed'] and 'OPEN_FINDING_EXPERT' in g['warnings'] and not g['reasons'], '1:問題では R5 は警告だけ')
    # 記録ごとの「警告・拒否の対象か」を直接確かめる（未解決の指摘として数えられるのは R5 だけ）
    OPEN = {'R1': False, 'R2': False, 'R3': False, 'R4': False, 'R5': True}
    v = Q.verification(with_tracks(base, 'atlas', ai_ok, recs), 'atlas')
    for rid, want in OPEN.items():
        check((rid in v['expert']['open']) == want, f'1:{rid} は未解決の指摘として警告・拒否の対象か（期待：{want}）')
    check(v['expert']['open'] == ['R5'], '1:未解決の指摘は R5 だけ')
    # R5 を除くと、図鑑は通り、問題の警告も消える（拒否・警告の原因が R5 だけであることの直接の確認）
    no5 = [r for r in recs if r['id'] != 'R5']
    g = Q.gate(with_tracks(base, 'atlas', ai_ok, no5), 'atlas', 'pass', None, None)
    check(g == {'allowed': True, 'reasons': [], 'warnings': [], 'transition_removable': False}, '1:R5 が無ければ図鑑は通る（R1〜R4 は拒否の原因でない）')
    pno5 = [r for r in precs if r['id'] != 'R5']
    g = Q.gate(with_tracks(pb, 'problem', [], pno5), 'problem', 'pass', 'pass', NUM)
    check(g == {'allowed': True, 'reasons': [], 'warnings': [], 'transition_removable': False}, '1:R5 が無ければ問題の警告も無い（R1〜R4 は警告の原因でない）')
    # AI の系列でも同じ判定
    _, cur2, recs_ai = r1_r5(track='ai')
    fs2 = Q.findings(recs_ai, cur2)
    check({k: v['resolved'] for k, v in fs2.items()} == {'R1': True, 'R3': True, 'R5': False}, '1:AI の系列でも同じ')


# ------------------------------------------------------------------ 2. 系列をまたいだ follows
def t02():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    ex = [rec('X1', REV_A, 'rejected')]
    ai = [rec('Y1', cur, 'ok', follows='X1', track='ai', date='2026-12-11')]
    codes = {x['code'] for x in Q.check_track(ai, other=ex, track='ai')}
    check('FOLLOWS_OTHER_TRACK' in codes, '2:AI の ok が専門家の記録に follows すると拒否')
    check(Q.findings(ex, cur)['X1']['resolved'] is False, '2:専門家の rejected は AI の ok で解決しない')
    g = Q.gate(with_tracks(base, 'atlas', ai, ex), 'atlas', 'pass', None, None)
    check('L0_RECORDS_INVALID' in g['reasons'] and 'OPEN_FINDING_EXPERT' in g['reasons'], '2:関門も拒否')


# ------------------------------------------------------------------ 3. follows の無い ok
def t03():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    recs = [rec('E1', REV_A, 'needs_revision'), rec('E2', cur, 'ok', date='2026-12-11')]
    check(Q.valid_ok(recs, cur) == ['E2'], '3:follows の無い ok は今の版の合格に数える')
    check(Q.findings(recs, cur)['E1']['resolved'] is False, '3:follows の無い ok は過去の指摘を解決しない')


# ------------------------------------------------------------------ 4. 同じ版の ok と rejected
def t04():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    recs = [rec('E1', cur, 'rejected', reviewer='専門家A'), rec('E2', cur, 'ok', follows='E1', reviewer='専門家B', date='2026-12-11')]
    check(Q.findings(recs, cur)['E1']['resolved'] is False, '4:同じ版の ok は rejected を解決しない')
    recs2 = [rec('E1', cur, 'rejected', reviewer='専門家A'), rec('E2', cur, 'ok', reviewer='専門家B')]
    check(Q.findings(recs2, cur)['E1']['resolved'] is False, '4:並んだ ok（follows 無し）でも未解決')


# ------------------------------------------------------------------ 5. 修正前と同じ版の ok
def t05():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    recs = [rec('E1', cur, 'needs_revision'), rec('E2', cur, 'ok', follows='E1', date='2026-12-11')]
    check(Q.findings(recs, cur)['E1']['resolved'] is False, '5:修正前と同じ版の ok は解決しない')


# ------------------------------------------------------------------ 6. 内容を1文字変える
def t06():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    pa = with_tracks(p, 'problem', [rec('A1', cur, 'ok', track='ai')], [rec('E1', cur, 'ok')])
    check(Q.verification(pa, 'problem')['label'] == '専門家確認済み', '6:変える前は専門家確認済み')
    pb = copy.deepcopy(pa)
    pb['statement']['tex'] = pb['statement']['tex'].replace('0.100', '0.101')
    check(Q.compute_rev(pb, 'problem') != cur, '6:1文字で版が変わる')
    v = Q.verification(pb, 'problem')
    check(v['ai']['ok'] == [] and v['expert']['ok'] == [] and v['label'] == '未検証', '6:前の版の L2・L3 は無効')
    for path in (('answer', 'tex'), ('idea', 'tex'), ('grading', 'spec')):
        pc = copy.deepcopy(p)
        pc[path[0]][path[1]] += 'x'
        check(Q.compute_rev(pc, 'problem') != cur, f'6:{".".join(path)} の変更で版が変わる')
    pc = copy.deepcopy(p)
    pc['solutions'][0]['tex'] += 'x'
    check(Q.compute_rev(pc, 'problem') != cur, '6:解説の変更で版が変わる')


# ------------------------------------------------------------------ 7. 正規化
def t07():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    a = copy.deepcopy(p)
    a['statement']['tex'] = a['statement']['tex'] + '   \t'
    check(Q.compute_rev(a, 'problem') == cur, '7:行末の空白')
    b = copy.deepcopy(p)
    b['solutions'][0]['tex'] = b['solutions'][0]['tex'] + '\n2行目'
    c = copy.deepcopy(p)
    c['solutions'][0]['tex'] = c['solutions'][0]['tex'] + '\r\n2行目'
    check(Q.compute_rev(b, 'problem') == Q.compute_rev(c, 'problem'), '7:改行コード')
    d = copy.deepcopy(p)
    d['solutions'] = [dict(reversed(list(s.items()))) for s in d['solutions']]
    d = dict(reversed(list(d.items())))
    check(Q.compute_rev(d, 'problem') == cur, '7:キーの順序')
    e1, e2 = copy.deepcopy(p), copy.deepcopy(p)
    e1['idea']['tex'] = 'が'                       # 合成済み（U+304C）
    e2['idea']['tex'] = 'か\u3099'                 # 分解（か＋濁点）
    check(Q.compute_rev(e1, 'problem') == Q.compute_rev(e2, 'problem'), '7:Unicode の合成')
    f = copy.deepcopy(p)
    f['statement']['tex'] = '  ' + f['statement']['tex']
    check(Q.compute_rev(f, 'problem') != cur, '7:行頭の空白は違いとして扱う')


# ------------------------------------------------------------------ 8. 版の対象外の項目
def t08():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    for k, v in (('id', 'ZZ-09-009'), ('field', 'ZZ-02'), ('minutes', 99), ('theme', '別'), ('topic', '別'),
                 ('unit', '別'), ('tags', ['別']), ('atlas', []), ('methods', ['tech.x']), ('provenance', {'created': '2030-01-01'}),
                 ('quality', {'status': 'hidden', 'ai': [rec('A1', REV_A, 'ok', track='ai')], 'expert': [], 'legacy': {'verified': True}})):
        x = copy.deepcopy(p)
        x[k] = v
        check(Q.compute_rev(x, 'problem') == cur, f'8:問題の {k} は版の対象外')
    x = copy.deepcopy(p)
    x['level'] = (p.get('level') or 1) % 5 + 1
    check(Q.compute_rev(x, 'problem') != cur, '8:問題の level（難易度）は版の対象（第2.4版 D1）')
    x = copy.deepcopy(p)
    x['solutions'][0]['memo'] = '版に入れない'
    check(Q.compute_rev(x, 'problem') == cur, '8:解説の要素の id・kind・tex 以外は対象外')
    a = load('atlas_item.json')
    acur = Q.compute_rev(a, 'atlas')
    for k, v in (('id', 'law.other'), ('former', ['x']), ('status', 'published'), ('problems', []), ('reviewed', True),
                 ('review', {'ai': [rec('A1', REV_A, 'ok', track='ai')], 'expert': [], 'legacy': {'reviewed': True}})):
        x = copy.deepcopy(a)
        x[k] = v
        check(Q.compute_rev(x, 'atlas') == acur, f'8:図鑑の {k} は版の対象外')
    t = load('technique.json')
    tcur = Q.compute_rev(t, 'technique')
    for k, v in (('id', 'tech.other'), ('former', ['x']), ('tags', ['別']), ('weak', ['別']), ('status', 'published'), ('reviewed', True)):
        x = copy.deepcopy(t)
        x[k] = v
        check(Q.compute_rev(x, 'technique') == tcur, f'8:解法カードの {k} は版の対象外')
    s = copy.deepcopy(SIM)
    scur = Q.compute_rev(s, 'sim', **SIM_KW)
    s['quality'] = {'status': 'published', 'ai': [], 'expert': []}
    s['id'] = 'sim.other'
    check(Q.compute_rev(s, 'sim', **SIM_KW) == scur, '8:シミュレーターの id・quality は版の対象外')
    s['model']['eq'] = 'dA/dt=-2kA'
    check(Q.compute_rev(s, 'sim', **SIM_KW) != scur, '8:シミュレーターのモデルの変更で版が変わる')
    check(Q.compute_rev(SIM, 'sim', fields=SIM_FIELDS, code_rev='code-v2') != scur, '8:モデルのコードの版で版が変わる')
    try:
        Q.compute_rev(SIM, 'sim')
        check(False, '8:シミュレーターは許可リストとコードの版が必要')
    except Q.QualityError:
        check(True, '8:シミュレーターは許可リストとコードの版が必要')


# ------------------------------------------------------------------ 9. 配列の順序・null・型
def t09():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    x = copy.deepcopy(p)
    x['solutions'].append({'id': 'alt', 'kind': 'alt', 'tex': '別解'})
    y = copy.deepcopy(x)
    y['solutions'].reverse()
    check(Q.compute_rev(x, 'problem') != Q.compute_rev(y, 'problem'), '9:解説の順序で版が変わる')
    z = copy.deepcopy(p)
    z['images'].reverse()
    check(Q.compute_rev(z, 'problem') != cur, '9:図の順序で版が変わる')
    a = load('atlas_item.json')
    acur = Q.compute_rev(a, 'atlas')
    b = copy.deepcopy(a)
    b['aliases'].reverse()
    check(Q.compute_rev(b, 'atlas') != acur, '9:図鑑の aliases の順序で版が変わる')
    c = copy.deepcopy(a)
    c['figure'] = None
    check('figure' not in a and Q.compute_rev(c, 'atlas') != acur, '9:無い項目と null は別')
    d2, ds = copy.deepcopy(a), copy.deepcopy(a)
    d2['level'], ds['level'] = 2, '2'
    check(Q.compute_rev(d2, 'atlas') != Q.compute_rev(ds, 'atlas'), '9:2 と "2" は別')
    df = copy.deepcopy(a)
    df['level'] = 2.0
    check(Q.compute_rev(d2, 'atlas') != Q.compute_rev(df, 'atlas'), '9:2 と 2.0 も別（実装の解釈。実装メモ）')


# ------------------------------------------------------------------ 10. inconclusive
def t10():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    recs = [rec('E1', REV_A, 'needs_revision'), rec('E2', cur, 'inconclusive', follows='E1', date='2026-12-11')]
    check(Q.findings(recs, cur)['E1']['resolved'] is False, '10:inconclusive は解決にならない')
    check(Q.valid_ok(recs, cur) == [], '10:inconclusive は合格に数えない')
    check('E2' not in Q.findings(recs, cur), '10:inconclusive は指摘にも数えない')
    v = Q.verification(with_tracks(base, 'atlas', [rec('A1', cur, 'inconclusive', track='ai')], []), 'atlas')
    check(v['label'] == '未検証' and v['ai']['open'] == [], '10:inconclusive だけなら未検証で、警告の対象でもない')


# ------------------------------------------------------------------ 11. 多段の訂正
def t11():
    raw = [rec('X', REV_A, 'rejected', date='2026-12-01'),
           rec('K1', REV_A, 'needs_revision', date='2026-12-01', corrects='X'),
           rec('K2', REV_B, 'needs_revision', date='2026-12-01', corrects='K1', notes='版も訂正')]
    before = copy.deepcopy(raw)
    check(Q.check_track(raw, track='expert') == [], '11:多段の訂正は正しい系列')
    view = Q.effective(raw)
    check([r['id'] for r in view] == ['X'], '11:表示は X だけ（K1・K2 は別の記録として出ない）')
    check(view[0]['rev'] == REV_B and view[0]['notes'] == '版も訂正' and view[0]['_corrected_by'] == ['K1', 'K2'], '11:X は K2 の内容')
    check(raw == before and len(raw) == 3, '11:原本は3件とも残り、変わらない')


# ------------------------------------------------------------------ 12. 訂正の競合
def t12():
    raw = [rec('X', REV_A, 'rejected'), rec('K1', REV_A, 'needs_revision', corrects='X'), rec('K2', REV_B, 'rejected', corrects='X')]
    codes = {x['code'] for x in Q.check_track(raw, track='expert')}
    check('CORRECTS_CONFLICT' in codes, '12:同じ記録を2件が直接訂正すると拒否')
    try:
        Q.effective(raw)
        check(False, '12:競合のある系列から表示を作らない')
    except Q.QualityError:
        check(True, '12:競合のある系列から表示を作らない')


# ------------------------------------------------------------------ 13. corrects・follows の循環
def t13():
    raw = [rec('K1', REV_A, 'ok', corrects='K2'), rec('K2', REV_A, 'ok', corrects='K1')]
    codes = {x['code'] for x in Q.check_track(raw, track='expert')}
    check('CORRECTS_CYCLE' in codes, '13:corrects の循環を拒否')
    raw2 = [rec('X', REV_A, 'needs_revision', date='2026-12-10'), rec('Y', REV_B, 'ok', follows='X', date='2026-12-10'),
            rec('K', REV_A, 'needs_revision', date='2026-12-10', follows='Y', corrects='X')]
    check(Q.check_track(raw2[:2], track='expert') == [], '13:訂正の前は循環しない')
    codes2 = {x['code'] for x in Q.check_track(raw2, track='expert')}
    check('FOLLOWS_CYCLE' in codes2, '13:訂正後の表示で follows が循環すると拒否')
    raw3 = [rec('X', REV_A, 'needs_revision'), rec('K', REV_B, 'needs_revision', corrects='X'), rec('Z', REV_B, 'ok', follows='K')]
    check('FOLLOWS_TO_CORRECTION' in {x['code'] for x in Q.check_track(raw3, track='expert')}, '13:follows は訂正の記録を指さない（実装の解釈）')


# ------------------------------------------------------------------ 14. 訂正された rejected
def t14():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    x = rec('X', cur, 'rejected', date='2026-12-01')          # 実際は古い版 A を確認したのに、版を書き間違えた
    s = rec('S', cur, 'ok', follows='X', date='2026-12-05')
    prev = [x, s]
    check(Q.findings(prev, cur)['X']['resolved'] is False, '14:訂正の前は（同じ版なので）未解決')
    k = rec('K', REV_A, 'rejected', date='2026-12-01', corrects='X', notes='版の書き間違いを訂正')
    raw = [x, s, k]
    check(Q.check_track(raw, track='expert') == [], '14:訂正つきの系列は正しい')
    check(Q.findings(raw, cur)['X']['resolved'] is True and Q.findings(raw, cur)['X']['by'] == 'S', '14:判定は訂正後の内容で行う')
    check(raw[0]['result'] == 'rejected' and raw[0]['rev'] == cur, '14:原本には rejected が元のまま残る')
    check(Q.append_only(prev, raw) == [], '14:訂正の追加は追記だけの検査を通る（原本で比べる）')
    k2 = rec('K', cur, 'needs_revision', date='2026-12-01', corrects='X')
    v = Q.effective([x, k2])
    check(v[0]['result'] == 'needs_revision' and [x][0]['result'] == 'rejected', '14:結果の訂正も表示だけに反映')


# ------------------------------------------------------------------ 15. 別の系列・別の確認者の訂正
def t15():
    ai = [rec('A1', REV_A, 'rejected', track='ai')]
    ex = [rec('K', REV_A, 'needs_revision', corrects='A1')]
    codes = {x['code'] for x in Q.check_track(ex, other=ai, track='expert')}
    check('CORRECTS_OTHER_TRACK' in codes, '15:別の系列の記録は訂正できない')
    ex2 = [rec('E1', REV_A, 'rejected', reviewer='専門家A'), rec('K', REV_A, 'needs_revision', corrects='E1', reviewer='専門家B')]
    check('CORRECTS_OTHER_REVIEWER' in {x['code'] for x in Q.check_track(ex2, track='expert')}, '15:専門家の記録は別の確認者が訂正できない')
    ex3 = [rec('E1', REV_A, 'rejected', reviewer='専門家A'), rec('K1', REV_A, 'needs_revision', corrects='E1', reviewer='専門家A'),
           rec('K2', REV_B, 'needs_revision', corrects='K1', reviewer='専門家B')]
    check('CORRECTS_OTHER_REVIEWER' in {x['code'] for x in Q.check_track(ex3, track='expert')}, '15:多段の訂正でも元の確認者と比べる')
    ai2 = [rec('A1', REV_A, 'rejected', track='ai', model='m1'), rec('K', REV_A, 'needs_revision', corrects='A1', track='ai', model='m2')]
    check(Q.check_track(ai2, track='ai') == [], '15:AI の記録の訂正は同じ系列なら通る（確認者の制限は専門家だけ）')


# ------------------------------------------------------------------ 16. append_only
def t16():
    prev = [rec('E1', REV_A, 'needs_revision', notes='元'), rec('E2', REV_B, 'ok', follows='E1')]
    cur = copy.deepcopy(prev) + [rec('E3', REV_B, 'ok'), rec('K1', REV_A, 'rejected', corrects='E1')]
    check(Q.append_only(prev, cur) == [], '16:追加（訂正の記録を含む）だけなら通る')
    d = copy.deepcopy(prev)[1:]
    check([x['code'] for x in Q.append_only(prev, d)] == ['REMOVED'], '16:削除を検出')
    r = copy.deepcopy(prev)
    r[0]['result'] = 'ok'
    check([x['code'] for x in Q.append_only(prev, r)] == ['CHANGED'], '16:result の書き換えを検出')
    n = copy.deepcopy(prev)
    n[0]['notes'] = '書き換え'
    check([x['code'] for x in Q.append_only(prev, n)] == ['CHANGED'], '16:notes の書き換えを検出')
    i = copy.deepcopy(prev)
    i[0]['id'] = 'E1b'
    check('REMOVED' in [x['code'] for x in Q.append_only(prev, i)], '16:id の付け替えを検出')
    a = with_tracks(load('atlas_item.json'), 'atlas', [rec('A1', REV_A, 'ok', track='ai')], prev)
    b = with_tracks(load('atlas_item.json'), 'atlas', [], prev)
    out = Q.append_only_obj(a, b, 'atlas')
    check([(x['track'], x['code']) for x in out] == [('ai', 'REMOVED')], '16:対象の2つの系列をまとめて検査')


# ------------------------------------------------------------------ 17. legacy は検証状態にならない
def t17():
    p = load('problem.json')
    p['quality']['legacy'] = {'checks': {'dual': True, 'sympy': True, 'human': True}, 'verified': True}
    v = Q.verification(p, 'problem')
    check(v['label'] == '未検証', '17:legacy の true は未検証のまま')
    g = Q.gate(p, 'problem', 'pass', 'not_applicable', QUAL)
    check('L2_MISSING' in g['reasons'], '17:legacy の true では定性問題の L2 にならない')
    old = load('problem.json')                       # 今の content/ と同じ旧形式（quality の直下に checks・verified）
    old['quality'] = {'status': 'published', 'checks': {'dual': True, 'sympy': True, 'human': True}, 'verified': True}
    check(Q.verification(old, 'problem')['label'] == '未検証', '17:旧形式の checks・verified も未検証')
    for kind, name in (('atlas', 'atlas_item.json'), ('technique', 'technique.json')):
        o = load(name)
        o['reviewed'] = True
        o['review']['legacy'] = {'reviewed': True}
        check(Q.verification(o, kind)['label'] == '未検証', f'17:{kind} の reviewed: true は未検証')
        check('L3_MISSING' in Q.gate(o, kind, 'pass', None, None)['reasons'], f'17:{kind} の reviewed: true は L3 にならない')


# ------------------------------------------------------------------ 18. 公開の関門（対象ごと）
def t18():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    g = Q.gate(p, 'problem', 'pass', 'pass', NUM)
    check(g == {'allowed': True, 'reasons': [], 'warnings': [], 'transition_removable': False}, '18:数値問題は L0・L1 で通る（L3 なし・警告なし）')
    g = Q.gate(p, 'problem', 'pass', 'not_applicable', QUAL)
    check(g['reasons'] == ['L2_MISSING'], '18:定性問題は L2 が無いと拒否')
    q = with_tracks(p, 'problem', [rec('A1', cur, 'ok', track='ai')], [])
    check(Q.gate(q, 'problem', 'pass', 'not_applicable', QUAL)['allowed'], '18:定性問題は L2 で通る（L3 なし）')
    for kind, name in (('atlas', 'atlas_item.json'), ('technique', 'technique.json')):
        o = load(name)
        c = Q.compute_rev(o, kind)
        only_ai = with_tracks(o, kind, [rec('A1', c, 'ok', track='ai')], [])
        g = Q.gate(only_ai, kind, 'pass', None, None)
        check(g['reasons'] == ['L3_MISSING'], f'18:{kind} は L3 が無いと拒否')
        both = with_tracks(o, kind, [rec('A1', c, 'ok', track='ai')], [rec('E1', c, 'ok')])
        check(Q.gate(both, kind, 'pass', None, None)['allowed'], f'18:{kind} は L2・L3 で通る')
        no_ai = with_tracks(o, kind, [], [rec('E1', c, 'ok')])
        check(Q.gate(no_ai, kind, 'pass', None, None)['reasons'] == ['L2_MISSING'], f'18:{kind} は L2 も必要')
    s = copy.deepcopy(SIM)
    sc = Q.compute_rev(s, 'sim', **SIM_KW)
    s_ai = with_tracks(s, 'sim', [rec('A1', sc, 'ok', track='ai')], [])
    check(Q.gate(s_ai, 'sim', 'pass', 'pass', None, **SIM_KW)['reasons'] == ['L3_MISSING'], '18:シミュレーターは L3 が無いと拒否')
    s_all = with_tracks(s, 'sim', [rec('A1', sc, 'ok', track='ai')], [rec('E1', sc, 'ok')])
    check(Q.gate(s_all, 'sim', 'pass', 'pass', None, **SIM_KW)['allowed'], '18:シミュレーターは L1・L2・L3 で通る')
    check(Q.gate(s_all, 'sim', 'pass', 'not_run', None, **SIM_KW)['reasons'] == ['L1_NOT_RUN'], '18:シミュレーターは L1 が必要')
    # 未解決の指摘：問題は警告、図鑑は拒否
    pw = with_tracks(p, 'problem', [rec('A1', cur, 'needs_revision', track='ai')], [])
    g = Q.gate(pw, 'problem', 'pass', 'pass', NUM)
    check(g['allowed'] and g['warnings'] == ['OPEN_FINDING_AI'], '18:問題の未解決の指摘は警告')
    a = load('atlas_item.json')
    ac = Q.compute_rev(a, 'atlas')
    aw = with_tracks(a, 'atlas', [rec('A1', ac, 'ok', track='ai'), rec('A2', ac, 'needs_revision', track='ai')], [rec('E1', ac, 'ok')])
    g = Q.gate(aw, 'atlas', 'pass', None, None)
    check(not g['allowed'] and g['reasons'] == ['OPEN_FINDING_AI'], '18:図鑑の未解決の指摘は拒否')


# ------------------------------------------------------------------ 19. L0 不合格・省略
def t19():
    a = load('atlas_item.json')
    c = Q.compute_rev(a, 'atlas')
    good = with_tracks(a, 'atlas', [rec('A1', c, 'ok', track='ai')], [rec('E1', c, 'ok')])
    check(Q.gate(good, 'atlas', 'pass', None, None)['allowed'], '19:L0 pass なら通る（前提）')
    check(Q.gate(good, 'atlas', 'fail', None, None)['reasons'] == ['L0_FAIL'], '19:L2・L3 が合格でも L0 fail で拒否')
    check(Q.gate(good, 'atlas', None, None, None)['reasons'] == ['L0_MISSING'], '19:L0 の省略は不合格')
    check(Q.gate(good, 'atlas', 'PASS', None, None)['reasons'] == ['L0_MISSING'], '19:L0 の不明な値は不合格')
    p = load('problem.json')
    check(Q.gate(p, 'problem', None, 'pass', NUM)['reasons'] == ['L0_MISSING'], '19:問題も L0 の省略は不合格')


# ------------------------------------------------------------------ 20. L1 の未実行と対象外
def t20():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    check(Q.gate(p, 'problem', 'pass', 'not_run', NUM)['reasons'] == ['L1_NOT_RUN'], '20:数値問題の未実行は拒否')
    check(Q.gate(p, 'problem', 'pass', None, NUM)['reasons'] == ['L1_NOT_RUN'], '20:L1 の省略は未実行')
    check(Q.gate(p, 'problem', 'pass', 'not_applicable', NUM)['reasons'] == ['L1_INCONSISTENT'], '20:数値問題の対象外は矛盾')
    check(Q.gate(p, 'problem', 'pass', 'stale', NUM)['reasons'] == ['L1_STALE'], '20:古い検算は拒否')
    check(Q.gate(p, 'problem', 'pass', 'fail', NUM)['reasons'] == ['L1_FAIL'], '20:検算の不合格は拒否')
    q = with_tracks(p, 'problem', [rec('A1', cur, 'ok', track='ai')], [])
    check(Q.gate(q, 'problem', 'pass', 'not_applicable', QUAL)['allowed'], '20:定性問題の対象外は通る')
    check('COMPOSITION_UNKNOWN' in Q.gate(q, 'problem', 'pass', 'pass', None)['reasons'], '20:欄の構成が不明なら通さない（COMPOSITION_UNKNOWN。D3）')
    for bad in ({'l1': 0, 'other': 0}, {'l1': -1, 'other': 2}, {'l1': True, 'other': 0}, {'l1': 1}, {'l1': 1, 'other': 0, 'x': 0}):
        check('COMPOSITION_UNKNOWN' in Q.gate(q, 'problem', 'pass', 'pass', bad)['reasons'], f'20:読めない欄の構成 {bad} は COMPOSITION_UNKNOWN')
    try:
        Q.gate(p, 'problem', 'pass', 'skipped', NUM)
        check(False, '20:L1 の不明な値は誤り')
    except Q.QualityError:
        check(True, '20:L1 の不明な値は誤り')


# ------------------------------------------------------------------ 21. 理由の列挙
def t21():
    a = load('atlas_item.json')
    c = Q.compute_rev(a, 'atlas')
    bad = with_tracks(a, 'atlas', [rec('A1', c, 'needs_revision', track='ai')], [rec('E1', c, 'rejected')])
    g = Q.gate(bad, 'atlas', None, None, None)
    check(set(g['reasons']) == {'L0_MISSING', 'L2_MISSING', 'L3_MISSING', 'OPEN_FINDING_AI', 'OPEN_FINDING_EXPERT'},
          f'21:すべての理由が返る（{g["reasons"]}）')
    p = load('problem.json')
    g = Q.gate(p, 'problem', 'fail', 'stale', NUM)
    check(set(g['reasons']) == {'L0_FAIL', 'L1_STALE'}, '21:問題でも最初の1つで止まらない')


# ------------------------------------------------------------------ 22. 純粋性
def t22():
    base, cur, recs = r1_r5()
    raw = recs + [rec('K1', REV_A, 'needs_revision', date='2026-12-01', corrects='R1')]
    other = [rec('A1', cur, 'ok', track='ai')]
    obj = with_tracks(base, 'atlas', other, raw)
    p = load('problem.json')
    calls = [
        ('compute_rev', lambda: Q.compute_rev(obj, 'atlas'), (obj,)),
        ('rev_payload', lambda: Q.rev_payload(p, 'problem'), (p,)),
        ('check_track', lambda: Q.check_track(raw, other=other, track='expert'), (raw, other)),
        ('effective', lambda: Q.effective(raw), (raw,)),
        ('findings', lambda: Q.findings(raw, cur), (raw,)),
        ('valid_ok', lambda: Q.valid_ok(raw, cur), (raw,)),
        ('verification', lambda: Q.verification(obj, 'atlas', 'pass'), (obj,)),
        ('gate', lambda: Q.gate(obj, 'atlas', 'pass', None, None), (obj,)),
        ('append_only', lambda: Q.append_only(raw[:-1], raw), (raw,)),
        ('append_only_obj', lambda: Q.append_only_obj(obj, obj, 'atlas'), (obj,)),
        ('sim', lambda: Q.gate(SIM, 'sim', 'pass', 'pass', None, **SIM_KW), (SIM,)),
    ]
    for name, fn, args in calls:
        snap = copy.deepcopy(args)
        fn()
        check(args == snap and json.dumps(args, ensure_ascii=False) == json.dumps(snap, ensure_ascii=False), f'22:{name} は入力を変えない（順序も）')
    snap = copy.deepcopy(raw)
    view = Q.effective(raw)
    for v in view:                                  # 訂正された記録も、されていない記録も
        v['result'] = 'changed'
        v['notes'] = 'changed'
        if isinstance(v.get('_corrected_by'), list):
            v['_corrected_by'].append('changed')
    check(raw == snap, '22:表示を書き換えても原本は変わらない（訂正の無い記録も別の物）')
    check(all(v is not r for v in view for r in raw), '22:表示の記録は原本の記録と同じ物ではない')


# ------------------------------------------------------------------ 23. スキーマ
def t23():
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    S = ROOT / 'tools' / 'schema'
    docs = {n: json.loads((S / f'{n}.schema.json').read_text(encoding='utf-8')) for n in ('quality', 'quality-v2', 'review-v2')}
    reg = Registry().with_resources([(d['$id'], Resource.from_contents(d)) for d in docs.values()])
    vq = Draft202012Validator(docs['quality-v2'], registry=reg)
    vr = Draft202012Validator(docs['review-v2'], registry=reg)
    p = load('problem.json')
    good = with_tracks(p, 'problem', [rec('A1', REV_A, 'ok', track='ai')],
                       [rec('E1', REV_A, 'needs_revision'), rec('K1', REV_B, 'needs_revision', corrects='E1')])['quality']
    check(not list(vq.iter_errors(good)), '23:正しい quality は通る')
    for st in ('submitted', 'rejected', 'ai_checked', 'verified', 'expert_reviewed'):
        x = copy.deepcopy(good)
        x['status'] = st
        check(bool(list(vq.iter_errors(x))), f'23:公開状態 {st} は拒否')
    for k, v in (('verified', True), ('checks', {'sympy': True}), ('qv', '専門家確認済み'), ('issues', [])):
        x = copy.deepcopy(good)
        x[k] = v
        check(bool(list(vq.iter_errors(x))), f'23:quality に検証状態の欄 {k} を足すと拒否')
    bad_records = [
        ('AI の記録に model が無い', 'ai', lambda r: r.pop('model')),
        ('専門家の記録に reviewer が無い', 'expert', lambda r: r.pop('reviewer')),
        ('結果が不明', 'ai', lambda r: r.__setitem__('result', 'fix')),
        ('版の形が違う', 'ai', lambda r: r.__setitem__('rev', 'A')),
        ('訂正に corrected_on が無い', 'expert', lambda r: (r.__setitem__('corrects', 'E1'), r.__setitem__('correction_note', 'x'))),
        ('AI の記録に reviewer がある', 'ai', lambda r: r.__setitem__('reviewer', '人')),
        ('記録に検証状態の欄', 'ai', lambda r: r.__setitem__('verified', True)),
    ]
    for label, track, mut in bad_records:
        x = copy.deepcopy(good)
        mut(x[track][0])
        check(bool(list(vq.iter_errors(x))), f'23:{label}は拒否')
    a = load('atlas_item.json')
    ra = {'status': a['status'], 'review': a['review']}
    check(not list(vr.iter_errors(ra)), '23:図鑑の status・review は通る')
    for k, v in (('verified', True), ('status', 'published')):
        x = copy.deepcopy(ra)
        x['review'][k] = v
        check(bool(list(vr.iter_errors(x))), f'23:review に {k} を足すと拒否')
    x = copy.deepcopy(ra)
    x['status'] = 'ai_checked'
    check(bool(list(vr.iter_errors(x))), '23:図鑑の公開状態に検証状態を入れると拒否')
    # 問題のスキーマは、移行の前の旧形式と移行の後の新しい形のどちらか1つだけを受け入れる（1-B）
    old = json.loads((S / 'problem.schema.json').read_text(encoding='utf-8'))
    one = old['properties']['quality']['oneOf']
    check(one[0]['required'] == ['status', 'checks', 'verified'] and one[1] == {'$ref': 'urn:cartesia:schema:quality-field:2'},
          '23:problem.schema.json は旧形式と新しい形のどちらか')


# ------------------------------------------------------------------ 24. 不変条件（仕様 11節）とテストの対応
INVARIANTS = {   # 11節の表の行（先頭のことばで照合） → それを破るデータで拒否を確かめるテストの番号
    '専門家の有効な `ok` が無い図鑑の項目': [18, 17],
    '旧データの真偽値は検証状態にならない': [17],
    '内容を変えたら古い記録は合格に数えない': [6, 5],
    'AI の記録で専門家の記録を解決しない': [2],
    'ある枝の `ok` で別の枝の指摘を解決しない': [1, 3],
    '確認の記録は消えない・書き換わらない': [16, 14],
    '採点は誤答を拒否する': ['1-C'],          # 採点の検査は L0 の実装（1-C）。1-A の範囲外（実装メモ）
    'L0 の結果が無いか不合格なら': [19],
    'L1 の未実行を対象外として扱わない': [20],
    '判定は原本を変えない': [22, 11],
    '必須の範囲を確かめていない `ok` は段階の合格に数えない': [33],
    '混ざった問題は L1 だけでは公開しない': [34],
    '経過措置は検証にならず': [35, 'tests/transition.test.py'],   # 20の符号の検査は経過措置のテスト（1-B0）
}


def t24():
    spec = (ROOT / 'docs' / 'improvement' / 'quality-standards.md').read_text(encoding='utf-8')
    sec = spec[spec.index('## 11. 仕組みで守る不変条件'):spec.index('## 12.')]
    rows = [l for l in sec.splitlines() if l.startswith('| ') and not l.startswith('| 不変条件') and not l.startswith('|---')]
    firsts = [r.split('|')[1].strip() for r in rows]
    for f in firsts:
        hit = [k for k in INVARIANTS if f.startswith(k)]
        check(len(hit) == 1, f'24:11節の行「{f[:30]}…」に対応するテストがある')
    check(len(firsts) == len(INVARIANTS), f'24:11節の行の数（{len(firsts)}）と対応表の数（{len(INVARIANTS)}）が同じ')


# ------------------------------------------------------------------ 25. 報告は何も書き込まない
SNAP_DIRS = ('content', 'new', 'data')


def snapshot(root=ROOT):
    """content/・new/・data/ の全ファイルのハッシュ。ディレクトリが無いときは None を記録する
    （無いことも状態として比べる：報告がディレクトリを作っても消しても検出する）"""
    out = {}
    for d in SNAP_DIRS:
        base = Path(root) / d
        if not base.is_dir():
            out[d] = None
            continue
        out[d] = {str(f.relative_to(root)): hashlib.sha1(f.read_bytes()).hexdigest() for f in sorted(base.rglob('*')) if f.is_file()}
    return out


def t25():
    before = snapshot()
    check(all(before[d] is not None for d in SNAP_DIRS), '25:このリポジトリには content/・new/・data/ がすべてある（無ければ None として比べる）')
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'quality.py'), '--report'], capture_output=True, text=True, cwd=ROOT)
    after = snapshot()
    check(r.returncode == 0, '25:報告が動く')
    for d in SNAP_DIRS:
        check(before[d] == after[d], f'25:{d}/ のどのファイルも変わらない（ディレクトリの有無も同じ）')
    check('新しい形の合格の記録をもつ対象：0件' in r.stdout, '25:今のデータの新しい形の合格は 0 件')


# ------------------------------------------------------------------ 26. 解決の条件4：途中に未解決の指摘がある（監査 X4）
def t26():
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    # 異常系：R1（版 A の指摘）← R3（今の版の指摘）← S（今の版の ok）。R3 は S と同じ版なので未解決。
    # 途中に未解決の R3 があるので、S は祖先の R1 も解決しない
    bad = [rec('R1', REV_A, 'needs_revision', date='2026-12-01'),
           rec('R3', cur, 'needs_revision', follows='R1', date='2026-12-02'),
           rec('S', cur, 'ok', follows='R3', date='2026-12-03')]
    check(Q.check_track(bad, track='expert') == [], '26:系列としては正しい（前提）')
    fs = Q.findings(bad, cur)
    check(fs['R3']['resolved'] is False, '26:異常系：R3 は同じ版の ok では解決しない')
    check(fs['R1']['resolved'] is False and fs['R1']['by'] is None, '26:異常系：途中に未解決の R3 があるので、祖先の R1 も解決しない')
    g = Q.gate(with_tracks(base, 'atlas', [rec('A1', cur, 'ok', track='ai')], bad), 'atlas', 'pass', None, None)
    check('OPEN_FINDING_EXPERT' in g['reasons'], '26:異常系：図鑑の関門は拒否')
    # 正常系：途中の R3 が古い版（B）の指摘なら、S は R3 も R1 も解決する
    good = [dict(bad[0]), dict(bad[1], rev=REV_B), dict(bad[2])]
    fs = Q.findings(good, cur)
    check(fs['R3']['resolved'] is True and fs['R1']['resolved'] is True and fs['R1']['by'] == 'S', '26:正常系：途中の指摘が解決済みなら祖先も解決')


# ------------------------------------------------------------------ 27. 日付の順序（監査 X16）
def t27():
    ok_same = [rec('E1', REV_A, 'needs_revision', date='2026-12-10'), rec('E2', REV_B, 'ok', follows='E1', date='2026-12-10')]
    ok_later = [rec('E1', REV_A, 'needs_revision', date='2026-12-10'), rec('E2', REV_B, 'ok', follows='E1', date='2026-12-11')]
    check(Q.check_track(ok_same, track='expert') == [], '27:正常系：follows の先と同じ日は通る')
    check(Q.check_track(ok_later, track='expert') == [], '27:正常系：follows の先より後の日は通る')
    bad = [rec('E1', REV_A, 'needs_revision', date='2026-12-10'), rec('E2', REV_B, 'ok', follows='E1', date='2026-12-09')]
    issues = Q.check_track(bad, track='expert')
    check([(x['code'], x['id']) for x in issues] == [('DATE_ORDER', 'E2')], '27:異常系：follows の先より前の日は DATE_ORDER（E2）')
    # 訂正で日付が前になった場合も、訂正後の表示で検出する
    corr = ok_later + [rec('K', REV_B, 'ok', follows='E1', date='2026-12-01', corrects='E2')]
    check('DATE_ORDER' in {x['code'] for x in Q.check_track(corr, track='expert')}, '27:異常系：訂正で日付が前になっても検出')
    g = Q.gate(with_tracks(load('atlas_item.json'), 'atlas', [], bad), 'atlas', 'pass', None, None)
    check('L0_RECORDS_INVALID' in g['reasons'], '27:異常系：日付の順序の誤りは関門でも拒否')


# ------------------------------------------------------------------ 28. 訂正で follows の先が消える（監査 X15b）
def t28():
    good = [rec('X', REV_A, 'needs_revision'), rec('Y', REV_B, 'ok', follows='X', date='2026-12-11'),
            rec('K', REV_B, 'ok', follows='X', date='2026-12-11', corrects='Y')]
    check(Q.check_track(good, track='expert') == [], '28:正常系：訂正後も follows の先が表示にあれば通る')
    bad = [rec('X', REV_A, 'needs_revision'), rec('Y', REV_B, 'ok', follows='X', date='2026-12-11'),
           rec('K', REV_B, 'ok', follows='GONE', date='2026-12-11', corrects='Y')]
    check(Q.check_track(bad[:2], track='expert') == [], '28:訂正の前は通る（前提）')
    issues = Q.check_track(bad, track='expert')
    check([(x['code'], x['id']) for x in issues] == [('FOLLOWS_UNKNOWN', 'Y')], '28:異常系：訂正で follows の先が無くなると FOLLOWS_UNKNOWN（元の id の Y）')
    other = [rec('GONE', REV_A, 'ok', track='ai')]
    check([x['code'] for x in Q.check_track(bad, other=other, track='expert')] == ['FOLLOWS_OTHER_TRACK'],
          '28:異常系：消えた先がもう一方の系列にあれば FOLLOWS_OTHER_TRACK（区別する）')


# ------------------------------------------------------------------ 29. 系列の中の id の重複（監査 X22）
def t29():
    good = [rec('E1', REV_A, 'needs_revision'), rec('E2', REV_B, 'ok', follows='E1')]
    check(Q.check_track(good, track='expert') == [], '29:正常系：id が重複しなければ通る')
    bad = [rec('E1', REV_A, 'needs_revision'), rec('E1', REV_B, 'ok')]
    check([(x['code'], x['id']) for x in Q.check_track(bad, track='expert')] == [('DUP_ID', 'E1')], '29:異常系：同じ系列の id の重複は DUP_ID')
    try:
        Q.effective(bad)
        check(False, '29:異常系：重複のある系列から判定用の表示を作らない')
    except Q.QualityError:
        check(True, '29:異常系：重複のある系列から判定用の表示を作らない')
    a = [rec('E1', REV_A, 'ok', track='ai')]
    check(Q.check_track(good, other=a, track='expert') == [], '29:正常系：別の系列と同じ id は重複ではない（系列ごと）')
    g = Q.gate(with_tracks(load('atlas_item.json'), 'atlas', [], bad), 'atlas', 'pass', None, None)
    check('L0_RECORDS_INVALID' in g['reasons'], '29:異常系：関門でも拒否')


# ------------------------------------------------------------------ 30. 欄の足りない訂正の記録（監査 X21）
def t30():
    full = rec('K', REV_B, 'needs_revision', corrects='E1')
    check(Q.check_track([rec('E1', REV_A, 'rejected'), full], track='expert') == [], '30:正常系：corrected_on・correction_note がそろえば通る')
    for missing in ('corrected_on', 'correction_note'):
        k = {key: v for key, v in full.items() if key != missing}
        issues = Q.check_track([rec('E1', REV_A, 'rejected'), k], track='expert')
        check([(x['code'], x['id']) for x in issues] == [('CORRECTION_FIELDS', 'K')], f'30:異常系：{missing} の無い訂正は CORRECTION_FIELDS')
    k = dict(full, correction_note='')
    check('CORRECTION_FIELDS' in {x['code'] for x in Q.check_track([rec('E1', REV_A, 'rejected'), k], track='expert')},
          '30:異常系：空の correction_note も CORRECTION_FIELDS')


# ------------------------------------------------------------------ 31. 自分自身を訂正する記録（監査 X23 の根拠）
def t31():
    # 自分自身を指す corrects は、専用の検査（CORRECTS_CYCLE）と corrects の循環の検査の両方が拒否する。
    # 専用の検査を外した変異（X23）でも循環の検査が同じ符号で拒否することを、quality_mutation.test.py が確かめる
    raw = [rec('E1', REV_A, 'rejected'), rec('K', REV_B, 'needs_revision', corrects='K')]
    issues = Q.check_track(raw, track='expert')
    check(('CORRECTS_CYCLE', 'K') in {(x['code'], x['id']) for x in issues}, '31:異常系：自分自身を訂正する記録は CORRECTS_CYCLE')
    try:
        Q.effective(raw)
        check(False, '31:異常系：判定用の表示を作らない')
    except Q.QualityError:
        check(True, '31:異常系：判定用の表示を作らない')


# ------------------------------------------------------------------ 32. 枝の分岐：別の枝の指摘が古い版のとき（ミューテーション M1）
def t32():
    # 4.1節の例では R5 が今の版なので、どの ok でも条件3で解決できず、枝の誤った扱いを検出できない。
    # 別の枝の指摘 R5 を古い版 B にすると、枝をまたいで解決する誤りは R5 を解決済みにしてしまう
    base = load('atlas_item.json')
    cur = Q.compute_rev(base, 'atlas')
    recs = [rec('R1', REV_A, 'needs_revision', date='2026-12-01'),
            rec('R3', REV_B, 'needs_revision', follows='R1', date='2026-12-02'),
            rec('R4', cur, 'ok', follows='R3', date='2026-12-03'),
            rec('R5', REV_B, 'rejected', follows='R1', date='2026-12-02')]
    check(Q.check_track(recs, track='expert') == [], '32:系列としては正しい（前提）')
    fs = Q.findings(recs, cur)
    check(fs['R1']['resolved'] and fs['R3']['resolved'], '32:正常系：R4 の枝の R3・R1 は解決')
    check(fs['R5']['resolved'] is False and fs['R5']['by'] is None, '32:異常系：別の枝の R5（古い版）は R4 で解決しない')
    v = Q.verification(with_tracks(base, 'atlas', [rec('A1', cur, 'ok', track='ai')], recs), 'atlas')
    check(v['expert']['open'] == ['R5'], '32:未解決は R5 だけ')
    # R5 の枝に今の版の ok が来れば解決する（正常系）
    fixed = recs + [rec('R6', cur, 'ok', follows='R5', date='2026-12-04')]
    check(Q.findings(fixed, cur)['R5']['resolved'] is True, '32:正常系：R5 をたどる今の版の ok で解決')


# ------------------------------------------------------------------ 33. 確認の範囲（2.3節。D2）
def t33():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    for bad in ('全体', [], ['correctness', 'correctness'], ['style'], None, [1]):
        r = rec('A1', cur, 'ok', track='ai')
        if bad is None:
            r.pop('scope')
        else:
            r['scope'] = bad
        check([x['code'] for x in Q.check_track([r], track='ai')] == ['SCOPE_INVALID'], f'33:scope {bad!r} は SCOPE_INVALID')
        g = Q.gate(with_tracks(p, 'problem', [r], []), 'problem', 'pass', 'not_applicable', QUAL)
        check('L0_RECORDS_INVALID' in g['reasons'], f'33:scope {bad!r} は関門で L0_RECORDS_INVALID')
    # L2 は correctness が必要
    expl = rec('A1', cur, 'ok', track='ai', scope=['explanation'])
    check(Q.verification(with_tracks(p, 'problem', [expl], []), 'problem')['ai']['ok'] == [], '33:explanation だけの AI の ok は L2 に数えない')
    check('L2_MISSING' in Q.gate(with_tracks(p, 'problem', [expl], []), 'problem', 'pass', 'not_applicable', QUAL)['reasons'],
          '33:explanation だけの ok では定性問題を公開できない')
    corr = rec('A1', cur, 'ok', track='ai', scope=['correctness'])
    check(Q.gate(with_tracks(p, 'problem', [corr], []), 'problem', 'pass', 'not_applicable', QUAL)['allowed'], '33:correctness の ok で L2')
    # 問題の L3 は correctness と difficulty
    for sc, want in ((['explanation'], False), (['correctness'], False), (['correctness', 'difficulty'], True), (['difficulty', 'correctness', 'explanation'], True)):
        v = Q.verification(with_tracks(p, 'problem', [], [rec('E1', cur, 'ok', scope=sc)]), 'problem')
        check(bool(v['expert']['ok']) == want, f'33:問題の専門家の ok {sc} は L3 に数える：{want}')
    # 図鑑・解法カード・シミュレーターの L3 は correctness と pedagogy
    for kind, name in (('atlas', 'atlas_item.json'), ('technique', 'technique.json')):
        o = load(name)
        c = Q.compute_rev(o, kind)
        for sc, want in ((['correctness', 'difficulty'], False), (['correctness', 'pedagogy'], True), (['pedagogy'], False)):
            obj = with_tracks(o, kind, [rec('A1', c, 'ok', track='ai', scope=['correctness'])], [rec('E1', c, 'ok', scope=sc)])
            check(Q.gate(obj, kind, 'pass', None, None)['allowed'] == want, f'33:{kind} の専門家の ok {sc} で公開できる：{want}')
    sc_ = Q.compute_rev(SIM, 'sim', **SIM_KW)
    s1 = with_tracks(SIM, 'sim', [rec('A1', sc_, 'ok', track='ai', scope=['correctness'])], [rec('E1', sc_, 'ok', scope=['correctness'])])
    check(Q.gate(s1, 'sim', 'pass', 'pass', None, **SIM_KW)['reasons'] == ['L3_MISSING'], '33:シミュレーターの L3 は pedagogy も要る')
    # 範囲の足りない ok でも、指摘の解決（4.1節）の判定はそのまま（範囲は段階の合格の数え方だけ）
    recs = [rec('E1', REV_A, 'needs_revision'), rec('E2', cur, 'ok', follows='E1', date='2026-12-11', scope=['explanation'])]
    check(Q.findings(recs, cur)['E1']['resolved'] is True, '33:範囲の足りない ok も指摘の解決には数える（4.1節は範囲を見ない）')


# ------------------------------------------------------------------ 34. 欄の構成による関門（2.2.1節。D3）
def t34():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    ai = [rec('A1', cur, 'ok', track='ai', scope=['correctness'])]
    pa = with_tracks(p, 'problem', ai, [])
    table = [   # 13.2節の表（経過措置が無い列）
        (NUM, 'pass', False, []), (NUM, 'not_run', False, ['L1_NOT_RUN']), (NUM, 'pass', True, []),
        (QUAL, 'not_applicable', True, []), (QUAL, 'not_applicable', False, ['L2_MISSING']), (QUAL, 'not_run', True, []),
        (MIX, 'pass', True, []), (MIX, 'pass', False, ['L2_MISSING']), (MIX, 'stale', True, ['L1_STALE']),
        (MIX, 'fail', False, ['L1_FAIL', 'L2_MISSING']), (MIX, 'not_applicable', True, ['L1_INCONSISTENT']),
    ]
    for comp, l1, has_l2, want in table:
        g = Q.gate(pa if has_l2 else p, 'problem', 'pass', l1, comp)
        check(g['reasons'] == want and g['allowed'] == (not want), f'34:構成 {comp}・L1 {l1}・L2 {has_l2} → {want}（{g["reasons"]}）')
    check(Q.gate(p, 'problem', 'pass', 'pass', MIX)['reasons'] == ['L2_MISSING'], '34:混ざった問題は L1 の合格だけでは公開できない')
    check(Q.gate(p, 'problem', 'pass', 'pass', None)['reasons'] == ['COMPOSITION_UNKNOWN', 'L2_MISSING'], '34:構成が不明なら両方を要求し、COMPOSITION_UNKNOWN で拒否')
    check('NUMERIC_UNKNOWN' not in json.dumps(Q.gate(p, 'problem', 'pass', 'pass', None)), '34:第2.3版の NUMERIC_UNKNOWN は使わない')


# ------------------------------------------------------------------ 35. 経過措置の関門（5.1.7節）
def t35():
    p = load('problem.json')
    cur = Q.compute_rev(p, 'problem')
    pt = copy.deepcopy(p)
    pt['quality']['transition'] = {'migration': 'phase1b-2026-12-25', 'rev': cur}
    check(Q.verification(pt, 'problem')['label'] == '未検証', '35:印があっても検証状態は未検証（印は検証にならない）')
    for comp, l1, want_w in ((NUM, 'not_run', ['TRANSITIONAL', 'L1_NOT_RUN']), (QUAL, 'not_applicable', ['TRANSITIONAL', 'L2_MISSING']),
                             (MIX, 'stale', ['TRANSITIONAL', 'L1_STALE', 'L2_MISSING']), (MIX, 'fail', ['TRANSITIONAL', 'L1_FAIL', 'L2_MISSING'])):
        g = Q.gate(pt, 'problem', 'pass', l1, comp, transition=True)
        check(g['allowed'] and g['warnings'] == want_w and not g['transition_removable'], f'35:経過措置で {want_w[1:]} は警告に下がる')
        check(not Q.gate(pt, 'problem', 'pass', l1, comp)['allowed'], f'35:経過措置が無ければ {want_w[1:]} は拒否')
    for l0, l1, comp, code in (('fail', 'pass', NUM, 'L0_FAIL'), (None, 'pass', NUM, 'L0_MISSING'), ('pass', 'pass', None, 'COMPOSITION_UNKNOWN'),
                               ('pass', 'not_applicable', NUM, 'L1_INCONSISTENT')):
        g = Q.gate(pt, 'problem', l0, l1, comp, transition=True)
        check(not g['allowed'] and code in g['reasons'], f'35:経過措置でも {code} は拒否のまま')
    bad = with_tracks(pt, 'problem', [rec('A1', cur, 'ok', track='ai', scope='全体')], [])
    check('L0_RECORDS_INVALID' in Q.gate(bad, 'problem', 'pass', 'pass', NUM, transition=True)['reasons'], '35:経過措置でも記録の誤りは拒否')
    w = with_tracks(pt, 'problem', [rec('A1', cur, 'needs_revision', track='ai')], [])
    g = Q.gate(w, 'problem', 'pass', 'pass', NUM, transition=True)
    check(g['allowed'] and 'OPEN_FINDING_AI' in g['warnings'], '35:未解決の指摘は警告のまま')
    g = Q.gate(pt, 'problem', 'pass', 'pass', NUM, transition=True)
    check(g['allowed'] and g['warnings'] == ['TRANSITIONAL'] and g['transition_removable'], '35:経過措置なしでも通るなら「外せる」と報告')
    for kind, name in (('atlas', 'atlas_item.json'), ('technique', 'technique.json')):
        try:
            Q.gate(load(name), kind, 'pass', None, None, transition=True)
            check(False, f'35:{kind} に経過措置は使えない')
        except Q.QualityError:
            check(True, f'35:{kind} に経過措置は使えない')


# ------------------------------------------------------------------ 36. 記録の欄の規則（4節の表。D4）
def t36():
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    S = ROOT / 'tools' / 'schema'
    docs = {n: json.loads((S / f'{n}.schema.json').read_text(encoding='utf-8')) for n in ('quality', 'quality-v2')}
    reg = Registry().with_resources([(d['$id'], Resource.from_contents(d)) for d in docs.values()])
    vq = Draft202012Validator(docs['quality-v2'], registry=reg)
    p = load('problem.json')
    good = with_tracks(p, 'problem', [rec('A1', REV_A, 'ok', track='ai')], [rec('E1', REV_A, 'ok')])['quality']
    check(not list(vq.iter_errors(good)), '36:正しい記録は通る（前提）')
    bad = [
        ('id が記号で始まる', 'ai', lambda r: r.__setitem__('id', '-A1')),
        ('id に空白', 'ai', lambda r: r.__setitem__('id', 'A 1')),
        ('id が 65 文字', 'ai', lambda r: r.__setitem__('id', 'A' * 65)),
        ('notes が無い', 'ai', lambda r: r.pop('notes')),
        ('scope が文字列', 'ai', lambda r: r.__setitem__('scope', 'correctness')),
        ('scope が空', 'expert', lambda r: r.__setitem__('scope', [])),
        ('scope が重複', 'expert', lambda r: r.__setitem__('scope', ['correctness', 'correctness'])),
        ('scope に不明な語', 'expert', lambda r: r.__setitem__('scope', ['全体'])),
        ('専門家の記録に model', 'expert', lambda r: r.__setitem__('model', 'm')),
    ]
    for label, track, mut in bad:
        x = copy.deepcopy(good)
        mut(x[track][0])
        check(bool(list(vq.iter_errors(x))), f'36:{label}は拒否')
    x = copy.deepcopy(good)
    x['ai'][0]['id'] = 'A' * 64
    x['ai'][0]['notes'] = ''
    check(not list(vq.iter_errors(x)), '36:64 文字の id・空の notes は通る')
    for t in ({'migration': 'phase1b-2026-12-25', 'rev': REV_A},):
        x = copy.deepcopy(good)
        x['transition'] = t
        check(not list(vq.iter_errors(x)), '36:経過措置の印は通る')
    for t in ({'migration': 'phase1b-2026-12-25'}, {'migration': 'x', 'rev': REV_A}, {'migration': 'phase1b-2026-12-25', 'rev': REV_A, 'ok': True}):
        x = copy.deepcopy(good)
        x['transition'] = t
        check(bool(list(vq.iter_errors(x))), f'36:形の違う印 {t} は拒否')


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if re.fullmatch(r't\d\d', k)]
    for t in tests:
        try:
            t()
        except Exception as e:  # テストの中の例外も失敗として数える
            failed.append(f'{t.__name__}: {type(e).__name__}: {e}')
            print('FAIL', t.__name__, type(e).__name__, e)
    print(f'quality_rules.test: {len(tests)} 項目・{passed} 件 OK' + (f'、{len(failed)} 件失敗' if failed else ''))
    sys.exit(1 if failed else 0)
