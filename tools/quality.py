#!/usr/bin/env python3
"""品質の判定の関数（CARTESIA Phase 1-A・1-B0。docs/improvement/quality-standards.md 第2.4版）

    python3 tools/quality.py --report    今の content/ を読むだけの報告（何も書き込まない）

build・アプリにはまだ組み込まない（公開の関門は 1-D）。経過措置の検査は tools/transition.py。
第2.4版の変更：問題の版に level（D1）、scope の配列と段階ごとの必須の範囲（D2）、欄の構成による関門（D3）、経過措置（D8）。
すべての関数は入力を変更しない（引数の辞書・リストを書き換えない、並べ替えない）。

対象の種類（kind）：'problem'・'atlas'・'technique'・'sim'

記録の置き場所（3.3節）：
    problem・sim         obj['quality']['ai' | 'expert' | 'legacy'] と obj['quality']['status']
    atlas・technique     obj['review']['ai' | 'expert' | 'legacy'] と obj['status']

内容の版（rev）には SHA-1 を使うが、これは内容の版の識別のためだけで、改ざんの検出などのセキュリティの用途ではない。
"""
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = ('problem', 'atlas', 'technique', 'sim')
STATUSES = ('draft', 'published', 'hidden', 'withdrawn')
RESULTS = ('ok', 'needs_revision', 'rejected', 'inconclusive')
FINDING = ('needs_revision', 'rejected')
L0_VALUES = ('pass', 'fail')
L1_VALUES = ('pass', 'fail', 'stale', 'not_run', 'not_applicable')
TRACKS = ('ai', 'expert')
# 確認の範囲の語（2.3節。D2）と、段階の合格に数える必須の範囲
SCOPES = ('correctness', 'explanation', 'difficulty', 'pedagogy')
REQUIRED_SCOPE = {
    ('problem', 'ai'): ('correctness',), ('problem', 'expert'): ('correctness', 'difficulty'),
    ('atlas', 'ai'): ('correctness',), ('atlas', 'expert'): ('correctness', 'pedagogy'),
    ('technique', 'ai'): ('correctness',), ('technique', 'expert'): ('correctness', 'pedagogy'),
    ('sim', 'ai'): ('correctness',), ('sim', 'expert'): ('correctness', 'pedagogy'),
}


class QualityError(ValueError):
    """仕様上ありえない入力（系列が壊れていて判定用の表示を作れない、など）"""


# ------------------------------------------------------------------ 内容の版（4.2節）

# 許可リスト：版に入れる項目。'a.b' は obj['a']['b']。書かれていない項目は版に入れない
REV_FIELDS = {
    'problem': ('statement.tex', 'answer.tex', 'solutions', 'idea.tex', 'grading.spec', 'images', 'level'),   # level は第2.4版（D1）
    'atlas': ('kind', 'name', 'aliases', 'field', 'fields', 'level', 'summary', 'tex', 'body', 'conditions',
              'derivation', 'facts', 'misconceptions', 'links', 'calc', 'sim', 'cards', 'figure', 'sources'),
    'technique': ('name', 'group', 'kind', 'summary', 'essence', 'when', 'cue', 'caution', 'pre', 'rec', 'rel', 'alt'),
}
# 問題の solutions は、各要素のこの項目だけを版に入れる（4.2節）
SOLUTION_FIELDS = ('id', 'kind', 'tex')
_MISSING = object()


def _get(obj, path):
    cur = obj
    for key in path.split('.'):
        if not isinstance(cur, dict) or key not in cur:
            return _MISSING
        cur = cur[key]
    return cur


def _norm(v):
    """正規化した新しい値を返す（入力は変えない）。文字列：NFC・改行を LF・各行の末尾の空白を除く。
    配列は順序を保つ。辞書のキーの順序は書き出しで固定する。数値・真偽値・null はそのまま（型を区別する）"""
    if isinstance(v, str):
        s = unicodedata.normalize('NFC', v).replace('\r\n', '\n').replace('\r', '\n')
        return '\n'.join(line.rstrip() for line in s.split('\n'))
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {_norm(k): _norm(x) for k, x in v.items()}
    if v is None or isinstance(v, (bool, int, float)):
        return v
    raise QualityError(f'版に入れられない型：{type(v).__name__}')


