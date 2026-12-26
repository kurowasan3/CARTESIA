#!/usr/bin/env python3
"""品質の判定のミューテーションテスト（CARTESIA Phase 1-A）

tools/quality.py の規則を1つずつわざと壊した版を作り、tests/quality_rules.test.py がそれを検出する（失敗する）ことを確かめる。

    python3 tests/quality_mutation.test.py            全部の変異を実行する
    python3 tests/quality_mutation.test.py --list     変異の一覧だけを表示する

安全のため、本体の tools/quality.py は書き換えない。一時ディレクトリに必要なファイルを写し、その写しだけを変異させる。
次のどれかが起きたら、このテスト全体を失敗させる（許容しない）：
    ・変異していない写しでテストが通らない（前提が壊れている）
    ・変異の置き換え元の文字列が、写しの quality.py にちょうど1回ない（変異を適用できない）
    ・変異させてもテストが失敗しない、または期待したテスト番号が失敗しない（規則がテストで守られていない）
    ・同値の変異（EQUIVALENT）で、根拠として挙げたテストが失敗する、またはテスト全体が失敗する（同値でない）
    ・実行の前後で本体の tools/quality.py が変わった
"""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = 'tools/quality.py'
COPY = ['tools/quality.py', 'tools/schema', 'tests/quality_rules.test.py', 'tests/fixtures/quality',
        'docs/improvement/quality-standards.md', 'content', 'new', 'data']   # テスト24は仕様を、25は content/・new/・data/ を読む

