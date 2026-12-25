#!/usr/bin/env python3
"""移行の経過措置の検査（CARTESIA Phase 1-B0。docs/improvement/quality-standards.md 第2.4版 5.1節）

    python3 tools/transition.py                 ① 今の状態（作業ツリー）と ② HEAD との差と ③ 基準点からの全履歴を検査する
    python3 tools/transition.py --base REF      ② の比べる元を REF にする（プルリクエストでは分岐点、push では push の前）
    python3 tools/transition.py --ci            CI 用：③ が実行できない（not_run）ことも失敗にする
    python3 tools/transition.py --json          結果を JSON で出す

3層（5.1.4節）：
    ① 今の状態        台帳・印・失効の記録・問題の版の整合（T3〜T8）
    ② 変更の前後      比べる元と今の状態の差（T1・T2・T8・印が増えていない。台帳の初回作成は 5.1.5節）
    ③ 履歴と基準点    注釈つきのタグ transition-anchor と、基準点から HEAD までの全コミット（マージの全ての親を含む。T1〜T11）
                      違反の記録（content/quality/transition-incidents.json。5.1.4.4）で修復が証明された違反だけを除く

台帳がどこにも無く（履歴にも一度も現れず）、基準点のタグも無いときは「移行の前」として何も検査しない。
符号は 5.1.6節の20個。どれか1つでもあれば終了コード 1。
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import quality as Q  # noqa: E402

LEDGER = 'content/quality/transition-ledger.json'
EXPIRED = 'content/quality/transition-expired.json'
INCIDENTS = 'content/quality/transition-incidents.json'
ANCHOR = 'transition-anchor'
LEDGER_SCHEMA = 'cartesia.transition-ledger/1'
EXPIRED_SCHEMA = 'cartesia.transition-expired/1'
INCIDENTS_SCHEMA = 'cartesia.transition-incidents/1'
RULE_FILES = (LEDGER, EXPIRED, INCIDENTS)
REASONS = ('content_changed', 'unpublished', 'deleted', 'withdrawn_by_choice')
EXPIRED_KEYS = ('id', 'expired_at', 'reason', 'expired_version', 'based_on_commit')
INCIDENT_KEYS = ('incident_id', 'violations', 'description', 'fixed_by_commit', 'resolution', 'reviewed_by', 'reviewed_at')
VIOLATION_KEYS = ('commit', 'code', 'subject')
RESOLUTION_KEYS = ('merge_commit', 'id', 'kept', 'superseded', 'reason', 'decided_by', 'approved_by', 'approved_at')
CODES = ('TRANSITION_NOT_GRANTED', 'TRANSITION_MISMATCH', 'TRANSITION_EXPIRED', 'TRANSITION_REGRANT',
         'TRANSITION_REMOVED_UNRECORDED', 'TRANSITION_WRONG_KIND', 'TRANSITION_EXPIRY_WITHOUT_REMOVAL',
         'TRANSITION_EXPIRY_DUPLICATE', 'TRANSITION_EXPIRY_INVALID', 'TRANSITION_EXPIRY_LOG_CHANGED',
         'TRANSITION_LEDGER_CHANGED', 'TRANSITION_LEDGER_INVALID', 'TRANSITION_ANCHOR_MISSING', 'TRANSITION_ANCHOR_INVALID',
         'TRANSITION_HISTORY_INCOMPLETE', 'TRANSITION_MERGE_CONFLICT', 'TRANSITION_PRE_ANCHOR_BRANCH',
         'TRANSITION_PAST_VIOLATION', 'TRANSITION_INCIDENT_INVALID', 'TRANSITION_INCIDENT_LOG_CHANGED')
DATE = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
SHA = re.compile(r'^[0-9a-f]{40}$')
REV = re.compile(r'^[0-9a-f]{12}$')
GH_LOGIN = re.compile(r'^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$')


def issue(code, subject, msg, stage='state', about=None):
    """stage：'state'（そのコミットの状態）・'diff'（親との差）。about：違反がどのファイルの規則か（修復の判定に使う）"""
    assert code in CODES, code
    return {'code': code, 'subject': subject, 'msg': msg, 'stage': stage, 'about': about}


def dumps(x):
    return json.dumps(x, ensure_ascii=False)


# ------------------------------------------------------------------ 書き方（正規形。5.1.2節 (c)）
def canon_log(schema, migration, rows):
    """失効の記録・違反の記録の正規形。各行は1行のテキスト（キーは決まった順、区切りは ', ' と ': '、UTF-8、行末 LF）"""
    head = '{\n "schema": ' + dumps(schema) + ',\n "migration": ' + dumps(migration) + ',\n "entries": ['
    if not rows:
        return head + ']\n}\n'
    return head + '\n' + ',\n'.join('  ' + dumps(r) for r in rows) + '\n ]\n}\n'


def canon_ledger(ledger):
    return json.dumps(ledger, ensure_ascii=False, indent=1) + '\n'


# ------------------------------------------------------------------ ファイルを読む（作業ツリー・コミット）
class FsTree:
    """作業ツリー（または任意のディレクトリ）"""

    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.key = ('fs', str(self.root))

    def read(self, rel):
        p = self.root / rel
        return p.read_bytes() if p.is_file() else None

    def files(self, reldir):
        d = self.root / reldir
        return sorted(f'{reldir}/{p.name}' for p in d.glob('*.json')) if d.is_dir() else []

    def sha(self, rel):
        return None


class GitError(Exception):
    pass


class Repo:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self._cat = None
        self._blobs = {}
        self._trees = {}
        self._anc = {}

    def git(self, *args, check=True):
        r = subprocess.run(['git', '-C', str(self.root), *args], capture_output=True, text=True)
        if check and r.returncode:
            raise GitError(f'git {" ".join(args)}: {r.stderr.strip()}')
        return r

    def ok(self):
        return self.git('rev-parse', '--git-dir', check=False).returncode == 0

    def resolve(self, ref):
        r = self.git('rev-parse', '--verify', '--quiet', f'{ref}^{{commit}}', check=False)
        return r.stdout.strip() if r.returncode == 0 else None

    def exists(self, sha):
        return bool(SHA.match(sha or '')) and self.resolve(sha) == sha

    def blob(self, sha):
        if sha not in self._blobs:
            if self._cat is None:
                self._cat = subprocess.Popen(['git', '-C', str(self.root), 'cat-file', '--batch'],
                                             stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self._cat.stdin.write((sha + '\n').encode())
            self._cat.stdin.flush()
            head = self._cat.stdout.readline().split()
            if len(head) < 3 or head[1] == b'missing':
                raise GitError(f'オブジェクトが読めない：{sha}')
            n = int(head[2])
            data = self._cat.stdout.read(n)
            self._cat.stdout.read(1)
            self._blobs[sha] = data
        return self._blobs[sha]

    def tree(self, commit):
        """コミットの content/ の下のファイル → blob の sha"""
        if commit not in self._trees:
            r = self.git('ls-tree', '-r', '-z', commit, '--', 'content/problems', 'content/atlas', 'content/quality',
                         'content/techniques.json', check=False)
            if r.returncode:
                raise GitError(f'コミットが読めない：{commit}')
            out = {}
            for ent in r.stdout.split('\0'):
                if not ent:
                    continue
                meta, path = ent.split('\t', 1)
                _, typ, sha = meta.split()
                if typ == 'blob':
                    out[path] = sha
            self._trees[commit] = out
        return self._trees[commit]

    def at(self, commit):
        return GitTree(self, commit)

    def is_anc(self, a, b):
        """a が b の祖先か、b そのもの"""
        if a == b:
            return True
        k = (a, b)
        if k not in self._anc:
            self._anc[k] = self.git('merge-base', '--is-ancestor', a, b, check=False).returncode == 0
        return self._anc[k]

    def parents(self, commit):
        return self.git('rev-list', '--parents', '-n', '1', commit).stdout.split()[1:]

    def rev_list(self, *args):
        return [x for x in self.git('rev-list', *args).stdout.split() if x]

    def close(self):
        if self._cat:
            self._cat.stdin.close()
            self._cat.wait()
            self._cat = None


class GitTree:
    def __init__(self, repo, commit):
        self.repo, self.commit = repo, commit
        self.key = ('git', commit)

    def read(self, rel):
        sha = self.repo.tree(self.commit).get(rel)
        return self.repo.blob(sha) if sha else None

    def files(self, reldir):
        return sorted(p for p in self.repo.tree(self.commit) if p.startswith(reldir + '/') and p.endswith('.json')
                      and '/' not in p[len(reldir) + 1:])

    def sha(self, rel):
        return self.repo.tree(self.commit).get(rel)


# ------------------------------------------------------------------ 状態（1つのコミット・作業ツリーの、経過措置に関わる値）
_problem_cache = {}


def _problems_of(blob_bytes, key):
    """問題のファイル1つ → {id: (版, 公開状態, 印)}。blob の sha で覚える"""
    if key is not None and key in _problem_cache:
        return _problem_cache[key]
    out = {}
    for p in json.loads(blob_bytes.decode('utf-8')):
        q = p.get('quality') or {}
        out[p.get('id')] = (Q.compute_rev(p, 'problem'), q.get('status'), q.get('transition'))
    if key is not None:
        _problem_cache[key] = out
    return out


class State:
    def __init__(self, tree):
        self.tree = tree
        self.errors = []
        self.problems = {}
        for f in tree.files('content/problems'):
            try:
                for pid, v in _problems_of(tree.read(f), tree.sha(f)).items():
                    self.problems[pid] = v
            except (ValueError, Q.QualityError) as e:
                self.errors.append(f'{f} が読めない：{e}')
        self.wrong_kind = []          # 問題以外の印（T7）
        for f in tree.files('content/atlas'):
            try:
                for it in json.loads(tree.read(f).decode('utf-8')).get('items', []):
                    if 'transition' in it or 'transition' in (it.get('review') or {}):
                        self.wrong_kind.append(it.get('id'))
            except ValueError as e:
                self.errors.append(f'{f} が読めない：{e}')
        tb = tree.read('content/techniques.json')
        if tb:
            try:
                for t in json.loads(tb.decode('utf-8')).get('techniques', []):
                    if 'transition' in t or 'transition' in (t.get('review') or {}):
                        self.wrong_kind.append(t.get('id'))
            except ValueError as e:
                self.errors.append(f'content/techniques.json が読めない：{e}')
        self.ledger_bytes = tree.read(LEDGER)
        self.ledger, self.ledger_err = None, None
        if self.ledger_bytes is not None:
            self.ledger, self.ledger_err = parse_ledger(self.ledger_bytes)
        self.ledger_map = {e['id']: e['rev'] for e in self.ledger['entries']} if self.ledger else {}
        self.expired_bytes = tree.read(EXPIRED)
        self.expired = parse_log(self.expired_bytes, EXPIRED_SCHEMA) if self.expired_bytes is not None else None
        self.incidents_bytes = tree.read(INCIDENTS)
        self.incidents = parse_log(self.incidents_bytes, INCIDENTS_SCHEMA) if self.incidents_bytes is not None else None

    def rows(self):
        return self.expired['rows'] if self.expired else []

    def texts(self):
        return [dumps(r) for r in self.rows()]

    def inc_texts(self):
        return [dumps(r) for r in self.incidents['rows']] if self.incidents else []

    def mark(self, pid):
        v = self.problems.get(pid)
        return v[2] if v else None

    def row_of(self, pid):
        """その問題の失効の記録の行（正規形のテキスト）。無ければ None。2行以上なら全部をつなぐ"""
        t = [dumps(r) for r in self.rows() if r.get('id') == pid]
        return '\n'.join(t) if t else None

    def four(self, pid):
        """B8 で比べる4つの値"""
        v = self.problems.get(pid)
        return (v[0] if v else None, v[1] if v else None, dumps(v[2]) if v and v[2] is not None else None, self.row_of(pid))


def parse_ledger(b):
    try:
        d = json.loads(b.decode('utf-8'))
    except ValueError as e:
        return None, f'JSON として読めない：{e}'
    if not isinstance(d, dict) or list(d) != ['schema', 'migration', 'rev_scheme', 'created', 'base_commit', 'entries']:
        return None, '項目が schema・migration・rev_scheme・created・base_commit・entries の順でない'
    if d['schema'] != LEDGER_SCHEMA or d['rev_scheme'] != '2.4' or not DATE.match(str(d['created'])) or \
            d['migration'] != f'phase1b-{d["created"]}' or not SHA.match(str(d['base_commit'])):
        return None, 'schema・migration・rev_scheme・created・base_commit の値が不正'
    es = d['entries']
    if not isinstance(es, list) or any(not isinstance(e, dict) or list(e) != ['id', 'rev'] or not REV.match(str(e['rev'])) for e in es):
        return None, 'entries の形が不正'
    ids = [e['id'] for e in es]
    if ids != sorted(set(ids)):
        return None, 'entries が id の順でないか、id が重複'
    if canon_ledger(d).encode('utf-8') != b:
        return None, '書き方が移行の道具の出力と違う'
    return d, None


def parse_log(b, schema):
    """失効の記録・違反の記録を読む。{'rows': [...], 'canonical': bool, 'migration', 'error'}"""
    try:
        d = json.loads(b.decode('utf-8'))
    except ValueError as e:
        return {'rows': [], 'canonical': False, 'migration': None, 'error': f'JSON として読めない：{e}'}
    if not isinstance(d, dict) or list(d) != ['schema', 'migration', 'entries'] or d['schema'] != schema \
            or not isinstance(d['entries'], list) or not all(isinstance(r, dict) for r in d['entries']):
        return {'rows': [], 'canonical': False, 'migration': None, 'error': '項目が schema・migration・entries でない'}
    can = canon_log(schema, d['migration'], d['entries']).encode('utf-8') == b
    return {'rows': d['entries'], 'canonical': can, 'migration': d['migration'],
            'error': None if can else '正規形でない（各行を1行に、キーの順・区切りの空白を決まったとおりに書く）'}


def row_problems(r):
    """失効の記録の1行の欄の誤り（項目・値の形）"""
    errs = []
    if list(r) != list(EXPIRED_KEYS):
        errs.append('項目が id・expired_at・reason・expired_version・based_on_commit の順にそろっていない')
    if r.get('reason') not in REASONS:
        errs.append(f'reason が不明：{r.get("reason")!r}')
    if not DATE.match(str(r.get('expired_at', ''))):
        errs.append('expired_at が日付でない')
    if not REV.match(str(r.get('expired_version', ''))):
        errs.append('expired_version が版の形でない')
    if not SHA.match(str(r.get('based_on_commit', ''))):
        errs.append('based_on_commit がコミットの id（40桁）でない')
    return errs


# ------------------------------------------------------------------ ① 今の状態（T3〜T8）
def check_state(S, anchor_ledger=None):
    """S：State。anchor_ledger：基準点の台帳のバイト列（③ で T1 を確かめるとき）"""
    out = []
    for e in S.errors:
        out.append(issue('TRANSITION_HISTORY_INCOMPLETE', 'content', e))
    if anchor_ledger is not None and S.ledger_bytes != anchor_ledger:
        out.append(issue('TRANSITION_LEDGER_CHANGED', LEDGER, '台帳が基準点と違う（削除を含む）', about=LEDGER))
    if S.ledger_bytes is not None and S.ledger is None:
        out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, f'台帳が読めない：{S.ledger_err}', about=LEDGER))
    L = S.ledger_map
    mig = S.ledger['migration'] if S.ledger else None
    rows = S.rows()
    if S.ledger and S.expired_bytes is None:
        out.append(issue('TRANSITION_EXPIRY_INVALID', EXPIRED, '失効の記録が無い', about=EXPIRED))
    if S.expired is not None:
        if S.expired['error']:
            out.append(issue('TRANSITION_EXPIRY_INVALID', EXPIRED, S.expired['error'], about=EXPIRED))
        elif S.ledger and S.expired['migration'] != mig:
            out.append(issue('TRANSITION_EXPIRY_INVALID', EXPIRED, 'migration が台帳と違う', about=EXPIRED))
    if S.ledger and S.incidents_bytes is None:
        out.append(issue('TRANSITION_INCIDENT_INVALID', INCIDENTS, '違反の記録が無い', about=INCIDENTS))
    if S.incidents is not None:
        if S.incidents['error']:
            out.append(issue('TRANSITION_INCIDENT_INVALID', INCIDENTS, S.incidents['error'], about=INCIDENTS))
        elif S.ledger and S.incidents['migration'] != mig:
            out.append(issue('TRANSITION_INCIDENT_INVALID', INCIDENTS, 'migration が台帳と違う', about=INCIDENTS))
    exp_ids = {}
    for r in rows:
        exp_ids[r.get('id')] = exp_ids.get(r.get('id'), 0) + 1
    for pid, n in sorted(exp_ids.items(), key=lambda x: str(x[0])):
        if n > 1:
            out.append(issue('TRANSITION_EXPIRY_DUPLICATE', pid, f'失効の記録に {n} 行ある', about=EXPIRED))
    for r in rows:
        pid = r.get('id')
        errs = row_problems(r)
        if pid in L and r.get('expired_version') != L[pid]:
            errs.append('expired_version が台帳の rev と違う（B9）')
        if errs:
            out.append(issue('TRANSITION_EXPIRY_INVALID', pid, '・'.join(errs), about=EXPIRED))
        if pid not in L:
            out.append(issue('TRANSITION_EXPIRY_WITHOUT_REMOVAL', pid, '台帳に無い問題の行', about=EXPIRED))
    for pid, (rev, status, mark) in sorted(S.problems.items(), key=lambda x: str(x[0])):
        if mark is None:
            continue
        if pid in exp_ids:
            out.append(issue('TRANSITION_REGRANT', pid, '失効の記録にある問題に印がある（T5）'))
            continue
        if pid not in L:
            out.append(issue('TRANSITION_NOT_GRANTED', pid, '台帳に無い問題に印がある（T3）'))
            continue
        if mark != {'migration': mig, 'rev': L[pid]}:
            out.append(issue('TRANSITION_MISMATCH', pid, f'印 {dumps(mark)} が台帳と違う（T3）'))
            continue
        if rev != L[pid] or status != 'published':
            why = '内容の版が台帳と違う' if rev != L[pid] else f'公開状態が {status}'
            out.append(issue('TRANSITION_EXPIRED', pid, f'{why}のに印が残っている（T4。印を外し、失効の記録に追記する）'))
    for pid in sorted(L):
        if S.mark(pid) is None and pid not in exp_ids:
            what = '削除された' if pid not in S.problems else '印の無い'
            out.append(issue('TRANSITION_REMOVED_UNRECORDED', pid, f'台帳にあって{what}問題が失効の記録に無い（T6）'))
    for oid in S.wrong_kind:
        out.append(issue('TRANSITION_WRONG_KIND', oid, '問題以外に印がある（T7）'))
    return out


# ------------------------------------------------------------------ ② 変更の前後（親が1つ。T1・T2・T8・印の増加）
def reason_problem(r, S):
    """行の reason がそのコミットの実際と合うか（5.1.6節 TRANSITION_EXPIRY_INVALID）"""
    pid, why = r.get('id'), r.get('reason')
    v = S.problems.get(pid)
    L = S.ledger_map
    if why == 'deleted' and v is not None:
        return 'deleted なのに問題がある'
    if why in ('content_changed', 'unpublished', 'withdrawn_by_choice') and v is None:
        return f'{why} なのに問題が無い'
    if why == 'content_changed' and v[0] == L.get(pid):
        return 'content_changed なのに版が台帳と同じ'
    if why == 'unpublished' and v[1] == 'published':
        return 'unpublished なのに公開中'
    return None


def check_change(P, C):
    """P：比べる元（親）の State、C：今の State。戻り値：(違反の一覧, 足された行の一覧)"""
    out, added = [], []
    if P.ledger_bytes is not None and C.ledger_bytes != P.ledger_bytes:
        out.append(issue('TRANSITION_LEDGER_CHANGED', LEDGER, '台帳が比べる元と違う（削除を含む）', 'diff', LEDGER))
    pt, ct = P.texts(), C.texts()
    if ct[:len(pt)] != pt:
        out.append(issue('TRANSITION_EXPIRY_LOG_CHANGED', EXPIRED, '失効の記録の既存の行が消えたか、変わったか、並びが変わった', 'diff', EXPIRED))
        new_rows = [r for r, t in zip(C.rows(), ct) if t not in set(pt)]
    else:
        new_rows = C.rows()[len(pt):]
    for r in new_rows:
        pid = r.get('id')
        added.append(r)
        if pid in C.ledger_map and not (P.mark(pid) is not None and C.mark(pid) is None):
            out.append(issue('TRANSITION_EXPIRY_WITHOUT_REMOVAL', pid, '印を同じ変更で外さずに失効の記録の行を足した（T8・B7）', 'diff', EXPIRED))
        rp = reason_problem(r, C) if not row_problems(r) else None
        if rp:
            out.append(issue('TRANSITION_EXPIRY_INVALID', pid, rp, 'diff', EXPIRED))
    pi, ci = P.inc_texts(), C.inc_texts()
    if ci[:len(pi)] != pi:
        out.append(issue('TRANSITION_INCIDENT_LOG_CHANGED', INCIDENTS, '違反の記録の既存の行が消えたか、変わったか、並びが変わった', 'diff', INCIDENTS))
    for pid in sorted(C.problems, key=str):
        if C.mark(pid) is not None and P.mark(pid) is None and P.ledger is not None:
            out.append(issue('TRANSITION_REGRANT', pid, '比べる元で印の無かった問題に印がある', 'diff'))
    return out, added


def union_rows(parent_texts):
    """マージで期待される行の並び（5.1.4.2）：第一親の行をそのまま、その後に第二親以降の新しい行を親の順に"""
    out, seen = [], set()
    for texts in parent_texts:
        for t in texts:
            if t not in seen:
                seen.add(t)
                out.append(t)
    return out


def conflicts(parent_rows):
    """同じ id で内容の違う行（親ごとの行の一覧から）→ {id: [テキスト…]}"""
    by = {}
    for rows in parent_rows:
        for r in rows:
            by.setdefault(r.get('id'), set()).add(dumps(r))
    return {k: sorted(v) for k, v in by.items() if len(v) > 1}


def check_merge(Ps, C):
    """マージのコミット（親が2つ以上）。5.1.4.2・B6"""
    out = []
    for P in Ps:
        if P.ledger_bytes != C.ledger_bytes:
            out.append(issue('TRANSITION_LEDGER_CHANGED', LEDGER, 'マージで台帳が親と違う', 'diff', LEDGER))
            break
    for pid, texts in sorted(conflicts([P.rows() for P in Ps]).items(), key=lambda x: str(x[0])):
        out.append(issue('TRANSITION_MERGE_CONFLICT', pid, f'同じ id の内容の違う行が親にある：{len(texts)}通り', 'diff', EXPIRED))
    if C.texts() != union_rows([P.texts() for P in Ps]):
        out.append(issue('TRANSITION_EXPIRY_LOG_CHANGED', EXPIRED, 'マージの失効の記録が親の行の和（決まった並び）と違う', 'diff', EXPIRED))
    if C.inc_texts() != union_rows([P.inc_texts() for P in Ps]):
        out.append(issue('TRANSITION_INCIDENT_LOG_CHANGED', INCIDENTS, 'マージの違反の記録が親の行の和（決まった並び）と違う', 'diff', INCIDENTS))
    for pid in sorted(C.problems, key=str):
        if C.mark(pid) is None:
            continue
        if not any(P.mark(pid) is not None for P in Ps) or any(pid in {r.get('id') for r in P.rows()} for P in Ps):
            out.append(issue('TRANSITION_REGRANT', pid, 'マージで、どの親でも印の無い（または失効した）問題に印がある', 'diff'))
    return out


# ------------------------------------------------------------------ 台帳の初回作成（5.1.5節）
def check_initial(repo, base, C, tag_exists):
    """base：比べる元のコミット。C：今の State（台帳を初めて含む）。戻り値：違反の一覧"""
    import migrate_1b as M
    out = []
    if tag_exists:
        out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, '基準点のタグがあるのに台帳を作った（再作成の禁止）', 'diff', LEDGER))
    if C.ledger is None:
        return out + [issue('TRANSITION_LEDGER_INVALID', LEDGER, f'台帳が読めない：{C.ledger_err}', 'diff', LEDGER)]
    if C.ledger['base_commit'] != base:
        out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, f'base_commit {C.ledger["base_commit"][:12]} が比べる元 {base[:12]} と違う', 'diff', LEDGER))
    bt = repo.at(base)
    if bt.read(EXPIRED) is not None or bt.read(INCIDENTS) is not None:
        out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, '比べる元に失効の記録か違反の記録がある', 'diff', LEDGER))
    try:
        expect = M.migrate_tree(bt, base, C.ledger['created'])
    except M.MigrationStop as e:
        return out + [issue('TRANSITION_LEDGER_INVALID', LEDGER, f'比べる元で移行の道具が止まる：{e}', 'diff', LEDGER)]
    # content/ の差が、移行の道具の出力とちょうど同じ（問題の内容の変更を混ぜない）
    before = {p: bt.read(p) for p in repo.tree(base)}
    after_paths = set(C.tree.repo.tree(C.tree.commit)) if isinstance(C.tree, GitTree) else _fs_content_paths(C.tree)
    changed = {p for p in after_paths | set(before) if C.tree.read(p) != before.get(p)}
    want = {p for p, b in expect.items() if b != before.get(p)}
    for p in sorted(changed - want):
        out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, f'移行の変更に移行以外の変更が混ざっている：{p}', 'diff', LEDGER))
    for p in sorted(want):
        if C.tree.read(p) != expect[p]:
            out.append(issue('TRANSITION_LEDGER_INVALID', LEDGER, f'移行の道具をもう一度実行した結果と1バイトでも違う：{p}', 'diff', LEDGER))
    return out


def _fs_content_paths(tree):
    base = tree.root / 'content'
    out = set()
    for sub in ('problems', 'atlas', 'quality'):
        d = base / sub
        if d.is_dir():
            out |= {f'content/{sub}/{p.name}' for p in d.iterdir() if p.is_file()}
    if (base / 'techniques.json').is_file():
        out.add('content/techniques.json')
    return out


# ------------------------------------------------------------------ ③ 基準点と全履歴
def anchor_info(repo):
    """戻り値：(基準点のコミット or None, 違反の一覧)。タグの検査（5.1.4.1）"""
    r = repo.git('for-each-ref', '--format=%(refname:short) %(objecttype) %(*objectname) %(objectname)', f'refs/tags/{ANCHOR}*')
    tags = [x.split() for x in r.stdout.splitlines() if x.strip()]
    if not tags:
        return None, [issue('TRANSITION_ANCHOR_MISSING', ANCHOR, '台帳があるのに基準点のタグ transition-anchor が無い')]
    out = []
    if len(tags) > 1 or tags[0][0] != ANCHOR:
        out.append(issue('TRANSITION_ANCHOR_INVALID', ANCHOR, f'transition-anchor で始まるタグが {len(tags)} 個（{", ".join(t[0] for t in tags)}）'))
    t = next((t for t in tags if t[0] == ANCHOR), tags[0])
    if t[1] != 'tag':
        out.append(issue('TRANSITION_ANCHOR_INVALID', ANCHOR, '注釈つきのタグでない（軽量タグ）'))
        commit = t[-1]
    else:
        commit = repo.resolve(f'{t[0]}^{{commit}}') or t[2]
    return commit, out


def ledger_introductions(repo, head):
    """履歴の中で台帳が現れたコミット（台帳があり、親のすべてに無い。根のコミットを含む）。
    親のどれかにあればマージによる継承で、現れたのではない"""
    out = []
    for c in repo.rev_list('--full-history', head, '--', LEDGER):
        ps = repo.parents(c)
        if repo.at(c).read(LEDGER) is not None and all(repo.at(p).read(LEDGER) is None for p in ps):
            out.append(c)
    return out


def default_approvals(commit):
    """GitHub の API で、commit を main に入れたプルリクエストと、その承認者を取る（R6）。取れなければ None"""
    import urllib.request
    tok, repo = os.environ.get('GITHUB_TOKEN'), os.environ.get('GITHUB_REPOSITORY')
    api = os.environ.get('GITHUB_API_URL', 'https://api.github.com')
    if not tok or not repo:
        return None

    def get(url):
        req = urllib.request.Request(url, headers={'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'})
        with urllib.request.urlopen(req, timeout=20) as f:
            return json.loads(f.read().decode('utf-8'))
    try:
        prs = get(f'{api}/repos/{repo}/commits/{commit}/pulls')
        out = []
        for pr in prs:
            if not pr.get('merged_at') and os.environ.get('GITHUB_EVENT_NAME') != 'pull_request':
                continue
            revs = get(f'{api}/repos/{repo}/pulls/{pr["number"]}/reviews?per_page=100')
            out.append({'pr': pr['number'], 'approvers': sorted({r['user']['login'] for r in revs if r.get('state') == 'APPROVED'})})
        return out
    except Exception:   # noqa: BLE001 取得できなければ合格にしない
        return None


class History:
    """③：基準点から HEAD までの全コミットの検査"""

    def __init__(self, repo, head='HEAD', approvals=default_approvals):
        self.repo = repo
        self.head = repo.resolve(head)
        self.approvals = approvals
        self.states = {}
        self.result = {'status': 'not_run', 'failures': [], 'covered': [], 'violations': [], 'notes': []}

    def state(self, c):
        if c not in self.states:
            self.states[c] = State(self.repo.at(c))
        return self.states[c]

    def fail(self, code, subject, msg, commit=None):
        self.result['failures'].append({'code': code, 'subject': subject, 'msg': msg, 'commit': commit})

    def run(self):
        R, res = self.repo, self.result
        if not R.ok() or not self.head:
            res['notes'].append('git の履歴が無い')
            return res
        if R.git('rev-parse', '--is-shallow-repository').stdout.strip() == 'true':
            res['status'] = 'fail'
            self.fail('TRANSITION_HISTORY_INCOMPLETE', 'HEAD', '浅い取得（shallow clone）。fetch-depth: 0 で全履歴を取得する')
            return res
        tags = R.git('for-each-ref', '--format=%(refname)', f'refs/tags/{ANCHOR}*').stdout.split()
        touched = R.rev_list(self.head, '--', LEDGER)
        if not tags and not touched:
            res['status'] = 'not_started'
            res['notes'].append('移行の前（台帳も基準点のタグも無い）')
            return res
        res['status'] = 'fail'
        anchor, aerr = anchor_info(R)
        for x in aerr:
            self.fail(x['code'], x['subject'], x['msg'])
        if anchor is None:
            return res
        if not R.exists(anchor):
            self.fail('TRANSITION_HISTORY_INCOMPLETE', ANCHOR, '基準点のコミットが取得できない')
            return res
        if not R.is_anc(anchor, self.head):
            self.fail('TRANSITION_ANCHOR_INVALID', ANCHOR, '基準点が HEAD の祖先でない')
            return res
        intro = ledger_introductions(R, self.head)
        if len(intro) != 1:
            self.fail('TRANSITION_ANCHOR_INVALID', ANCHOR, f'台帳が現れたコミットが {len(intro)} 個（一度消えて再び現れた）')
        elif intro[0] != anchor:
            self.fail('TRANSITION_ANCHOR_INVALID', ANCHOR, f'タグの指すコミット {anchor[:12]} が台帳の初出 {intro[0][:12]} と違う')
        self.anchor = anchor
        self.anchor_ledger = R.at(anchor).read(LEDGER)
        try:
            self._walk()
        except GitError as e:
            self.fail('TRANSITION_HISTORY_INCOMPLETE', 'HEAD', str(e))
            return res
        self._incidents()
        if not res['failures']:
            res['status'] = 'pass'
        return res

    # -------------------------------------------------- 各コミットの検査
    def _walk(self):
        R = self.repo
        lines = R.git('rev-list', '--topo-order', '--reverse', '--parents', f'{self.anchor}..{self.head}').stdout.splitlines()
        self.order = [ln.split()[0] for ln in lines]
        self.par = {ln.split()[0]: ln.split()[1:] for ln in lines}
        self.fp = set(R.rev_list('--first-parent', self.head))
        self.viol = []          # {'commit','code','subject','msg','stage','about'}
        self.intro = {}         # 失効の記録の行のテキスト → [(追加元のコミット, 正当か)]
        self.inc_intro = {}     # 違反の記録の行のテキスト → [追加元のコミット]
        self.pre = set()
        for c in self.order:
            if not R.is_anc(self.anchor, c):
                self.pre.add(c)
        for c in self.order:
            if c in self.pre:
                continue
            ps = self.par[c]
            pre_ps = [p for p in ps if p in self.pre or not R.is_anc(self.anchor, p)]
            if pre_ps:
                self._v(c, issue('TRANSITION_PRE_ANCHOR_BRANCH', c, f'基準点の子孫でない枝を取り込んだ（{", ".join(p[:12] for p in pre_ps)}）', 'diff'))
                ps = [p for p in ps if p not in pre_ps]
            C = self.state(c)
            for x in check_state(C, self.anchor_ledger):
                self._v(c, x)
            if len(ps) == 1:
                P = self.state(ps[0])
                found, added = check_change(P, C)
                for x in found:
                    self._v(c, x)
                bad_ids = {x['subject'] for x in found if x['code'] in ('TRANSITION_EXPIRY_WITHOUT_REMOVAL', 'TRANSITION_EXPIRY_INVALID')}
                for r in added:
                    errs = self._b_checks(c, ps[0], r)
                    for e in errs:
                        self._v(c, issue('TRANSITION_EXPIRY_INVALID', r.get('id'), e, 'diff', EXPIRED))
                    self.intro.setdefault(dumps(r), []).append((c, not errs and r.get('id') not in bad_ids and not row_problems(r)))
                pi = set(P.inc_texts())
                for t in C.inc_texts():
                    if t not in pi:
                        self.inc_intro.setdefault(t, []).append(c)
            elif len(ps) > 1:
                for x in check_merge([self.state(p) for p in ps], C):
                    self._v(c, x)

    def _v(self, c, x):
        self.viol.append(dict(x, commit=c))

    def _b_checks(self, I, parent, r):
        """失効の記録の1行の追加元 I について B2〜B5・B8・B9 を確かめる（B1・B6・B7 は ②・マージの検査）"""
        R, pid, b = self.repo, r.get('id'), r.get('based_on_commit')
        errs = []
        if row_problems(r):
            return errs   # 欄の誤りは ① で報告済み
        if not R.exists(b):
            return ['based_on_commit がこのリポジトリに無い（作業用の枝だけのコミットを squash した、など。B3）']
        if b not in self.fp or not R.is_anc(self.anchor, b):
            errs.append('based_on_commit が HEAD の第一親の鎖（main）の上で基準点以後のコミットでない（B3）')
        if b == I or not R.is_anc(b, I):
            errs.append('based_on_commit が追加したコミットの真の祖先でない（B4）')
            return errs
        S = self.state(b)
        L = S.ledger_map
        v = S.problems.get(pid)
        if not (v and pid in L and v[2] == {'migration': S.ledger['migration'], 'rev': L[pid]} and v[0] == L[pid]
                and v[1] == 'published' and pid not in {x.get('id') for x in S.rows()}):
            errs.append('based_on_commit の時点で印が有効でなかった（B5）')
        if not (v and r.get('expired_version') == v[0] == L.get(pid)):
            errs.append('expired_version が based_on_commit の時点の版・台帳の rev と違う（B9）')
        ref = S.four(pid)
        for c in R.rev_list(f'{b}..{parent}'):
            if self.state(c).four(pid) != ref:
                errs.append(f'based_on_commit の後、{c[:12]} でその問題の版・公開状態・印・失効の記録の行が変わった（B8：根拠が古い）')
                break
        return errs

    # -------------------------------------------------- 違反の記録（5.1.4.4）
    def _window(self, V, F):
        return {c for c in self.order if c not in self.pre and c != F and (c == V or (self.repo.is_anc(V, c) and self.repo.is_anc(c, F)))}

    def _incidents(self):
        R, res = self.repo, self.result
        H = self.state(self.head)
        rows = H.incidents['rows'] if H.incidents else []
        inrange = set(self.order) - self.pre
        trip_rows = {}
        bad_rows = set()
        groups = []   # (行の番号, 行, [(V, code, subject)], F)
        seen_inc = set()

        def bad(i, msg):
            bad_rows.add(i)
            self.fail('TRANSITION_INCIDENT_INVALID', rows[i].get('incident_id') if i < len(rows) else '?', msg)
        for i, r in enumerate(rows):
            if list(r) != list(INCIDENT_KEYS):
                bad(i, '項目が incident_id・violations・description・fixed_by_commit・resolution・reviewed_by・reviewed_at の順でない（条件2・5）')
                continue
            if r['incident_id'] in seen_inc or not isinstance(r['incident_id'], str) or not r['incident_id']:
                bad(i, f'incident_id が空か重複（条件7）：{r["incident_id"]!r}')
            seen_inc.add(r['incident_id'])
            if not isinstance(r['violations'], list) or not r['violations'] or \
                    any(not isinstance(v, dict) or list(v) != list(VIOLATION_KEYS) for v in r['violations']):
                bad(i, 'violations が「commit・code・subject」の1件以上の一覧でない（条件2）')
                continue
            if not str(r['description']).strip():
                bad(i, 'description が空（条件2）')
            if not str(r['reviewed_by']).strip() or not DATE.match(str(r['reviewed_at'])):
                bad(i, 'reviewed_by・reviewed_at が無い（条件5）')
            F = r['fixed_by_commit']
            trips = [(v['commit'], v['code'], v['subject']) for v in r['violations']]
            for t in trips:
                if t in trip_rows:
                    bad(i, f'同じ違反の組を2つの行に書いた（条件7）：{t[1]} {t[2]}')
                trip_rows.setdefault(t, i)
            if not (isinstance(F, str) and F in inrange):
                bad(i, 'fixed_by_commit が対象のコミット（基準点..HEAD）に無い（条件3）')
                continue
            groups.append((i, r, trips, F))
        vset = {(v['commit'], v['code'], v['subject']) for v in self.viol}
        self._file_trips = {}
        for i, r, trips, F in groups:
            for t in trips:
                self._file_trips[t] = self._files_of([t])
        # 修復のコミット F では、直した対象のファイルを親とではなく期待される内容 E と比べる
        for i, r, trips, F in groups:
            files = self._files_of(trips)
            self.viol = [v for v in self.viol if not (v['commit'] == F and v['stage'] == 'diff' and v['about'] in files)]
            for t in self.intro.values():
                t[:] = [(c, ok) for c, ok in t if not (c == F and EXPIRED in files)]
        windows = []
        for i, r, trips, F in groups:
            for V, code, subj in trips:
                if V not in inrange:
                    bad(i, f'違反したコミット {str(V)[:12]} が対象のコミットに無い（条件1）')
                    continue
                if (V, code, subj) not in vset:
                    bad(i, f'{str(V)[:12]} に {code}（{subj}）の違反は無い（条件1）')
                    continue
                if not R.is_anc(V, F) or V == F:
                    bad(i, f'fixed_by_commit が {V[:12]} の子孫でない（条件3）')
                    continue
                # V の親は、その対象について正当でなければならない。ただし同じ行の別の組の窓で覆われる親の違反は除く
                # （片方の追加元が不正な競合では「不正な追加元」と「V・MERGE_CONFLICT」の両方を1つの行に書く。5.1.4.4）
                own = [self._window(V2, F) for V2, _, s2 in trips if s2 == subj and (V2, _, s2) != (V, code, subj)
                       and V2 in inrange and R.is_anc(V2, F)]
                if any(v['subject'] == subj and v['commit'] in self.par[V] and not any(v['commit'] in w for w in own) for v in self.viol):
                    bad(i, f'{V[:12]} の親がすでに同じ対象で違反している（最初の違反のコミットを書く）')
                    continue
                W = self._window(V, F)
                for j, Wj, sj in windows:
                    if j != i and sj == subj and W & Wj:
                        bad(i, f'別の行（{rows[j].get("incident_id")}）と窓が重なる（条件7）')
                windows.append((i, W, subj))
                again = [v for v in self.viol if v['code'] == code and v['subject'] == subj and R.is_anc(F, v['commit'])]
                if again:
                    bad(i, f'修復の後に同じ違反が再び起きた（{again[0]["commit"][:12]}。条件4）')
            if i not in bad_rows:
                self._restore_check(i, r, trips, F, bad)
            if r.get('resolution') is not None and i not in bad_rows:
                self._resolution(i, r, trips, bad)
        # 今の HEAD の状態（条件4）：T1〜T9・T11（① と基準点の検査）
        # 覆う範囲：各違反は、ちょうど1つの行の窓の中で同じ対象のときだけ覆われる
        for v in self.viol:
            cov = sorted({i for i, W, s in windows if s == v['subject'] and v['commit'] in W and i not in bad_rows})   # 1つの行の複数の組は1つと数える
            rec = {'commit': v['commit'], 'code': v['code'], 'subject': v['subject'], 'msg': v['msg']}
            if len(cov) == 1:
                res['covered'].append(dict(rec, incident=rows[cov[0]]['incident_id']))
                continue
            if v['commit'] == self.head:
                self.fail(v['code'], v['subject'], v['msg'], v['commit'])
            else:
                self.fail('TRANSITION_PAST_VIOLATION', v['subject'], f'{v["commit"][:12]} の {v["code"]}：{v["msg"]}', v['commit'])
        res['violations'] = [{k: v[k] for k in ('commit', 'code', 'subject', 'msg')} for v in self.viol]

    def _files_of(self, trips):
        """違反の組が関わるファイル（対象がファイルのもの、または違反がそのファイルの規則のもの）。修復のコミットでは E と比べる"""
        out = {t[2] for t in trips if t[2] in RULE_FILES}
        for v in self.viol:
            if (v['commit'], v['code'], v['subject']) in trips and v.get('about') in RULE_FILES:
                out.add(v['about'])
        return out

    def _P_rows(self, V, which):
        """違反の直前の正当な状態 P の行（失効の記録・違反の記録）"""
        ps = [self.state(p) for p in self.par.get(V) or self.repo.parents(V)]
        get = (lambda S: S.texts()) if which == EXPIRED else (lambda S: S.inc_texts())
        return union_rows([get(S) for S in ps])

    def _restore_check(self, i, r, trips, F, bad):
        """直前の正当な状態への復元（5.1.4.4）：F の内容が E と1バイト同じ"""
        SF = self.state(F)
        files = self._file_trips
        for V, code, subj in trips:
            if LEDGER in files.get((V, code, subj), ()) and SF.ledger_bytes != self.anchor_ledger:
                bad(i, 'fixed_by_commit の台帳が基準点と違う')
        for which in (EXPIRED, INCIDENTS):
            vs = [t for t in trips if which in files.get(t, ())]
            if not vs:
                continue
            P = union_rows([self._P_rows(V, which) for V, _, _ in vs])
            sup = set()
            rs = self._all_resolutions()
            if which == EXPIRED:
                sup = {x['superseded'] for x in rs}
                # 競合した id の行が P に2つ残るなら、どちらを残すかを決める根拠が要る（resolution か不正な行の除外）
                P = [t for t in P if t not in sup and self._row_valid(t) is not False]
                ids = [json.loads(t).get('id') for t in P]
                if len(ids) != len(set(ids)):
                    bad(i, '直前の状態 P に同じ id の内容の違う行が残る（resolution が要る）')
                    continue
            Fp = self.par[F][0] if self.par.get(F) else None
            fpt = (self.state(Fp).texts() if which == EXPIRED else self.state(Fp).inc_texts()) if Fp else []
            cand = []
            W = set().union(*[self._window(V, F) for V, _, _ in vs]) | set(self.par.get(F) or [])
            for c in [c for c in self.order if c in W]:
                S = self.state(c)
                for t in (S.texts() if which == EXPIRED else S.inc_texts()):
                    if t not in P and t not in cand:
                        cand.append(t)
            keep = [t for t in cand if t not in sup and (which == INCIDENTS or self._row_valid(t))]
            keep.sort(key=lambda t: (fpt.index(t) if t in fpt else len(fpt) + cand.index(t)))
            E = P + keep
            got = SF.texts() if which == EXPIRED else SF.inc_texts()
            if got != E:
                bad(i, f'fixed_by_commit の {which} が期待される内容 E（直前の正当な状態と、その後の正当な追記）と違う')

    def _row_valid(self, t):
        """行の追加元のどれかが正当なら True、すべて不正なら False、追加元が無ければ None（基準点の前からある行など）"""
        ins = self.intro.get(t)
        if not ins:
            return None
        return any(ok for _, ok in ins)

    def _all_resolutions(self):
        H = self.state(self.head)
        out = []
        for r in (H.incidents['rows'] if H.incidents else []):
            x = r.get('resolution') if isinstance(r, dict) else None
            if isinstance(x, dict):
                out.append(x)
        return out

    def _resolution(self, i, r, trips, bad):
        """両方が正当な競合の解消（R1〜R6）"""
        x = r['resolution']
        if not isinstance(x, dict) or list(x) != list(RESOLUTION_KEYS):
            return bad(i, 'resolution の項目がそろっていない')
        V, pid = x['merge_commit'], x['id']
        if (V, 'TRANSITION_MERGE_CONFLICT', pid) not in trips:
            return bad(i, 'resolution が同じ行の violations の競合（V・TRANSITION_MERGE_CONFLICT・id）を指していない（R1）')
        ps = self.par.get(V) or []
        if len(ps) < 2:
            return bad(i, 'merge_commit がマージのコミットでない（R1）')
        rows_by_parent = [[dumps(rr) for rr in self.state(p).rows() if rr.get('id') == pid] for p in ps]
        conf = conflicts([[rr for rr in self.state(p).rows() if rr.get('id') == pid] for p in ps]).get(pid, [])
        hit = [k for k, t in enumerate(rows_by_parent) if x['kept'] in t], [k for k, t in enumerate(rows_by_parent) if x['superseded'] in t]
        if sorted([x['kept'], x['superseded']]) != conf or not hit[0] or not hit[1] or set(hit[0]) == set(hit[1]):
            return bad(i, 'kept・superseded が V の別々の親の競合した行とちょうど一致しない（R2）')
        for t in (x['kept'], x['superseded']):
            ins = self.intro.get(t) or []
            if not ins or not all(ok for _, ok in ins):
                return bad(i, '競合した行の追加元に不正なものがある。resolution は使えない（R3）')
        if not str(x['reason']).strip():
            return bad(i, 'reason が空（R4）')
        if not (GH_LOGIN.match(str(x['decided_by'])) and GH_LOGIN.match(str(x['approved_by']))) or x['decided_by'] == x['approved_by']:
            return bad(i, 'decided_by・approved_by が GitHub のアカウント名でないか、同じ人（R5）')
        if not DATE.match(str(x['approved_at'])):
            return bad(i, 'approved_at が日付でない')
        adders = self.inc_intro.get(dumps(r)) or []
        if not adders:
            return bad(i, 'この行を足したコミットが見つからない（R6）')
        for c in adders:
            prs = self.approvals(c) if self.approvals else None
            if prs is None:
                return bad(i, 'GitHub の API でプルリクエストと承認を取得できない（R6。検査できないことを合格にしない）')
            if not any(x['approved_by'] in p.get('approvers', []) for p in prs):
                return bad(i, f'{c[:12]} を入れたプルリクエストを approved_by が承認していない（R6）')
        return None


# ------------------------------------------------------------------ 3層をまとめて
def run_all(root=ROOT, base=None, ci=False, approvals=default_approvals, worktree=True):
    """戻り値：{'state': [...], 'change': [...], 'history': {...}, 'ok': bool}"""
    root = Path(root)
    repo = Repo(root)
    out = {'state': [], 'change': [], 'history': None, 'ok': True}
    C = State(FsTree(root) if worktree else repo.at('HEAD'))
    out['state'] = check_state(C)
    if repo.ok():
        bref = base or 'HEAD'
        b = repo.resolve(bref)
        if b is None and base:
            out['change'].append(issue('TRANSITION_HISTORY_INCOMPLETE', str(base), f'比べる元 {base} が取得できない', 'diff'))
        elif b is not None:
            P = State(repo.at(b))
            tag = bool(repo.git('for-each-ref', f'refs/tags/{ANCHOR}*').stdout.strip())
            if P.ledger_bytes is None and C.ledger_bytes is not None:
                out['change'] = check_initial(repo, b, C, tag)
                out['initial'] = True
            elif not (b == repo.resolve('HEAD') and not worktree):
                out['change'] = check_change(P, C)[0]
        out['history'] = History(repo, 'HEAD', approvals).run()
        h = out['history']
        if out.get('initial') and not out['change'] and [x['code'] for x in h['failures']] == ['TRANSITION_ANCHOR_MISSING']:
            # 台帳の初回作成の変更（5.1.5節）：基準点のタグは main に入った後に人が付ける。付けた後に CI をもう一度実行する
            h['status'] = 'initial'
            h['failures'] = []
            h['notes'].append('台帳の初回作成（②で確かめた）。main に入ったら、そのコミットに注釈つきのタグ transition-anchor を付け、CI をもう一度実行する')
        repo.close()
    else:
        out['history'] = {'status': 'not_run', 'failures': [], 'covered': [], 'violations': [], 'notes': ['git の履歴が無い']}
    h = out['history']
    out['ok'] = not out['state'] and not out['change'] and h['status'] != 'fail' and not (ci and h['status'] == 'not_run')
    return out


def active_marks(root=ROOT):
    """経過措置が有効な問題の id（T3・T4 を満たし、失効の記録に無い）。関門（5.1.7節）と表示に使う"""
    S = State(FsTree(root))
    if not S.ledger:
        return set()
    exp = {r.get('id') for r in S.rows()}
    return {pid for pid, (rev, st, m) in S.problems.items()
            if m == {'migration': S.ledger['migration'], 'rev': S.ledger_map.get(pid)} and rev == S.ledger_map.get(pid)
            and st == 'published' and pid not in exp}


def summary(root=ROOT):
    """build の報告（5.1.7節）：有効な数・失効した数（理由ごと）・移行からの日数"""
    from datetime import date
    S = State(FsTree(root))
    if not S.ledger:
        return None
    reasons = {}
    for r in S.rows():
        reasons[r.get('reason')] = reasons.get(r.get('reason'), 0) + 1
    days = (date.today() - date.fromisoformat(S.ledger['created'])).days
    return {'active': len(active_marks(root)), 'expired': reasons, 'days': days, 'ledger': len(S.ledger['entries'])}


def main(argv):
    base = argv[argv.index('--base') + 1] if '--base' in argv else None
    r = run_all(ROOT, base, ci='--ci' in argv)
    if '--json' in argv:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r['ok'] else 1
    h = r['history']
    print(f'① 今の状態：{len(r["state"])}件')
    for x in r['state']:
        print(f'  {x["code"]} {x["subject"]}：{x["msg"]}')
    print(f'② 変更の前後（比べる元 {base or "HEAD"}）：{len(r["change"])}件')
    for x in r['change']:
        print(f'  {x["code"]} {x["subject"]}：{x["msg"]}')
    print(f'③ 履歴と基準点：{h["status"]}' + (f'（{"・".join(h["notes"])}）' if h['notes'] else ''))
    for x in h['failures']:
        print(f'  {x["code"]} {x["subject"]}：{x["msg"]}')
    for x in h['covered']:
        print(f'  覆われた違反（{x["incident"]}）：{x["commit"][:12]} {x["code"]} {x["subject"]}')
    s = summary(ROOT)
    if s:
        print(f'経過措置：有効 {s["active"]}問・失効 {sum(s["expired"].values())}問 {s["expired"]}・移行から {s["days"]}日')
    print('合格' if r['ok'] else '不合格（L0）')
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