def rev_payload(obj, kind, *, fields=None, code_rev=None):
    """版の元になる、正規化した辞書（テストと説明のため公開する）"""
    if kind == 'sim':
        # シミュレーターの定義の書式は未定（12節）。許可リストとモデルのコードの版を呼び出す側が渡す
        if fields is None or code_rev is None:
            raise QualityError('シミュレーターの版には fields（許可リスト）と code_rev（モデルのコードの版）が必要（定義の書式は未定）')
        allow = tuple(fields)
    elif kind in REV_FIELDS:
        if fields is not None or code_rev is not None:
            raise QualityError(f'{kind} の版の項目は仕様 4.2 節の許可リストで決まっている（fields・code_rev は使わない）')
        allow = REV_FIELDS[kind]
    else:
        raise QualityError(f'対象の種類が不明：{kind}')
    out = {}
    for path in allow:
        v = _get(obj, path)
        if v is _MISSING:
            continue                       # 無い項目は出さない（null とは区別する）
        if kind == 'problem' and path == 'solutions' and isinstance(v, list):
            v = [{k: s[k] for k in SOLUTION_FIELDS if isinstance(s, dict) and k in s} if isinstance(s, dict) else s for s in v]
        out[path] = _norm(v)
    if kind == 'sim':
        out['@code_rev'] = _norm(code_rev)
    return out


def compute_rev(obj, kind, *, fields=None, code_rev=None):
    """内容の版：許可リストの項目だけを正規化し、書き出しの形式を固定した JSON の SHA-1 の先頭 12 文字"""
    payload = rev_payload(obj, kind, fields=fields, code_rev=code_rev)
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]


# ------------------------------------------------------------------ 記録の系列（4.1・4.3・4.4節）

def _issue(code, rid, msg):
    return {'code': code, 'id': rid, 'msg': msg}


def _ids(records):
    return [r.get('id') if isinstance(r, dict) else None for r in records]


def _raw_checks(records, other=None, track=None):
    """原本の検査。戻り値：(問題の一覧, 判定用の表示を作れるか)"""
    issues = []
    other_ids = {r.get('id') for r in (other or []) if isinstance(r, dict)}
    by_id, buildable = {}, True
    for i, r in enumerate(records):
        if not isinstance(r, dict) or not isinstance(r.get('id'), str) or not r.get('id'):
            issues.append(_issue('RECORD_NO_ID', None, f'{i} 番目の記録に id が無い'))
            buildable = False
            continue
        if r.get('result') not in RESULTS:
            issues.append(_issue('RESULT_UNKNOWN', r['id'], f'結果が不明：{r.get("result")!r}'))
        sc = r.get('scope')
        if not (isinstance(sc, list) and sc and all(isinstance(x, str) and x in SCOPES for x in sc) and len(set(sc)) == len(sc)):
            issues.append(_issue('SCOPE_INVALID', r['id'], f'scope が 2.3節の語の配列でない：{sc!r}'))
        if r['id'] in by_id:
            issues.append(_issue('DUP_ID', r['id'], 'id が系列の中で重複'))
            buildable = False
        by_id.setdefault(r['id'], r)
    targets = {}
    for r in records:
        if not isinstance(r, dict) or 'corrects' not in r:
            continue
        t = r['corrects']
        if t == r.get('id'):
            issues.append(_issue('CORRECTS_CYCLE', r.get('id'), '自分自身を訂正している'))
            buildable = False
            continue
        if t not in by_id:
            code = 'CORRECTS_OTHER_TRACK' if t in other_ids else 'CORRECTS_UNKNOWN'
            issues.append(_issue(code, r.get('id'), f'訂正する記録 {t} がこの系列に無い'))
            buildable = False
            continue
        if not r.get('corrected_on') or not r.get('correction_note'):
            issues.append(_issue('CORRECTION_FIELDS', r.get('id'), '訂正の記録に corrected_on・correction_note が無い'))
        targets.setdefault(t, []).append(r.get('id'))
    for t, ks in targets.items():
        if len(ks) > 1:
            issues.append(_issue('CORRECTS_CONFLICT', t, f'同じ記録を {len(ks)} 件が直接訂正している：{", ".join(ks)}'))
            buildable = False
    # corrects の循環
    for r in records:
        if not isinstance(r, dict) or 'corrects' not in r:
            continue
        seen, cur = set(), r
        while isinstance(cur, dict) and 'corrects' in cur:
            if cur.get('id') in seen:
                issues.append(_issue('CORRECTS_CYCLE', r.get('id'), 'corrects をたどると循環する'))
                buildable = False
                break
            seen.add(cur.get('id'))
            cur = by_id.get(cur['corrects'])
    # 専門家の記録の訂正は、元の記録と同じ reviewer だけ（4.3節）
    if track == 'expert' and buildable:
        for r in records:
            if isinstance(r, dict) and 'corrects' in r:
                root = _root(r, by_id)
                if root is not None and r.get('reviewer') != root.get('reviewer'):
                    issues.append(_issue('CORRECTS_OTHER_REVIEWER', r.get('id'),
                                         f'専門家の記録 {root.get("id")} を別の確認者が訂正している'))
    # 重複を除く
    uniq, seen = [], set()
    for x in issues:
        key = (x['code'], x['id'])
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    return uniq, buildable


