#!/usr/bin/env python3
"""new/*.json（検査済みの問題）→ CARTESIA問題管理表.xlsx

    python3 tools/make_xlsx.py [出力.xlsx]

シート：問題一覧・分野一覧・使い方・テスト記録（import_xlsx.py が読む見出しと同じ）
ID は「科目記号-分野番号-通し番号」（例 ME-03-002）。
"""
import json
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from chem_fields import SUBJECTS, LEVELS, SHEET_ORDER  # noqa: E402
from build_app_data import NO_MAIN, NO_SUPPORT  # noqa: E402

COLS = ['ID', '作成日', '科目', '分野', '単元・テーマ', '難易度', '想定時間(分)', '問題文（LaTeX）', '答え', '解答・解説',
        '核となるアイデア', '参考元（非公開）', '作成方法', '検証:二重解答', '検証:SymPy等', '検証:人間確認', '検証済み', 'タグ', 'メモ',
        '入力用の答え', '図', '図鑑', '主な解法', '補助の解法']
WIDTH = {'ID': 13, '作成日': 11, '科目': 12, '分野': 20, '単元・テーマ': 26, '難易度': 7, '想定時間(分)': 8,
         '問題文（LaTeX）': 60, '答え': 34, '解答・解説': 60, '核となるアイデア': 34, 'タグ': 18, '入力用の答え': 34, '図': 24, '図鑑': 24, '主な解法': 18, '補助の解法': 18}