# 検出されるべき変異：id・壊す規則（仕様の節）・置き換え（old → new）・失敗すべきテスト番号（quality_rules.test.py）
MUTANTS = [
    # ---- Phase 1-A の実装時の11通り
    dict(id='M1', rule='4.1 別の枝の ok で解決しない（follows で着かない ok を解決に使う）',
         old="            if mids is None:\n                continue", new="            if mids is None:\n                mids = []", expect=[3, 32]),
    dict(id='M2', rule='4.1 条件3：修正前と同じ版の ok では解決しない',
         old="S.get('rev') == R.get('rev')", new="False", expect=[4, 5]),
    dict(id='M3', rule='2.2 L0 の省略・不明な値は不合格',
         old="    elif l0 != 'pass':\n        reasons.append('L0_MISSING')", new="    elif False:\n        pass", expect=[19, 21]),
    dict(id='M4', rule='2 図鑑は L3 が必須',
         old="'atlas':     {'l1': None,          'l2': True,          'l3': True", new="'atlas':     {'l1': None,          'l2': True,          'l3': False",
         expect=[17, 18, 21]),
    dict(id='M5', rule='2.2 L1 の未実行を対象外として扱わない',
         old="L1_REASON = {'not_run': 'L1_NOT_RUN'", new="L1_REASON = {'not_run': None", expect=[18, 20]),
    dict(id='M6', rule='4.3 訂正の競合を拒否',
         old="        if len(ks) > 1:", new="        if False:", expect=[12]),
    dict(id='M7', rule='4.2 版の許可リスト（問題の level は入れる。第2.4版 D1）',
         old="'grading.spec', 'images', 'level'),", new="'grading.spec', 'images'),", expect=[8]),
    dict(id='M8', rule='4.4 判定用の表示は原本と別の物（原本を変えない）',
         old="            v = json.loads(json.dumps(r))", new="            v = r", expect=[22]),
    dict(id='M9', rule='4.4 訂正の記録は判定用の表示に別の記録として出さない',
         old="        if 'corrects' in r:\n            continue                                   # 訂正の記録は別の記録として出さない",
         new="        if False:\n            continue", expect=[11]),
    dict(id='M10', rule='5 旧記録（verified）を検証状態にしない',
         old="    if e['valid'] and e['ok']:\n        label = '専門家確認済み'",
         new="    if (e['valid'] and e['ok']) or (obj.get('quality') or {}).get('verified'):\n        label = '専門家確認済み'", expect=[17]),
    dict(id='M11', rule='4.3 追記だけの検査は記録の内容も比べる',
         old="        elif cur_by[rid] != r:", new="        elif False:", expect=[16]),
    # ---- 最終監査で足した変異
    dict(id='X1', rule='4.2・11 内容を変えたら古い ok は合格に数えない',
         old="if r.get('result') == 'ok' and r.get('rev') == current_rev\n", new="if r.get('result') == 'ok'\n", expect=[1, 6]),
    dict(id='X2', rule='4.1・11 系列をまたぐ follows を拒否（FOLLOWS_OTHER_TRACK）',
         old="            code = 'FOLLOWS_OTHER_TRACK' if f in other_ids else 'FOLLOWS_UNKNOWN'\n            issues.append(_issue(code, r['id'], f'follows の先 {f} がこの系列に無い'))",
         new="            code = 'FOLLOWS_OTHER_TRACK' if f in other_ids else 'FOLLOWS_UNKNOWN'\n            if code != 'FOLLOWS_OTHER_TRACK': issues.append(_issue(code, r['id'], f'follows の先 {f} がこの系列に無い'))",
         expect=[2, 28]),
    dict(id='X3', rule='4.1・11 follows の無い ok は過去の指摘を解決しない',
         old="            if mids is None:\n                continue                                   # 条件1",
         new="            if mids is None and S.get('follows'):\n                continue\n            mids = mids or []                              # 条件1",
         expect=[3]),
    dict(id='X4', rule='4.1 条件4：途中に未解決の指摘があれば祖先を解決しない',
         old="            if all(vid[m].get('result') not in FINDING or resolver(m, stack + (rid,)) is not None for m in mids):",
         new="            if True:", expect=[26]),
    dict(id='X5', rule='2 問題には L3 を要求しない',
         old="'problem':   {'l1': 'composition', 'l2': 'composition', 'l3': False", new="'problem':   {'l1': 'composition', 'l2': 'composition', 'l3': True",
         expect=[18, 19, 20, 21]),
    dict(id='X6', rule='2.2 図鑑の未解決の指摘は警告でなく拒否',
         old="'atlas':     {'l1': None,          'l2': True,          'l3': True,  'open': 'reject'}",
         new="'atlas':     {'l1': None,          'l2': True,          'l3': True,  'open': 'warn'}", expect=[1, 18, 21, 26]),
    dict(id='X7', rule='2.2 L0 の不合格は拒否',
         old="    if l0 == 'fail':\n        reasons.append('L0_FAIL')", new="    if l0 == 'fail':\n        pass", expect=[19, 21]),
    dict(id='X8', rule='2.2 数値問題の L1 対象外は矛盾として拒否',
         old="'not_applicable': 'L1_INCONSISTENT'}", new="'not_applicable': None}", expect=[20]),
    dict(id='X9', rule='4.3 追記だけの検査は削除・id の付け替えを検出',
         old="            issues.append(_issue('REMOVED', rid, '前回あった記録が無い（削除か id の付け替え）'))", new="            pass", expect=[16]),
    dict(id='X10', rule='4.3 別の系列の記録は訂正できない',
         old="            code = 'CORRECTS_OTHER_TRACK' if t in other_ids else 'CORRECTS_UNKNOWN'\n            issues.append(_issue(code, r.get('id'), f'訂正する記録 {t} がこの系列に無い'))\n            buildable = False\n            continue",
         new="            continue", expect=[15]),
    dict(id='X11', rule='4.3 専門家の記録は同じ確認者だけが訂正できる',
         old="                if root is not None and r.get('reviewer') != root.get('reviewer'):", new="                if False:", expect=[15]),
    dict(id='X12', rule='4.3 corrects の循環を拒否',
         old="                issues.append(_issue('CORRECTS_CYCLE', r.get('id'), 'corrects をたどると循環する'))\n                buildable = False\n                break",
         new="                break", expect=[13]),
    dict(id='X13', rule='4.3 訂正後の表示で follows の循環を拒否',
         old="                issues.append(_issue('FOLLOWS_CYCLE', r['id'], 'follows をたどると循環する'))\n                break",
         new="                break", expect=[13]),
    dict(id='X14', rule='4.4（実装の解釈）follows は訂正の記録を指さない',
         old="        elif f in corr_ids:", new="        elif False:", expect=[13]),
    dict(id='X15b', rule='4.3 訂正で follows の先が無くなれば FOLLOWS_UNKNOWN',
         old="            code = 'FOLLOWS_OTHER_TRACK' if f in other_ids else 'FOLLOWS_UNKNOWN'\n            issues.append(_issue(code, r['id'], f'follows の先 {f} がこの系列に無い'))",
         new="            code = 'FOLLOWS_OTHER_TRACK' if f in other_ids else 'FOLLOWS_UNKNOWN'\n            if code != 'FOLLOWS_UNKNOWN': issues.append(_issue(code, r['id'], f'follows の先 {f} がこの系列に無い'))",
         expect=[28]),
    dict(id='X16', rule='4.1 日付が follows の先より前にならない',
         old="            issues.append(_issue('DATE_ORDER', r['id'], f'日付が follows の先 {f} より前'))", new="            pass", expect=[27]),
    dict(id='X17', rule='4.2 版の許可リスト（問題の images は入れる）',
         old="'grading.spec', 'images', 'level'),", new="'grading.spec', 'level'),", expect=[9]),
    dict(id='X18', rule='4.2 正規化：各行の末尾の空白を除く',
         old="        return '\\n'.join(line.rstrip() for line in s.split('\\n'))", new="        return s", expect=[7]),
    dict(id='X19', rule='4.3 多段の訂正は最後の訂正の内容を使う',
         old="            final = by_id[chain[-1]]", new="            final = by_id[chain[0]]", expect=[11]),
    dict(id='X20', rule='4.1（実装の解釈）壊れた記録では関門を通さない（L0_RECORDS_INVALID）',
         old="        reasons.append('L0_RECORDS_INVALID')            # 記録の検査は L0（4.5節）。壊れた記録では判定しない",
         new="        pass", expect=[2, 27, 29]),
    dict(id='X21', rule='4.3 訂正の記録には corrected_on・correction_note が要る',
         old="            issues.append(_issue('CORRECTION_FIELDS', r.get('id'), '訂正の記録に corrected_on・correction_note が無い'))",
         new="            pass", expect=[30]),
    dict(id='X22', rule='4.1 系列の中で id が重複しない',
         old="            issues.append(_issue('DUP_ID', r['id'], 'id が系列の中で重複'))\n            buildable = False", new="            pass",
         expect=[29]),
    dict(id='X24', rule='2.2.1 欄の構成が分からなければ通さない（COMPOSITION_UNKNOWN。第2.4版 D3）',
         old="            reasons.append('COMPOSITION_UNKNOWN')       # 分類できない欄があれば通さない（2.2.1節）",
         new="            pass", expect=[20, 34, 35]),
    dict(id='V1', rule='2.3 scope は語の配列（SCOPE_INVALID。第2.4版 D2）',
         old="            issues.append(_issue('SCOPE_INVALID', r['id'], f'scope が 2.3節の語の配列でない：{sc!r}'))",
         new="            pass", expect=[33, 35]),
    dict(id='V2', rule='2.3 段階の合格は必須の範囲を確かめた ok だけ（第2.4版 D2）',
         old="            and all(x in (r.get('scope') or []) for x in required)]", new="            ]", expect=[33]),
    dict(id='V3', rule='2.3 問題の L3 は correctness と difficulty（第2.4版 D2）',
         old="('problem', 'expert'): ('correctness', 'difficulty'),", new="('problem', 'expert'): ('correctness',),", expect=[33]),
    dict(id='V4', rule='2.2.1 混ざった問題は L1 と L2 の両方が要る（第2.4版 D3）',
         old="need_l1, need_l2 = composition['l1'] > 0, composition['other'] > 0", new="need_l1, need_l2 = composition['l1'] > 0, composition['l1'] == 0",
         expect=[34]),
    dict(id='V5', rule='5.1.7 経過措置は L0・構成の不明・L1 の矛盾を下げない',
         old="TRANSITION_DOWNGRADE = ('L1_NOT_RUN', 'L1_STALE', 'L1_FAIL', 'L2_MISSING')",
         new="TRANSITION_DOWNGRADE = ('L1_NOT_RUN', 'L1_STALE', 'L1_FAIL', 'L2_MISSING', 'L0_FAIL', 'L1_INCONSISTENT')", expect=[35]),
    dict(id='V6', rule='5.1.7 経過措置は問題だけ',
         old="    if transition and kind != 'problem':", new="    if False:", expect=[35]),
]