def _root(rec, by_id):
    """訂正の記録をたどって、訂正されている元の記録を返す（循環のときは None）"""
    seen, cur = set(), rec
    while isinstance(cur, dict) and 'corrects' in cur:
        if cur.get('id') in seen:
            return None
        seen.add(cur.get('id'))
        cur = by_id.get(cur['corrects'])
    return cur


def effective(records):
    """判定用の表示（4.4節）：訂正された記録を、元の id のまま最後の訂正の内容に置き換え、訂正の記録そのものは除いた
    新しい一覧を返す（元の順序）。原本は変えない。系列が壊れていて作れないときは QualityError"""
    issues, ok = _raw_checks(records)
    if not ok:
        raise QualityError('判定用の表示を作れない：' + '、'.join(f'{x["code"]}({x["id"]})' for x in issues))
    by_id = {r['id']: r for r in records}
    corrected_by = {r['corrects']: r['id'] for r in records if 'corrects' in r}
    out = []
    for r in records:
        if 'corrects' in r:
            continue                                   # 訂正の記録は別の記録として出さない
        chain, cur = [], r['id']
        while cur in corrected_by:                     # 多段の訂正：最後まで
            cur = corrected_by[cur]
            chain.append(cur)
        if chain:
            final = by_id[chain[-1]]
            v = {k: json.loads(json.dumps(x)) for k, x in final.items() if k not in ('corrects', 'corrected_on', 'correction_note')}
            v['id'] = r['id']
            v['_corrected_by'] = list(chain)
        else:
            v = json.loads(json.dumps(r))
        out.append(v)
    return out


def check_track(records, other=None, track=None):
    """系列の検査（4.1・4.3節）。原本の検査のあと、判定用の表示で follows を検査し直す。問題の一覧を返す（空なら合格）。
    other：もう一方の系列の記録（系列をまたぐ参照を見分けるため）。track：'ai' か 'expert'"""
    issues, buildable = _raw_checks(records, other, track)
    if not buildable:
        return issues
    view = effective(records)
    vid = {r['id']: r for r in view}
    corr_ids = {r['id'] for r in records if 'corrects' in r}
    other_ids = {r.get('id') for r in (other or []) if isinstance(r, dict)}
    for r in view:
        f = r.get('follows')
        if f is None:
            continue
        if f == r['id']:
            issues.append(_issue('FOLLOWS_CYCLE', r['id'], '自分自身に follows している'))
        elif f in corr_ids:
            issues.append(_issue('FOLLOWS_TO_CORRECTION', r['id'], f'follows が訂正の記録 {f} を指している（元の記録の id を指す）'))
        elif f not in vid:
            code = 'FOLLOWS_OTHER_TRACK' if f in other_ids else 'FOLLOWS_UNKNOWN'
            issues.append(_issue(code, r['id'], f'follows の先 {f} がこの系列に無い'))
        elif str(r.get('date', '')) < str(vid[f].get('date', '')):
            issues.append(_issue('DATE_ORDER', r['id'], f'日付が follows の先 {f} より前'))
    for r in view:                                     # follows の循環
        seen, cur = [], r
        while isinstance(cur, dict) and cur.get('follows') in vid:
            if cur['id'] in seen:
                issues.append(_issue('FOLLOWS_CYCLE', r['id'], 'follows をたどると循環する'))
                break
            seen.append(cur['id'])
            cur = vid[cur['follows']]
    uniq, seen = [], set()
    for x in issues:
        key = (x['code'], x['id'])
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    return uniq


