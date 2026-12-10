"""問題の絵の図（figs/<名前>.svg）をまとめて描く。管理表の「図」列からは名前で参照する。

    python3 tools/figsrc.py            … すべて描き直す
    python3 tools/figsrc.py or-da      … 名前の一部が合うものだけ

図を足すときは，下に @fig('名前') の関数を1つ書く（構造式は Fig.mol に SMILES を渡すだけで描ける）。
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemfig import ACC, ACC2, GRID, INK, Fig  # noqa: E402

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn
        return fn
    return deco


# ---------------------------------------------------------------- 立体（結晶の単位格子・八面体）
def proj(x, y, z, ox, oy, s):
    """斜投影：x 右，y 上，z 奥"""
    return ox + s * (x + 0.42 * z), oy - s * (y + 0.30 * z)


def cube_edges(f, ox, oy, s):
    P = lambda *p: proj(*p, ox, oy, s)
    for a in (0, 1):
        for b in (0, 1):
            back = (a == 0 and b == 1)   # 見えにくい辺は点線
            f.line(*P(0, a, b), *P(1, a, b), w=1.1, color='#6b7c7a', dash='4 3' if (a == 0 and b == 1) else None)
            f.line(*P(a, 0, b), *P(a, 1, b), w=1.1, color='#6b7c7a', dash='4 3' if (a == 0 and b == 1) else None)
            f.line(*P(a, b, 0), *P(a, b, 1), w=1.1, color='#6b7c7a', dash='4 3' if (a == 0 and b == 0) else None)
            del back


def atoms(f, pts, ox, oy, s):
    """pts = [(x,y,z,半径,色)] を奥から順に描く"""
    for x, y, z, r, c in sorted(pts, key=lambda p: (-p[2], p[1])):
        px, py = proj(x, y, z, ox, oy, s)
        f.circle(px, py, r, color=INK, fill=c, sw=1.1)
        f.circle(px - r * 0.3, py - r * 0.3, r * 0.28, color='none', fill='#ffffff', sw=0)


def legend(f, x, y, items):
    for k, (r, c, s) in enumerate(items):
        f.circle(x, y + k * 26, r, color=INK, fill=c, sw=1.1)
        f.text(x + 18, y + k * 26, s, size=13, anchor='start')


@fig('in-perovskite')
def _():
    f = Fig(400, 250)
    ox, oy, s = 70, 205, 150
    cube_edges(f, ox, oy, s)
    pts = [(x, y, z, 15, '#9bb7d4') for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    pts += [(0.5, 0.5, 0.5, 11, ACC)]
    pts += [(0.5, 0.5, z, 8, '#e05a3a') for z in (0, 1)] + [(0.5, y, 0.5, 8, '#e05a3a') for y in (0, 1)] + [(x, 0.5, 0.5, 8, '#e05a3a') for x in (0, 1)]
    atoms(f, pts, ox, oy, s)
    legend(f, 300, 70, [(12, '#9bb7d4', 'Sr'), (10, ACC, 'Ti'), (8, '#e05a3a', 'O')])
    f.text(318, 160, '頂点：Sr', size=12, anchor='start')
    f.text(318, 178, '体心：Ti', size=12, anchor='start')
    f.text(318, 196, '面心：O', size=12, anchor='start')
    return f


@fig('in-fluorite')
def _():
    f = Fig(450, 260)
    ox, oy, s = 60, 215, 160
    cube_edges(f, ox, oy, s)
    pts = [(x, y, z, 12, '#9bb7d4') for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    pts += [(0.5, 0.5, z, 12, '#9bb7d4') for z in (0, 1)] + [(0.5, y, 0.5, 12, '#9bb7d4') for y in (0, 1)] + [(x, 0.5, 0.5, 12, '#9bb7d4') for x in (0, 1)]
    pts += [(x, y, z, 8, '#7cc47c') for x in (0.25, 0.75) for y in (0.25, 0.75) for z in (0.25, 0.75)]
    atoms(f, pts, ox, oy, s)
    legend(f, 300, 90, [(12, '#9bb7d4', 'Ca^{2+}'), (8, '#7cc47c', 'F^-')])
    f.text(300, 160, 'F^- は立方体を', size=12, anchor='start')
    f.text(300, 178, '8等分した小立方体', size=12, anchor='start')
    f.text(300, 196, 'の中心にある', size=12, anchor='start')
    return f


def octa(f, cx, cy, s, ligs, title):
    """八面体錯体。ligs = [上, 下, 右, 左, 手前, 奥] の配位子の文字"""
    V = [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, -1), (0, 0, 1)]
    P = lambda v: (cx + s * (v[0] + 0.55 * v[2]), cy - s * (v[1] + 0.40 * v[2]))
    eq = [V[2], V[4], V[3], V[5]]
    for k in range(4):
        a, b = eq[k], eq[(k + 1) % 4]
        f.line(*P(a), *P(b), w=1, color='#8a9a98', dash='3 3' if (a == V[5] or b == V[5]) else None)
    for ax in (V[0], V[1]):
        for e in eq:
            f.line(*P(ax), *P(e), w=1, color='#8a9a98', dash='3 3' if e == V[5] else None)
    for v, L in zip(V, ligs):
        f.line(cx, cy, *P(v), w=2.2, color=INK)
    f.circle(cx, cy, 13, fill='#f3d9a4', color=INK, sw=1.2)
    f.text(cx, cy + 1, 'Co', size=12)
    for v, L in zip(V, ligs):
        x, y = P(v)
        col = ACC2 if L.startswith('Cl') else INK
        dx = 18 if v[0] > 0 else -18 if v[0] < 0 else (-16 if v[2] < 0 else 16)
        dy = -11 if v[1] > 0 else 11 if v[1] < 0 else (11 if v[2] < 0 else -11)
        f.text(x + dx, y + dy, L, size=13, color=col, weight='bold' if col == ACC2 else 'normal')
    f.text(cx, cy + s + 40, title, size=14)


@fig('co-cis-trans')
def _():
    f = Fig(440, 250)
    octa(f, 110, 105, 66, ['Cl', 'Cl', 'NH_3', 'NH_3', 'NH_3', 'NH_3'], 'trans 形（Cl が向かい合う）')
    octa(f, 325, 105, 66, ['Cl', 'NH_3', 'Cl', 'NH_3', 'NH_3', 'NH_3'], 'cis 形（Cl がとなり合う）')
    return f


# ---------------------------------------------------------------- 装置
def beaker(f, x, y, w, h, level, fill):
    f.rect(x, y + h * (1 - level), w, h * level, color='none', fill=fill, sw=0)
    f.poly([(x, y), (x, y + h), (x + w, y + h), (x + w, y)], w=1.8)
    f.line(x - 5, y, x, y + 4, w=1.8)


@fig('ec-daniell')
def _():
    f = Fig(440, 270)
    beaker(f, 40, 110, 140, 130, 0.72, '#dde7f2')
    beaker(f, 260, 110, 140, 130, 0.72, '#cfe3f7')
    # 電極
    f.rect(85, 70, 22, 150, color=INK, fill='#b8bfc6', sw=1.4)
    f.rect(333, 70, 22, 150, color=INK, fill='#d58b52', sw=1.4)
    f.text(96, 250 + 5, 'ZnSO_4 水溶液', size=12)
    f.text(330, 255, 'CuSO_4 水溶液', size=12)
    f.text(70, 92, 'Zn', size=14, anchor='end')
    f.text(370, 92, 'Cu', size=14, anchor='start')
    # 塩橋
    f.poly([(140, 200), (140, 120), (300, 120), (300, 200)], w=16, color='#e8dfc4')
    f.poly([(140, 200), (140, 120), (300, 120), (300, 200)], w=1.2, color='#9a8b5c', fill='none')
    f.text(220, 92, '塩橋（KNO_3）', size=12)
    # 導線と電圧計
    f.poly([(96, 70), (96, 30), (190, 30)], w=1.6)
    f.poly([(250, 30), (344, 30), (344, 70)], w=1.6)
    f.circle(220, 30, 22, fill='#ffffff', sw=1.6)
    f.text(220, 31, 'V', size=16, weight='bold')
    return f


@fig('gc-combustion')
def _():
    f = Fig(540, 190)
    f.raw('<g transform="translate(20,0)">')
    # 燃焼管
    f.rect(20, 70, 230, 34, r=14, fill='#f4f7f6', sw=1.6)
    f.rect(60, 79, 26, 16, r=3, fill='#c9b48a', sw=1.2)
    f.text(73, 120, '試料', size=12)
    f.rect(130, 74, 100, 26, r=3, fill='#3d3a37', sw=0)
    f.text(180, 120, 'CuO（酸化剤）', size=12)
    f.arrow(0, 87, 22, 87)
    f.text(4, 66, 'O_2', size=13)
    # 加熱
    for xx in (73, 150, 205):
        f.poly([(xx, 152), (xx - 7, 142), (xx - 2, 136), (xx, 128), (xx + 3, 136), (xx + 7, 142), (xx, 152)], w=1.3, color=ACC2, fill='#fbd5b8', close=True)
    f.text(140, 170, 'バーナーで加熱', size=12, color=ACC2)
    # 吸収管 A，B
    f.line(250, 87, 290, 87)
    f.rect(290, 70, 80, 34, r=10, fill='#eef3fb', sw=1.6)
    f.text(330, 87, 'A', size=15, weight='bold')
    f.text(330, 120, '塩化カルシウム', size=12)
    f.line(370, 87, 410, 87)
    f.rect(410, 70, 80, 34, r=10, fill='#f1f6ee', sw=1.6)
    f.text(450, 87, 'B', size=15, weight='bold')
    f.text(450, 120, 'ソーダ石灰', size=12)
    f.arrow(490, 87, 512, 87)
    f.raw('</g>')
    return f


@fig('an-redox-titration')
def _():
    f = Fig(300, 300)
    # ビュレット
    f.rect(130, 10, 22, 170, sw=1.5, fill='#fff7e6')
    f.rect(131, 40, 20, 140, color='none', fill='#f2b37a', sw=0)
    for k in range(8):
        f.line(130, 40 + k * 18, 138, 40 + k * 18, w=1)
    f.poly([(130, 180), (138, 200), (144, 200), (152, 180)], w=1.5)
    f.line(141, 200, 141, 214, w=1.5)
    f.rect(133, 186, 16, 6, fill=INK, sw=0)
    f.text(165, 60, 'K_2Cr_2O_7 水溶液', size=12, anchor='start')
    f.text(165, 78, '0.0200 mol/L', size=12, anchor='start')
    # 三角フラスコ
    f.poly([(126, 226), (126, 246), (96, 290), (186, 290), (156, 246), (156, 226)], w=1.6, fill='#e8f2e0')
    f.text(200, 262, 'Fe^{2+} を含む', size=12, anchor='start')
    f.text(200, 280, '硫酸酸性の水溶液 25.0 mL', size=12, anchor='start')
    return f


# ---------------------------------------------------------------- グラフ
@fig('an-titration-curve')
def _():
    f = Fig(420, 290)
    T = f.axes(60, 20, 330, 220, (0, 30), (0, 14), xlabel='加えた NaOH 水溶液の体積 [mL]', ylabel='pH',
               xticks=range(0, 31, 4), yticks=range(0, 15, 2), grid=True)
    Ka, Kw = 10 ** -4.20, 1e-14

    def pH(V):
        ca, cb = 0.0800 * 20 / (20 + V), 0.100 * V / (20 + V)
        lo, hi = -14.0, 0.0
        for _ in range(80):
            m = (lo + hi) / 2
            h = 10 ** m
            if h + cb - Kw / h - ca * Ka / (Ka + h) > 0:
                hi = m
            else:
                lo = m
        return -m
    vs = [i * 0.05 for i in range(0, 601)]
    f.poly([T(v, pH(v)) for v in vs], w=2.2, color=ACC)
    # 読み取りの補助線
    x, y = T(8, pH(8))
    f.line(x, y, x, T(8, 0)[1], w=1, color=ACC2, dash='4 3')
    f.line(T(0, 0)[0], y, x, y, w=1, color=ACC2, dash='4 3')
    f.dot(x, y, color=ACC2)
    f.text(x + 6, y - 14, '(8.0, 4.20)', size=12, anchor='start', color=ACC2)
    x2, y2 = T(16, pH(16))
    f.line(x2, y2, x2, T(16, 0)[1], w=1, color=ACC2, dash='4 3')
    f.dot(x2, y2, color=ACC2)
    f.text(x2 + 8, y2 + 2, '当量点', size=12, anchor='start', color=ACC2)
    return f


@fig('ki-arrhenius')
def _():
    f = Fig(400, 280)
    T = f.axes(70, 20, 300, 200, (2.9, 3.5), (-8, 0), xlabel='1/T [10^{-3} K^{-1}]', ylabel='ln(k / s^{-1})',
               xticks=[2.9, 3.0, 3.1, 3.2, 3.3, 3.4, 3.5], yticks=range(-8, 1, 2), grid=True, fmt='{:.1f}', yfmt='{:g}')
    line = lambda u: -2.0 - 10.0 * (u - 3.0)
    f.poly([T(2.9, line(2.9)), T(3.5, line(3.5))], w=2.2, color=ACC)
    for u in (3.0, 3.1, 3.2, 3.3, 3.4):
        f.dot(*T(u, line(u)), r=4, color=INK)
    x, y = T(3.0, -2.0)
    f.text(x + 8, y - 12, '(3.00, −2.0)', size=12, anchor='start', color=ACC2)
    x, y = T(3.4, -6.0)
    f.text(x - 10, y + 16, '(3.40, −6.0)', size=12, anchor='end', color=ACC2)
    return f


@fig('bc-lineweaver')
def _():
    f = Fig(420, 280)
    T = f.axes(60, 20, 330, 200, (-0.06, 0.10), (0, 0.06), xlabel='1/[S] [μM^{-1}]', ylabel='1/v [s μM^{-1}]',
               xticks=[-0.04, 0, 0.04, 0.08], yticks=[0, 0.02, 0.04, 0.06], fmt='{:g}')
    # y 軸を x=0 に描き直す
    x0 = T(0, 0)[0]
    f.line(x0, 20, x0, 220, w=1.4)
    line = lambda u: 0.020 + 0.50 * u
    f.poly([T(-0.04, line(-0.04)), T(0.08, line(0.08))], w=2.2, color=ACC)
    for u in (0.01, 0.02, 0.04, 0.06, 0.08):
        f.dot(*T(u, line(u)), r=4)
    f.dot(*T(-0.04, 0), r=4, color=ACC2)
    f.text(T(-0.04, 0)[0], T(0, 0)[1] - 16, '−0.040', size=12, color=ACC2)
    f.dot(*T(0, 0.020), r=4, color=ACC2)
    f.text(x0 + 8, T(0, 0.020)[1] + 14, '0.020', size=12, anchor='start', color=ACC2)
    return f


@fig('th-born-haber')
def _():
    f = Fig(470, 380)
    Y = lambda h: 345 - (h + 411) * 0.29   # 縦軸：エンタルピー（kJ/mol）。基準 Na(s)+½Cl2(g) = 0
    for h, lab in [(725, 'Na^+(g) + e^- + Cl(g)'), (376, 'Na^+(g) + Cl^-(g)'), (229, 'Na(g) + Cl(g)'), (107, 'Na(g) + ½Cl_2(g)'),
                   (0, 'Na(s) + ½Cl_2(g)'), (-411, 'NaCl(s)')]:
        f.line(150, Y(h), 300, Y(h), w=2)
        f.text(306, Y(h), lab, size=12, anchor='start')

    def step(x, h1, h2, lab, side, ly=None, col=INK):
        f.arrow(x, Y(h1), x, Y(h2), color=col, w=1.5, head=7)
        yy = Y(ly) if ly is not None else (Y(h1) + Y(h2)) / 2
        if side == 'L':
            f.text(144, yy, lab, size=11.5, anchor='end', color=col)
        else:
            f.text(306, yy, lab, size=11.5, anchor='start', color=col)
    step(170, 0, 107, '昇華 +107', 'L')
    step(170, 107, 229, '½ 解離 +122', 'L')
    step(205, 229, 725, 'イオン化 +496', 'L')
    step(240, 725, 376, '電子付加 −349', 'R', ly=550)
    step(275, 376, -411, '格子の解離の逆 −U', 'R', ly=-200, col=ACC2)
    step(170, 0, -411, 'Δ_fH = −411', 'L', ly=-200)
    f.text(10, 16, '単位：kJ/mol', size=11, anchor='start')
    return f


@fig('qc-o2-mo')
def _():
    f = Fig(420, 330)
    # 2p の領域：σ2p < π2p < π*2p < σ*2p（O2）
    def level(x, y, n=1, w=34):
        for k in range(n):
            xx = x + (k - (n - 1) / 2) * (w + 10)
            f.line(xx - w / 2, y, xx + w / 2, y, w=2.2)
    # 原子軌道
    level(60, 170, 3, 26)
    level(360, 170, 3, 26)
    f.text(60, 150, '2p（O）', size=12)
    f.text(360, 150, '2p（O）', size=12)
    mo = [(275, 1, 'σ_{2p}'), (215, 2, 'π_{2p}'), (125, 2, 'π^*_{2p}'), (55, 1, 'σ^*_{2p}')]
    for y, n, s in mo:
        level(210, y, n, 30)
        f.text(210, y - 14, s, size=13)
    for y, n, s in mo:
        for side in (-1, 1):
            f.line(60 + side * 0 + (45 if side < 0 else 0), 170, 210 - 30 if side < 0 else 210 + 30, y, w=0.8, color=GRID, dash='3 3') if False else None
    for y, n, s in mo:
        f.line(105, 170, 210 - 22 * n - 8, y, w=0.9, color='#9aa9a7', dash='3 3')
        f.line(315, 170, 210 + 22 * n + 8, y, w=0.9, color='#9aa9a7', dash='3 3')
    f.text(210, 315, 'O_2 の 2p 由来の分子軌道（2s 由来は省略）', size=12)
    f.arrow(20, 300, 20, 30, w=1.2)
    f.text(30, 30, 'エネルギー', size=11, anchor='start')
    return f


@fig('ki-profile')
def _():
    f = Fig(440, 300)
    T = f.axes(70, 20, 340, 220, (0, 10), (-60, 100), xlabel='反応座標', ylabel='エネルギー [kJ/mol]', yticks=[-40, 0, 80], fmt='{:g}')
    pts = [(0.3, 0), (0.8, 0), (1.3, 3), (2.6, 80), (4.2, 30), (5.8, 60), (7.4, -36), (8.2, -40), (9.7, -40)]
    f.poly([T(*p) for p in pts], w=2.4, color=ACC, smooth=True)
    for x, y, s in [(0.8, 0, 'R'), (2.6, 80, 'TS1'), (4.2, 30, 'I'), (5.8, 60, 'TS2'), (8.8, -40, 'P')]:
        X, Yv = T(x, y)
        f.text(X, Yv - 13, s, size=13, weight='bold')
    for y in (80, 30, 60, -40):
        f.line(T(0, y)[0], T(0, y)[1], T(9.7, y)[0], T(9.7, y)[1], w=0.8, color=GRID, dash='3 3')
    f.text(T(0, 30)[0] - 7, T(0, 30)[1], '30', size=11, anchor='end')
    f.text(T(0, 60)[0] - 7, T(0, 60)[1], '60', size=11, anchor='end')
    return f


@fig('th-co2-phase')
def _():
    f = Fig(420, 300)
    T = f.axes(70, 20, 320, 220, (180, 320), (0, 90), xlabel='温度 T [K]', ylabel='圧力 p [bar]', xticks=[180, 200, 220, 240, 260, 280, 300, 320],
               yticks=[0, 20, 40, 60, 80], fmt='{:g}')
    tp, cp = (216.6, 5.18), (304.1, 73.8)
    # 昇華曲線・融解曲線・蒸発曲線
    sub = [(180 + i * (tp[0] - 180) / 30, 1.013 * math.exp(-26126 / 8.314 * (1 / (180 + i * (tp[0] - 180) / 30) - 1 / 194.7))) for i in range(31)]
    f.poly([T(*p) for p in sub], w=2, color=INK)
    f.poly([T(*tp), T(226, 90)], w=2)
    vap = [(tp[0] + i * (cp[0] - tp[0]) / 40, tp[1] * math.exp(-16.4e3 / 8.314 * (1 / (tp[0] + i * (cp[0] - tp[0]) / 40) - 1 / tp[0]))) for i in range(41)]
    f.poly([T(*p) for p in vap], w=2)
    f.dot(*T(*tp), r=4.5, color=ACC2)
    f.dot(*T(*cp), r=4.5, color=ACC2)
    f.line(*T(*tp), *T(258, 11), w=0.9, color=ACC2)
    f.text(*T(260, 12.5), '三重点', size=11.5, anchor='start', color=ACC2)
    f.text(*T(260, 6.5), '(216.6 K, 5.18 bar)', size=11.5, anchor='start', color=ACC2)
    f.text(T(*cp)[0] - 6, T(*cp)[1] - 14, '臨界点 (304.1 K, 73.8 bar)', size=11.5, anchor='end', color=ACC2)
    f.line(*T(180, 1.013), *T(320, 1.013), w=1, color=ACC, dash='5 4')
    f.text(*T(195, 55), '固体', size=15)
    f.text(*T(268, 62), '液体', size=15)
    f.text(*T(302, 32), '気体', size=15)
    return f


def lorentz(x, x0, g=0.006):
    return g * g / ((x - x0) ** 2 + g * g)


@fig('or-nmr-c4h8o2')
def _():
    f = Fig(460, 260)
    T = f.axes(30, 70, 400, 130, (5, 0), (0, 1.25), xlabel='化学シフト δ [ppm]', xticks=[5, 4, 3, 2, 1, 0], fmt='{:g}')
    J = 7.1 / 400   # ppm
    peaks = [(4.12 + d * J, h * 0.45) for d, h in [(-1.5, 1), (-0.5, 3), (0.5, 3), (1.5, 1)]]
    peaks += [(2.04, 2.7)]
    peaks += [(1.26 + d * J, h * 0.6) for d, h in [(-1, 1), (0, 2), (1, 1)]]
    peaks += [(0.0, 0.5)]
    xs = [5 - i * 5 / 2000 for i in range(2001)]
    ys = [min(1.2, sum(h * lorentz(x, p) for p, h in peaks) * 0.42) for x in xs]
    f.poly([T(x, y) for x, y in zip(xs, ys)], w=1.4, color=INK)
    for x, lab, mult in [(4.12, '2H', '四重線'), (2.04, '3H', '一重線'), (1.26, '3H', '三重線')]:
        X = T(x, 0)[0]
        f.text(X, 22, lab, size=13, weight='bold', color=ACC)
        f.text(X, 40, mult, size=11, color=ACC)
    f.text(T(0, 0)[0], T(0, 0.3)[1] - 8, 'TMS', size=11)
    return f


@fig('or-ir-c3h6o')
def _():
    f = Fig(460, 250)
    T = f.axes(60, 20, 380, 170, (4000, 500), (0, 100), xlabel='波数 [cm^{-1}]', ylabel='透過率 [%]', xticks=[4000, 3000, 2000, 1500, 1000, 500],
               yticks=[0, 50, 100], fmt='{:g}')
    bands = [(3005, 28, 25), (2920, 20, 20), (1715, 88, 18), (1420, 35, 15), (1362, 55, 12), (1222, 62, 14), (1092, 20, 12), (530, 30, 15)]
    xs = [4000 - i * 3500 / 1400 for i in range(1401)]
    ys = [92 - sum(d * math.exp(-((x - c) / w) ** 2) for c, d, w in bands) for x in xs]
    f.poly([T(x, max(1, y)) for x, y in zip(xs, ys)], w=1.4)
    X, Yv = T(1715, 8)
    f.text(X + 8, Yv, '1715', size=12, weight='bold', color=ACC2, anchor='start')
    return f


# ---------------------------------------------------------------- 反応式（構造式つき）
def scheme(parts, w=None, h=130):
    """parts = [('mol', smiles, 幅, 名前) | ('arrow', 長さ, 上, 下) | ('plus',) | ('text', 文字, 幅)] を横に並べる"""
    width = w or sum(p[2] if p[0] == 'mol' else p[1] if p[0] == 'arrow' else 26 if p[0] == 'plus' else p[2] for p in parts) + 20
    f = Fig(width, h)
    x = 10
    for p in parts:
        if p[0] == 'mol':
            f.mol(p[1], x, 4, p[2], h - 8, label=p[3] if len(p) > 3 else None)
            x += p[2]
        elif p[0] == 'arrow':
            f.arrow(x + 4, (h - 18) / 2, x + p[1] - 4, (h - 18) / 2, label=p[2] if len(p) > 2 else None, below=p[3] if len(p) > 3 else None, size=12)
            x += p[1]
        elif p[0] == 'eq':
            f.eq_arrow(x + 4, (h - 18) / 2, x + p[1] - 4, label=p[2] if len(p) > 2 else None, below=p[3] if len(p) > 3 else None, size=12)
            x += p[1]
        elif p[0] == 'plus':
            f.text(x + 13, (h - 18) / 2, '+', size=20)
            x += 26
        elif p[0] == 'text':
            f.text(x + p[2] / 2, (h - 18) / 2, p[1], size=p[3] if len(p) > 3 else 20, italic=True, weight='bold')
            x += p[2]
    return f


@fig('or-da')
def _():
    return scheme([('mol', 'C=CC=C', 100, '1,3-ブタジエン'), ('plus',), ('mol', 'O=C1OC(=O)C=C1', 110, '無水マレイン酸'), ('arrow', 90, '加熱'), ('text', 'A', 40)])


@fig('or-da-ans')
def _():
    return scheme([('mol', 'O=C1OC(=O)C2CC=CCC12', 150, 'A')], h=140)


def fan(f, x0, x1, ys, labels, ends, yc):
    """左の物質から分かれる矢印：(x0, yc) から縦の線を引き，各 y へ横の矢印"""
    f.line(x0 - 14, yc, x0, yc)
    f.line(x0, min(ys), x0, max(ys))
    for y, (up, down), end in zip(ys, labels, ends):
        f.arrow(x0, y, x1, y, label=up, below=down, size=12)
        f.text(x1 + 10, y, end, size=18 if len(end) == 1 else 15, anchor='start', italic=len(end) == 1, weight='bold')


@fig('or-propene')
def _():
    f = Fig(400, 240)
    f.mol('CC=C', 10, 70, 100, 100, label='プロペン')
    fan(f, 140, 320, [45, 125, 205], [('HBr', None), ('HBr', '過酸化物'), ('① BH_3', '② H_2O_2, NaOH')], ['A', 'B', 'C'], 112)
    return f


@fig('or-propene-ans')
def _():
    return scheme([('mol', 'CC(Br)C', 110, 'A'), ('mol', 'BrCCC', 120, 'B'), ('mol', 'OCCC', 120, 'C')], h=110)


@fig('or-elim')
def _():
    f = Fig(470, 200)
    f.mol('CCC(C)(C)Br', 10, 30, 130, 140, label='2-ブロモ-2-メチルブタン')
    fan(f, 170, 340, [55, 150], [('C_2H_5ONa', 'C_2H_5OH, 加熱'), ('(CH_3)_3COK', '(CH_3)_3COH, 加熱')], ['A', 'B'], 100)
    return f


@fig('or-elim-ans')
def _():
    return scheme([('mol', 'CC=C(C)C', 130, 'A：2-メチル-2-ブテン'), ('mol', 'C=C(C)CC', 150, 'B：2-メチル-1-ブテン')], h=120)


@fig('or-fc')
def _():
    return scheme([('mol', 'c1ccccc1', 90), ('arrow', 120, 'CH_3COCl', 'AlCl_3'), ('text', 'A', 40), ('arrow', 120, 'Zn(Hg)', '濃 HCl, 加熱'), ('text', 'B', 40)], h=110)


@fig('or-fc-ans')
def _():
    return scheme([('mol', 'CC(=O)c1ccccc1', 140, 'A：アセトフェノン'), ('mol', 'CCc1ccccc1', 140, 'B：エチルベンゼン')], h=130)


@fig('or-grignard')
def _():
    return scheme([('mol', 'Brc1ccccc1', 100), ('arrow', 110, 'Mg', '乾燥エーテル'), ('text', 'A', 36), ('arrow', 150, '① (CH_3)_2CO', '② H_3O^+'), ('text', 'B', 36)], h=110)


@fig('or-grignard-ans')
def _():
    return scheme([('mol', 'Br[Mg]c1ccccc1', 140, 'A'), ('mol', 'CC(C)(O)c1ccccc1', 190, 'B：2-フェニル-2-プロパノール')], h=130)


@fig('or-aldol')
def _():
    return scheme([('text', '2', 24, 18), ('mol', 'CC=O', 80, 'アセトアルデヒド'), ('arrow', 110, 'NaOH aq', '低温'), ('text', 'A', 36), ('arrow', 110, '加熱', '−H_2O'), ('text', 'B', 36)], h=110)


@fig('or-aldol-ans')
def _():
    return scheme([('mol', 'CC(O)CC=O', 150, 'A：3-ヒドロキシブタナール'), ('mol', 'C/C=C/C=O', 150, 'B：2-ブテナール')], h=120)


@fig('or-nmr-ans')
def _():
    f = Fig(300, 140)
    f.mol('CC(=O)OCC', 20, 10, 260, 120, atom_labels={0: 'δ 2.04', 4: 'δ 4.12', 5: 'δ 1.26'}, scale=34)
    return f


@fig('po-polymers')
def _():
    f = Fig(470, 150)
    f.mol('*CC(C)(C(=O)OC)*', 10, 6, 170, 136, label='(a) 高分子 P の繰り返し単位')
    f.mol('*NCCCCCCNC(=O)CCCCC(=O)*', 190, 6, 270, 136, label='(b) 高分子 Q の繰り返し単位')
    return f


@fig('bc-dipeptide')
def _():
    f = Fig(300, 140)
    f.mol('C[C@H](N)C(=O)NCC(=O)O', 20, 6, 260, 128)
    return f


@fig('or-stereo')
def _():
    f = Fig(440, 150)
    f.mol('OC(=O)C(O)C(O)C(=O)O', 10, 6, 200, 136, label='(1) 酒石酸')
    f.mol('CC(Br)C(Cl)C', 240, 6, 180, 136, label='(2) 2-ブロモ-3-クロロブタン')
    return f


def main():
    want = sys.argv[1:]
    n = 0
    for name, fn in FIGS.items():
        if want and not any(w in name for w in want):
            continue
        fn().save(name)
        n += 1
    print(f'{n}枚の図を figs/ に書き出しました')


if __name__ == '__main__':
    main()