HEAD = PatternFill('solid', fgColor='1F3478')
SUBJ_ORDER = list(SUBJECTS)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'CARTESIA問題管理表.xlsx'
    items = []
    for f in sorted((HERE.parent / 'new').glob('*.json')):
        items += json.loads(f.read_text(encoding='utf-8'))
    items.sort(key=lambda it: (SUBJ_ORDER.index(it['subject']), SUBJECTS[it['subject']][1].index(it['field']), it['level']))

    wb = Workbook()
    ws = wb.active
    ws.title = '問題一覧'
    ws.append(COLS)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = HEAD
        c.alignment = Alignment(vertical='center', wrap_text=True)
    # 既存の管理表があれば、同じ問題文の問題には前と同じ ID・作成日を使う（学習記録が ID に結びついているため）
    known, counter, byid = {}, {}, {}   # byid：ID → 作成日（問題文を直した問題も、new/*.json の id で同じ ID を保つ）
    if out.exists():
        old = load_workbook(out, read_only=True)['問題一覧']
        head = None
        for r in old.iter_rows(values_only=True):
            if head is None:
                head = {h: i for i, h in enumerate(r)}
                continue
            pid, q = r[head['ID']], r[head['問題文（LaTeX）']]
            if not pid or not q:
                continue
            known[q] = (pid, r[head['作成日']])
            byid[pid] = r[head['作成日']]
            code, fno, n = pid.rsplit('-', 2)
            counter[(code, int(fno))] = max(counter.get((code, int(fno)), 0), int(n))
    # 管理表が無いとき（新しい環境など）も、new/*.json の id と content/ の作成日で同じ ID・作成日を保つ
    created = {}
    for f in (HERE.parent / 'content' / 'problems').glob('*.json'):
        for pr in json.loads(f.read_text(encoding='utf-8')):
            created[pr['id']] = (pr.get('provenance') or {}).get('created')
    for it in items:
        pid = it.get('id')
        if pid and pid not in byid:
            byid[pid] = created.get(pid) or date.today().isoformat()
            code, fno, n = pid.rsplit('-', 2)
            counter[(code, int(fno))] = max(counter.get((code, int(fno)), 0), int(n))
    today = date.today().isoformat()
    # 参考元などの非公開の情報（private/sources.json、リポジトリには入れない）：tid → {source, method, memo, date, checks}
    sp = HERE.parent / 'private' / 'sources.json'
    private = json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else {}
    mark = lambda b: '済' if b else '未'
    for it in items:
        code = SUBJECTS[it['subject']][0]
        fno = SUBJECTS[it['subject']][1].index(it['field']) + 1
        k = (code, fno)
        if it.get('id') in byid:
            pid, made = it['id'], byid[it['id']]
        elif it['q'] in known:
            pid, made = known[it['q']]
        else:
            counter[k] = counter.get(k, 0) + 1
            pid, made = f'{code}-{fno:02d}-{counter[k]:03d}', today
        row = {'ID': pid, '作成日': made, '科目': it['subject'], '分野': it['field'], '単元・テーマ': it['theme'],
               '難易度': it['level'], '想定時間(分)': it['minutes'], '問題文（LaTeX）': it['q'], '答え': it['answer'],
               '解答・解説': it['solution'], '核となるアイデア': it['idea'], '参考元（非公開）': '', '作成方法': 'AI作成',
               '検証:二重解答': '', '検証:SymPy等': '✓', '検証:人間確認': '', '検証済み': '', 'タグ': it['tags'],
               'メモ': '', '入力用の答え': it['input'], '図': it.get('figs', ''),
               '図鑑': '、'.join(it['atlas']) if isinstance(it.get('atlas'), list) else it.get('atlas', ''),
               '主な解法': (it['technique_main'] or NO_MAIN) if 'technique_main' in it else '',      # 明示の「なし」は予約語で書く（空欄は「指定なし」）
               '補助の解法': ('、'.join(it['technique_support']) or NO_SUPPORT) if 'technique_support' in it else ''}
        pv = private.get(it.get('tid') or '')
        if pv:
            ck = pv.get('checks') or {}
            row.update({'参考元（非公開）': pv.get('source', ''), '作成方法': pv.get('method', ''), 'メモ': pv.get('memo', ''),
                        '検証:二重解答': mark(ck.get('dual')), '検証:SymPy等': mark(ck.get('sympy')), '検証:人間確認': mark(ck.get('human'))})
            if pv.get('date') and it['q'] not in known:
                row['作成日'] = pv['date']
        ws.append([row[c] for c in COLS])
    for i, c in enumerate(COLS, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = WIDTH.get(c, 10)
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = Alignment(vertical='top', wrap_text=True)
    ws.freeze_panes = 'C2'
    ws.auto_filter.ref = ws.dimensions
    dv = DataValidation(type='whole', operator='between', formula1='0', formula2='4', showErrorMessage=True,
                        error='難易度は 0〜4')
    ws.add_data_validation(dv)
    dv.add(f'F2:F{max(ws.max_row, 2000)}')

    wf = wb.create_sheet('分野一覧')
    wf.append(['科目', '分野', '科目記号', '分野番号', '問題数'])
    for s, f in SHEET_ORDER:   # 既存の分野キーを保つため、後から足した分野は最後に並べる
        code, fields = SUBJECTS[s]
        wf.append([s, f, code, fields.index(f) + 1, sum(1 for it in items if it['subject'] == s and it['field'] == f)])
    for c in wf[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = HEAD
    for col, w in zip('ABCDE', (16, 32, 9, 9, 8)):
        wf.column_dimensions[col].width = w

    wu = wb.create_sheet('使い方')
    lines = [
        'CARTESIA 問題管理表',
        '',
        '■ 列',
        '難易度：' + '・'.join(f'{k}={v}' for k, v in LEVELS.items()),
        '「参考元（非公開）」「作成方法」「メモ」はアプリに出ません。タグに「非表示」を付けた問題もアプリに出ません。',
        '科目・分野は「分野一覧」シートの名前と完全に一致させる（並び順もこのシートに従う）。',
        '',
        '■ 入力用の答え（アプリの自動採点はこの列を正とする）',
        '(1) t_{1/2}：ln(2)/k              ← 小問ごとに1行。ラベルは全角「：」',
        '(2) pH：≈4.74                     ← ≈ を付けた数値は相対誤差2%まで正解',
        '(3) ΔG [kJ/mol]：≈-55.2 (1%)      ← 許容幅の指定。単位はラベルの [ ]',
        '(4) K_m：(k_r+k_2)/k_1 ; v：V x/(K+x)   ← 欄は「 ; 」。添字 k_1・K_a、ギリシャ文字 omega/ω',
        '(5) {0, sqrt(2), -sqrt(2)}        ← 順不同の組。( ) は順序あり、1:3:3:1 は比、0<x<1 は範囲',
        '(6) (1, 1, 0)                     ← 項記号の (S, L, J) など順序のある組',
        '(7) 記述：要点                    ← 証明・導出・説明は自己採点',
        '(8) 組成式：化学式 C2H4O           ← 元素の数と電荷で照合（SO4^2-、[Co(NH3)6]Cl3、CuSO4·5H2O）',
        '(9) 反応式 2H2 + O2 -> 2H2O        ← 物質と係数で照合（物質の区切りの + の前後は空白、平衡は <=>）',
        '(10) 生成物：構造式 CC(=O)O        ← SMILES。原子のつながりで照合（別解は「 | 」で区切る）',
        '変数は1文字（＋添字）だけ。ab は a×b。e はネイピア数、E は変数。',
        '',
        '■ 図鑑（この問題が扱う図鑑の項目の ID。読点区切り。空欄なら図鑑に結ばない。候補は python3 tools/atlas.py --candidates）',
        'law.van-t-hoff、con.chemical-potential       ← ID は content/atlas/*.json（python3 tools/atlas.py で検査）',
        '',
        '■ 図（figs/<名前>.svg。tools/figsrc.py で描く）',
        '問題：or-da                       ← 問題文の下に出す（「問題：」は省略できる）',
        '解説：or-da-ans｜付加物 A          ← 解説の上に出す。「｜」のあとは図の下の一言',
        '',
        '■ 取り込み',
        'python3 tools/import_xlsx.py CARTESIA問題管理表.xlsx',
        'node tools/check_answers.mjs data',
        'node tools/check_katex.cjs',
    ]
    for l in lines:
        wu.append([l])
    wu['A1'].font = Font(bold=True, size=14)
    wu.column_dimensions['A'].width = 110

    wt = wb.create_sheet('テスト記録')
    wt.append(['日付', '問題ID', '科目', '分野', '難易度', '正誤', '所要時間', '手応え', 'どこで詰まったか', '感想'])
    for c in wt[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = HEAD

    wb.save(out)
    print(f'{len(items)}問 → {out}')


if __name__ == '__main__':
    main()