def findings(records, current_rev):
    """各指摘（needs_revision・rejected）を1件ずつ、解決済みか未解決かに分ける（4.1節）。
    戻り値：{id: {'result', 'rev', 'resolved': bool, 'by': 解決した記録の id か None}}。判定用の表示で計算する"""
    view = effective(records)
    vid = {r['id']: r for r in view}
    memo = {}

    def path_to(s, target):
        """s から follows をたどって target に着けば、その間の記録の id（s と target を除く）。着かなければ None"""
        mids, seen, cur = [], {s['id']}, s.get('follows')
        while cur in vid and cur not in seen:
            if cur == target:
                return mids
            mids.append(cur)
            seen.add(cur)
            cur = vid[cur].get('follows')
        return None

    def resolver(rid, stack=()):
        if rid in memo:
            return memo[rid]
        if rid in stack:
            return None
        R = vid[rid]
        found = None
        for S in view:
            if S['id'] == rid or S.get('result') != 'ok':
                continue
            if S.get('rev') != current_rev or S.get('rev') == R.get('rev'):
                continue                                   # 条件3：今の版で、修正のあとの版
            mids = path_to(S, rid)
            if mids is None:
                continue                                   # 条件1：S から R に着く（別の枝・follows の無い ok は着かない）
            if all(vid[m].get('result') not in FINDING or resolver(m, stack + (rid,)) is not None for m in mids):
                found = S['id']                            # 条件4：途中の指摘はすべて解決済み
                break
        memo[rid] = found
        return found

    out = {}
    for r in view:
        if r.get('result') in FINDING:
            by = resolver(r['id'])
            out[r['id']] = {'result': r['result'], 'rev': r.get('rev'), 'resolved': by is not None, 'by': by}
    return out


def valid_ok(records, current_rev, required=()):
    """今の版に対する有効な ok の id の一覧（判定用の表示で。follows の無い ok も数える）。
    required：段階の合格に数えるのに必要な確認の範囲（2.3節。D2）。範囲が足りない ok は数えない"""
    return [r['id'] for r in effective(records) if r.get('result') == 'ok' and r.get('rev') == current_rev
            and all(x in (r.get('scope') or []) for x in required)]


# ------------------------------------------------------------------ 置き場所（3.3節）

def tracks_of(obj, kind):
    """(ai の原本, expert の原本, 公開状態)。新しい形の欄が無ければ空の系列（旧形式は legacy としてだけ読む）"""
    if kind in ('problem', 'sim'):
        box = obj.get('quality') if isinstance(obj.get('quality'), dict) else {}
        status = box.get('status')
    elif kind in ('atlas', 'technique'):
        box = obj.get('review') if isinstance(obj.get('review'), dict) else {}
        status = obj.get('status')
    else:
        raise QualityError(f'対象の種類が不明：{kind}')
    ai = box.get('ai') if isinstance(box.get('ai'), list) else []
    ex = box.get('expert') if isinstance(box.get('expert'), list) else []
    return ai, ex, status


# ------------------------------------------------------------------ 検証状態（3.2節）

