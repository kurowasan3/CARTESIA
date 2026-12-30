#!/usr/bin/env python3
"""問題の図（tools/figsrc.py）が，問題の答え・化学と食い違っていないかを確かめる（図の描画はしない。rdkit は要らない）。

1. 曲線を描く関数の値が，その図を付けた問題の「入力用の答え」と一致する
2. 立体の図：SN2 の図の置換基の位置から CIP 順位で R/S を計算する。いす形の座標から結合の向きを確かめる
3. 反応機構の図：原子・電荷の数と，臭素付加・E2 の立体が答えと合う
4. すべての図に代替テキストがある（figs/*.svg の <title> と figsrc.py が同じ）。content で使う図がある
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import figsrc as F  # noqa: E402
from build_app_data import figure_alt  # noqa: E402

bad, n = [], 0


def ok(cond, msg):
    global n
    n += 1
    if not cond:
        bad.append(msg)


P = {}
for f in (ROOT / 'content/problems').glob('*.json'):
    for p in json.loads(f.read_text(encoding='utf-8')):
        P[p['id']] = p


def spec(pid, k):
    """入力用の答えの (k) の行にある最初の数（ラベルと単位を除く）"""
    line = next(x for x in P[pid]['grading']['spec'].split('\n') if x.startswith(f'({k})'))
    line = re.sub(r'\[[^\]]*\]', '', line[3:]).split('：')[-1]
    return [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?(?:e-?\d+)?', line)]


def near(a, b, tol, msg):
    ok(abs(a - b) <= tol, f'{msg}：図 {a:.5g}・答え {b:.5g}')


# 1. 曲線と答え
for k, v in ((1, 0), (2, 12.5), (3, 25)):
    near(F.weak_acid_pH(v), spec('AN-01-003', k)[0], 0.012, f'滴定曲線 {v} mL の pH')
ph = [i / 100 for i in range(1401)]
for k, j in ((1, 1), (2, 2)):
    near(max(ph, key=lambda x: F.phosphate_alpha(x)[j]), spec('AN-01-004', k)[0], 0.015, 'リン酸の分布の山')
r = F.phosphate_alpha(7.40)
near(r[2] / r[1], spec('AN-01-004', 3)[0], 0.01, 'pH 7.40 の比')
for d, want in ((4, spec('CO-02-005', 1)[0]), (9, spec('CO-02-005', 1)[1]), (3, spec('CO-02-005', 3)[0]), (8, spec('CO-02-005', 3)[1]), (0, 0), (5, 0), (10, 0)):
    near(F.cfse_hs(d), want, 1e-9, f'd{d} の CFSE')
xs, chi = F.cv_reversible(dx=0.04)
h = len(xs) // 2
c, a = max(range(h), key=lambda i: chi[i]), min(range(h, len(xs)), key=lambda i: chi[i])
near(chi[c], 0.4463, 0.004, 'CV のピーク電流（ランドルズ＝セブチックの係数）')
near((xs[a] - xs[c]) * 25.68, spec('EC-04-005', 3)[0], 3.0, 'CV のピーク電位差')
coef, eps = F.butadiene()
near(2 * sum(eps[:2]), 2 * math.sqrt(5), 1e-9, 'ブタジエンの全 π 電子エネルギー（β の係数）')
near(2 * sum(eps[:2]) - 4, spec('QC-05-002', 3)[0], 5e-4, '非局在化エネルギー')
for k in range(4):
    near(sum(x * x for x in coef[k]), 1, 1e-9, '係数の規格化')
    ok(sum(coef[k][i] * coef[k][i + 1] < 0 for i in range(3)) == k, f'ブタジエンの軌道 {k + 1} の節の数')
    hc = [sum(coef[k][j] for j in (i - 1, i + 1) if 0 <= j < 4) for i in range(4)]
    ok(all(abs(hc[i] - eps[k] * coef[k][i]) < 1e-9 for i in range(4)), f'ブタジエンの軌道 {k + 1} が固有ベクトル')
xb = F.binodal(3)
near(xb, 0.0707, 5e-4, 'A=3 の共存組成')
ok(xb < 0.5 * (1 - math.sqrt(1 / 3)), '共存組成はスピノーダルの外側')
NJ = lambda J: (2 * J + 1) * math.exp(-1.93 * J * (J + 1) / 207)
ok(max(range(30), key=NJ) == spec('SP-01-003', 2)[0], '最も占有数の大きい J')

# 2. 立体
PRIORITY = {'Br': 4, 'OH': 4, 'C2H5': 3, 'CH3': 2, 'H': 1}   # CIP 順位（2-ブロモブタン・2-ブタノールの C2）


def cip(L):
    v = [L[k] for k in sorted(L, key=lambda k: -PRIORITY[k])][:3]
    (a1, a2, a3), (b1, b2, b3), (c1, c2, c3) = v
    det = a1 * (b2 * c3 - b3 * c2) - a2 * (b1 * c3 - b3 * c1) + a3 * (b1 * c2 - b2 * c1)
    return 'S' if det > 0 else 'R'   # 右手系（x 右・y 上・z 手前）で，最下位の反対側から見て 1→2→3 が反時計回りなら S


# 判定そのものの確かめ：H を奥に置き，手前から見て時計回りなら R
ok(cip({'Br': (0, 1, 0.3), 'C2H5': (0.9, -0.5, 0.3), 'CH3': (-0.9, -0.5, 0.3), 'H': (0, 0, -1)}) == 'R', 'CIP の判定の向き')
ok(cip(F.sn2_ligands(-1)) == 'R', 'SN2 の図の出発物が R')
ok(cip(F.sn2_ligands(1)) == 'S', 'SN2 の図の生成物が S')
ok('記述：S' in P['OR-04-002']['grading']['spec'], 'OR-04-002 (1) の答えが S')
A = F.chair_atoms()
dot = lambda u, v: sum(x * y for x, y in zip(u, v))
for k in range(6):
    c0, ax, eq = A[k]
    d = [math.dist(c0, A[(k + j) % 6][0]) for j in (1, 2)]
    ok(1.48 < d[0] < 1.58, f'いす形の C–C {d[0]:.3f} Å')
    for w in (ax, eq):
        for j in (1, 5):
            u = [A[(k + j) % 6][0][i] - c0[i] for i in range(3)]
            ang = math.degrees(math.acos(dot(u, w) / math.hypot(*u) / math.hypot(*w)))
            ok(104 < ang < 115, f'いす形の結合角 {ang:.1f}°')

# 2b. 反応機構の図：描くと，反応の前後の原子・電荷の数と原子価が確かめられる（合わなければ例外で止まる）
MECH = ['or-hbr-markov', 'or-bromonium', 'or-methyl-shift', 'or-hydroboration', 'or-sigma-complex', 'or-fc-mech', 'or-benzyne', 'or-aldol-mech',
        'or-ester-hydrolysis', 'or-grignard-ester', 'or-pinacol', 'or-e2-menthyl',
        'or-epoxide-opening', 'or-hbr-diene', 'or-enol-chelate', 'or-hofmann-curtius', 'or-mclafferty', 'or-endo-exo', 'or-cope-chair']
for name in MECH:
    try:
        now = F.FIGS[name]().svg(F.ALT[name])
        ok(now == (ROOT / 'figs' / f'{name}.svg').read_text(encoding='utf-8'), f'{name}: figs/ が古い → python3 tools/figsrc.py {name}')
    except ValueError as e:
        ok(False, f'{name}: {e}')
try:
    F.balance('検査の確かめ', [F.chem('HBr')], [F.chem('Br^-')])
    ok(False, 'balance が，合わない反応を見逃す')
except ValueError:
    ok(True, '')
iso = {k: {F.BR_ADD[k, h] for h in (2, 3)} for k in ('cis', 'trans')}
ok(iso['cis'] == {('R', 'R'), ('S', 'S')} and len(iso['cis']) == spec('OR-05-002', 1)[0], f'cis-2-ブテンの生成物 {iso["cis"]}')
ok(iso['trans'] == {('R', 'S'), ('S', 'R')} and spec('OR-05-002', 2)[0] == 1, f'trans-2-ブテンの生成物（メソ） {iso["trans"]}')
ok(F.beta_axial(F.menthyl(True)) == [2, 4] and F.beta_axial(F.menthyl(False)) == [2], 'メンチルの反対向きのアキシアル H')
flip = {'a': 'e', 'e': 'a'}   # 環反転した塩化メンチルを戻すと Cl・CH3・iPr がすべてエクアトリアル
ok(all(v['a'] == 'H' for v in ({k: s[flip[k]] for k in s} for s in F.menthyl(False).values())), '塩化メンチルの安定な配座')

out = {k: {key: (c['C'], c['H'], c['N'], c['O']) for key, c in v.items()} for k, v in F.ORG_OUT.items()}
ok(out['or-epoxide-opening'] == {'塩基性': (5, 12, 0, 2), '酸性': (5, 12, 0, 2)}, 'エポキシドの開環の生成物の分子式')
ok(out['or-enol-chelate']['ケト'] == out['or-enol-chelate']['エノール'] == (5, 8, 0, 2), 'ケト形とエノール形は異性体')
for i, name in ((1, 'アミン'), (2, 'イソシアナート'), (3, 'アミン')):   # 図の分子式が答えの欄と合う
    nc, nh, _nn, no = out['or-hofmann-curtius'][name]
    want = f'C{nc}H{nh}N' + ('O' if no else '')
    line = next(x for x in P['OR-09-007']['grading']['spec'].split('\n') if x.startswith(f'({i})'))
    ok(want in line.replace('_', '').replace('{', '').replace('}', ''), f'OR-09-007 ({i})：図は {want}，答えは {line}')
for i, mz in ((1, 58), (3, 72)):
    nc, nh, _nn, no = out['or-mclafferty'][mz]
    ok(12 * nc + nh + 16 * no == mz == spec('OR-10-009', i)[0], f'OR-10-009 ({i})：m/z {mz}')
ok(all(f'${F.HBR_DIENE[k]:.1f}\\,' in P['OR-05-008']['statement']['tex'] for k in ('TS', 'P')), 'OR-05-008 の差が問題文と違う')
ok(F.cope(F.COPE['メソ体']) == (('R', 'S'), ('E', 'Z')), f'コープ転位（メソ体） {F.cope(F.COPE["メソ体"])}')
rs, ez = F.cope(F.COPE['ラセミ体'])
ok(rs[0] == rs[1] and ez == ('E', 'E'), f'コープ転位（ラセミ体） {rs} {ez}')
ok(set(F.cope({3: 'a', 4: 'a'})[1]) == {'Z'}, 'コープ転位：両方アキシアルなら (Z,Z)')
for endo in (True, False):   # 無水物のカルボニル炭素に近いのは，エンドでは二重結合（C6），エキソでは CH2 の橋（C7）
    a = F.norbornene(endo)
    ok((math.dist(a['Q2'], a['C6']) < math.dist(a['Q2'], a['C7'])) == endo, f'エンド・エキソの向き（endo={endo}）')

# 2d. CO2 の相図：3本の曲線が三重点で出会い，蒸発曲線は臨界点で終わる。融解曲線はほぼ垂直
near(F.co2_melt(216.6), 5.18, 1e-9, '融解曲線の始点')
near(F.co2_vapor(216.6), 5.18, 1e-9, '蒸発曲線の始点')
near(F.co2_vapor(304.1), 73.8, 1e-9, '蒸発曲線の終点')
near(F.co2_vapor(273.15), 34.9, 0.35, '0 °C の蒸気圧（資料は 34.9 bar）')
near(F.bisect(lambda t: F.co2_melt(t) - 90, 216.6, 230), 218.4, 0.05, '90 bar の融点')

# 2c. 図鑑だけで使う図：曲線を描く関数が，その項目の式を満たす（微分は差分で求める）
W, hh = F.WATER, 1e-3
near(F.water_entropy(W['Tf']) - F.water_entropy(W['Tf'] - 1e-9), W['Hf'] / W['Tf'], 1e-3, '融解エントロピー')
near(F.water_entropy(W['Tb']) - F.water_entropy(W['Tb'] - 1e-9), W['Hv'] / W['Tb'], 1e-3, '蒸発エントロピー')
near((F.water_entropy(300 + hh) - F.water_entropy(300 - hh)) / (2 * hh) * 300, W['Cl'], 1e-3, 'T dS/dT = Cp')
for rx, lab in ((F.AMMONIA, 'アンモニア合成'), (F.N2O4, 'N2O4 の解離')):
    for t in (300, 450):
        dif = lambda g: (g(t + hh) - g(t - hh)) / (2 * hh)
        near(dif(lambda x: F.dG(rx, x)), -rx['S'], 1e-4, f'{lab}：∂G/∂T = −S')
        near(dif(lambda x: F.dG(rx, x) / x) * -t * t, rx['H'], 1, f'{lab}：ギブズ＝ヘルムホルツの式')
        near(dif(lambda x: F.lnK(rx, x)) * F.R_GAS * t * t, rx['H'], 1, f'{lab}：ファントホッフの式')
for name, (hv, tb) in F.VAPOR.items():
    near(F.vapor_p(name, tb), 1.013, 1e-9, f'{name}の標準沸点')
    near((math.log(F.vapor_p(name, 300 + hh)) - math.log(F.vapor_p(name, 300 - hh))) / (2 * hh) * F.R_GAS * 9e4, hv, 1, f'{name}：クラウジウス＝クラペイロンの式')
for b0 in (0, 0.5, 0.9):
    near(F.quotient(b0, 60), 3, 1e-6, f'はじめの B が {b0} のときの平衡')
for t in (0.5, 1, 3):
    a, i, p_, ss = F.chain_abc(t)
    near((F.chain_abc(t + hh)[1] - F.chain_abc(t - hh)[1]) / (2 * hh), a - 10 * i, 1e-5, '中間体の速度式')
    ok(abs(ss / i - 1) < 0.13, f'定常状態近似と厳密解の差 {ss / i - 1:.3f}')
near(F.nernst_shift(1, 1), -59.16, 0.01, 'ネルンストの式 n=1')
near(F.nernst_shift(1, 2), -29.58, 0.01, 'ネルンストの式 n=2')
sl = [F.MU[k][0] for k in ('固体', '液体', '気体')]
ok(0 < sl[0] < sl[1] < sl[2], '化学ポテンシャルの傾き（モルエントロピー）は 固体＜液体＜気体')
for x, st in ((0.2, '固体'), (0.55, '液体'), (0.9, '気体')):
    ok(min(F.MU, key=lambda k: F.mu(k, x)) == st, f'x={x} で安定な相は {st}')

# 4. 代替テキストと図のファイル
for name in F.FIGS:
    alt = figure_alt(name)
    ok(alt and len(alt) >= 12, f'{name}: 代替テキストが無いか短すぎる')
    ok(alt == F.ALT[name], f'{name}: figs/ の <title> と figsrc.py の alt が違う → python3 tools/figsrc.py {name}')
used = {im['id'] for p in P.values() for im in p.get('images') or []}
atlas = [x for f in (ROOT / 'content/atlas').glob('*.json') for x in json.loads(f.read_text(encoding='utf-8'))['items']]
ok(all(x.get('figure') for x in atlas), f'図の無い図鑑の項目 {[x["id"] for x in atlas if not x.get("figure")]}')
used |= {x['figure']['id'] for x in atlas if x.get('figure')}
ok(used <= set(F.FIGS), f'figsrc.py に無い図を使っている {sorted(used - set(F.FIGS))}')
files = {f.stem for f in (ROOT / 'figs').glob('*.svg')}
ok(files == set(F.FIGS), f'figs/ と figsrc.py の図の名前が違う {sorted(files ^ set(F.FIGS))}')
ok(files == used, f'どの問題にも図鑑にも付いていない図 {sorted(files - used)}')

for b in bad:
    print('✗', b)
print(f'figure_values_test: {n - len(bad)} / {n} 件 OK')
sys.exit(1 if bad else 0)
