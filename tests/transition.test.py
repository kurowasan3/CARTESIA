#!/usr/bin/env python3
"""経過措置の検査（tools/transition.py）と移行の道具（tools/migrate_1b.py）のテスト：CARTESIA Phase 1-B0・1-B

仕様：docs/improvement/quality-standards.md 第2.4版 5節・5.1節。5.1.8節のテストの一覧に対応する。
作業用の git リポジトリ（一時ディレクトリ）に作り物のデータとコミットの履歴を作って確かめる。このリポジトリは変えない。
各テストの名前の先頭の番号は、下の COVER（5.1.8節の行との対応）で使う。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import migrate_1b as M  # noqa: E402
import quality as Q  # noqa: E402
import transition as T  # noqa: E402

passed, failed = 0, []
DAY = '2026-12-25'
MIG = f'phase1b-{DAY}'


def check(cond, label):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(label)
        print('FAIL', label)


def prob(pid, status='published', text=None):
    return {'id': pid, 'field': 'XX-01', 'level': 2, 'statement': {'tex': text or f'{pid} の問題文'}, 'answer': {'tex': '1'},
            'solutions': [{'id': 's1', 'kind': 'main', 'tex': '解説'}], 'idea': {'tex': 'アイデア'},
            'quality': {'status': status, 'checks': {'dual': False, 'sympy': False, 'human': False}, 'verified': False}}


class R:
    """作業用のリポジトリ。コミットの日時は数で決める（日時を変えた作り直しのテストに使う）"""

    def __init__(self, tmp, name='repo', date_base=1_800_000_000):
        self.dir = Path(tmp) / name
        self.dir.mkdir(parents=True)
        self.n = 0
        self.date_base = date_base
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'テスト')
        self.git('config', 'user.email', 't@example.com')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'tag.gpgsign', 'false')

    def git(self, *a, check=True):
        self.n += 1
        d = f'{self.date_base + self.n * 60} +0900'
        env = dict(os.environ, GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d)
        r = subprocess.run(['git', '-C', str(self.dir), *a], capture_output=True, text=True, env=env)
        if check and r.returncode:
            raise RuntimeError(f'git {a}: {r.stderr}')
        return r.stdout.strip()

    def head(self):
        return self.git('rev-parse', 'HEAD')

    def commit(self, msg):
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', msg)
        return self.head()

    # ---- データ
    def path(self, rel):
        return self.dir / rel

    def write(self, rel, data):
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))

    def probs(self):
        return json.loads(self.path('content/problems/XX-01.json').read_text(encoding='utf-8'))

    def set_probs(self, ps):
        self.write('content/problems/XX-01.json', json.dumps(ps, ensure_ascii=False, indent=1) + '\n')

    def edit(self, pid, fn):
        ps = self.probs()
        for p in ps:
            if p['id'] == pid:
                fn(p)
        self.set_probs(ps)

    def ledger(self):
        return json.loads(self.path(T.LEDGER).read_text(encoding='utf-8'))

    def rows(self, which=T.EXPIRED):
        return json.loads(self.path(which).read_text(encoding='utf-8'))['entries']

    def set_rows(self, rows, which=T.EXPIRED, raw=False):
        schema = T.EXPIRED_SCHEMA if which == T.EXPIRED else T.INCIDENTS_SCHEMA
        self.write(which, raw if raw else T.canon_log(schema, MIG, rows))

    def add_row(self, row, which=T.EXPIRED):
        self.set_rows(self.rows(which) + [row], which)

    def row(self, pid, based_on, reason='content_changed', day='2027-01-10', version=None):
        return {'id': pid, 'expired_at': day, 'reason': reason, 'expired_version': version or self.ledger_rev(pid),
                'based_on_commit': based_on}

    def ledger_rev(self, pid):
        return {e['id']: e['rev'] for e in self.ledger()['entries']}[pid]

    def unmark(self, pid):
        self.edit(pid, lambda p: p['quality'].pop('transition', None))

    def expire(self, pid, reason='content_changed', based_on=None, day='2027-01-10', change=True, remove=True):
        """正しい失効：内容を変え（または公開をやめ）、印を外し、同じ変更で行を足す"""
        based_on = based_on or self.head()
        if change and reason == 'content_changed':
            self.edit(pid, lambda p: p['statement'].__setitem__('tex', p['statement']['tex'] + '（直した）'))
        if change and reason == 'unpublished':
            self.edit(pid, lambda p: p['quality'].__setitem__('status', 'draft'))
        if remove:
            self.unmark(pid)
        self.add_row(self.row(pid, based_on, reason, day))

    def incident(self, iid, violations, fixed_by, resolution=None, description='説明', reviewed_by='確認者'):
        self.add_row({'incident_id': iid, 'violations': [{'commit': c, 'code': k, 'subject': s} for c, k, s in violations],
                      'description': description, 'fixed_by_commit': fixed_by, 'resolution': resolution,
                      'reviewed_by': reviewed_by, 'reviewed_at': '2027-01-12'}, T.INCIDENTS)

    def show(self, ref, rel):
        r = subprocess.run(['git', '-C', str(self.dir), 'show', f'{ref}:{rel}'], capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def merge(self, ref, msg='マージ', commit=True):
        """内容の競合を作らないマージ（親の順は今の枝・ref）。問題は変わった側を、失効の記録・違反の記録は親の行の和
        （5.1.4.2 の決まった並び）を、ほかのファイルは変わった側を取る。commit=False なら、書いた後にテストが手を入れてからコミットする"""
        base = self.git('merge-base', 'HEAD', ref)
        ours = 'HEAD'
        files = set(self.git('ls-tree', '-r', '--name-only', ours).split()) | set(self.git('ls-tree', '-r', '--name-only', ref).split())
        out = {}
        for rel in files:
            o, t, b = self.show(ours, rel), self.show(ref, rel), self.show(base, rel)
            if rel == 'content/problems/XX-01.json':
                lo = {x['id']: x for x in json.loads(o)} if o else {}
                lt = {x['id']: x for x in json.loads(t)} if t else {}
                lb = {x['id']: x for x in json.loads(b)} if b else {}
                ids = list(lo) + [i for i in lt if i not in lo]
                merged = [lt[i] if (i in lt and lo.get(i) == lb.get(i)) else lo[i] for i in ids if i in lo or i in lt]
                out[rel] = (json.dumps(merged, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
            elif rel in (T.EXPIRED, T.INCIDENTS):
                schema = T.EXPIRED_SCHEMA if rel == T.EXPIRED else T.INCIDENTS_SCHEMA
                rows = [json.loads(x) for x in T.union_rows([[T.dumps(e) for e in json.loads(v)['entries']] for v in (o, t) if v])]
                out[rel] = T.canon_log(schema, MIG, rows).encode('utf-8')
            else:
                out[rel] = t if (o == b and t is not None) else o
        self.git('merge', '-q', '--no-ff', '--no-commit', '-s', 'ours', ref)
        for rel, data in out.items():
            if data is None:
                if self.path(rel).exists():
                    self.path(rel).unlink()
            else:
                self.write(rel, data)
        return self.commit(msg) if commit else None

    # ---- 検査
    def history(self, approvals=None):
        repo = T.Repo(self.dir)
        try:
            return T.History(repo, 'HEAD', approvals or (lambda c: [])).run()
        finally:
            repo.close()

    def state(self, ref=None):
        if ref is None:
            return T.State(T.FsTree(self.dir))
        repo = T.Repo(self.dir)
        return T.State(repo.at(repo.resolve(ref)))

    def change(self, a, b=None):
        repo = T.Repo(self.dir)
        try:
            P = T.State(repo.at(repo.resolve(a)))
            C = T.State(repo.at(repo.resolve(b))) if b else T.State(T.FsTree(self.dir))
            return T.check_change(P, C)[0]
        finally:
            repo.close()


def setup(tmp, name='repo', date_base=1_800_000_000, tag=True):
    """移行の前のデータ（公開 P1〜P3・非表示 P4・図鑑の項目 1つ）→ 移行のコミット M（基準点）"""
    r = R(tmp, name, date_base)
    r.set_probs([prob('P1'), prob('P2'), prob('P3'), prob('P4', 'hidden')])
    r.write('content/atlas/a.json', json.dumps({'schema': 'cartesia.atlas/1', 'section': 'physchem', 'name': 'x', 'items': [
        {'id': 'con.x', 'kind': 'concept', 'name': 'X', 'summary': 's', 'reviewed': False, 'sources': []}]}, ensure_ascii=False, indent=1) + '\n')
    r.base = r.commit('移行の前')
    repo = T.Repo(r.dir)
    files = M.migrate_tree(repo.at(r.base), r.base, DAY)
    repo.close()
    for p, b in files.items():
        r.write(p, b)
    r.M = r.commit('1-B 移行')
    if tag:
        r.git('tag', '-a', T.ANCHOR, '-m', '基準点', r.M)
    return r


def codes(res):
    return sorted({x['code'] for x in res['failures']})


def past(res):
    """過去の違反（PAST_VIOLATION）の元の符号"""
    return sorted({x['msg'].split('の ', 1)[1].split('：')[0] for x in res['failures'] if x['code'] == 'TRANSITION_PAST_VIOLATION'})


def vcodes(res):
    return sorted({v['code'] for v in res['violations']})


def state_codes(S):
    return sorted({x['code'] for x in T.check_state(S)})


# ================================================================== 移行の道具（5節・5.1.8節の前半）
def t01_migration(tmp):
    r = setup(tmp, tag=False)
    S = r.state()
    led = r.ledger()
    check([e['id'] for e in led['entries']] == ['P1', 'P2', 'P3'], '1:台帳の entries が比べる元で published の問題と完全に一致（P4 は非表示）')
    ps = {p['id']: p for p in r.probs()}
    for pid in ('P1', 'P2', 'P3'):
        rev = Q.compute_rev(ps[pid], 'problem')
        check(r.ledger_rev(pid) == rev == ps[pid]['quality']['transition']['rev'], f'1:{pid} の台帳と印の rev が移行の後の内容の版と一致')
        check(ps[pid]['quality']['transition']['migration'] == MIG == led['migration'], f'1:{pid} の印の migration が台帳と同じ')
    check('transition' not in ps['P4']['quality'], '1:移行の前に published でなかった問題に印が無い')
    atlas = json.loads(r.path('content/atlas/a.json').read_text(encoding='utf-8'))['items'][0]
    check('transition' not in atlas and 'transition' not in atlas['review'] and atlas['status'] == 'draft', '1:図鑑の項目に印が無く、draft になる')
    check(atlas['review']['legacy']['reviewed'] is False and 'reviewed' not in atlas, '1:図鑑の reviewed は review.legacy に移る')
    check(r.rows() == [] and r.rows(T.INCIDENTS) == [], '1:失効の記録と違反の記録が空の一覧として作られる')
    check(r.path(T.EXPIRED).read_text(encoding='utf-8') == T.canon_log(T.EXPIRED_SCHEMA, MIG, []), '1:空の失効の記録は正規形')
    check(all(Q.verification(p, 'problem')['label'] == '未検証' for p in ps.values()), '1:移行の後で、印のある問題の検証状態はすべて未検証')
    check(all(p['quality']['legacy']['checks'] == {'dual': False, 'sympy': False, 'human': False} and p['quality']['ai'] == [] == p['quality']['expert']
              for p in ps.values()), '1:旧記録は legacy にそのまま残り、新しい記録は空')
    check(led['base_commit'] == r.base and led['rev_scheme'] == '2.4' and led['created'] == DAY, '1:台帳の base_commit・rev_scheme・created')
    check(T.check_state(S) == [], '1:移行の直後の状態は①を通る')
    # 旧データが true でも、有効な合格は 0 のまま（5節の移行のテスト）
    r2 = R(tmp, 'truthy')
    p = prob('P1')
    p['quality'].update({'checks': {'dual': True, 'sympy': True, 'human': True}, 'verified': True})
    r2.set_probs([p])
    b = r2.commit('旧データが true')
    repo = T.Repo(r2.dir)
    files = M.migrate_tree(repo.at(b), b, DAY)
    repo.close()
    mp = json.loads(files['content/problems/XX-01.json'])[0]
    v = Q.verification(mp, 'problem', 'not_run')
    check(v['label'] == '未検証' and not v['ai']['ok'] and not v['expert']['ok'], '1:旧データが true でも、移行の後の L1〜L3 の有効な合格は 0')
    check(mp['quality']['legacy']['verified'] is True and mp['quality']['legacy']['checks']['human'] is True, '1:true の旧値も legacy にそのまま残る')
    # 再実行で1バイトも同じ（5.1.5節）
    repo = T.Repo(r.dir)
    again = M.migrate_tree(repo.at(r.base), r.base, DAY)
    repo.close()
    check(all(r.path(p).read_bytes() == b for p, b in again.items()), '1:同じ入力から移行の道具は1バイトも同じ結果を出す')


def t02_migration_stops(tmp):
    for st in ('submitted', 'rejected'):
        r = R(tmp, f'stop-{st}')
        r.set_probs([prob('P1'), prob('P2', st)])
        b = r.commit('旧公開状態')
        repo = T.Repo(r.dir)
        try:
            M.migrate_tree(repo.at(b), b, DAY)
            check(False, f'2:旧公開状態 {st} があれば止まる')
        except M.MigrationStop as e:
            check('P2' in str(e), f'2:旧公開状態 {st} があれば止まり、その問題を出す')
        repo.close()
    r = setup(tmp, 'twice', tag=False)
    repo = T.Repo(r.dir)
    try:
        M.migrate_tree(repo.at(r.M), r.M, DAY)
        check(False, '2:移行した後のデータでは止まる（再作成の禁止）')
    except M.MigrationStop:
        check(True, '2:移行した後のデータでは止まる（再作成の禁止）')
    repo.close()
    # 道具の CLI：作業ツリーが比べる元と違えば何も書かない
    r2 = R(tmp, 'cli')
    r2.set_probs([prob('P1'), prob('P2', 'rejected')])
    r2.commit('base')
    shutil.copytree(ROOT / 'tools', r2.dir / 'tools')
    out = subprocess.run([sys.executable, 'tools/migrate_1b.py', '--base', 'HEAD', '--date', DAY], cwd=r2.dir, capture_output=True, text=True)
    check(out.returncode == 1 and not r2.path(T.LEDGER).exists() and 'P2' in out.stdout, '2:CLI でも旧公開状態があれば何も書かずに止まる')


# ================================================================== ① 今の状態（5.1.6節の各符号）
def t03_state_codes(tmp):
    r = setup(tmp)
    S0 = r.state()
    check(T.check_state(S0) == [], '3:前提：移行の直後は通る')

    def case(label, fn, want):
        snap = {p: r.path(p).read_bytes() for p in ('content/problems/XX-01.json', T.LEDGER, T.EXPIRED, T.INCIDENTS, 'content/atlas/a.json')}
        fn()
        got = state_codes(r.state())
        check(want in got, f'3:{label} → {want}（{got}）')
        for p, b in snap.items():
            r.write(p, b)
    case('台帳に無い問題（P4）に印', lambda: r.edit('P4', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': 'a' * 12})),
         'TRANSITION_NOT_GRANTED')
    case('印の rev が台帳と違う', lambda: r.edit('P1', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': 'b' * 12})),
         'TRANSITION_MISMATCH')
    case('内容を変えたのに印が残る', lambda: r.edit('P1', lambda p: p['statement'].__setitem__('tex', '変えた')), 'TRANSITION_EXPIRED')
    case('公開をやめたのに印が残る', lambda: r.edit('P1', lambda p: p['quality'].__setitem__('status', 'draft')), 'TRANSITION_EXPIRED')
    case('失効の記録にある問題に印', lambda: r.add_row(r.row('P1', r.M)), 'TRANSITION_REGRANT')
    case('印を外して記録しない', lambda: r.unmark('P1'), 'TRANSITION_REMOVED_UNRECORDED')
    case('問題を消して記録しない', lambda: r.set_probs([p for p in r.probs() if p['id'] != 'P1']), 'TRANSITION_REMOVED_UNRECORDED')

    def atlas_mark():
        d = json.loads(r.path('content/atlas/a.json').read_text(encoding='utf-8'))
        d['items'][0]['review']['transition'] = {'migration': MIG, 'rev': 'a' * 12}
        r.write('content/atlas/a.json', json.dumps(d, ensure_ascii=False, indent=1) + '\n')
    case('図鑑の項目に印', atlas_mark, 'TRANSITION_WRONG_KIND')
    case('台帳に無い問題の行', lambda: r.add_row(r.row('P1', r.M) | {'id': 'P4'}), 'TRANSITION_EXPIRY_WITHOUT_REMOVAL')

    def dup():
        r.unmark('P1')
        r.add_row(r.row('P1', r.M))
        r.add_row(r.row('P1', r.M, day='2027-01-11'))
    case('同じ id を2行', dup, 'TRANSITION_EXPIRY_DUPLICATE')
    for label, mut in (('項目が足りない', lambda x: x.pop('based_on_commit')), ('reason が不明', lambda x: x.__setitem__('reason', 'fixed')),
                       ('expired_version が台帳と違う', lambda x: x.__setitem__('expired_version', 'c' * 12)),
                       ('キーの順が違う', lambda x: x.update({'expired_at': x.pop('expired_at')}))):
        def bad_row(mut=mut):
            r.unmark('P1')
            x = r.row('P1', r.M)
            mut(x)
            r.add_row(x)
        case(f'行の{label}', bad_row, 'TRANSITION_EXPIRY_INVALID')

    def noncanon():
        r.unmark('P1')
        text = T.canon_log(T.EXPIRED_SCHEMA, MIG, [r.row('P1', r.M)]).replace('", "', '","', 1)
        r.set_rows(None, raw=text)
    case('正規形でない（空白だけ違う）', noncanon, 'TRANSITION_EXPIRY_INVALID')
    case('台帳が読めない', lambda: r.write(T.LEDGER, r.path(T.LEDGER).read_text(encoding='utf-8').replace(' "', '  "', 1)), 'TRANSITION_LEDGER_INVALID')
    # 正しい失効は通る
    r.expire('P1')
    check(T.check_state(r.state()) == [], '3:印を外し、同じ変更で行を足した状態は通る')
    # 経過措置は検証にならない
    act = T.active_marks(r.dir)
    check(act == {'P2', 'P3'}, f'3:経過措置が有効なのは失効していない公開中の問題だけ（{sorted(act)}）')


# ================================================================== ② 変更の前後（失効の記録の操作の表）
def t04_operations(tmp):
    r = setup(tmp)
    cases = []

    def op(label, fn, want):
        r.git('checkout', '-q', '-f', r.M)
        r.git('clean', '-qfd')
        fn()
        found = sorted({x['code'] for x in r.change(r.M)} | {x['code'] for x in T.check_state(r.state())})
        ok = (want is None and found == []) or (want is not None and want in found)
        check(ok, f'4:{label} → {want or "許可"}（{found}）')
        cases.append(label)
    op('印を外し、同じ変更で1行を追記', lambda: r.expire('P1'), None)
    op('印を外して、追記しない', lambda: r.unmark('P1'), 'TRANSITION_REMOVED_UNRECORDED')
    op('印を外さずに、行だけを追記', lambda: r.add_row(r.row('P1', r.M)), 'TRANSITION_EXPIRY_WITHOUT_REMOVAL')
    # 既存の行がある状態から
    r.git('checkout', '-q', '-f', r.M)
    r.expire('P1')
    r.expire('P2', 'unpublished')
    two = r.commit('2つ失効')

    def from_two(label, fn, want):
        r.git('checkout', '-q', '-f', two)
        r.git('clean', '-qfd')
        fn()
        found = sorted({x['code'] for x in r.change(two)} | {x['code'] for x in T.check_state(r.state())})
        check(want in found, f'4:{label} → {want}（{found}）')
        cases.append(label)
    from_two('既存の行を削除', lambda: r.set_rows(r.rows()[1:]), 'TRANSITION_EXPIRY_LOG_CHANGED')
    from_two('既存の行を書き換え', lambda: r.set_rows([dict(r.rows()[0], expired_at='2027-02-01'), r.rows()[1]]), 'TRANSITION_EXPIRY_LOG_CHANGED')
    from_two('既存の行を並べ替え', lambda: r.set_rows(r.rows()[::-1]), 'TRANSITION_EXPIRY_LOG_CHANGED')
    from_two('失効した問題に再び印', lambda: r.edit('P1', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev('P1')})),
             'TRANSITION_REGRANT')
    from_two('同じ id を重複して追記', lambda: r.add_row(r.row('P1', two, day='2027-03-01')), 'TRANSITION_EXPIRY_DUPLICATE')

    def bad_reason():
        r.unmark('P3')
        r.add_row(r.row('P3', two, 'content_changed'))   # 内容を変えていないのに content_changed
    from_two('実際と合わない行を追記', bad_reason, 'TRANSITION_EXPIRY_INVALID')

    def deleted_but_there():
        r.unmark('P3')
        r.add_row(r.row('P3', two, 'deleted'))
    from_two('deleted なのに問題がある', deleted_but_there, 'TRANSITION_EXPIRY_INVALID')
    from_two('台帳を書き換え', lambda: r.write(T.LEDGER, r.path(T.LEDGER).read_text(encoding='utf-8').replace('"P3"', '"P9"')),
             'TRANSITION_LEDGER_CHANGED')
    from_two('台帳を削除', lambda: r.path(T.LEDGER).unlink(), 'TRANSITION_LEDGER_CHANGED')
    check(len(cases) >= 9, f'4:失効の記録の操作の表の9通り以上を確かめた（{len(cases)}通り）')


def t05_initial(tmp):
    """台帳の初回作成（5.1.5節）"""
    r = setup(tmp, tag=False)

    def init_codes(tag=False):
        repo = T.Repo(r.dir)
        try:
            return sorted({x['code'] for x in T.check_initial(repo, r.base, T.State(T.FsTree(r.dir)), tag)})
        finally:
            repo.close()
    check(init_codes() == [], '5:移行の道具の出力そのものは初回作成として通る')
    check(init_codes(tag=True) == ['TRANSITION_LEDGER_INVALID'], '5:基準点のタグがあるときの作成は失敗（再作成の禁止）')
    snap = r.path('content/problems/XX-01.json').read_bytes()
    r.edit('P2', lambda p: p['statement'].__setitem__('tex', '移行と一緒に直す'))
    check(init_codes() == ['TRANSITION_LEDGER_INVALID'], '5:問題の内容の変更を混ぜると失敗')
    r.write('content/problems/XX-01.json', snap)
    led = r.ledger()
    led['base_commit'] = 'f' * 40
    r.write(T.LEDGER, T.canon_ledger(led))
    check('TRANSITION_LEDGER_INVALID' in init_codes(), '5:base_commit が比べる元と違うと失敗')
    led['base_commit'] = r.base
    led['entries'] = led['entries'][:2]
    r.write(T.LEDGER, T.canon_ledger(led))
    check('TRANSITION_LEDGER_INVALID' in init_codes(), '5:entries が published の問題と一致しないと失敗（再実行と違う）')


# ================================================================== ③ 全履歴
def t06_history_basic(tmp):
    r = setup(tmp)
    res = r.history()
    check(res['status'] == 'pass', f'6:移行の直後の履歴は通る（{codes(res)}）')
    r.expire('P1')
    r.commit('P1 を直して失効')
    res = r.history()
    check(res['status'] == 'pass', f'6:正しい失効の後も通る（{codes(res)}）')
    # CI を通らずに入った違反の後に、正しいコミットを重ねても失敗し続ける
    r.set_rows([])
    bad = r.commit('失効の記録の行を消した（違反）')
    r.set_rows([r.row('P1', r.M)])   # 戻す（ただし違反の記録が無い）
    r.commit('戻した')
    r.git('commit', '-q', '--allow-empty', '-m', '関係のない変更')
    res = r.history()
    check(res['status'] == 'fail' and 'TRANSITION_PAST_VIOLATION' in codes(res) and 'TRANSITION_EXPIRY_LOG_CHANGED' in past(res),
          f'6:違反の後に正しいコミットを重ねても③は失敗する（{codes(res)} {past(res)}）')
    check(any(x['commit'] == bad for x in res['failures']), '6:違反したコミットを報告する')


def t07_branch_violation(tmp):
    """枝で違反し、その枝をマージした履歴（第一親だけをたどると見逃す形）"""
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'topic')
    r.unmark('P2')                      # 印を外して記録しない（違反）
    r.commit('枝で違反')
    r.edit('P2', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev('P2')}))
    r.commit('枝で戻す')
    r.git('checkout', '-q', 'main')
    r.git('commit', '-q', '--allow-empty', '-m', 'main 側')
    r.merge('topic')
    check(T.check_state(r.state()) == [], '7:前提：今の状態は正しい')
    res = r.history()
    check(res['status'] == 'fail' and 'TRANSITION_REMOVED_UNRECORDED' in past(res), f'7:マージで取り込んだ枝の途中の違反を検出（{past(res)}）')


def t08_merge_rows(tmp):
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'a')
    r.expire('P1', based_on=r.M)
    r.commit('a：P1 を失効')
    r.git('checkout', '-q', 'main')
    r.expire('P2', based_on=r.M)
    m = r.commit('main：P2 を失効')
    r.merge('a')
    check(r.rows() == [r.rows()[0], r.rows()[1]] and [x['id'] for x in r.rows()] == ['P2', 'P1'], '8:前提：git のマージは第一親の行の後に第二親の行')
    res = r.history()
    check(res['status'] == 'pass', f'8:決まった並びのマージは通る（{codes(res)}）')
    good = r.head()
    # マージで行を落とす
    r.git('reset', '-q', '--hard', m)
    r.merge('a', commit=False)
    r.set_rows(r.rows()[:1])
    r.unmark('P1')
    r.commit('マージで行を落とした')
    res = r.history()
    check('TRANSITION_EXPIRY_LOG_CHANGED' in codes(res) + past(res), f'8:マージで行を落とすと LOG_CHANGED（{codes(res)}）')
    # マージで行を足す
    r.git('reset', '-q', '--hard', m)
    r.merge('a', commit=False)
    r.unmark('P3')
    r.add_row(r.row('P3', r.M, 'withdrawn_by_choice'))
    r.commit('マージで行を足した')
    res = r.history()
    check('TRANSITION_EXPIRY_LOG_CHANGED' in codes(res) + past(res), f'8:どの親にも無い行がマージに現れると LOG_CHANGED（{codes(res)}）')
    # 並びを崩す
    r.git('reset', '-q', '--hard', m)
    r.merge('a', commit=False)
    r.set_rows(r.rows()[::-1])
    r.commit('マージで並びを崩した')
    res = r.history()
    check('TRANSITION_EXPIRY_LOG_CHANGED' in codes(res) + past(res), f'8:マージの並びが決まった並びと違うと LOG_CHANGED（{codes(res)}）')
    # 両方の親に1バイトも同じ行（同じ失効を2つの枝で）
    r.git('reset', '-q', '--hard', r.M)
    r.git('checkout', '-q', '-b', 'b')
    r.expire('P3', based_on=r.M)
    r.commit('b：P3')
    r.git('checkout', '-q', 'main')
    r.expire('P3', based_on=r.M)
    r.commit('main：同じ P3')
    r.merge('b', '同じ行のマージ')
    res = r.history()
    check(res['status'] == 'pass' and len(r.rows()) == 1, f'8:同じ id で1バイトも同じ行は1行として通る（{codes(res)}）')
    check(good != r.head(), '8:（履歴を作り直した）')


def t09_conflicts(tmp):
    """同じ id の内容の違う行（B6）"""
    for label, mut in (('expired_at だけ', lambda x: x.__setitem__('expired_at', '2027-01-11')),
                       ('reason だけ', None)):
        r = setup(tmp, f'conf-{label}')
        r.git('checkout', '-q', '-b', 'b')
        if mut is None:
            r.expire('P1', 'unpublished', based_on=r.M)
        else:
            r.expire('P1', based_on=r.M)
            rows = r.rows()
            mut(rows[0])
            r.set_rows(rows)
        r.commit('b')
        r.git('checkout', '-q', 'main')
        r.expire('P1', based_on=r.M)
        r.commit('main')
        r.merge('b', commit=False)
        r.set_rows([r.row('P1', r.M)])          # 第一親の行だけを残す
        r.set_probs(r.probs())
        r.commit('競合を第一親で解いたマージ')
        res = r.history()
        check('TRANSITION_MERGE_CONFLICT' in codes(res) + past(res), f'9:{label}が違う行がマージの両方の親にあると MERGE_CONFLICT（{codes(res)}）')
    # 正規形でない（空白だけ違う）行は、先に EXPIRY_INVALID
    S = T.State(T.FsTree(r.dir))
    r.set_rows(None, raw=T.canon_log(T.EXPIRED_SCHEMA, MIG, r.rows()).replace('", "', '","', 1))
    check('TRANSITION_EXPIRY_INVALID' in state_codes(r.state()), '9:空白だけ違う行は正規形でないので EXPIRY_INVALID')
    check(S is not None, '9:（前提）')


def t10_anchor(tmp):
    r = setup(tmp, 'no-tag', tag=False)
    check('TRANSITION_ANCHOR_MISSING' in codes(r.history()), '10:台帳があるのに基準点のタグが無い')
    r = setup(tmp, 'light', tag=False)
    r.git('tag', T.ANCHOR, r.M)
    check('TRANSITION_ANCHOR_INVALID' in codes(r.history()), '10:軽量タグは失敗')
    r = setup(tmp, 'two')
    r.git('tag', '-a', T.ANCHOR + '-2', '-m', '2つ目', r.M)
    check('TRANSITION_ANCHOR_INVALID' in codes(r.history()), '10:候補が2つは失敗')
    r = setup(tmp, 'wrong')
    r.git('commit', '-q', '--allow-empty', '-m', '後のコミット')
    r.git('tag', '-f', '-a', T.ANCHOR, '-m', '付け替え', r.head())
    check('TRANSITION_ANCHOR_INVALID' in codes(r.history()), '10:指す先が台帳の初出と違うと失敗')
    r = setup(tmp, 'reappear')
    led = r.path(T.LEDGER).read_bytes()
    r.path(T.LEDGER).unlink()
    r.commit('台帳を消した')
    r.write(T.LEDGER, led)
    r.commit('台帳を戻した')
    res = r.history()
    check('TRANSITION_ANCHOR_INVALID' in codes(res), f'10:台帳が消えて再び現れた履歴は失敗（{codes(res)}）')
    # 移行の前（台帳もタグも無い）は検査しない
    r = R(tmp, 'before')
    r.set_probs([prob('P1')])
    r.commit('移行の前')
    check(r.history()['status'] == 'not_started', '10:移行の前は not_started')


def t11_shallow(tmp):
    r = setup(tmp)
    for i in range(3):
        r.git('commit', '-q', '--allow-empty', '-m', f'c{i}')
    dst = Path(tmp) / 'shallow'
    subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{r.dir}', str(dst)], check=True, capture_output=True)
    repo = T.Repo(dst)
    res = T.History(repo, 'HEAD', lambda c: []).run()
    repo.close()
    check(res['status'] == 'fail' and 'TRANSITION_HISTORY_INCOMPLETE' in codes(res), '11:浅い取得は HISTORY_INCOMPLETE')
    out = T.run_all(dst, ci=True, approvals=lambda c: [])
    check(not out['ok'], '11:CI では③が実行できなければ失敗')


def t12_incident(tmp):
    """違反の記録（5.1.4.4）：記録がある場合だけ③が通り、記録の行を消すと失敗する"""
    r = setup(tmp)
    r.expire('P1')
    A = r.commit('正当な失効 A')
    r.set_rows([])
    V = r.commit('失効の記録の行を消した（違反）')
    res = r.history()
    vs = sorted({(v['code'], v['subject']) for v in res['violations'] if v['commit'] == V})
    check(('TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED) in vs and ('TRANSITION_REMOVED_UNRECORDED', 'P1') in vs, f'12:前提：違反の組（{vs}）')
    r.set_rows([r.row('P1', r.M)])
    F = r.commit('修復：A の行を戻す')
    r.incident('INC-0001', [(V, c, s) for c, s in vs], F)
    G = r.commit('違反の記録')
    res = r.history()
    check(res['status'] == 'pass' and len(res['covered']) >= 2, f'12:違反の記録があれば通り、覆った違反を並べる（{codes(res)} 覆った {len(res["covered"])}）')
    # 記録の行を消すと失敗
    r.set_rows([], T.INCIDENTS)
    r.commit('違反の記録を消した')
    res = r.history()
    check(res['status'] == 'fail' and 'TRANSITION_INCIDENT_LOG_CHANGED' in codes(res) + past(res), f'12:違反の記録の行を消すと失敗（{codes(res)}）')
    # 基準点の内容に戻して A を消した修復は失敗
    r.git('reset', '-q', '--hard', V)
    F2 = r.commit('修復のつもりで何もしない（A を戻さない）')
    r.incident('INC-0001', [(V, c, s) for c, s in vs], F2)
    r.commit('違反の記録')
    res = r.history()
    check(res['status'] == 'fail' and 'TRANSITION_INCIDENT_INVALID' in codes(res), f'12:A を消したままの修復は失敗（{codes(res)}）')
    check(A and G, '12:（前提）')
    return r, V, vs


def t13_incident_conditions(tmp):
    """違反の記録の条件1〜7のそれぞれを破る行"""
    r = setup(tmp)
    r.expire('P1')
    r.commit('A')
    r.set_rows([])
    V = r.commit('違反')
    vs = [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')]
    r.set_rows([r.row('P1', r.M)])
    F = r.commit('修復')
    base = r.head()

    def with_rows(label, rows_fn, want='TRANSITION_INCIDENT_INVALID'):
        r.git('reset', '-q', '--hard', base)
        rows_fn()
        r.commit('違反の記録')
        res = r.history()
        check(want in codes(res), f'13:{label} → {want}（{codes(res)}）')
    with_rows('存在しない違反', lambda: r.incident('INC-1', vs + [(V, 'TRANSITION_REGRANT', 'P2')], F))
    with_rows('修復のコミットが違反より前', lambda: r.incident('INC-1', vs, r.M))
    with_rows('同じ違反の組を2つの行に', lambda: (r.incident('INC-1', vs, F), r.incident('INC-2', vs[:1], F)))
    with_rows('incident_id の重複', lambda: (r.incident('INC-1', vs[:1], F), r.incident('INC-1', vs[1:], F)))
    with_rows('description が空', lambda: r.incident('INC-1', vs, F, description=''))
    with_rows('reviewed_by が空', lambda: r.incident('INC-1', vs, F, reviewed_by=''))

    def recur():
        r.incident('INC-1', vs, F)
        r.commit('記録')
        r.set_rows([])
        r.unmark('P2')
        r.add_row(r.row('P2', r.head(), 'withdrawn_by_choice'))   # 行を消して別の行を足す：LOG_CHANGED が再発
    with_rows('修復の後に同じ違反が再発', recur)
    with_rows('違反の組の一部しか書かない（REMOVED_UNRECORDED が残る）', lambda: r.incident('INC-1', vs[:1], F), 'TRANSITION_PAST_VIOLATION')


def t14_pre_anchor(tmp):
    r = setup(tmp, tag=False)
    r.git('checkout', '-q', '-b', 'old', r.base)     # 基準点より前から分かれた枝
    r.write('README.md', '枝の変更\n')
    old = r.commit('古い枝の変更')
    r.git('checkout', '-q', 'main')
    r.git('tag', '-a', T.ANCHOR, '-m', '基準点', r.M)
    r.merge('old', '古い枝をそのままマージ')
    res = r.history()
    check('TRANSITION_PRE_ANCHOR_BRANCH' in codes(res) + past(res), f'14:基準点より前に分かれた枝をそのままマージすると PRE_ANCHOR_BRANCH（{codes(res)}）')
    r.git('reset', '-q', '--hard', r.M)
    r.git('checkout', '-q', 'old')
    r.git('rebase', '-q', 'main')
    r.git('checkout', '-q', 'main')
    r.merge('old', 'rebase してからマージ')
    res = r.history()
    check(res['status'] == 'pass', f'14:rebase してから取り込むと通る（{codes(res)}）')
    check(old, '14:（前提）')


def t15_recovery_pr(tmp):
    """復旧の手順（5.1.4.4）：main から枝を作り、修復と記録を別のコミットにして、通常のマージで取り込む"""
    r = setup(tmp)
    r.expire('P1')
    r.commit('A')
    r.set_rows([])
    V = r.commit('保護を迂回した違反')
    r.git('checkout', '-q', '-b', 'fix')
    r.set_rows([r.row('P1', r.M)])
    F = r.commit('修復')
    r.incident('INC-0001', [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')], F)
    r.commit('違反の記録')
    r.git('checkout', '-q', 'main')
    r.merge('fix', 'プルリクエストのマージ')
    res = r.history()
    check(res['status'] == 'pass', f'15:復旧の手順どおりのマージで③が通る（保護の設定は変えない）（{codes(res)}）')


def t16_based_on(tmp):
    """B1〜B9"""
    # 作業用の枝だけのコミットを based_on に書き、squash で取り込む
    r = setup(tmp, 'squash')
    r.git('checkout', '-q', '-b', 'work')
    r.git('commit', '-q', '--allow-empty', '-m', '枝の作業')
    tip = r.head()
    r.expire('P1', based_on=tip)
    r.commit('失効')
    r.git('checkout', '-q', 'main')
    r.git('merge', '-q', '--squash', 'work')
    r.commit('squash')
    r.git('branch', '-q', '-D', 'work')
    r.git('reflog', 'expire', '--expire=now', '--all')
    r.git('gc', '-q', '--prune=now')
    res = r.history()
    check('TRANSITION_EXPIRY_INVALID' in codes(res), f'16:based_on に作業用の枝だけのコミットを書いて squash すると EXPIRY_INVALID（{codes(res)}）')
    # based_on が印の無効な時点（B5）
    r = setup(tmp, 'b5')
    r.edit('P1', lambda p: p['quality'].__setitem__('status', 'draft'))
    r.commit('P1 を下げた（違反：印が残る）')
    bad_at = r.head()
    r.unmark('P1')
    r.add_row(r.row('P1', bad_at, 'unpublished'))
    r.commit('失効（根拠は印の無効な時点）')
    res = r.history()
    msgs = ' '.join(v['msg'] for v in res['violations'])
    check('B5' in msgs, f'16:based_on の時点で印が有効でないと B5（{codes(res)}）')
    # based_on が introduced_by と同じ（B4）・基準点より前（B3）
    for label, which, mark in (('introduced_by と同じ', 'self', 'B4'), ('基準点より前', 'base', 'B3')):
        r = setup(tmp, f'b-{mark}')
        r.expire('P1', based_on=r.base if which == 'base' else '0' * 40)
        c = r.commit('失効')
        if which == 'self':
            rows = r.rows()
            rows[0]['based_on_commit'] = c       # 自分の id は書けないので、書いたコミットを作り直す（id が変わる）
            r.set_rows(rows)
            r.git('commit', '-q', '--amend', '-a', '--no-edit')
        res = r.history()
        msgs = ' '.join(v['msg'] for v in res['violations'])
        check('TRANSITION_EXPIRY_INVALID' in vcodes(res) and (mark in msgs or 'リポジトリに無い' in msgs), f'16:based_on が{label}は失敗（{mark}）')
    # B8：枝を作った後に main で対象の内容が変わり、古い based_on のまま失効を記録
    r = setup(tmp, 'b8')
    r.git('checkout', '-q', '-b', 'late')
    r.git('checkout', '-q', 'main')
    r.expire('P2', based_on=r.M)
    r.commit('main：P2 を失効（別の問題）')
    main2 = r.head()
    r.git('checkout', '-q', 'late')
    r.git('merge', '-q', 'main')
    r.expire('P3', based_on=r.M)
    r.commit('late：P3 を失効（根拠は M）')
    res = r.history()
    check(res['status'] == 'pass', f'16:比べる範囲で他の問題の行が足されても通る（B8）（{codes(res)}）')
    r.git('reset', '-q', '--hard', main2)
    r.edit('P3', lambda p: p['quality'].__setitem__('status', 'draft'))
    r.commit('main：P3 の公開状態が変わった（違反）')
    r.edit('P3', lambda p: p['quality'].__setitem__('status', 'published'))
    r.commit('main：戻した')
    r.expire('P3', based_on=r.M)
    r.commit('P3 を失効（根拠は古い M）')
    res = r.history()
    msgs = ' '.join(v['msg'] for v in res['violations'])
    check('B8' in msgs, f'16:based_on の後にその問題の値が変わっていると B8（{codes(res)}）')
    # based_on が introduced_by の親そのもの：範囲が空で通る
    r = setup(tmp, 'b8-empty')
    r.expire('P1')
    r.commit('親を根拠に')
    check(r.history()['status'] == 'pass', '16:based_on が introduced_by の親そのものなら通る')
    # B9：expired_version が based_on の時点の版と違う
    r = setup(tmp, 'b9')
    r.expire('P1')
    rows = r.rows()
    rows[0]['expired_version'] = '0' * 12
    r.set_rows(rows)
    r.commit('版の違う行')
    res = r.history()
    msgs = ' '.join(v['msg'] for v in res['violations'])
    check('B9' in msgs, f'16:expired_version がその時点の版と違うと B9（{codes(res)}）')


def t17_dates(tmp):
    """同じ履歴をコミットの日時を変えて作り直しても、結果が同じ"""
    def build(name, base):
        r = setup(tmp, name, date_base=base)
        r.expire('P1')
        r.commit('A')
        r.set_rows([])
        r.commit('違反')
        r.git('checkout', '-q', '-b', 'x')
        r.expire('P2')
        r.commit('枝')
        r.git('checkout', '-q', 'main')
        r.merge('x', 'm')
        res = r.history()
        return sorted((v['code'], v['subject']) for v in res['violations']), codes(res)
    a, b = build('d1', 1_800_000_000), build('d2', 1_700_000_000)
    check(a == b and a, f'17:日時を変えて作り直しても検査の結果が同じ（{b[1]}）')


def t18_restore_order(tmp):
    """窓の中で正当な失効 B が足された後の修復：P の後に B を保つと通り、B を消すか P の行の間に入れると失敗"""
    r = setup(tmp)
    r.expire('P1')
    r.commit('A')
    r.set_rows([])
    V = r.commit('違反：行を消す')
    r.expire('P2')
    r.commit('窓の中の正当な失効 B')
    vs = [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')]
    pre = r.head()
    for label, rows_fn, want in (('P の後に B を保つ', lambda rA, rB: [rA, rB], 'pass'),
                                 ('B を消す', lambda rA, rB: [rA], 'fail'),
                                 ('B を P の行の前に入れる', lambda rA, rB: [rB, rA], 'fail')):
        r.git('reset', '-q', '--hard', pre)
        rB = r.rows()[0]
        rA = r.row('P1', r.M)
        if label == 'B を消す':
            r.edit('P2', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev('P2')}))
        r.set_rows(rows_fn(rA, rB))
        F = r.commit('修復')
        r.incident('INC-1', vs, F)
        r.commit('記録')
        res = r.history()
        check(res['status'] == want, f'18:{label} → {want}（{codes(res)}）')


def t19_invalid_between(tmp):
    """P → 正当 A → 不正 B → 正当 C → 修復"""
    r = setup(tmp)
    r.expire('P1')
    r.commit('A')
    r.add_row(r.row('P2', r.head()))                 # 印を外さずに行だけ（不正）
    B = r.commit('B（不正）')
    r.expire('P3', 'withdrawn_by_choice', change=False)
    r.commit('C')
    pre = r.head()
    rows = r.rows()
    rA, rB, rC = rows

    def run(label, keep, trips, want):
        r.git('reset', '-q', '--hard', pre)
        r.set_rows(keep)
        F = r.commit('修復')
        r.incident('INC-1', trips, F)
        r.commit('記録')
        res = r.history()
        check(res['status'] == want, f'19:{label} → {want}（{codes(res)} {past(res)}）')
    bt = [(B, 'TRANSITION_EXPIRY_WITHOUT_REMOVAL', 'P2')]
    run('B を書いて除く', [rA, rC], bt, 'pass')
    run('B を書かずに除く', [rA, rC], [], 'fail') if False else None
    r.git('reset', '-q', '--hard', pre)
    r.set_rows([rA, rC])
    r.commit('記録なしで B を除いた')
    check(r.history()['status'] == 'fail', '19:B を書かずに除くと失敗')
    run('A を除く', [rC], bt, 'fail')
    run('C を除く', [rA], bt, 'fail')
    run('正当な A を違反の記録に書いて除く', [rC], bt + [(r.git('rev-list', '-n', '1', '--grep', '^A$', 'HEAD'), 'TRANSITION_EXPIRY_WITHOUT_REMOVAL', 'P1')], 'fail')


def t20_window(tmp):
    """窓の外や別の対象の違反は覆われない。V から分かれ、F に取り込まれなかった枝は窓に入らない"""
    r = setup(tmp)
    r.expire('P1')
    r.commit('A')
    r.set_rows([])
    V = r.commit('違反')
    r.git('checkout', '-q', '-b', 'side')
    r.git('commit', '-q', '--allow-empty', '-m', 'V から分かれた枝（壊れた状態を引き継ぐ）')
    r.git('checkout', '-q', 'main')
    r.set_rows([r.row('P1', r.M)])
    F = r.commit('修復')
    vs = [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')]
    r.incident('INC-1', vs, F)
    r.commit('記録')
    check(r.history()['status'] == 'pass', '20:前提：修復と記録で通る')
    r.merge('side', 'V から分かれた枝をマージ')
    res = r.history()
    check(res['status'] == 'fail', f'20:F に取り込まれなかった枝のコミットは窓に入らず、別の記録が無ければ失敗（{codes(res)} {past(res)}）')


def t21_two_adders(tmp):
    """2つの枝が同じ行を足し、片方は正当・片方は不正（印を外していない）"""
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'bad')
    r.edit('P1', lambda p: p['statement'].__setitem__('tex', p['statement']['tex'] + '（直した）'))
    r.add_row(r.row('P1', r.M))                     # 内容は変えたが、印を外していない（不正）
    r.unmark('P1')
    r.commit('印を外した')                            # → 行の追加は前のコミットにしたいので作り直す
    r.git('reset', '-q', '--hard', r.M)
    r.edit('P1', lambda p: p['statement'].__setitem__('tex', p['statement']['tex'] + '（直した）'))
    r.add_row(r.row('P1', r.M))
    bad = r.commit('不正：印を外さずに行')
    r.unmark('P1')
    r.commit('後で印を外す')
    r.git('checkout', '-q', 'main')
    r.expire('P1', based_on=r.M)
    good = r.commit('正当')
    r.merge('bad', '同じ行のマージ')
    pre = r.head()
    res = r.history()
    check(res['status'] == 'fail' and any(v['commit'] == bad for v in res['violations']),
          f'21:2つ目の追加元だけが不正な場合も検出する（{codes(res)}）')
    check(len(r.rows()) == 1, '21:行は1行だけ残る')
    trips = sorted({(v['commit'], v['code'], v['subject']) for v in res['violations'] if v['commit'] == bad})
    r.git('commit', '-q', '--allow-empty', '-m', '修復（行は正当な追加元があるので残す）')
    F = r.head()
    r.incident('INC-1', trips, F)
    r.commit('記録')
    res = r.history()
    check(res['status'] == 'pass', f'21:不正な側を違反の記録に書けば通る（{codes(res)} {past(res)}）')
    check(good and pre, '21:（前提）')


def t22_both_valid_conflict(tmp):
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'b')
    r.expire('P1', 'unpublished', based_on=r.M)
    r.commit('b：P1 を下げて失効')
    r.git('checkout', '-q', 'main')
    r.expire('P1', based_on=r.M)
    r.commit('main：P1 を直して失効')
    main1 = r.head()
    r.merge('b', commit=False)
    r.edit('P1', lambda p: p['quality'].__setitem__('status', 'published'))
    kept, sup = r.row('P1', r.M), None
    r.set_rows([kept])
    V = r.commit('両方が正当な競合を第一親で解いたマージ（保護を迂回）')
    res = r.history()
    check('TRANSITION_MERGE_CONFLICT' in vcodes(res), f'22:両方が正当な競合のマージは MERGE_CONFLICT（{vcodes(res)}）')
    r.git('checkout', '-q', '-f', 'b')
    sup = r.rows()[0]
    r.git('checkout', '-q', '-f', 'main')
    trips = sorted({(v['commit'], v['code'], v['subject']) for v in res['violations'] if v['commit'] == V})
    F = r.commit('修復（E は kept の行）')
    pre = r.head()

    def run(label, res_fn, approvals, want):
        r.git('reset', '-q', '--hard', pre)
        reso = {'merge_commit': V, 'id': 'P1', 'kept': T.dumps(kept), 'superseded': T.dumps(sup), 'reason': '内容の修正を優先',
                'decided_by': 'alice', 'approved_by': 'bob', 'approved_at': '2027-01-12'}
        res_fn(reso)
        r.incident('INC-1', trips, F, resolution=reso)
        r.commit('違反の記録（resolution）')
        out = r.history(approvals)
        check(out['status'] == want, f'22:{label} → {want}（{codes(out)}）')
        return out
    ok_api = lambda c: [{'pr': 7, 'approvers': ['bob']}]  # noqa: E731
    run('R1〜R6 を満たす resolution', lambda x: None, ok_api, 'pass')
    check(r.rows(T.INCIDENTS)[0]['resolution']['superseded'] == T.dumps(sup), '22:superseded のテキストが違反の記録に残る')
    run('競合していない行を superseded に', lambda x: x.__setitem__('superseded', T.dumps(r.row('P2', r.M))), ok_api, 'fail')
    run('decided_by と approved_by が同じ', lambda x: x.__setitem__('decided_by', 'bob'), ok_api, 'fail')
    run('承認の無いプルリクエスト', lambda x: None, lambda c: [{'pr': 7, 'approvers': []}], 'fail')
    run('API で承認を取得できない', lambda x: None, lambda c: None, 'fail')
    run('理由が空', lambda x: x.__setitem__('reason', ''), ok_api, 'fail')
    run('merge_commit が違う', lambda x: x.__setitem__('merge_commit', main1), ok_api, 'fail')
    # 親の順を入れ替えても失敗する
    r.git('reset', '-q', '--hard', 'b')
    r.merge(main1, commit=False)
    r.set_rows([sup])
    r.commit('親の順を入れ替えたマージ')
    check('TRANSITION_MERGE_CONFLICT' in vcodes(r.history()), '22:親の順を入れ替えても MERGE_CONFLICT')
    # 通常の経路：後の枝を rebase して行を取り除くと通る
    r.git('checkout', '-q', '-f', 'main')
    r.git('reset', '-q', '--hard', main1)
    r.git('checkout', '-q', '-b', 'b2', r.M)
    r.write('README.md', 'b2 の別の変更\n')
    r.commit('b2：関係のない変更')
    r.git('checkout', '-q', 'main')
    r.merge('b2', 'rebase した後の取り込み')
    res = r.history()
    check(res['status'] == 'pass' and [x['id'] for x in r.rows()] == ['P1'], f'22:rebase して行を取り除いてから取り込むと通る（{codes(res)}）')


def t23_one_invalid_conflict(tmp):
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'b')
    r.add_row(r.row('P1', r.M, 'withdrawn_by_choice'))     # 印を外さずに行だけ（不正）
    bad = r.commit('b：不正な行')
    r.git('checkout', '-q', 'main')
    r.expire('P1', based_on=r.M)
    r.commit('main：正当')
    r.merge('b', commit=False)
    good_row = r.row('P1', r.M)
    r.set_rows([good_row])
    r.unmark('P1')
    V = r.commit('片方が不正な競合のマージ')
    res = r.history()
    check('TRANSITION_MERGE_CONFLICT' in vcodes(res) and any(v['commit'] == bad for v in res['violations']),
          f'23:MERGE_CONFLICT と不正な追加元の違反の両方を報告（{vcodes(res)}）')
    trips = sorted({(v['commit'], v['code'], v['subject']) for v in res['violations'] if v['commit'] in (V, bad)})
    F = r.commit('修復')
    pre = r.head()
    r.incident('INC-1', trips, F)
    r.commit('記録（resolution 無し）')
    res = r.history()
    check(res['status'] == 'pass', f'23:2つの組を違反の記録に書けば resolution 無しで通る（{codes(res)} {past(res)}）')
    r.git('reset', '-q', '--hard', pre)
    bad_row = T.dumps(r.row('P1', r.M, 'withdrawn_by_choice'))
    r.incident('INC-1', trips, F, resolution={'merge_commit': V, 'id': 'P1', 'kept': T.dumps(good_row), 'superseded': bad_row,
                                              'reason': 'x', 'decided_by': 'alice', 'approved_by': 'bob', 'approved_at': '2027-01-12'})
    r.commit('記録（resolution あり）')
    res = r.history(lambda c: [{'pr': 1, 'approvers': ['bob']}])
    check(res['status'] == 'fail', f'23:片方が不正なのに resolution を書くと失敗（R3）（{codes(res)}）')


def t24_rebase_recheck(tmp):
    """rebase の後のコミットを最初から検査する：rebase の前に通っていた行が、rebase で取り込んだ変更のために B8 で失敗する"""
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'topic')
    r.expire('P1', based_on=r.M)
    r.commit('topic：P1 を失効（根拠 M）')
    check(r.history()['status'] == 'pass', '24:前提：rebase の前は通る')
    r.git('checkout', '-q', 'main')
    r.edit('P1', lambda p: p['quality'].__setitem__('status', 'hidden'))
    r.commit('main：P1 の公開状態を一時的に変えた')
    r.edit('P1', lambda p: p['quality'].__setitem__('status', 'published'))
    r.commit('main：戻した')
    # rebase：topic の変更を main の先端の上に作り直す（行は同じ。based_on は M のまま）
    r.git('checkout', '-q', '-b', 'topic-rebased')
    r.expire('P1', based_on=r.M)
    c = r.commit('topic（rebase の後）')
    res = r.history()
    msgs = ' '.join(v['msg'] for v in res['violations'] if v['commit'] == c)
    check(res['status'] == 'fail' and 'B8' in msgs, f'24:rebase の後のコミットは最初から検査され、B8 で失敗する（{msgs[:80]}）')


def t25_run_all_and_build(tmp):
    """3層をまとめた実行と、build の L0（①）"""
    r = setup(tmp)
    out = T.run_all(r.dir, ci=True, approvals=lambda c: [])
    check(out['ok'], f'25:移行の直後は3層とも通る（{out["state"]} {out["change"]} {out["history"]["status"]}）')
    r.unmark('P1')
    out = T.run_all(r.dir, ci=True, approvals=lambda c: [])
    check(not out['ok'] and any(x['code'] == 'TRANSITION_REMOVED_UNRECORDED' for x in out['state']), '25:作業ツリーの①の違反で不合格')
    rr = R(tmp, 'pre')
    rr.set_probs([prob('P1')])
    rr.commit('移行の前')
    out = T.run_all(rr.dir, ci=True, approvals=lambda c: [])
    check(out['ok'] and out['history']['status'] == 'not_started', '25:移行の前は通る（not_started）')
    # ②：作業ツリーで初めて台帳を作る（移行の道具の出力）
    rr2 = setup(tmp, 'init-wt', tag=False)
    rr2.git('reset', '-q', '--soft', rr2.base)   # 移行のコミットを取り消し、作業ツリーに移行の結果を残す
    rr2.git('tag', '-d', T.ANCHOR, check=False)
    out = T.run_all(rr2.dir, approvals=lambda c: [])
    check(out['change'] == [] and out['state'] == [], f'25:作業ツリーでの初回作成は②を通る（{out["change"]}）')
    # コミットした後（タグを付ける前）の CI：② が初回作成として通れば、③ は「初回作成」として通す
    rr2.commit('1-B 移行')
    out = T.run_all(rr2.dir, base=rr2.base, ci=True, approvals=lambda c: [], worktree=False)
    check(out['ok'] and out['history']['status'] == 'initial', f'25:タグを付ける前の初回作成のコミットは CI を通る（{out["history"]["status"]}）')
    rr2.edit('P2', lambda p: p['statement'].__setitem__('tex', '混ぜた変更'))
    rr2.git('commit', '-q', '-a', '--amend', '--no-edit')
    out = T.run_all(rr2.dir, base=rr2.base, ci=True, approvals=lambda c: [], worktree=False)
    check(not out['ok'], '25:内容の変更を混ぜた初回作成のコミットは CI で失敗する')



def t27_side_branch_d(tmp):
    """「P → A → B（違反）→ C（修復）」と「P → D（正当）」を後でマージ"""
    r = setup(tmp)
    r.git('checkout', '-q', '-b', 'd')
    r.expire('P2', based_on=r.M)
    D = r.commit('D（正当）')
    r.git('checkout', '-q', 'main')
    r.expire('P1', based_on=r.M)
    r.commit('A')
    r.set_rows([])
    V = r.commit('B（違反）')
    r.set_rows([r.row('P1', r.M)])
    F = r.commit('C（修復）')
    vs = [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')]
    pre = r.head()
    r.incident('INC-1', vs, F)
    r.commit('記録')
    r.merge('d', 'D をマージ')
    res = r.history()
    check(res['status'] == 'pass' and not any(x['commit'] == D for x in res['covered']), f'27:D は窓に入らず、通常の規則で通る（{codes(res)}）')
    r.git('reset', '-q', '--hard', pre)
    r.incident('INC-1', vs + [(D, 'TRANSITION_EXPIRY_WITHOUT_REMOVAL', 'P2')], F)
    r.commit('記録（D を含めようとする）')
    r.merge('d', 'D をマージ')
    check('TRANSITION_INCIDENT_INVALID' in codes(r.history()), '27:D を違反の記録の窓に含めようとする行は失敗')


def t28_window_two_branches(tmp):
    """窓の中で2つの枝から正当な行が足されマージされた後の修復で、E の並びが一意に決まる"""
    r = setup(tmp)
    r.expire('P1', based_on=r.M)
    r.commit('A')
    rA = r.rows()[0]
    r.set_rows([])
    V = r.commit('違反')
    r.git('checkout', '-q', '-b', 'x')
    r.expire('P2')
    r.commit('x：P2')
    r.git('checkout', '-q', '-b', 'y', V)
    r.expire('P3')
    r.commit('y：P3')
    r.git('checkout', '-q', 'main')
    r.merge('x', 'x をマージ')
    r.merge('y', 'y をマージ')
    pre = r.head()
    rows = r.rows()
    check([x['id'] for x in rows] == ['P2', 'P3'], '28:前提：窓の中のマージは決まった並び')
    vs = [(V, 'TRANSITION_EXPIRY_LOG_CHANGED', T.EXPIRED), (V, 'TRANSITION_REMOVED_UNRECORDED', 'P1')]
    for label, order, want in (('P の後に x・y の並び', [rA] + rows, 'pass'), ('x・y を入れ替える', [rA] + rows[::-1], 'fail')):
        r.git('reset', '-q', '--hard', pre)
        r.set_rows(order)
        F = r.commit('修復')
        r.incident('INC-1', vs, F)
        r.commit('記録')
        res = r.history()
        check(res['status'] == want, f'28:{label} → {want}（{codes(res)}）')


def t29_merge_V(tmp):
    """V がマージのコミットのとき、P は親の順で1通りに決まる。親が同じ対象で違反していれば V を書いても失敗"""
    for name, swap in (('order1', False), ('order2', True)):
        r = setup(tmp, name)
        r.git('checkout', '-q', '-b', 'b')
        r.expire('P2', based_on=r.M)
        r.commit('b：P2')
        r.git('checkout', '-q', 'main')
        r.expire('P1', based_on=r.M)
        r.commit('main：P1')
        if swap:
            r.git('checkout', '-q', 'b')
            r.merge('main', commit=False)
        else:
            r.merge('b', commit=False)
        first = r.rows()
        r.set_rows(first[:1])                     # マージで行を1つ落とす（違反）
        r.edit(first[1]['id'], lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev(first[1]['id'])}))
        V = r.commit('行を落としたマージ（違反）')
        res = r.history()
        trips = sorted({(v['commit'], v['code'], v['subject']) for v in res['violations'] if v['commit'] == V})
        r.unmark(first[1]['id'])
        r.set_rows([r.row('P1', r.M), r.row('P2', r.M)])   # 並び：P1・P2
        F = r.commit('修復')
        r.incident('INC-1', trips, F)
        r.commit('記録')
        res = r.history()
        want = 'fail' if swap else 'pass'           # 親の順が b・main なら P の並びは P2・P1
        check(res['status'] == want, f'29:親の順 {"b・main" if swap else "main・b"} で修復の並び P1・P2 → {want}（{codes(res)}）')
    r = setup(tmp, 'parent-bad')
    r.git('checkout', '-q', '-b', 'b')
    r.expire('P2', based_on=r.M)
    r.commit('b：P2')
    r.set_rows([])
    X1 = r.commit('b：行を消す（最初の違反）')
    r.git('checkout', '-q', 'main')
    r.expire('P1', based_on=r.M)
    r.commit('main：P1')
    V = r.merge('b', 'マージ')
    res = r.history()
    tripsV = sorted({(v['commit'], v['code'], v['subject']) for v in res['violations'] if v['commit'] == V and v['subject'] == T.EXPIRED})
    r.set_rows([r.row('P1', r.M), r.row('P2', r.M)])
    F = r.commit('修復')
    r.incident('INC-1', tripsV + [(V, 'TRANSITION_REMOVED_UNRECORDED', 'P2')], F)
    r.commit('記録（最初の違反 X1 でなく V を書いた）')
    res = r.history()
    check('TRANSITION_INCIDENT_INVALID' in codes(res), f'29:V の親が同じ対象で違反していれば、V を書いても失敗（{codes(res)}）')
    check(X1, '29:（前提）')


def t30_b8_row(tmp):
    """B8：その問題の失効の記録の行（テキスト全体）を比べる"""
    r = setup(tmp)
    r.expire('P1')
    S1 = r.state()
    rows = r.rows()
    rows[0]['expired_at'] = '2027-02-02'
    r.set_rows(rows)
    S2 = r.state()
    check(S1.four('P1')[:3] == S2.four('P1')[:3] and S1.four('P1') != S2.four('P1'), '30:expired_at だけの書き換えも4つ目の値が変わる')
    rows[0]['reason'] = 'withdrawn_by_choice'
    r.set_rows(rows)
    check(r.state().four('P1') != S1.four('P1'), '30:reason だけの書き換えも4つ目の値が変わる')
    r.set_rows([])
    r.edit('P1', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev('P1')}))
    r.edit('P1', lambda p: p['statement'].__setitem__('tex', 'P1 の問題文'))
    check(r.state().four('P1') == T.State(r.dir and T.FsTree(r.dir)).four('P1'), '30:（前提）')
    # 履歴：根拠 M の後に、その問題の行が足されて書き換えられ、消された → B8
    r.git('checkout', '-q', '-f', r.M)
    r.git('checkout', '-q', '-B', 'main')
    r.expire('P1', based_on=r.M)
    r.commit('P1 を失効')
    rows = r.rows()
    rows[0]['expired_at'] = '2027-02-02'
    r.set_rows(rows)
    r.commit('行の expired_at だけを書き換えた（違反）')
    r.set_rows([])
    r.edit('P1', lambda p: p['quality'].__setitem__('transition', {'migration': MIG, 'rev': r.ledger_rev('P1')}))
    r.edit('P1', lambda p: p['statement'].__setitem__('tex', 'P1 の問題文'))
    r.commit('行を消し、印と内容を戻した（違反）')
    r.expire('P1', based_on=r.M)
    c = r.commit('根拠 M のまま、もう一度失効')
    res = r.history()
    msgs = ' '.join(v['msg'] for v in res['violations'] if v['commit'] == c)
    check('B8' in msgs, f'30:根拠の後にその問題の行が変わっていれば B8（{msgs[:60]}）')


# ================================================================== 5.1.8節との対応
COVER = {
    '台帳の `entries` が、比べる元で `published` の問題と完全に一致する': 't01',
    '台帳の `rev` と印の `rev` が、移行の後の内容から計算した版と一致する': 't01',
    '移行の前に `published` でなかった問題・図鑑の項目に印が無い': 't01',
    '失効の記録が空の一覧として作られる': 't01',
    '移行の後で、印のある問題の検証状態がすべて「未検証」': 't01',
    '5.1.6節の各符号について': 't03・t04・t05・t10・t11・t12・t13・t14・t09',
    'CI を通らずに入った違反のコミットの後に': 't06',
    '枝で違反し、その枝をマージした履歴': 't07',
    'マージで失効の記録の行を落とす・足す': 't08',
    '基準点のタグの欠落・軽量タグ・候補が2つ・指す先の違い・台帳が消えて再び現れる履歴': 't10',
    '浅い取得で③が': 't11',
    '違反の記録（5.1.4.4）がある場合だけ③が通り': 't12',
    '違反の記録の条件1〜7のそれぞれを破る行': 't13',
    '基準点より前に分かれた枝をそのままマージした履歴で': 't14',
    '復旧の手順（5.1.4.4）どおりにプルリクエストを作ると': 't15',
    '`based_on_commit` に作業用の枝だけにあるコミットを書き': 't16',
    'B1〜B9 のそれぞれを破る行': 't16',
    'マージの両方の親に、同じ `id` で正規形のテキストが1バイトも同じ行がある': 't08',
    'マージの両方の親に、同じ `id` で空白だけ・`expired_at` だけ・`reason` だけが違う行がある': 't09',
    'マージの行の並びが決まった並び': 't08',
    '同じ履歴を、コミットの日時を変えて作り直しても': 't17',
    'B8：枝を作った後に main で対象の内容が変わり': 't16',
    'B9：`expired_version` を': 't16',
    '「基準点 → 正当な失効 A → 失効の記録の行の削除 → 修復＋違反の記録」の履歴で': 't12',
    '窓の中で正当な失効 B が足された後に修復した履歴で': 't18',
    '「P → 正当 A → 不正 B → 正当 C → 修復」で': 't19',
    '窓の中で2つの枝から正当な行が足されマージされた後の修復で': 't28',
    '2つの枝が同じ行を足し、片方は正当・片方は不正': 't21',
    '「P → A → B（違反）→ C（修復）」と「P → D（正当）」を後でマージ': 't27',
    '1つの行に2つの違反の組を書いた場合と、違反の窓が重なる2つの行を書いた場合': 't12・t13',
    '追加元が2つある行で、2つ目の追加元だけが不正な場合も検出する': 't21',
    'V がマージのコミットのとき、P が親の順で1通りに決まる': 't29',
    '両方の追加元が正当な競合：': 't22',
    '片方の追加元が不正な競合：': 't23',
    '同じ `id` の違う行が、両方の親で継承されている': 't09・t22',
    '両方が正当な競合が main に入った場合：': 't22',
    'rebase の後のコミットを最初から検査する': 't24',
    'マージに、どの親にも無い行が現れると': 't08',
    'V から分かれ、F に取り込まれなかった枝のコミットは窓に入らず': 't20',
    'B8：比べる範囲の中で、その問題の失効の記録の行の `expired_at` や `reason` だけが書き換えられても失敗する': 't30',
    'B8：比べる範囲の中で他の問題の行が失効の記録に足されても通る': 't16',
    '窓の外や別の対象の違反は、違反の記録の行で覆われない': 't13・t20',
}


def t26_cover():
    spec = (ROOT / 'docs' / 'improvement' / 'quality-standards.md').read_text(encoding='utf-8')
    sec = spec[spec.index('#### 5.1.8 移行のテスト'):spec.index('## 6.')]
    rows = [ln.strip()[2:] for ln in sec.splitlines() if ln.strip().startswith('- ') and not ln.strip().startswith('- ②③')]
    for row in rows:
        hit = [k for k in COVER if row.startswith(k)]
        check(len(hit) == 1, f'26:5.1.8節の行「{row[:40]}…」に対応がある')
    manual = [k for k, v in COVER.items() if v == 'manual']
    print(f'  5.1.8節の行 {len(rows)}・自動のテストで確かめた行 {len(rows) - len(manual)}・まだ自動化していない行 {len(manual)}')
    for k in manual:
        print(f'    まだ自動化していない：{k[:60]}')


TESTS = [t01_migration, t02_migration_stops, t03_state_codes, t04_operations, t05_initial, t06_history_basic, t07_branch_violation,
         t08_merge_rows, t09_conflicts, t10_anchor, t11_shallow, t12_incident, t13_incident_conditions, t14_pre_anchor, t15_recovery_pr,
         t16_based_on, t17_dates, t18_restore_order, t19_invalid_between, t20_window, t21_two_adders, t22_both_valid_conflict,
         t23_one_invalid_conflict, t24_rebase_recheck, t25_run_all_and_build, t27_side_branch_d, t28_window_two_branches,
         t29_merge_V, t30_b8_row]

if __name__ == '__main__':
    only = sys.argv[1:]
    with tempfile.TemporaryDirectory() as tmp:
        for t in TESTS:
            if only and not any(t.__name__.startswith(o) for o in only):
                continue
            try:
                t(Path(tmp) / t.__name__)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                failed.append(f'{t.__name__}: {type(e).__name__}: {e}')
                print('FAIL', t.__name__, type(e).__name__, e)
    if not only:
        t26_cover()
    print(f'transition.test: {len(TESTS)} 項目・{passed} 件 OK' + (f'、{len(failed)} 件失敗' if failed else ''))
    sys.exit(1 if failed else 0)