def _track_state(records, other, track, rev, kind=None):
    issues = check_track(records, other, track)
    if issues:
        return {'valid': False, 'issues': issues, 'ok': [], 'open': [], 'findings': {}}
    fs = findings(records, rev)
    return {'valid': True, 'issues': [], 'ok': valid_ok(records, rev, REQUIRED_SCOPE.get((kind, track), ())),
            'open': [k for k, v in fs.items() if not v['resolved']], 'findings': fs}


def verification(obj, kind, l1=None, *, fields=None, code_rev=None):
    """検証状態を段階ごとに計算する（保存しない）。legacy は読まない。l1 を省略すると not_run"""
    l1 = 'not_run' if l1 is None else l1
    if l1 not in L1_VALUES:
        raise QualityError(f'L1 の値が不明：{l1!r}')
    rev = compute_rev(obj, kind, fields=fields, code_rev=code_rev)
    ai, ex, status = tracks_of(obj, kind)
    a = _track_state(ai, ex, 'ai', rev, kind)
    e = _track_state(ex, ai, 'expert', rev, kind)
    if e['valid'] and e['ok']:
        label = '専門家確認済み'
    elif a['valid'] and a['ok']:
        label = 'AI確認済み'
    elif l1 == 'pass':
        label = '独立検算済み'
    else:
        label = '未検証'
    return {'kind': kind, 'rev': rev, 'status': status, 'l1': l1, 'ai': a, 'expert': e, 'label': label}


# ------------------------------------------------------------------ 公開の関門（2・2.2節）

# 対象の種類ごとの条件（2節の表）。問題の L1・L2 は欄の構成（2.2.1節。D3）で決まる
GATE_RULES = {
    'problem':   {'l1': 'composition', 'l2': 'composition', 'l3': False, 'open': 'warn'},
    'atlas':     {'l1': None,          'l2': True,          'l3': True,  'open': 'reject'},
    'technique': {'l1': None,          'l2': True,          'l3': True,  'open': 'reject'},
    'sim':       {'l1': True,          'l2': True,          'l3': True,  'open': 'reject'},
}
L1_REASON = {'not_run': 'L1_NOT_RUN', 'stale': 'L1_STALE', 'fail': 'L1_FAIL', 'not_applicable': 'L1_INCONSISTENT'}
# 経過措置が有効なとき警告に下げる理由（5.1.7節）。L0_*・COMPOSITION_UNKNOWN・L1_INCONSISTENT は下げない
TRANSITION_DOWNGRADE = ('L1_NOT_RUN', 'L1_STALE', 'L1_FAIL', 'L2_MISSING')


def composition_ok(c):
    """欄の構成 {'l1': L1 で確かめられる欄の数, 'other': それ以外の欄の数}（2.2.1節）が読めるか"""
    return (isinstance(c, dict) and set(c) == {'l1', 'other'} and all(isinstance(c[k], int) and not isinstance(c[k], bool)
            and c[k] >= 0 for k in c) and c['l1'] + c['other'] > 0)


