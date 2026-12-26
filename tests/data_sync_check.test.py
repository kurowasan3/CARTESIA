#!/usr/bin/env python3
"""tools/check_sync.py が new/ と content/ のずれを見逃さないことのテスト（CARTESIA v0.3.1.1）

作業用のコピー（tools・new・content・js・figs）で、わざとずれを作り、それぞれ検出されることを確かめる。
本物の new/・content/ は読むだけで、書き換えない。
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
passed, failed = 0, 0


def copy_repo(tmp):
    for d in ('tools', 'new', 'content', 'js', 'figs'):
        shutil.copytree(ROOT / d, tmp / d, ignore=shutil.ignore_patterns('__pycache__'))
    return tmp


def run(tmp, *args):
    r = subprocess.run([sys.executable, str(tmp / 'tools' / 'check_sync.py'), *args], capture_output=True, text=True, cwd=tmp)
    return r.returncode, r.stdout + r.stderr


def edit_json(path, fn):
    d = json.loads(path.read_text(encoding='utf-8'))
    fn(d)
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def expect(name, setup, want_code, *needles, args=()):
    global passed, failed
    with tempfile.TemporaryDirectory() as t:
        tmp = copy_repo(Path(t))
        if setup:
            setup(tmp)
        code, out = run(tmp, *args)
        ok = code == want_code and all(n in out for n in needles)
        if ok:
            passed += 1
        else:
            failed += 1
            print('FAIL', name, 'code', code, '\n', out[:1500])
    return ok


def new_entry(tmp, fname, pid):
    for e in json.loads((tmp / 'new' / fname).read_text(encoding='utf-8')):
        if e.get('id') == pid:
            return e
    raise KeyError(pid)


# 0. 今のリポジトリ（コピー）は一致
expect('一致', None, 0, 'は一致')

# 1. new/ の id が無い → 取り込みで ID がずれる（v0.3.1 までの状態）。id の欠けと ID のずれの両方が出る
def drop_ids(tmp):
    for f in (tmp / 'new').glob('*.json'):
        edit_json(f, lambda d: [e.pop('id', None) for e in d])
expect('id が無い', drop_ids, 1, 'id の無い問題', 'ID のずれ')

# 2. --write-ids で戻せる（問題文の一致で書き足す）
def drop_then_write(tmp):
    drop_ids(tmp)
    subprocess.run([sys.executable, str(tmp / 'tools' / 'check_sync.py'), '--write-ids'], cwd=tmp, check=True, capture_output=True)
expect('--write-ids で戻る', drop_then_write, 0, 'は一致')

# 3. content/ だけで解説を直した（new/ に入れ忘れ）→ 解説の違い
def content_only_edit(tmp):
    def f(d):
        p = next(p for p in d if p['id'] == 'EC-04-005')
        p['solutions'][0]['tex'] += '（content だけの変更）'
    edit_json(tmp / 'content' / 'problems' / 'EC-04.json', f)
expect('content だけの変更', content_only_edit, 1, '項目の違い：解説', 'EC-04-005')

# 4. new/ だけで入力用の答えを直した（取り込み忘れ）→ 入力用の答えの違い
def new_only_edit(tmp):
    def f(d):
        e = next(e for e in d if e.get('id') == 'AN-01-003')
        e['input'] = e['input'].replace('≈8.72 ±0.03abs', '≈8.72')
    edit_json(tmp / 'new' / 'AN.json', f)
expect('new だけの変更', new_only_edit, 1, '項目の違い：入力用の答え', 'AN-01-003')

# 5. id の重複
def dup_id(tmp):
    def f(d):
        d[1]['id'] = d[0]['id']
    edit_json(tmp / 'new' / 'AN.json', f)
expect('id の重複', dup_id, 1, 'id が重複')

# 6. new/ から問題が消えた → content/ の問題が new/ に無い（取り込むと消える）
def drop_entry(tmp):
    edit_json(tmp / 'new' / 'SP.json', lambda d: d.pop(0))
expect('new から問題が消える', drop_entry, 1, 'new/ に無い', '取り込むと消える')

# 7. 作成日：content/ の作成日が取り込みで保たれる（id があれば今日の日付にならない）
def change_created(tmp):
    def f(d):
        d[0]['provenance']['created'] = '2026-01-01'
    edit_json(tmp / 'content' / 'problems' / 'AN-01.json', f)
expect('作成日は content/ のものを保つ', change_created, 0, 'は一致')

print(f'data_sync_check.test: {passed} 件 OK' + (f'、{failed} 件失敗' if failed else ''))
sys.exit(1 if failed else 0)
