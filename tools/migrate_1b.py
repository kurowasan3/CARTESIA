#!/usr/bin/env python3
"""既存データの移行（CARTESIA Phase 1-B。docs/improvement/quality-standards.md 第2.4版 5節・5.1節）

    python3 tools/migrate_1b.py --base REF [--date YYYY-MM-DD]   比べる元のコミット REF のデータを移行し、作業ツリーの content/ に書く
    python3 tools/migrate_1b.py --base REF --dry-run              書かずに、何が変わるかだけ表示する

すること（品質の欄だけを変える。問題の内容は変えない）：
    1. 問題の quality：旧記録（checks・verified・issues）を quality.legacy に移し、ai・expert を空で作る
       旧公開状態 submitted・rejected の問題が1つでもあれば、何も書かずに止まる（D7）
    2. 移行の時点で published の問題に経過措置の印 quality.transition {migration, rev} を付ける（5.1.2節 (b)）
    3. 図鑑の項目・解法カード：reviewed を review.legacy に移し、status を draft にする（5節）
    4. 台帳 content/quality/transition-ledger.json（published の問題すべて、id の順）、
       空の失効の記録 transition-expired.json、空の違反の記録 transition-incidents.json を作る

同じ入力（比べる元のデータ・base_commit・日付）からは1バイトも同じ結果になる（CI が再実行して確かめる。5.1.5節）。
すでに台帳がある、または新しい形の quality がある問題があるときは止まる（再作成の禁止）。
"""
import json
import sys
from datetime import date as _date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import quality as Q  # noqa: E402
import transition as T  # noqa: E402

LEGACY_FROM = 'v0.3 の管理表の取り込み'
OLD_STATUS_STOP = ('submitted', 'rejected')


class MigrationStop(Exception):
    pass


def _dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def _replace_key(d, old, new_items):
    """d の old の位置に new_items（[(k, v)]）を入れた新しい dict"""
    out = {}
    for k, v in d.items():
        if k == old:
            out.update(new_items)
        else:
            out[k] = v
    return out


def migrate_problem(p, migration, day):
    q = p.get('quality')
    if not isinstance(q, dict) or set(q) - {'status', 'checks', 'verified', 'issues'} or 'checks' not in q:
        raise MigrationStop(f'{p.get("id")}：quality が旧形式でない（すでに移行した？）')
    legacy = {'checks': q.get('checks'), 'verified': q.get('verified')}
    if 'issues' in q:
        legacy['issues'] = q['issues']
    legacy.update({'from': LEGACY_FROM, 'migrated': day})
    nq = {'status': q['status']}
    rev = Q.compute_rev(p, 'problem')
    if q['status'] == 'published':
        nq['transition'] = {'migration': migration, 'rev': rev}
    nq.update({'ai': [], 'expert': [], 'legacy': legacy})
    return dict(p, quality=nq), rev


def migrate_reviewed(it, day):
    if 'reviewed' not in it or 'review' in it or 'status' in it:
        raise MigrationStop(f'{it.get("id")}：reviewed が無いか、すでに status・review がある（すでに移行した？）')
    review = {'ai': [], 'expert': [], 'legacy': {'reviewed': it['reviewed'], 'from': LEGACY_FROM, 'migrated': day}}
    return _replace_key(it, 'reviewed', [('status', 'draft'), ('review', review)])