def gate(obj, kind, l0, l1, composition=None, *, transition=False, fields=None, code_rev=None):
    """公開状態を published にしてよいか。l0（'pass'・'fail'）は必須で、それ以外（None など）は L0_MISSING。
    l1 は 'pass'・'fail'・'stale'・'not_run'・'not_applicable'（None は not_run）。
    composition は問題の欄の構成 {'l1': n, 'other': m}（2.2.1節。読めない・分類できない欄があれば None → COMPOSITION_UNKNOWN）。
    transition は経過措置が有効か（tools/transition.py が判定する。5.1.7節）。問題以外では使わない。
    戻り値：{'allowed': bool, 'reasons': [...], 'warnings': [...], 'transition_removable': bool}。理由はすべて列挙する"""
    if kind not in GATE_RULES:
        raise QualityError(f'対象の種類が不明：{kind}')
    if transition and kind != 'problem':
        raise QualityError('経過措置は問題だけ（5.1.1節）')
    rule = GATE_RULES[kind]
    reasons, warnings = [], []
    if l0 == 'fail':
        reasons.append('L0_FAIL')
    elif l0 != 'pass':
        reasons.append('L0_MISSING')                     # 省略・不明は不合格（2.2節）
    l1 = 'not_run' if l1 is None else l1
    if l1 not in L1_VALUES:
        raise QualityError(f'L1 の値が不明：{l1!r}')
    v = verification(obj, kind, l1, fields=fields, code_rev=code_rev)
    if not v['ai']['valid'] or not v['expert']['valid']:
        reasons.append('L0_RECORDS_INVALID')            # 記録の検査は L0（4.5節）。壊れた記録では判定しない
    need_l1, need_l2 = rule['l1'], rule['l2']
    if kind == 'problem':
        if composition_ok(composition):
            need_l1, need_l2 = composition['l1'] > 0, composition['other'] > 0   # D3：混ざった問題は両方
        else:
            reasons.append('COMPOSITION_UNKNOWN')       # 分類できない欄があれば通さない（2.2.1節）
            need_l1, need_l2 = True, True
    if need_l1 and l1 != 'pass':
        reasons.append(L1_REASON[l1])
    if need_l2 and not (v['ai']['valid'] and v['ai']['ok']):
        reasons.append('L2_MISSING')
    # L3（問題には要求しない。警告もしない）
    if rule['l3'] and not (v['expert']['valid'] and v['expert']['ok']):
        reasons.append('L3_MISSING')
    # 未解決の指摘
    for track, code in (('ai', 'OPEN_FINDING_AI'), ('expert', 'OPEN_FINDING_EXPERT')):
        if v[track]['valid'] and v[track]['open']:
            (warnings if rule['open'] == 'warn' else reasons).append(code)
    removable = False
    if transition:
        down = [r for r in reasons if r in TRANSITION_DOWNGRADE]
        reasons = [r for r in reasons if r not in TRANSITION_DOWNGRADE]
        warnings = ['TRANSITIONAL'] + down + warnings
        removable = not down and not reasons             # 経過措置なしでも通る（5.1.7節：「外せる」と報告）
    return {'allowed': not reasons, 'reasons': reasons, 'warnings': warnings, 'transition_removable': removable}


def expert_reviewed(obj, kind):
    """アプリの表示用の「人による確認を受けた」（data/ の reviewed）。旧記録の reviewed は使わず、記録から計算する（5節）"""
    return verification(obj, kind)['label'] == '専門家確認済み'


def strip_quality(obj):
    """配信用のデータから品質の記録（公開状態・確認の記録・旧記録）を除き、表示用の reviewed だけを残す"""
    return {k: v for k, v in obj.items() if k not in ('status', 'review', 'reviewed')}


# ------------------------------------------------------------------ スキーマ
def schema_validator(name, root=ROOT):
    """tools/schema/<name>.schema.json の検査器。品質の共通の定義（quality・quality-v2）への参照を解決する"""
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    S = Path(root) / 'tools' / 'schema'
    docs = [json.loads((S / f'{n}.schema.json').read_text(encoding='utf-8')) for n in ('quality', 'quality-v2')]
    reg = Registry().with_resources([(d['$id'], Resource.from_contents(d)) for d in docs])
    return Draft202012Validator(json.loads((S / f'{name}.schema.json').read_text(encoding='utf-8')), registry=reg)


# ------------------------------------------------------------------ 追記だけの検査（4.3節）

def append_only(prev, cur):
    """原本どうしを比べる：前回の id がすべて残る・その内容が完全一致・違いは新しい id の追加だけ。問題の一覧を返す"""
    issues = []
    cur_by = {}
    for r in cur:
        if isinstance(r, dict) and 'id' in r:
            cur_by.setdefault(r['id'], r)
    for r in prev:
        rid = r.get('id') if isinstance(r, dict) else None
        if rid not in cur_by:
            issues.append(_issue('REMOVED', rid, '前回あった記録が無い（削除か id の付け替え）'))
        elif cur_by[rid] != r:
            keys = sorted(k for k in set(r) | set(cur_by[rid]) if r.get(k, _MISSING) != cur_by[rid].get(k, _MISSING))
            issues.append(_issue('CHANGED', rid, '前回あった記録の内容が変わった：' + '・'.join(keys)))
    return issues


