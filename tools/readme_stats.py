#!/usr/bin/env python3
"""README の「収録」の数を正規データ（content/）から書き出す（CARTESIA v0.3.1）

    python3 tools/readme_stats.py           README.md の統計の欄を書き直す
    python3 tools/readme_stats.py --check   README.md が今の content/ と合っているかだけ調べる（違えば終了コード 1）

README.md の次の2行の間だけを書き換える（ほかの文章には触れない）：
    <!-- stats:begin -->
    <!-- stats:end -->
数えるもの：科目・分野・問題（非表示を除く）・難易度別・1分野あたりの問題数・図のある問題・図鑑の項目・解法カード。
"""
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEGIN, END = '<!-- stats:begin -->', '<!-- stats:end -->'
LEVELS = ['基礎', '標準', '演習', '院試', '院試難関']


def collect(root=ROOT):
    content = root / 'content'
    tax = json.loads((content / 'taxonomy.json').read_text(encoding='utf-8'))
    probs = []
    for f in sorted(glob.glob(str(content / 'problems' / '*.json'))):
        if f.endswith('builtin.json'):
            continue
        probs += json.loads(Path(f).read_text(encoding='utf-8'))
    # 公開中の問題だけ数える。取り込みは管理表の「非表示」タグを外して quality.status を hidden にするので，状態で判定する
    probs = [p for p in probs if '非表示' not in p.get('tags', []) and (p.get('quality') or {}).get('status', 'published') == 'published']
    per_field = Counter(p['field'] for p in probs)
    atlas = 0
    for f in sorted(glob.glob(str(content / 'atlas' / '*.json'))):
        atlas += len(json.loads(Path(f).read_text(encoding='utf-8')).get('items', []))
    tpath = content / 'techniques.json'
    techs = len(json.loads(tpath.read_text(encoding='utf-8')).get('techniques', [])) if tpath.exists() else 0
    subjects = [s for s in tax['subjects']]
    return {
        'subjects': len(subjects),
        'subjects_main': sum(1 for s in subjects if s['id'] != 'X'),
        'fields': len(tax['fields']),
        'problems': len(probs),
        'levels': Counter(p['level'] for p in probs),
        'per_field_min': min(per_field.values()) if per_field else 0,
        'per_field_max': max(per_field.values()) if per_field else 0,
        'fields_with_problems': len(per_field),
        'figures': sum(1 for p in probs if p.get('images')),
        'atlas': atlas,
        'techniques': techs,
    }


def render(s):
    lv = '・'.join(f'{LEVELS[k]} {s["levels"].get(k, 0)}' for k in range(5))
    has_x = s['subjects'] > s['subjects_main']
    subj = f'{s["subjects_main"]}科目＋融合' if has_x else f'{s["subjects"]}科目'
    per = (f'{s["per_field_min"]}問' if s['per_field_min'] == s['per_field_max']
           else f'{s["per_field_min"]}〜{s["per_field_max"]}問')
    return '\n'.join([
        BEGIN,
        f'**収録**：{subj}・{s["fields"]}分野・{s["problems"]}問（1分野あたり {per}）。'
        f'難易度別：{lv}。図のある問題 {s["figures"]}問・図鑑 {s["atlas"]}項目・解法カード {s["techniques"]}枚。',
        '（この段落は `python3 tools/readme_stats.py` が `content/` から書き出す。手で直さない）',
        END,
    ])


def apply(text, block):
    m = re.search(re.escape(BEGIN) + r'.*?' + re.escape(END), text, flags=re.S)
    if not m:
        raise SystemExit(f'README.md に {BEGIN} … {END} がありません')
    return text[:m.start()] + block + text[m.end():]


def main(argv):
    readme = ROOT / 'README.md'
    text = readme.read_text(encoding='utf-8')
    new = apply(text, render(collect()))
    if '--check' in argv:
        if new != text:
            print('README.md の「収録」が content/ と合っていません → python3 tools/readme_stats.py')
            return 1
        print('README.md の「収録」は content/ と一致')
        return 0
    if new != text:
        readme.write_text(new, encoding='utf-8')
        print('README.md の「収録」を書き直しました')
    else:
        print('README.md の「収録」は変更なし')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
