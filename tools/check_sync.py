#!/usr/bin/env python3
"""new/*.json（作問の原稿）と content/（正規データ）が一致しているかを調べる（CARTESIA v0.3.1.1）

    python3 tools/check_sync.py               調べるだけ（違いがあれば分類して表示し、終了コード 1）
    python3 tools/check_sync.py --write-ids   new/ の問題のうち id の無いもの（取り込み済みの新しい問題）に、
                                              content/ の同じ問題文の問題 ID を書き足す（ほかの項目は変えない）

役割（docs/improvement/data-sync.md）：
    content/      正規データ。アプリ用データ（data/）・学習記録の問題 ID・テストはすべてここを基準にする
    new/*.json    作問の原稿。make_xlsx.py → 管理表（.xlsx、リポジトリに入れない）→ import_xlsx.py で content/ を作る
    取り込みは new/ → content/ の一方向。content/ を直接直したときは、同じ変更を new/ にも入れる（このスクリプトが確かめる）

調べること：
    1. new/ の各問題に id があり、重複せず、content/ の問題と1対1に対応する
    2. new/ から管理表を作って取り込んだ結果（別の場所に作る。content/ は書き換えない）が、今の content/ と同じ
       （取り込みの記録 content/meta.json の source・generated と、data/ の配信用の版だけは比べない）
"""
import glob
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
IGNORE_META = ('source', 'generated')   # 取り込みのたびに変わる記録（管理表のファイル名と更新時刻）


def load_new(root=ROOT):
    items = []
    for f in sorted((root / 'new').glob('*.json')):
        for e in json.loads(f.read_text(encoding='utf-8')):
            items.append((f, e))
    return items


def load_content(root=ROOT):
    out = {}
    for f in sorted((root / 'content' / 'problems').glob('*.json')):
        if f.name == 'builtin.json':
            continue
        for p in json.loads(f.read_text(encoding='utf-8')):
            out[p['id']] = p
    return out


def check_ids(items, content):
    """new/ の id の点検。戻り値：問題のリスト（空なら合格）"""
    errs = []
    ids = Counter(e.get('id') for _, e in items if e.get('id'))
    for pid, n in ids.items():
        if n > 1:
            errs.append(f'new/ で id が重複：{pid}（{n}回）')
    noid = [(f.name, e.get('tid')) for f, e in items if not e.get('id')]
    if noid:
        errs.append(f'new/ で id の無い問題 {len(noid)}問（例 {noid[:5]}）'
                    '：取り込み済みなら python3 tools/check_sync.py --write-ids、新しい問題なら先に取り込む')
    for pid in sorted(set(ids) - set(content)):
        errs.append(f'new/ の id が content/ に無い：{pid}')
    for pid in sorted(set(content) - set(ids)):
        errs.append(f'content/ の問題が new/ に無い：{pid}')
    for f, e in items:
        p = content.get(e.get('id'))
        if p and p['statement']['tex'] != e['q']:
            errs.append(f'{p["id"]}：new/ と content/ で問題文が違う（{f.name}）')
    return errs


def classify(old, new):
    """取り込みの前後の違いを分類する"""
    cls = defaultdict(list)
    bystmt = {p['statement']['tex']: pid for pid, p in old.items()}
    for pid in sorted(set(old) - set(new)):
        cls['content/ だけにある問題（取り込むと消える）'].append(pid)
    for pid in sorted(set(new) - set(old)):
        cls['取り込みだけにある問題'].append(pid)
    for pid in sorted(set(old) & set(new)):
        a, b = old[pid], new[pid]
        if a == b:
            continue
        src = bystmt.get(b['statement']['tex'])
        if src and src != pid:
            cls['ID のずれ（別の ID の問題が入る）'].append(f'{pid}←{src}')
            continue
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                name = {'statement': '問題文', 'answer': '答え', 'solutions': '解説', 'grading': '入力用の答え',
                        'idea': '核となるアイデア', 'provenance': '作成日など（provenance）', 'quality': '品質の記録',
                        'tags': 'タグ', 'atlas': '図鑑', 'images': '図'}.get(k, k)
                cls[f'項目の違い：{name}'].append(pid)
    return cls


def roundtrip(root=ROOT):
    """new/ → 管理表 → 別の場所の content/ に取り込み、今の content/ と比べる"""
    import import_xlsx as IX
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        x = tmp / 'check.xlsx'
        r = subprocess.run([sys.executable, str(TOOLS / 'make_xlsx.py'), str(x)], capture_output=True, text=True, cwd=root)
        if r.returncode:
            raise SystemExit('make_xlsx.py が失敗しました：\n' + r.stdout + r.stderr)
        tc, td = tmp / 'content', tmp / 'data'
        shutil.copytree(root / 'content', tc)
        try:
            IX.run(x, tc, td, transition_check=False)   # 比べるだけ。経過措置の検査（L0）は build と transition.py が行う
        except (SystemExit, Exception) as e:   # 取り込みそのものが失敗（ID の重複など）
            return {'取り込みが失敗する': [str(e).strip().replace('\n', ' ／ ')[:300]]}, []
        cls = classify(IX.load_problems(root / 'content'), IX.load_problems(tc))
        files = []
        for p in sorted((root / 'content').rglob('*.json')):
            rel = p.relative_to(root / 'content')
            q = tc / rel
            if rel.parts[0] == 'problems':
                continue   # 問題は classify で項目ごとに比べた
            if not q.exists():
                files.append(f'取り込みで消えるファイル：content/{rel}')
                continue
            a, b = json.loads(p.read_text(encoding='utf-8')), json.loads(q.read_text(encoding='utf-8'))
            if rel.name == 'meta.json':
                a = {k: v for k, v in a.items() if k not in IGNORE_META}
                b = {k: v for k, v in b.items() if k not in IGNORE_META}
            if a != b:
                files.append(f'取り込みで変わるファイル：content/{rel}')
        for q in sorted(tc.rglob('*.json')):
            if not (root / 'content' / q.relative_to(tc)).exists():
                files.append(f'取り込みで増えるファイル：content/{q.relative_to(tc)}')
    return cls, files


def write_ids(root=ROOT):
    content = load_content(root)
    bystmt = defaultdict(list)
    for p in content.values():
        bystmt[p['statement']['tex']].append(p['id'])
    taken = {e.get('id') for _, e in load_new(root) if e.get('id')}
    n = 0
    for f in sorted((root / 'new').glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        changed = False
        for e in d:
            if e.get('id'):
                continue
            hit = [pid for pid in bystmt.get(e['q'], []) if pid not in taken]
            if len(hit) != 1:
                print(f'  {f.name} {e.get("tid")}：content/ に同じ問題文の問題が {len(hit)}個（取り込み前か、問題文を直した）→ 書き足さない')
                continue
            e['id'] = hit[0]
            taken.add(hit[0])
            changed = True
            n += 1
        if changed:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'new/ に id を書き足した問題：{n}問')


def main(argv):
    if '--write-ids' in argv:
        write_ids()
        return 0
    content = load_content()
    errs = check_ids(load_new(), content)
    cls, files = roundtrip()
    for e in errs:
        print('✗', e)
    for k, v in cls.items():
        print(f'✗ {k}：{len(v)}問（例 {", ".join(v[:6])}）')
    for f in files:
        print('✗', f)
    if errs or cls or files:
        print('new/ と content/ が一致しません（docs/improvement/data-sync.md）')
        return 1
    print(f'new/ と content/ は一致（{len(content)}問。取り込みの往復で同じ content/ になる）')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