def append_only_obj(prev_obj, cur_obj, kind):
    """対象の2つの系列をまとめて検査する"""
    pa, pe, _ = tracks_of(prev_obj, kind)
    ca, ce, _ = tracks_of(cur_obj, kind)
    return [dict(x, track='ai') for x in append_only(pa, ca)] + [dict(x, track='expert') for x in append_only(pe, ce)]


# ------------------------------------------------------------------ 読むだけの報告

def _counter(values):
    out = {}
    for v in values:
        k = json.dumps(v, ensure_ascii=False, sort_keys=True)
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def report(root=ROOT):
    """今の content/ を読む。何も書き込まない。旧形式は legacy として読み、検証状態にはしない"""
    C = Path(root) / 'content'
    lines = []
    probs = []
    for f in sorted((C / 'problems').glob('*.json')):
        for p in json.loads(f.read_text(encoding='utf-8')):
            probs.append((f.name, p))
    main = [p for n, p in probs if n != 'builtin.json']
    builtin = [p for n, p in probs if n == 'builtin.json']
    q = [p.get('quality') or {} for p in main]
    lines.append(f'問題：{len(main)}問（内蔵問題 {len(builtin)}問は別）')
    lines.append(f'  公開状態（今の quality.status）：{_counter(x.get("status") for x in q)}')
    old = lambda x, k: x.get(k, (x.get('legacy') or {}).get(k))  # noqa: E731  移行の前は quality の直下、後は quality.legacy
    lines.append(f'  旧記録 checks（移行の後は quality.legacy）：{_counter(old(x, "checks") for x in q)}')
    lines.append(f'  旧記録 verified（移行の後は quality.legacy）：{_counter(old(x, "verified") for x in q)}')
    lines.append(f'  経過措置の印 quality.transition：{sum(1 for x in q if x.get("transition"))}問')
    lines.append(f'  新しい形の記録（quality.ai・quality.expert）：AI {sum(len(x.get("ai") or []) for x in q if isinstance(x.get("ai"), list))}件・'
                 f'専門家 {sum(len(x.get("expert") or []) for x in q if isinstance(x.get("expert"), list))}件')
    labels = _counter(verification(p, 'problem')['label'] for p in main)
    lines.append(f'  検証状態（L1 は未実行として計算。旧記録は使わない）：{labels}')
    items = []
    for f in sorted((C / 'atlas').glob('*.json')):
        items += json.loads(f.read_text(encoding='utf-8')).get('items', [])
    lines.append(f'図鑑の項目：{len(items)}項目')
    lines.append(f'  公開状態（項目の status）：{_counter(it.get("status") for it in items)}')
    lines.append(f'  旧記録 reviewed（移行の後は review.legacy）：{_counter(it.get("reviewed", ((it.get("review") or {}).get("legacy") or {}).get("reviewed")) for it in items)}')
    lines.append(f'  新しい形の記録（review.ai・review.expert）：{sum(len((it.get("review") or {}).get("ai") or []) + len((it.get("review") or {}).get("expert") or []) for it in items)}件')
    lines.append(f'  検証状態：{_counter(verification(it, "atlas")["label"] for it in items)}')
    tp = C / 'techniques.json'
    techs = json.loads(tp.read_text(encoding='utf-8')).get('techniques', []) if tp.exists() else []
    lines.append(f'解法カード：{len(techs)}枚')
    if techs:
        lines.append(f'  旧記録 reviewed：{_counter(t.get("reviewed") for t in techs)}')
        lines.append(f'  検証状態：{_counter(verification(t, "technique")["label"] for t in techs)}')
    lines.append('シミュレーター：0（定義の書式は未定。quality-standards.md 12節）')
    ok_total = sum(1 for p in main if verification(p, 'problem')['label'] != '未検証') + \
        sum(1 for it in items if verification(it, 'atlas')['label'] != '未検証') + \
        sum(1 for t in techs if verification(t, 'technique')['label'] != '未検証')
    lines.append(f'新しい形の合格の記録をもつ対象：{ok_total}件')
    return '\n'.join(lines)


if __name__ == '__main__':
    if '--report' in sys.argv[1:]:
        print(report())
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