# 同値の変異：壊しても、別の検査が同じ違反を同じ符号で拒否するので、テストは失敗しない（失敗してはならない）。
# 根拠のテスト（still_pass）が通り、テスト全体も通ることを確かめる
EQUIVALENT = [
    dict(id='X23', rule='4.3 自分自身を訂正する記録の専用の検査',
         old="            issues.append(_issue('CORRECTS_CYCLE', r.get('id'), '自分自身を訂正している'))\n            buildable = False\n            continue",
         new="            continue", still_pass=[31],
         why='専用の検査を外しても、corrects の循環の検査（K → K）が同じ CORRECTS_CYCLE で拒否し、判定用の表示も作らない（テスト31）'),
]

# 監査で試したが、ここに入れないもの（理由）
NOT_INCLUDED = {
    'X15': 'X2（FOLLOWS_OTHER_TRACK）と X15b（FOLLOWS_UNKNOWN）を同時に壊す複合の変異。2つに分けて入れた',
}


def sha1(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def failing_tests(stdout):
    """quality_rules.test.py の出力から、失敗したテストの番号を集める（FAIL 12:… と FAIL t12 … の両方）"""
    nums = set()
    for line in stdout.splitlines():
        m = re.match(r'FAIL (?:t)?(\d{1,2})[: ]', line)
        if m:
            nums.add(int(m.group(1)))
    return nums


def run_suite(work):
    r = subprocess.run([sys.executable, str(work / 'tests' / 'quality_rules.test.py')], capture_output=True, text=True,
                       cwd=work, timeout=120, env={'PYTHONDONTWRITEBYTECODE': '1', 'PATH': '/usr/bin:/bin'})
    return r.returncode, r.stdout + r.stderr


def main(argv):
    if '--list' in argv:
        for m in MUTANTS:
            print(f'{m["id"]:>5}  検出：テスト {m["expect"]}  {m["rule"]}')
        for m in EQUIVALENT:
            print(f'{m["id"]:>5}  同値：テスト {m["still_pass"]} が通る  {m["rule"]}（{m["why"]}）')
        for k, v in NOT_INCLUDED.items():
            print(f'{k:>5}  入れない：{v}')
        return 0
    ids = [m['id'] for m in MUTANTS + EQUIVALENT]
    errors = []
    if len(ids) != len(set(ids)):
        errors.append('変異の id が重複')
    original_hash = sha1(ROOT / TARGET)
    original = (ROOT / TARGET).read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for rel in COPY:
            src, dst = ROOT / rel, work / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__'))
            elif src.exists():
                shutil.copy2(src, dst)
        code, out = run_suite(work)
        if code != 0 or 'OK' not in out.splitlines()[-1] or '失敗' in out.splitlines()[-1]:
            print(out)
            print('FAIL 前提：変異させていない写しでテストが通らない')
            return 1
        print(f'前提：変異させていない写しで {out.splitlines()[-1]}')
        target = work / TARGET
        for m in MUTANTS + EQUIVALENT:
            n = original.count(m['old'])
            if n != 1:
                errors.append(f'{m["id"]}：置き換え元が {n} 回ある（ちょうど1回でないので適用できない）')
                print(f'✗ {m["id"]:>5} 適用できない（{n} 回）  {m["rule"]}')
                continue
            target.write_text(original.replace(m['old'], m['new']), encoding='utf-8')
            try:
                code, out = run_suite(work)
            except subprocess.TimeoutExpired:
                code, out = 1, 'FAIL timeout'
            failed = failing_tests(out)
            last = out.strip().splitlines()[-1] if out.strip() else ''
            if m in EQUIVALENT:
                bad = sorted(set(m['still_pass']) & failed)
                if code != 0 or bad:
                    errors.append(f'{m["id"]}：同値のはずが、テスト {sorted(failed)} が失敗した')
                    print(f'✗ {m["id"]:>5} 同値でない（失敗 {sorted(failed)}）  {m["rule"]}')
                else:
                    print(f'✓ {m["id"]:>5} 同値（テスト {m["still_pass"]} を含め全体が通る）  {m["rule"]}')
                continue
            missing = sorted(set(m['expect']) - failed)
            if code == 0 or not failed:
                errors.append(f'{m["id"]}：変異を検出しなかった（{last}）')
                print(f'✗ {m["id"]:>5} 検出しない  {m["rule"]}')
            elif missing:
                errors.append(f'{m["id"]}：期待したテスト {missing} が失敗しなかった（失敗したのは {sorted(failed)}）')
                print(f'✗ {m["id"]:>5} 期待と違う（失敗 {sorted(failed)}、期待 {m["expect"]}）  {m["rule"]}')
            else:
                print(f'✓ {m["id"]:>5} 検出（失敗 {sorted(failed)}）  {m["rule"]}')
        target.write_text(original, encoding='utf-8')
    if sha1(ROOT / TARGET) != original_hash:
        errors.append('本体の tools/quality.py が変わった')
    for e in errors:
        print('FAIL', e)
    print(f'quality_mutation.test: 検出 {len(MUTANTS)}通り・同値 {len(EQUIVALENT)}通り' + (f'、{len(errors)} 件失敗' if errors else '、すべて期待どおり'))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