def migrate_tree(tree, base_commit, day):
    """tree：transition.FsTree・GitTree（比べる元のデータ）。戻り値：{パス: 書く内容（bytes）}"""
    if tree.read(T.LEDGER) is not None or tree.read(T.EXPIRED) is not None or tree.read(T.INCIDENTS) is not None:
        raise MigrationStop('すでに台帳・失効の記録・違反の記録がある（再作成の禁止。5.1.5節）')
    if not T.SHA.match(base_commit or ''):
        raise MigrationStop(f'base_commit がコミットの id（40桁）でない：{base_commit!r}')
    if not T.DATE.match(day or ''):
        raise MigrationStop(f'日付の形が違う：{day!r}')
    migration = f'phase1b-{day}'
    files = {}
    probs = {}
    for f in tree.files('content/problems'):
        items = json.loads(tree.read(f).decode('utf-8'))
        for p in items:
            probs[p.get('id')] = (f, p)
    stop = sorted(pid for pid, (_, p) in probs.items() if (p.get('quality') or {}).get('status') in OLD_STATUS_STOP)
    if stop:
        raise MigrationStop('旧公開状態 submitted・rejected の問題がある（自動で変換しない。D7）：' + '、'.join(stop))
    entries = []
    for f in tree.files('content/problems'):
        items = json.loads(tree.read(f).decode('utf-8'))
        out = []
        for p in items:
            if 'quality' not in p:          # 内蔵問題など、品質の欄の無いもの
                out.append(p)
                continue
            np, rev = migrate_problem(p, migration, day)
            if np['quality']['status'] == 'published':
                entries.append({'id': np['id'], 'rev': rev})
            out.append(np)
        if out != items:
            files[f] = _dump(out)
    for f in tree.files('content/atlas'):
        doc = json.loads(tree.read(f).decode('utf-8'))
        if any('reviewed' in it for it in doc.get('items', [])):
            doc = dict(doc, items=[migrate_reviewed(it, day) for it in doc['items']])
            files[f] = _dump(doc)
    tb = tree.read('content/techniques.json')
    if tb:
        doc = json.loads(tb.decode('utf-8'))
        if any('reviewed' in t for t in doc.get('techniques', [])):
            doc = dict(doc, techniques=[migrate_reviewed(t, day) for t in doc['techniques']])
            files['content/techniques.json'] = (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    entries.sort(key=lambda e: e['id'])
    ids = [e['id'] for e in entries]
    if len(ids) != len(set(ids)):
        raise MigrationStop('問題の id が重複している')
    ledger = {'schema': T.LEDGER_SCHEMA, 'migration': migration, 'rev_scheme': '2.4', 'created': day,
              'base_commit': base_commit, 'entries': entries}
    files[T.LEDGER] = T.canon_ledger(ledger).encode('utf-8')
    files[T.EXPIRED] = T.canon_log(T.EXPIRED_SCHEMA, migration, []).encode('utf-8')
    files[T.INCIDENTS] = T.canon_log(T.INCIDENTS_SCHEMA, migration, []).encode('utf-8')
    return files


def main(argv):
    if '--base' not in argv:
        print(__doc__)
        return 2
    ref = argv[argv.index('--base') + 1]
    day = argv[argv.index('--date') + 1] if '--date' in argv else _date.today().isoformat()
    repo = T.Repo(ROOT)
    base = repo.resolve(ref)
    if not base:
        print(f'比べる元 {ref} が見つかりません')
        return 2
    if repo.git('diff', '--quiet', base, '--', 'content', check=False).returncode or \
            repo.git('ls-files', '--others', '--exclude-standard', '--', 'content').stdout.strip():
        print(f'作業ツリーの content/ が {ref} と違います。移行は比べる元のデータだけに対して行い、ほかの変更と混ぜません（5.1.5節）')
        return 2
    try:
        files = migrate_tree(repo.at(base), base, day)
    except MigrationStop as e:
        print(f'移行を止めました（何も書いていません）：{e}')
        return 1
    finally:
        repo.close()
    led = json.loads(files[T.LEDGER])
    print(f'比べる元 {base[:12]}・移行 {led["migration"]}：台帳 {len(led["entries"])}問、書くファイル {len(files)}個')
    if '--dry-run' in argv:
        for p in sorted(files):
            print(' ', p)
        return 0
    for p, b in files.items():
        dst = ROOT / p
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(b)
    print('書きました。次に python3 tools/build_app_data.py と python3 tools/transition.py を実行してください')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
