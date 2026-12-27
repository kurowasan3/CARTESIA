#!/usr/bin/env python3
"""取り込みの安全装置（tools/import_xlsx.py の compare_problems）の単体テスト：古い管理表で項目が消えるのを見つける"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import import_xlsx as I

passed = failed = 0
def ok(c, m):
    global passed, failed
    if c: passed += 1
    else: failed += 1; print('  FAIL ' + m)

old = {
    'A': {'id': 'A', 'statement': 's', 'answer_figures': [{'mode': '2d', 'exprs': ['y=x']}], 'memo': ''},
    'B': {'id': 'B', 'statement': 't', 'solutions': [{'text': '新しい解説'}]},
    'C': {'id': 'C', 'statement': 'u'},
}
new = {
    'A': {'id': 'A', 'statement': 's'},                                # 答えの図の列が無い古い管理表
    'B': {'id': 'B', 'statement': 't', 'solutions': [{'text': '古い解説'}]},  # 直した解説が戻る
    'D': {'id': 'D', 'statement': 'v'},                                # 新しい問題
}
gone, lost, changed = I.compare_problems(old, new)
ok(gone == ['C'], '管理表に無い問題を見つける')
ok(lost == [('A', ['answer_figures'])], '空になる項目を見つける（もともと空の項目は数えない）')
ok(changed == ['A', 'B'], '内容が変わる問題を数える（新しい問題 D は含めない）')
ok(I.compare_problems(old, old) == ([], [], []), '同じなら何も無い')

# 「図鑑」列（v0.3）：読み取りと、列の無い古い管理表で明示の指定が消えるのを止める
import json, tempfile, openpyxl
import xlsx_to_content as X
ok(X.parse_atlas(None) is None and X.parse_atlas('  ') is None, '空の「図鑑」列は None（図鑑に結ばない）')
ok(X.parse_atlas('law.van-t-hoff、con.chemical-potential, law.van-t-hoff') == ['law.van-t-hoff', 'con.chemical-potential'], '読点・カンマ区切り、重複は1つに')
for bad in ['ファントホッフの式', 'tech.ice', 'OR-08-006']:
    try:
        X.parse_atlas(bad); ok(False, f'図鑑の ID でない「{bad}」は止める')
    except X.ImportFailure:
        ok(True, '')
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / 'problems').mkdir()
    (d / 'problems' / 'TH-06.json').write_text(json.dumps([{'id': 'TH-06-001', 'atlas': ['law.van-t-hoff']}]), encoding='utf-8')
    (d / 'taxonomy.json').write_text((Path(__file__).resolve().parent.parent / 'content' / 'taxonomy.json').read_text(encoding='utf-8'), encoding='utf-8')
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = '問題一覧'
    ws.append(['ID', '科目', '分野', '問題文（LaTeX）', '答え', '主な解法', '補助の解法']); ws.append(['TH-06-001', '化学熱力学', '化学平衡', 'q', 'a', '', ''])
    wb.save(d / 'old.xlsx')
    try:
        X.convert(d / 'old.xlsx', d); ok(False, '「図鑑」列の無い管理表で、図鑑の指定が消える取り込みを止める')
    except X.ImportFailure as e:
        ok('図鑑' in str(e), '「図鑑」列の無い管理表で、図鑑の指定が消える取り込みを止める')

print(f'取り込みの安全装置：{passed} 件合格' + (f'，{failed} 件失敗' if failed else ''))
sys.exit(1 if failed else 0)
