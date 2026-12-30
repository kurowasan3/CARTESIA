"""問題の絵の図（figs/<名前>.svg）をまとめて描く。管理表の「図」列からは名前で参照する。

    python3 tools/figsrc.py            … すべて描き直す
    python3 tools/figsrc.py or-da      … 名前の一部が合うものだけ

図を足すときは，下に @fig('名前', alt='代替テキスト') の関数を1つ書く（構造式は Fig.mol に SMILES を渡すだけで描ける）。
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemfig import ACC, ACC2, GRID, INK, Fig  # noqa: E402
from mechsk import balance, chem, push, ring, sk, word  # noqa: E402

FIGS = {}
# v0.3.1 までの図の代替テキスト（新しい図は @fig の alt に書く）
ALT_OLD = {
    'in-perovskite': 'ペロブスカイト型構造の単位格子。立方体の頂点に Sr、中心に Ti、6つの面の中心に O がある。',
    'in-fluorite': 'ホタル石型構造の単位格子。カルシウムイオンが立方体の頂点と面の中心に、フッ化物イオンが8等分した小立方体の中心にある。',
    'co-cis-trans': '八面体錯体の2つの幾何異性体。trans 形は2つの Cl がコバルトをはさんで向かい合い、cis 形は2つの Cl がとなり合う。',
    'ec-daniell': '電池の図。左のビーカーは硫酸亜鉛水溶液に亜鉛板、右のビーカーは硫酸銅(II)水溶液に銅板。塩橋でつなぎ、導線の途中に電圧計がある。',
    'gc-combustion': '元素分析の装置。酸素を流した燃焼管で試料と酸化銅(II)を加熱し、出た気体を塩化カルシウムの管 A、ソーダ石灰の管 B の順に通す。',
    'an-redox-titration': '滴定の装置。ビュレットに 0.0200 mol/L の二クロム酸カリウム水溶液、三角フラスコに鉄(II)イオンを含む硫酸酸性の水溶液 25.0 mL。',
    'an-titration-curve': '弱酸を NaOH 水溶液で滴定した曲線。8.0 mL の点が pH 4.20、急に立ち上がる当量点は 16 mL。',
    'ki-arrhenius': 'ln k を 1/T に対して描いた右下がりの直線。横軸 3.00 で −2.0、3.40 で −6.0 を通る（横軸の単位は 10のマイナス3乗 毎ケルビン）。',
    'bc-lineweaver': '1/v を 1/[S] に対して描いた右上がりの直線。縦軸の切片が 0.020、横軸の切片が −0.040。',
    'th-born-haber': '塩化ナトリウムのボルン＝ハーバーサイクル。単位 kJ/mol で、昇華 +107、半分の解離 +122、イオン化 +496、電子付加 −349、格子の解離の逆 −U、生成エンタルピー −411。',
    'qc-o2-mo': '酸素分子の 2p 由来の分子軌道の準位。下から σ2p が1つ、π2p が2つ、π*2p が2つ、σ*2p が1つ。',
    'ki-profile': '反応のエネルギー図（単位 kJ/mol）。反応物 R が 0、遷移状態 TS1 が 80、中間体 I が 30、遷移状態 TS2 が 60、生成物 P が −40。',
    'th-co2-phase': '二酸化炭素の相図。横軸は温度 180〜320 K、縦軸は圧力 0〜90 bar。三重点は 216.6 K・5.18 bar、臨界点は 304.1 K・73.8 bar。融解曲線は右上がり。1.013 bar の水平な破線は三重点より下を通る。',
    'or-nmr-c4h8o2': '1H NMR スペクトルの模式図。4.12 ppm に 2H の四重線、2.04 ppm に 3H の一重線、1.26 ppm に 3H の三重線。',
    'or-ir-c3h6o': 'IR スペクトルの模式図。1715 毎センチメートルに非常に強い吸収、3000 付近に弱い吸収、1360 付近と 1220 付近に中くらいの吸収がある。3200〜3600 に幅広い吸収はない。',
    'or-da': '反応の図。1,3-ブタジエンと無水マレイン酸を加熱すると A が生じる。',
    'or-da-ans': '付加物 A の構造式。シクロヘキセン環に五員環の酸無水物が縮環している。',
    'or-propene': 'プロペンの3つの反応の図。HBr を加えると A、過酸化物があるときに HBr を加えると B、BH3 のあと H2O2 と NaOH で処理すると C が生じる。',
    'or-propene-ans': '生成物の構造式。A は 2-ブロモプロパン、B は 1-ブロモプロパン、C は 1-プロパノール。',
    'or-elim': '2-ブロモ-2-メチルブタンの2つの脱離反応の図。ナトリウムエトキシドとエタノールで加熱すると A、カリウム tert-ブトキシドと tert-ブチルアルコールで加熱すると B が主に生じる。',
    'or-elim-ans': '生成物の構造式。A は 2-メチル-2-ブテン、B は 2-メチル-1-ブテン。',
    'or-fc': 'ベンゼンのフリーデル＝クラフツアシル化と、続く還元の反応の流れ。',
    'or-fc-ans': 'フリーデル＝クラフツアシル化と還元の生成物の構造式。',
    'or-grignard': '反応の図。ブロモベンゼンを乾燥エーテル中でマグネシウムと反応させると A、A にアセトンを加え、酸の水溶液で処理すると B が生じる。',
    'or-grignard-ans': 'A は臭化フェニルマグネシウム、B は 2-フェニル-2-プロパノールの構造式。',
    'or-aldol': '反応の図。アセトアルデヒド2分子を低温で水酸化ナトリウム水溶液と反応させると A、A を加熱すると水がとれて B になる。',
    'or-aldol-ans': 'A は 3-ヒドロキシブタナール、B は 2-ブテナールの構造式。',
    'or-nmr-ans': '酢酸エチルの構造式と、各水素の化学シフトの対応。',
    'po-polymers': '(a) 高分子 P の繰り返し単位は、CH2 と、メチル基とメトキシカルボニル基の付いた炭素。(b) 高分子 Q の繰り返し単位は、炭素6個のジアミンと炭素6個のジカルボン酸がアミド結合でつながったもの。',
    'bc-dipeptide': 'アラニンとグリシンがペプチド結合でつながったジペプチドの構造式。',
    'or-stereo': '(1) 酒石酸と (2) 2-ブロモ-3-クロロブタンの構造式。立体は示していない。',
}


ALT = {}


def fig(name, alt=None):
    """alt：図の代替テキスト（読み上げ用）。見えるものだけを書き，問題の図では答えになることを書かない"""
    def deco(fn):
        FIGS[name] = fn
        ALT[name] = alt or ALT_OLD[name]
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
    f = Fig(350, 300)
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
    f.text(T(-0.04, 0)[0] + 24, T(0, 0)[1] - 9, '−0.040', size=12, anchor='start', color=ACC2)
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


CO2_TP, CO2_CP = (216.6, 5.18), (304.1, 73.8)   # 三重点・臨界点（K，bar）


def co2_melt(T):
    """CO2 の融解圧（bar）。Span と Wagner（1996）の式の係数"""
    x = T / CO2_TP[0] - 1
    return CO2_TP[1] * (1 + 1955.539 * x + 2055.4593 * x * x)


def co2_vapor(T):
    """CO2 の蒸気圧（bar）。三重点と臨界点を通るクラウジウス＝クラペイロンの式（230〜290 K で資料の値と 1 % 以内）"""
    (t0, p0), (t1, p1) = CO2_TP, CO2_CP
    return p0 * math.exp(math.log(p1 / p0) * (1 / t0 - 1 / T) / (1 / t0 - 1 / t1))


@fig('th-co2-phase')
def _():
    f = Fig(420, 300)
    T = f.axes(70, 20, 320, 220, (180, 320), (0, 90), xlabel='温度 T [K]', ylabel='圧力 p [bar]', xticks=[180, 200, 220, 240, 260, 280, 300, 320],
               yticks=[0, 20, 40, 60, 80], fmt='{:g}')
    tp, cp = CO2_TP, CO2_CP
    # 昇華曲線・融解曲線・蒸発曲線
    sub = [(180 + i * (tp[0] - 180) / 30, 1.013 * math.exp(-26126 / 8.314 * (1 / (180 + i * (tp[0] - 180) / 30) - 1 / 194.7))) for i in range(31)]
    f.poly([T(*p) for p in sub], w=2, color=INK)
    t90 = bisect(lambda t: co2_melt(t) - 90, tp[0], 230)
    f.poly(curve(T, co2_melt, tp[0], t90, 20), w=2)   # ほぼ垂直。90 bar で 218.4 K
    f.poly(curve(T, co2_vapor, *(p[0] for p in (tp, cp)), 40), w=2)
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


# ================================================================ 2026-12-27 追加：計算して描く図
# 曲線は問題の条件（定数・濃度）から計算する。図の中の数値と答えの一致は tests/figure_values_test.py で確かめる
BAND = '#e3efed'
SOFT = '#6b7c7a'


def bisect(g, lo, hi, n=80):
    """g(lo) と g(hi) の符号がちがう区間で g=0 の点を求める"""
    s = g(lo) > 0
    for _ in range(n):
        m = (lo + hi) / 2
        if (g(m) > 0) == s:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def curve(T, fn, a, b, n=160):
    return [T(a + (b - a) * i / n, fn(a + (b - a) * i / n)) for i in range(n + 1)]


def weak_acid_pH(V, Ka=1.8e-5, ca0=0.100, Va=25.0, cb0=0.100, Kw=1e-14):
    """弱酸 Va mL に強塩基を V mL 加えたときの pH（電荷収支を解く。近似なし）"""
    ca, cb = ca0 * Va / (Va + V), cb0 * V / (Va + V)
    return bisect(lambda pH: 10 ** -pH + cb - Kw / 10 ** -pH - ca * Ka / (Ka + 10 ** -pH), 0, 14)


@fig('an-weak-acid-curve', alt='0.100 mol/L 酢酸 25.0 mL を 0.100 mol/L NaOH で滴定した曲線。滴下前 pH 2.87、12.5 mL で 4.74、当量点 25.0 mL で 8.72。フェノールフタレインの変色域 8.0〜9.8 は急に立ち上がる部分に入り、メチルオレンジの 3.1〜4.4 は入らない。')
def _():
    f = Fig(400, 300)
    T = f.axes(56, 16, 326, 230, (0, 50), (0, 14), xlabel='加えた NaOH 水溶液の体積 [mL]', ylabel='pH', xticks=range(0, 51, 10), yticks=range(0, 15, 2), tick_size=12)
    for lo, hi, s in ((3.1, 4.4, 'メチルオレンジ'), (8.0, 9.8, 'フェノールフタレイン')):
        x0, y1 = T(0, hi)
        f.rect(x0 + 1, y1, 325, T(0, lo)[1] - y1, color='none', fill=BAND, sw=0)
        f.text(T(49.5, 0)[0], (T(0, lo)[1] + y1) / 2, s, size=12, anchor='end', color=SOFT)
    f.poly([T(v, weak_acid_pH(v)) for v in [i * 0.1 for i in range(0, 501)]], w=2.4, color=ACC)
    for v, s, dx, dy, an in ((0, '2.87', 8, 12, 'start'), (12.5, '4.74（半当量点）', -4, -16, 'middle'), (25, '8.72（当量点）', -10, -2, 'end')):
        x, y = T(v, weak_acid_pH(v))
        f.dot(x, y, r=4, color=ACC2)
        f.text(x + dx, y + dy, s, size=13, anchor=an, color=ACC2)
    return f


def phosphate_alpha(pH, pK=(2.15, 7.20, 12.35)):
    h = 10 ** -pH
    k1, k2, k3 = (10 ** -p for p in pK)
    t = [h ** 3, h ** 2 * k1, h * k1 * k2, k1 * k2 * k3]
    return [x / sum(t) for x in t]


@fig('an-phosphate-dist', alt='リン酸の4つの化学種の割合を pH に対して描いた分布曲線。隣り合う化学種の曲線は pH 2.15、7.20、12.35（pKa）で割合 0.5 で交わる。リン酸二水素イオンは pH 4.68、リン酸水素イオンは pH 9.78 の付近で割合が最大になる。')
def _():
    f = Fig(400, 300)
    T = f.axes(56, 34, 326, 205, (0, 14), (0, 1), xlabel='pH', ylabel='割合', xticks=range(0, 15, 2), yticks=[0, 0.5, 1.0], fmt='{:g}', yfmt='{:.1f}', tick_size=12)
    for k, (c, d) in enumerate(((INK, '6 4'), (ACC, None), (ACC2, None), (INK, None))):
        f.poly(curve(T, lambda p: phosphate_alpha(p)[k], 0, 14), w=2.2, color=c, dash=d)
    for x, s, c in ((1.0, 'H_3PO_4', INK), (4.68, 'H_2PO_4^-', ACC), (9.78, 'HPO_4^{2-}', ACC2), (13.3, 'PO_4^{3-}', INK)):
        f.text(T(x, 0)[0], 20, s, size=13, color=c)
    for x in (2.15, 7.20, 12.35):
        f.line(*T(x, 0), *T(x, 0.5), w=1, color=SOFT, dash='3 3')
        f.dot(*T(x, 0.5), r=3.5)
        f.text(T(x, 0)[0] + (9 if x < 12 else -9), T(0, 0.5)[1], f'{x:.2f}', size=12.5, anchor='start' if x < 12 else 'end')
    return f


def spin_arrows(f, x, y, n):
    """準位 (x, y) に電子を n 個（1個なら上向き，2個なら対）"""
    if n >= 1:
        f.arrow(x - (5 if n == 2 else 0), y + 12, x - (5 if n == 2 else 0), y - 13, w=1.6, color=ACC2, head=7)
    if n == 2:
        f.arrow(x + 5, y - 12, x + 5, y + 13, w=1.6, color=ACC2, head=7)


@fig('co-d6-spin', alt='八面体錯体の d6 の電子配置の比較。左の水和鉄(II)イオンは分裂 Δo が小さく、t2g に4個、eg に2個で不対電子は4個。右のヘキサシアニド鉄(II)酸イオンは Δo が大きく、t2g に6個入り不対電子は0個。')
def _():
    f = Fig(400, 290)
    for cx, half, tg, eg, name, note in ((105, 26, (2, 1, 1), (1, 1), '[Fe(H_2O)_6]^{2+}', '高スピン（Δ_o ＜ P）'), (295, 82, (2, 2, 2), (0, 0), '[Fe(CN)_6]^{4-}', '低スピン（Δ_o ＞ P）')):
        # 重心からの距離は t2g が 0.4，eg が 0.6
        yt, ye = 135 + 0.8 * half, 135 - 1.2 * half
        f.line(cx - 70, 135, cx + 70, 135, w=1, color=SOFT, dash='3 3')
        for k in range(3):
            x = cx + (k - 1) * 40
            f.line(x - 14, yt, x + 14, yt, w=2.2)
            spin_arrows(f, x, yt, tg[k])
        for k in range(2):
            x = cx + (k - 0.5) * 40
            f.line(x - 14, ye, x + 14, ye, w=2.2)
            spin_arrows(f, x, ye, eg[k])
        f.text(cx - 80, yt, 't_{2g}', size=13)
        f.text(cx - 80, ye, 'e_g', size=13)
        f.arrow(cx + 76, yt, cx + 76, ye, w=1.2, head=6, double=True)
        f.text(cx + 89, (yt + ye) / 2, 'Δ_o', size=13)
        f.text(cx, 246, name, size=14)
        f.text(cx, 270, note, size=13, color=ACC)
    return f


def cfse_hs(n):
    """高スピン八面体 d^n の CFSE（Δo 単位）"""
    m = n if n <= 5 else n - 5
    return round(-0.4 * min(m, 3) + 0.6 * max(m - 3, 0), 10)


@fig('co-cfse-hump', alt='高スピン八面体の結晶場安定化の大きさ（−CFSE/Δo）を d 電子数 0〜10 に対して描いた折れ線。d0、d5、d10 で 0、d3 と d8 で最大の 1.2、d4 と d9 で 0.6 となり、二つのこぶができる。')
def _():
    f = Fig(400, 270)
    T = f.axes(60, 20, 322, 195, (0, 10), (0, 1.4), xlabel='d 電子の数', ylabel='−CFSE / Δ_o', xticks=range(0, 11), yticks=[0, 0.4, 0.8, 1.2], yfmt='{:.1f}', tick_size=12)
    f.poly([T(n, -cfse_hs(n)) for n in range(11)], w=2.2, color=ACC)
    ion = {0: 'Ca', 2: 'Ti', 3: 'V', 4: 'Cr', 5: 'Mn', 6: 'Fe', 7: 'Co', 8: 'Ni', 9: 'Cu', 10: 'Zn'}
    for n in range(11):
        x, y = T(n, -cfse_hs(n))
        f.dot(x, y, r=4, color=ACC2 if n in (0, 5, 10) else INK)
        if n in ion:
            dx, dy = {0: (30, -7), 5: (0, -24), 10: (-30, -7), 3: (0, -14), 8: (0, -14), 4: (16, -8), 9: (16, -8)}.get(n, (-16, -8))
            f.text(x + dx, y + dy, ion[n], size=13)
    return f


@fig('ec-pourbaix-water', alt='縦軸が電位、横軸が pH の水の安定領域の図。酸素と水の境界線は pH 0 で 1.229 V、水素イオンと水素の境界線は pH 0 で 0 V から、どちらも同じ傾きで下がる平行な直線。pH 7 では 0.815 V と −0.414 V。二本の線の間で水が安定。')
def _():
    f = Fig(400, 310)
    T = f.axes(62, 16, 320, 240, (0, 14), (-1.0, 1.6), xlabel='pH', ylabel='E [V]', xticks=range(0, 15, 2), yticks=[-1.0, -0.5, 0, 0.5, 1.0, 1.5], yfmt='{:.1f}', tick_size=12)
    o2, h2 = (lambda p: 1.229 - 0.05916 * p), (lambda p: -0.05916 * p)
    f.poly([T(0, o2(0)), T(14, o2(14)), T(14, h2(14)), T(0, h2(0))], w=0, color='none', fill=BAND, close=True)
    f.poly([T(0, o2(0)), T(14, o2(14))], w=2.2, color=ACC2)
    f.poly([T(0, h2(0)), T(14, h2(14))], w=2.2, color=ACC)
    f.line(*T(7, -1.0), *T(7, o2(7)), w=1, color=SOFT, dash='3 3')
    for fn, s, c in ((o2, '0.815 V', ACC2), (h2, '−0.414 V', ACC)):
        x, y = T(7, fn(7))
        f.dot(x, y, r=4, color=c)
        f.text(x + 8, y - 13, s, size=13, anchor='start', color=c)
    f.text(T(10.5, 0)[0], T(0, 1.25)[1], 'O_2（水が酸化される）', size=13)
    f.text(T(3.6, 0)[0], T(0, 0.45)[1], 'H_2O が安定', size=14, weight='bold')
    f.text(T(3.6, 0)[0], T(0, -0.72)[1], 'H_2（水が還元される）', size=13)
    f.arrow(*T(1.2, h2(1.2) + 0.03), *T(1.2, o2(1.2) - 0.03), w=1.2, head=6, double=True)
    f.text(T(1.4, 0)[0], T(0, 0.75)[1], '1.229 V', size=13, anchor='start')
    return f


def cv_reversible(xi=8.0, dx=0.02):
    """可逆な1電子系の CV。x=(E−E1/2)F/RT を +xi → −xi → +xi と掃引し，無次元電流 χ=i/(FAc√(FvD/RT)) を返す（還元電流が正）。
    ∫0^t χ(z)/√(t−z) dz = √π/(1+exp(x(t))) を，区間ごとに一定の電流として解く"""
    n = int(round(4 * xi / dx))
    xs, chi = [], []
    w = [2 * math.sqrt(dx) * (math.sqrt(k + 1) - math.sqrt(k)) for k in range(n)]
    for j in range(n):
        t = (j + 1) * dx
        x = xi - t if t <= 2 * xi else -xi + (t - 2 * xi)
        rhs = math.sqrt(math.pi) / (1 + math.exp(x))
        xs.append(x)
        chi.append((rhs - sum(chi[m] * w[j - m] for m in range(j))) / w[0])
    return xs, chi


@fig('ec-cv', alt='可逆な1電子系のサイクリックボルタモグラムの模式図。横軸は電位、縦軸は電流。負の向きの掃引で還元の山、折り返して正の向きの掃引で酸化の谷が現れ、二つのピーク電位の差を ΔEp、還元のピーク電流を ip と示す。')
def _():
    f = Fig(400, 290)
    xs, chi = cv_reversible(dx=0.05)
    mV = [x * 25.68 for x in xs]
    T = f.axes(52, 20, 330, 215, (-210, 210), (-0.42, 0.55), xlabel='E − E_{1/2} [mV]', ylabel='電流（還元を正）', xticks=[-200, -100, 0, 100, 200], tick_size=12)
    f.line(*T(-210, 0), *T(210, 0), w=1, color=SOFT, dash='3 3')
    f.poly([T(a, b) for a, b in zip(mV, chi)], w=2.3, color=ACC)
    h = len(xs) // 2
    c = max(range(h), key=lambda k: chi[k])
    a = min(range(h, len(xs)), key=lambda k: chi[k])
    xc, yc = T(mV[c], chi[c])
    xa, ya = T(mV[a], chi[a])
    f.dot(xc, yc, r=4, color=ACC2)
    f.dot(xa, ya, r=4, color=ACC2)
    f.arrow(xc, T(0, 0)[1], xc, yc + 4, w=1.3, color=ACC2, head=7, double=True)
    f.text(xc - 8, (yc + T(0, 0)[1]) / 2, 'i_p', size=14, anchor='end', color=ACC2)
    yb = T(0, -0.37)[1]
    f.line(xc, T(0, 0)[1], xc, yb + 6, w=1, color=SOFT, dash='3 3')
    f.line(xa, ya, xa, yb + 6, w=1, color=SOFT, dash='3 3')
    f.arrow(xc, yb, xa, yb, w=1.3, color=ACC2, head=6, double=True)
    f.text(xa + 8, yb, 'ΔE_p', size=14, anchor='start', color=ACC2)
    k = min(range(h), key=lambda j: abs(mV[j] - 62))
    f.arrow(*T(mV[k] + 14, chi[k] + 0.09), *T(mV[k] - 24, chi[k] + 0.22), w=1.3, head=7)
    f.text(*T(118, 0.13), '行き', size=12)
    k = min(range(h, len(xs)), key=lambda j: abs(mV[j] + 90))
    f.arrow(*T(mV[k] - 12, chi[k] - 0.05), *T(mV[k] + 22, chi[k] - 0.13), w=1.3, head=7)
    f.text(*T(-128, -0.10), '帰り', size=12)
    return f


@fig('in-frost-mn', alt='酸性溶液でのマンガンのフロスト図。横軸は酸化数、縦軸は NE°。Mn が 0、Mn2+ が −2.36、MnO2 が 0.10、MnO4− が 5.20 で、Mn2+ が最も低い。')
def _():
    f = Fig(400, 310)
    T = f.axes(58, 16, 324, 240, (0, 7.5), (-3.8, 6), xlabel='酸化数 N', ylabel='NE° [V]', xticks=range(0, 8), yticks=[-2, 0, 2, 4, 6], tick_size=12)
    f.line(*T(0, 0), *T(7.5, 0), w=1, color=SOFT, dash='3 3')
    P = [(0, 0, 'Mn'), (2, -2.36, 'Mn^{2+}'), (4, 0.10, 'MnO_2'), (7, 5.20, 'MnO_4^-')]
    f.poly([T(a, b) for a, b, _s in P], w=2.2, color=ACC)
    for (a, b, s), (dx, dy, an) in zip(P, ((10, -14, 'start'), (0, 18, 'middle'), (10, 15, 'start'), (-10, -4, 'end'))):
        x, y = T(a, b)
        f.dot(x, y, r=4.5, color=ACC2 if a == 2 else INK)
        f.text(x + dx, y + dy, s, size=14, anchor=an, color=ACC2 if a == 2 else INK)
    for a, b, s, dx, dy in ((1, -1.18, '傾き −1.18', 12, -6), (3, -1.13, '傾き +1.23', 14, 8), (5.5, 2.65, '傾き +1.70', 14, 8)):
        x, y = T(a, b)
        f.text(x + dx, y + dy, s, size=12, anchor='start', color=SOFT)
    return f


@fig('in-ellingham', alt='酸素 1 mol あたりの酸化物生成の標準ギブズエネルギーを温度に対して描いたエリンガム図。一酸化炭素の線は右下がり、酸化鉄(II) の線は右上がりで、約 1012 K で交わる。それより高温では一酸化炭素の線が下になる。')
def _():
    f = Fig(400, 310)
    T = f.axes(68, 16, 314, 240, (400, 1800), (-600, -200), xlabel='T [K]', ylabel='', xticks=range(400, 1801, 400), yticks=[-600, -500, -400, -300, -200], tick_size=12)
    f.items.append(f'<g transform="translate(14,136) rotate(-90)">')
    f.text(0, 0, 'ΔG° [kJ/(mol O_2)]', size=13)
    f.items.append('</g>')
    co, fe = (lambda t: -221 - 0.179 * t), (lambda t: -544 + 0.140 * t)
    t0 = 323 / 0.319
    f.rect(T(t0, 0)[0], 16, T(1800, 0)[0] - T(t0, 0)[0], 240, color='none', fill=BAND, sw=0)
    f.poly([T(400, co(400)), T(1800, co(1800))], w=2.3, color=ACC2)
    f.poly([T(400, fe(400)), T(1800, fe(1800))], w=2.3, color=ACC)
    f.line(*T(t0, -600), *T(t0, co(t0)), w=1, color=SOFT, dash='3 3')
    f.dot(*T(t0, co(t0)), r=4)
    f.text(T(t0, 0)[0] - 6, T(0, -585)[1], '1012 K', size=13, anchor='end')
    f.text(*T(1370, -308), '2Fe + O_2 → 2FeO', size=13, color=ACC)
    f.text(*T(700, -290), '2C + O_2 → 2CO', size=13, color=ACC2)
    f.text(*T(1420, -575), 'C が FeO を還元できる', size=13)
    return f


@fig('ki-consecutive', alt='逐次反応 A→B→C の濃度の時間変化。A は単調に減り、中間体 B は 13.9 秒で最大値 0.5 をとってから減り、C ははじめゆっくり、あとで速く増える S 字の曲線になる。')
def _():
    f = Fig(400, 290)
    T = f.axes(56, 16, 326, 215, (0, 80), (0, 1), xlabel='t [s]', ylabel='濃度 / [A]_0', xticks=range(0, 81, 20), yticks=[0, 0.25, 0.5, 0.75, 1.0], tick_size=12)
    a = lambda t: math.exp(-0.10 * t)
    b = lambda t: 0.10 / -0.050 * (math.exp(-0.10 * t) - math.exp(-0.050 * t))
    f.poly(curve(T, a, 0, 80), w=2.2, dash='7 4')
    f.poly(curve(T, b, 0, 80), w=2.4, color=ACC2)
    f.poly(curve(T, lambda t: 1 - a(t) - b(t), 0, 80), w=2.2, color=ACC)
    tm = math.log(2) / 0.050
    x, y = T(tm, b(tm))
    f.line(x, y, x, T(0, 0)[1], w=1, color=SOFT, dash='3 3')
    f.dot(x, y, r=4, color=ACC2)
    f.text(x - 2, y - 18, '最大（13.9 s，0.50）', size=13, color=ACC2, anchor='start')
    f.text(*T(6.5, 0.72), 'A', size=15, weight='bold')
    f.text(*T(36, 0.36), 'B', size=15, weight='bold', color=ACC2)
    f.text(*T(58, 0.80), 'C', size=15, weight='bold', color=ACC)
    return f


@fig('ki-marcus', alt='マーカス理論の放物線を3つ並べた図。λ は 1.0 eV。ΔG° が −0.5 eV では生成物の放物線が反応物の谷の右側で交わり障壁 0.0625 eV、−1.0 eV では谷の底で交わり障壁なし、−1.5 eV では谷の左側で交わり再び障壁 0.0625 eV ができる。')
def _():
    f = Fig(420, 270)
    for k, (dg, name) in enumerate(((-0.5, '正常領域'), (-1.0, '障壁なし'), (-1.5, '逆転領域'))):
        x0 = 8 + k * 138
        X = lambda q: x0 + (q + 0.75) / 2.7 * 128
        Y = lambda e: 40 + (0.75 - e) / 2.4 * 165
        lim = lambda c, q: (q - c) ** 2 + (dg if c else 0)
        for c, col in ((0, INK), (1, ACC)):
            pts = [(q, lim(c, q)) for q in [-0.75 + i * 0.02 for i in range(136)]]
            f.poly([(X(q), Y(e)) for q, e in pts if e <= 0.75], w=2.1, color=col)
        qx = (1 + dg) / 2
        f.dot(X(qx), Y(qx * qx), r=4.2, color=ACC2)
        f.line(X(-0.6), Y(0), X(0.6), Y(0), w=1, color=SOFT, dash='3 3')
        f.text(X(-0.52), Y(-0.12), 'R', size=13, weight='bold')
        f.text(X(1), Y(dg) + 14, 'P', size=13, weight='bold', color=ACC)
        f.text(x0 + 64, 20, name, size=14, weight='bold')
        f.text(x0 + 64, 226, f'ΔG° = −{-dg:.1f} eV', size=13)
        f.text(x0 + 64, 248, 'ΔG^‡ = ' + f'{qx * qx:.4g} eV', size=13, color=ACC2)
        if k:
            f.line(x0 - 5, 12, x0 - 5, 256, w=0.8, color=GRID)
    return f


def chair_atoms(flip=False):
    """いす形シクロヘキサンの3次元座標（Å）。[(環の炭素, アキシアルの向き, エクアトリアルの向き)]（向きは単位ベクトル）。flip は環反転したもう一方のいす形"""
    out = []
    for k in range(6):
        a, s = math.radians(60 * k), (1 if (k % 2 == 0) != flip else -1)
        c, d = math.cos(a), math.sin(a)
        out.append(((1.45 * c, 1.45 * d, 0.25 * s), (0, 0, s), (0.943 * c, 0.943 * d, -0.333 * s)))
    return out


@fig('or-cyclohexane-chair', alt='メチルシクロヘキサンの2つのいす形配座の平衡。左はメチル基がアキシアル（環の面に垂直な向き）で、環の同じ側にあるアキシアル水素2つと近い。右はメチル基がエクアトリアル（環の外側の向き）。')
def _():
    f = Fig(460, 220)
    turn, tilt = math.radians(165), math.radians(17)

    def proj3(p, ox, oy, s=36, tilt=tilt):
        x, y, z = p
        u, v = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        return ox + s * u, oy - s * (z * math.cos(tilt) + v * math.sin(tilt))

    def chair(ox, axial):
        A = chair_atoms(flip=not axial)   # 環反転：同じ炭素のアキシアルとエクアトリアルが入れ替わる
        oy = 104
        view = tilt if axial else -tilt   # 反転したいす形は下から見て，見慣れた形にする
        def at(p):
            return proj3(p, ox, oy, tilt=view)
        f.poly([at(c) for c, _a, _e in A], w=2.3, close=True)
        for k, (c, ax, eq) in enumerate(A):
            for d, is_ax in ((ax, True), (eq, False)):
                me = k == 0 and is_ax == axial
                L = 1.25 if me else 0.85
                show = me or k == 0 or (is_ax and k in (2, 4))   # H は置換基のある炭素と，同じ側のアキシアルだけ
                if not show:
                    continue
                near = axial and is_ax and k in (2, 4)
                e = [c[i] + L * d[i] for i in range(3)]
                t = [c[i] + (L + (0.42 if me else 0.30)) * d[i] for i in range(3)]
                col = ACC if me else ACC2 if near else SOFT
                f.line(*at(c), *at(e), w=2.3 if me else 1.4, color=col)
                x, y = at(t)
                f.text(x - (8 if me and not axial else 0), y, 'CH_3' if me else 'H', size=14 if me else 13, color=col, weight='bold' if me else 'normal')
    chair(100, True)
    chair(362, False)
    f.eq_arrow(182, 104, 222)
    f.text(100, 182, 'アキシアル', size=14)
    f.text(362, 182, 'エクアトリアル', size=14)
    f.text(100, 205, '（橙の H と近い）', size=13, color=ACC2)
    return f


@fig('qc-1s-radial', alt='水素原子の 1s 軌道について、動径分布 P(r) と確率密度の形を r/a に対して描いた図。確率密度は原子核の位置で最大で単調に減る。動径分布は 0 から始まり r=a で最大、平均の距離は 1.5a にある。')
def _():
    f = Fig(400, 290)
    T = f.axes(56, 16, 326, 215, (0, 5), (0, 1.05), xlabel='r / a', ylabel='それぞれの最大値で割った値', xticks=range(0, 6), yticks=[0, 0.5, 1.0], yfmt='{:.1f}', tick_size=12)
    f.poly(curve(T, lambda r: math.exp(-2 * r), 0, 5), w=2.1, dash='7 4')
    f.poly(curve(T, lambda r: r * r * math.exp(2 - 2 * r), 0, 5), w=2.5, color=ACC)
    f.line(*T(1, 0), *T(1, 1), w=1, color=SOFT, dash='3 3')
    f.dot(*T(1, 1), r=4, color=ACC2)
    y15 = 2.25 * math.exp(-1)
    f.line(*T(1.5, 0), *T(1.5, y15), w=1, color=SOFT, dash='3 3')
    f.dot(*T(1.5, y15), r=4, color=ACC2)
    f.text(T(1, 0)[0] + 10, T(0, 1.0)[1], '最大 r = a', size=13, anchor='start', color=ACC2)
    f.text(T(1.5, 0)[0] + 10, T(0, y15)[1], '平均 ⟨r⟩ = 3a/2', size=13, anchor='start', color=ACC2)
    f.text(*T(3.55, 0.27), 'P(r)=4πr^2|ψ|^2', size=14, color=ACC)
    f.text(*T(0.52, 0.12), '|ψ|^2', size=14)
    return f


@fig('qc-box-levels', alt='長さ L の1次元の箱の中の粒子のエネルギー準位と波動関数。n=1、2、3 の準位が下から順に、間隔を広げながら並ぶ。波動関数は両端の壁で 0 になり、山の数は n 個。')
def _():
    f = Fig(400, 310)
    X = lambda u: 90 + 200 * u
    Y = lambda e: 262 - e * 24
    for x in (90, 290):
        f.line(x, 262, x, 14, w=2.4)
        for k in range(12):
            d = -8 if x == 90 else 8
            f.line(x, 22 + k * 20, x + d, 14 + k * 20, w=1, color=SOFT)
    f.line(90, 262, 290, 262, w=2.4)
    for n in (1, 2, 3):
        y = Y(n * n)
        f.line(90, y, 290, y, w=1.2, color=SOFT, dash='4 3')
        f.poly([(X(i / 80), y - 17 * math.sin(n * math.pi * i / 80)) for i in range(81)], w=2.3, color=ACC)
        f.text(304, y, f'E_{n}（*n* = {n}）', size=14, anchor='start')
    f.arrow(50, 262, 50, 20, w=1.3)
    f.items.append('<g transform="translate(32,141) rotate(-90)">')
    f.text(0, 0, 'エネルギー', size=13)
    f.items.append('</g>')
    f.text(90, 281, '0', size=13)
    f.text(290, 281, '*L*', size=14)
    f.text(190, 281, '位置 *x*', size=13)
    return f


def butadiene():
    """ブタジエンのヒュッケル係数 c[k][i] と x の値（E=α−xβ ではなく E=α+εβ の ε）"""
    c = [[math.sqrt(2 / 5) * math.sin(j * k * math.pi / 5) for j in range(1, 5)] for k in range(1, 5)]
    return c, [2 * math.cos(k * math.pi / 5) for k in range(1, 5)]


@fig('qc-butadiene-mo', alt='1,3-ブタジエンのπ分子軌道4つのエネルギー準位と、各炭素の p 軌道の係数の図。下から α+1.618β、α+0.618β、α−0.618β、α−1.618β。4個の電子は下の2つの軌道に入る。節の数は下から 0、1、2、3。')
def _():
    f = Fig(410, 366)
    c, eps = butadiene()
    for k in range(4):
        y = 172 + eps[k] * 82
        f.line(20, y, 66, y, w=2.4)
        if k < 2:
            spin_arrows(f, 43, y, 2)
        f.text(76, y, f'α {"+" if eps[k] > 0 else "−"} {abs(eps[k]):.3f}β', size=13, anchor='start')
        xs = [196 + 46 * j for j in range(4)]
        for j in range(3):
            f.line(xs[j], y, xs[j + 1], y, w=1.4, color=SOFT)
        for j in range(4):
            r = 23 * abs(c[k][j])
            s = 1 if c[k][j] > 0 else -1
            f.circle(xs[j], y - s * (r + 1), r, fill=ACC, color=INK, sw=1)
            f.circle(xs[j], y + s * (r + 1), r, fill='#ffffff', color=INK, sw=1)
        f.text(364, y, f'節 {k}', size=13, anchor='start')
    f.arrow(8, 335, 8, 15, w=1.2)
    f.text(250, 354, 'HOMO は下から2番目，LUMO は3番目', size=12)
    return f


@fig('qc-frost-circle', alt='フロストの円。左はベンゼンで、頂点を下にした正六角形を円に内接させると準位は α+2β、α+β が2つ、α−β が2つ、α−2β となり、6電子が下の3つを満たす。右はシクロブタジエンで、準位は α+2β、α が2つ、α−2β となり、縮重した2つに電子が1個ずつ入る。')
def _():
    f = Fig(440, 282)
    for cx, N, occ, name, labs in ((92, 6, {0: 2, 1: 2, 5: 2}, 'ベンゼン（6電子）', {2: 'α+2β', 1: 'α+β', -1: 'α−β', -2: 'α−2β'}),
                                   (306, 4, {0: 2, 1: 1, 3: 1}, 'シクロブタジエン（4電子）', {2: 'α+2β', 0: 'α', -2: 'α−2β'})):
        cy, R = 132, 74
        P = [(cx + R * math.sin(2 * math.pi * k / N), cy + R * math.cos(2 * math.pi * k / N)) for k in range(N)]
        f.circle(cx, cy, R, color=GRID, sw=1.4)
        f.poly(P, w=1.2, color=SOFT, close=True)
        f.line(cx - R - 12, cy, cx + R + 12, cy, w=1, color=SOFT, dash='3 3')
        for k, (x, y) in enumerate(P):
            f.line(x - 13, y, x + 13, y, w=2.6)
            if occ.get(k):
                spin_arrows(f, x, y, occ[k])
        for e, s in labs.items():
            f.text(cx + R + 17, cy + e * R / 2, s, size=12.5, anchor='start')
        f.text(cx + 8, 258, name, size=14)
    return f


@fig('sp-morse', alt='モースポテンシャルの図。横軸は核間距離、縦軸はエネルギー。平衡距離で谷になり、右へ行くと解離極限に近づく。谷の底から解離極限までが De、最低の振動準位 v=0 から解離極限までが D0。振動準位の間隔は上ほど狭い。')
def _():
    f = Fig(400, 310)
    X = lambda r: 50 + (r - 0.35) / 2.9 * 330
    Y = lambda e: 262 - e * 205
    a = 1.1 * 1.93
    V = lambda r: (1 - math.exp(-a * (r - 0.741))) ** 2
    f.line(50, 262 + 18, 380, 262 + 18, w=1.4)
    f.line(50, 14, 50, 280, w=1.4)
    pts = [(r, V(r)) for r in [0.35 + i * 0.01 for i in range(291)]]
    f.poly([(X(r), Y(v)) for r, v in pts if v < 1.18], w=2.5, color=ACC)
    f.line(50, Y(1), 380, Y(1), w=1.1, color=SOFT, dash='4 3')
    G = lambda v: (4401 * (v + .5) - 121.3 * (v + .5) ** 2) / (4401 ** 2 / 485.2)
    for v in range(5):
        e = G(v)
        r1, r2 = 0.741 - math.log(1 + math.sqrt(e)) / a, 0.741 - math.log(1 - math.sqrt(e)) / a
        f.line(X(r1), Y(e), X(r2), Y(e), w=1.5)
        if v < 3:
            f.text(X(r2) + 6, Y(e), f'*v* = {v}', size=12, anchor='start')
    f.text(X(1.02), Y(G(5) + 0.03), '⋮', size=16)
    f.arrow(X(2.35), Y(0), X(2.35), Y(1), w=1.4, color=ACC2, head=7, double=True)
    f.text(X(2.35) + 8, Y(0.45), 'D_e', size=15, anchor='start', color=ACC2)
    f.line(X(1.75), Y(0), X(2.45), Y(0), w=1, color=SOFT, dash='3 3')
    f.arrow(X(1.9), Y(G(0)), X(1.9), Y(1), w=1.4, color=ACC2, head=7, double=True)
    f.line(X(1.35), Y(G(0)), X(2.0), Y(G(0)), w=1, color=SOFT, dash='3 3')
    f.text(X(1.9) - 8, Y(0.6), 'D_0', size=15, anchor='end', color=ACC2)
    f.text(X(2.75), Y(1) - 13, '解離極限', size=13)
    f.text(215, 298, '核間距離', size=13)
    f.items.append('<g transform="translate(30,147) rotate(-90)">')
    f.text(0, 0, 'エネルギー', size=13)
    f.items.append('</g>')
    return f


@fig('sp-franck-condon', alt='基底状態と励起状態のポテンシャル曲線の図。励起状態の曲線は核間距離の大きい側へずれている。吸収は基底状態の最低準位から真上の高い振動準位へ、続いて振動緩和で最低振動準位へ落ち、蛍光はそこから真下の基底状態の高い振動準位へ降りる。蛍光の矢印は吸収より短い。')
def _():
    f = Fig(400, 330)
    X = lambda q: 60 + q * 100
    g, e = (lambda q: 292 - 62 * (q - 1.0) ** 2), (lambda q: 140 - 62 * (q - 1.75) ** 2)
    for fn, c in ((g, 1.0), (e, 1.75)):
        f.poly([(X(c - 1.4 + i * 0.035), fn(c - 1.4 + i * 0.035)) for i in range(81)], w=2.3, color=INK if c == 1.0 else ACC)
        for v in range(4):
            y0 = fn(c) - 9 - v * 17
            d = math.sqrt((fn(c) - y0) / 62)
            f.line(X(c - d), y0, X(c + d), y0, w=1.2, color=SOFT)
    ya0, yf0 = 292 - 9, 140 - 9
    yab, yfl = 140 - 9 - 17 * 2, 292 - 9 - 17 * 2
    f.arrow(X(1.0), ya0, X(1.0), yab, w=2.4, color=ACC2, head=10)
    f.arrow(X(1.75), yf0, X(1.75), yfl, w=2.4, color=ACC, head=10)
    f.poly([(X(1.42) + (4 if i % 2 else -4), yab + 3 + i * 5) for i in range(6)], w=1.5)
    f.arrow(X(1.42), yab + 28, X(1.42), yf0, w=1.5, head=6)
    f.text(X(1.0) - 8, 205, '吸収', size=14, anchor='end', color=ACC2)
    f.text(X(1.75) + 9, 205, '蛍光', size=14, anchor='start', color=ACC)
    f.text(X(2.72), yab + 14, '振動緩和', size=13, anchor='start')
    f.line(X(1.42) + 8, yab + 14, X(2.68), yab + 14, w=0.9, color=SOFT, dash='2 3')
    f.text(X(2.2), 262, '基底状態', size=13, anchor='start')
    f.text(X(1.75), 40, '励起状態', size=13, color=ACC)
    f.text(200, 318, '核の配置（核間距離など）', size=13)
    f.arrow(24, 300, 24, 20, w=1.3)
    f.items.append('<g transform="translate(12,160) rotate(-90)">')
    f.text(0, 0, 'エネルギー', size=13)
    f.items.append('</g>')
    return f


@fig('sp-co-rot', alt='298 K の CO の回転準位の占有数を J=0 の占有数で割った棒グラフ。J=0 で 1、J=1 で 2.94、J=7 で最大の約 8.9 になり、その後は減って J=20 では 1 より小さい。')
def _():
    f = Fig(400, 280)
    N = lambda J: (2 * J + 1) * math.exp(-1.93 * J * (J + 1) / 207)
    T = f.axes(54, 16, 328, 205, (-0.7, 22.7), (0, 10), xlabel='J', ylabel='N_J / N_0', xticks=[0, 5, 7, 10, 15, 20], yticks=[0, 2, 4, 6, 8, 10], tick_size=12)
    for J in range(23):
        x, y = T(J, N(J))
        f.rect(x - 5, y, 10, T(0, 0)[1] - y, color='none', fill=ACC2 if J == 7 else ACC, sw=0)
    f.text(T(7, 0)[0], T(0, N(7))[1] - 11, '最大', size=13, color=ACC2)
    f.text(T(12.2, 0)[0], T(0, 8.9)[1], '縮重度 2J+1 で増え，', size=12.5, anchor='start')
    f.text(T(12.2, 0)[0], T(0, 8.0)[1], 'ボルツマン因子で減る', size=12.5, anchor='start')
    return f


def binodal(A):
    """正則溶液 ΔG/RT = x ln x + (1-x) ln(1-x) + A x(1-x) の共存組成（小さい方の x）"""
    return bisect(lambda x: math.log(x / (1 - x)) + A * (1 - 2 * x), 1e-6, 0.5 * (1 - math.sqrt(1 - 2 / A)))   # スピノーダルの組成より外側で探す


@fig('th-mix-gibbs', alt='正則溶液のモル混合ギブズエネルギーを組成に対して描いた図。A=0 と A=1 では下に凸の一つの谷、A=2 では中央がほぼ平らになり、A=3 では中央が盛り上がって谷が二つに分かれ、共通接線が組成 0.071 と 0.929 で接する。')
def _():
    f = Fig(400, 310)
    T = f.axes(66, 16, 306, 240, (0, 1), (-0.8, 0.12), xlabel='x_1', ylabel='', xticks=[0, 0.25, 0.5, 0.75, 1], yticks=[-0.6, -0.4, -0.2, 0], yfmt='{:.1f}', tick_size=12)
    f.items.append('<g transform="translate(16,136) rotate(-90)">')
    f.text(0, 0, 'Δ_{mix}G / RT', size=13)
    f.items.append('</g>')
    f.line(*T(0, 0), *T(1, 0), w=1, color=SOFT, dash='3 3')
    g = lambda A: (lambda x: (x * math.log(x) + (1 - x) * math.log(1 - x) if 0 < x < 1 else 0) + A * x * (1 - x))
    for A, c, w, d in ((0, INK, 1.8, '7 4'), (1, INK, 1.8, None), (2, ACC, 2.4, None), (3, ACC2, 2.4, None)):
        f.poly(curve(T, g(A), 0, 1), w=w, color=c, dash=d)
        f.text(T(0.5, 0)[0], T(0, g(A)(0.5))[1] + (-11 if A == 3 else 13), f'A = {A}', size=13, color=c)
    xb = binodal(3)
    for x in (xb, 1 - xb):
        f.dot(*T(x, g(3)(x)), r=4, color=ACC2)
    f.line(*T(xb, g(3)(xb)), *T(1 - xb, g(3)(xb)), w=1.2, color=ACC2, dash='4 3')
    return f


@fig('th-g-xi', alt='理想気体の異性化 A⇌B の系のギブズエネルギーを反応進行度 ξ に対して描いた図。K=3、298 K。混合の項がないと A から B へ直線で下がるが、混合の項のために曲線は ξ=0.75 で最小の −3.43 kJ になり、純粋な B の −2.72 kJ より低い。')
def _():
    f = Fig(400, 300)
    T = f.axes(60, 24, 270, 215, (0, 1), (-4, 0), xlabel='反応進行度 ξ', ylabel='G(ξ) − G(0) [kJ]', xticks=[0, 0.25, 0.5, 0.75, 1], yticks=[-4, -3, -2, -1, 0], tick_size=12)
    RT = 8.314e-3 * 298
    lin = lambda x: -x * RT * math.log(3)
    G = lambda x: lin(x) + RT * (((1 - x) * math.log(1 - x) if x < 1 else 0) + (x * math.log(x) if x > 0 else 0))
    f.poly([T(0, 0), T(1, lin(1))], w=1.8, dash='7 4')
    f.poly(curve(T, G, 0, 1), w=2.5, color=ACC)
    x, y = T(0.75, G(0.75))
    f.line(x, y, x, T(0, -4)[1], w=1, color=SOFT, dash='3 3')
    f.dot(x, y, r=4.5, color=ACC2)
    f.text(x - 14, y + 15, '平衡（傾き 0）−3.43', size=13, color=ACC2)
    f.dot(*T(0, 0), r=4)
    f.dot(*T(1, lin(1)), r=4)
    f.text(T(0, 0)[0] + 9, T(0, 0)[1] - 11, '純粋な A', size=13, anchor='start')
    f.text(T(1, 0)[0] + 9, T(0, lin(1))[1] - 8, '純粋な B', size=13, anchor='start')
    f.text(T(1, 0)[0] + 9, T(0, lin(1))[1] + 9, '−2.72', size=13, anchor='start')
    f.text(*T(0.46, -0.78), '混合の項がないとき', size=12.5, anchor='start')
    return f


@fig('th-carnot-ts', alt='カルノーサイクルの T-S 図。縦軸が温度、横軸がエントロピー。500 K と 300 K の水平な線（等温変化）と、二本の垂直な線（断熱変化）でできた長方形を、右・下・左・上の順に一周する。')
def _():
    f = Fig(380, 280)
    T = f.axes(60, 16, 300, 205, (0, 4), (0, 600), xlabel='S', ylabel='T [K]', xticks=[], yticks=[0, 300, 500], tick_size=13)
    P = [(1, 500), (3, 500), (3, 300), (1, 300)]
    f.poly([T(*p) for p in P], w=0, color='none', fill=BAND, close=True)
    for (a, b), (c, d), s, dx, dy, an in zip(P, P[1:] + P[:1], ('等温膨張', '断熱膨張', '等温圧縮', '断熱圧縮'), (0, 9, 0, -9), (-13, 0, 15, 0), ('middle', 'start', 'middle', 'end')):
        x1, y1 = T(a, b)
        x2, y2 = T(c, d)
        f.line(x1, y1, x2, y2, w=2.3, color=ACC)
        f.arrow(x1, y1, x1 + (x2 - x1) * 0.58, y1 + (y2 - y1) * 0.58, w=2.3, color=ACC, head=10)
        f.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, s, size=13, anchor=an)
    return f


@fig('th-pv-iso-adia', alt='単原子理想気体 1 mol を 298 K、10 L から 20 L まで可逆に膨張させる P-V 図。等温線は 124 kPa まで、断熱線はそれより急に下がり 78 kPa、188 K に着く。曲線の下の面積が気体のした仕事で、断熱の方が小さい。')
def _():
    f = Fig(400, 300)
    T = f.axes(62, 16, 320, 225, (8, 22), (0, 280), xlabel='V [L]', ylabel='p [kPa]', xticks=[10, 15, 20], yticks=[0, 100, 200], tick_size=12)
    p0 = 8.314 * 298 / 10.0
    iso, adi = (lambda v: p0 * 10 / v), (lambda v: p0 * (10 / v) ** (5 / 3))
    f.poly([T(10, 0)] + curve(T, adi, 10, 20) + [T(20, 0)], w=0, color='none', fill=BAND, close=True)
    f.poly(curve(T, iso, 10, 20), w=2.4, color=ACC2)
    f.poly(curve(T, adi, 10, 20), w=2.4, color=ACC)
    f.line(*T(10, 0), *T(10, p0), w=1, color=SOFT, dash='3 3')
    f.line(*T(20, 0), *T(20, iso(20)), w=1, color=SOFT, dash='3 3')
    f.dot(*T(10, p0), r=4)
    f.dot(*T(20, iso(20)), r=4, color=ACC2)
    f.dot(*T(20, adi(20)), r=4, color=ACC)
    f.text(T(10, 0)[0] + 9, T(0, p0)[1] - 8, '298 K', size=13, anchor='start')
    f.text(T(15.2, 0)[0], T(0, iso(15.2))[1] - 16, '等温（298 K のまま）', size=13, anchor='start', color=ACC2)
    f.text(T(19.6, 0)[0], T(0, adi(20))[1] + 17, '断熱（188 K へ）', size=13, anchor='end', color=ACC)
    f.text(T(12.8, 0)[0], T(0, 45)[1], '面積＝した仕事', size=13)
    return f


@fig('gt-h2o-symmetry', alt='水分子の対称要素の図。分子は紙面（xz 面）にあり、酸素を通り H−O−H の角を二等分する縦の線が C2 軸（z 軸）。鏡映面は、分子のある面と、それに垂直で C2 軸を含む面の二枚。')
def _():
    f = Fig(400, 270)
    ox, oy = 180, 110
    # 分子面（紙面）σv(xz)
    f.rect(70, 34, 220, 180, color=ACC, fill='#f1f8f6', sw=1.3, dash='6 4')
    # それに垂直な面 σv'(yz)（斜めに見た平行四辺形）
    f.poly([(ox - 34, 60), (ox + 34, 18), (ox + 34, 196), (ox - 34, 238)], w=1.3, color=ACC2, fill='#fdeee4', close=True, dash='6 4')
    f.line(ox, 8, ox, 250, w=1.4, dash='9 3 2 3')
    th = math.radians(104.5 / 2)
    L = 82
    for s in (-1, 1):
        hx, hy = ox + s * L * math.sin(th), oy + L * math.cos(th)
        f.line(ox, oy, hx, hy, w=3)
        f.circle(hx, hy, 13, fill='#ffffff', sw=1.4)
        f.text(hx, hy + 1, 'H', size=14)
    f.circle(ox, oy, 17, fill='#f6c9bd', sw=1.4)
    f.text(ox, oy + 1, 'O', size=15)
    f.text(ox + 8, 256, 'C_2 軸', size=14, anchor='start')
    f.text(300, 200, 'σ_v（分子面）', size=13, anchor='start', color=ACC)
    f.line(290, 200, 298, 200, w=1, color=ACC)
    f.text(228, 16, "σ_v'（分子面に垂直）", size=13, anchor='start', color=ACC2)
    return f


@fig('gt-h2o-modes', alt='水の3つの基準振動の図。対称伸縮（A1）は2本の O−H が同時に伸びる。変角（A1）は2つの H が互いに近づき角が狭くなる。逆対称伸縮（B1）は片方の O−H が伸びるとき他方が縮む。')
def _():
    f = Fig(440, 190)
    th = math.radians(104.5 / 2)
    for k, (name, mode) in enumerate((('対称伸縮（A_1）', 'ss'), ('変角（A_1）', 'b'), ('逆対称伸縮（B_1）', 'as'))):
        ox, oy, L = 76 + k * 144, 52, 52
        for s in (-1, 1):
            ux, uy = s * math.sin(th), math.cos(th)
            hx, hy = ox + L * ux, oy + L * uy
            f.line(ox, oy, hx, hy, w=2.6)
            if mode == 'b':
                vx, vy = -s * math.cos(th), math.sin(th)
                a, b = 11, 36
            else:
                sg = 1 if (mode == 'ss' or s > 0) else -1
                vx, vy = sg * ux, sg * uy
                a, b = (11, 34) if sg > 0 else (11, 34)
            f.arrow(hx + a * vx, hy + a * vy, hx + b * vx, hy + b * vy, w=2, color=ACC2, head=8)
            f.circle(hx, hy, 10, fill='#ffffff', sw=1.4)
            f.text(hx, hy + 1, 'H', size=12)
        # O は重心を保つ向きに少し動く
        if mode == 'as':
            f.arrow(ox - 13, oy, ox - 30, oy, w=2, color=ACC2, head=7)
        else:
            f.arrow(ox, oy - 13, ox, oy - 30, w=2, color=ACC2, head=7)
        f.circle(ox, oy, 12, fill='#f6c9bd', sw=1.4)
        f.text(ox, oy + 1, 'O', size=13)
        f.text(ox, 170, name, size=13)
    return f


@fig('sf-tight-binding', alt='1次元の原子鎖の強結合バンド。縦軸はエネルギー、横軸は波数 ka で −π から π まで。余弦の形で、k=0 で最小の α+2β、両端で最大の α−2β。幅は 4|β|。原子あたり電子1個では ka=−π/2 から π/2 まで、エネルギー α までが埋まる。')
def _():
    f = Fig(400, 300)
    T = f.axes(74, 20, 262, 215, (-math.pi, math.pi), (-2.4, 2.4), xlabel='ka', xticks=[], yticks=[], tick_size=12)
    E = lambda q: -2 * math.cos(q)
    f.poly([T(-math.pi / 2, 0)] + curve(T, E, -math.pi / 2, math.pi / 2) + [T(math.pi / 2, 0)], w=0, color='none', fill='#cfe5e1', close=True)
    f.poly(curve(T, E, -math.pi, math.pi), w=2.2)
    f.poly(curve(T, E, -math.pi / 2, math.pi / 2), w=3.4, color=ACC)
    f.line(*T(-math.pi, 0), *T(math.pi, 0), w=1.2, color=ACC2, dash='5 3')
    for q, s in ((-math.pi, '−π'), (-math.pi / 2, '−π/2'), (0, '0'), (math.pi / 2, 'π/2'), (math.pi, 'π')):
        x = T(q, 0)[0]
        f.line(x, 235, x, 239, w=1.2)
        f.text(x, 249, s, size=13)
    for e, s in ((-2, 'α+2β'), (0, 'α'), (2, 'α−2β')):
        f.line(70, T(0, e)[1], 74, T(0, e)[1], w=1.2)
        f.text(66, T(0, e)[1], s, size=13, anchor='end')
    f.text(T(0, 0)[0], T(0, -0.75)[1], '電子が入る', size=13)
    f.text(T(0, 0)[0], T(0, 0.32)[1], 'フェルミ準位', size=13, color=ACC2)
    x = T(math.pi, 0)[0] + 16
    f.arrow(x, T(0, -2)[1], x, T(0, 2)[1], w=1.3, head=7, double=True)
    f.text(x + 7, T(0, 0)[1], '4|β|', size=14, anchor='start')
    return f


@fig('sf-langmuir', alt='ラングミュアの吸着等温線。K=0.50 /kPa。圧力 2.0 kPa で被覆率 0.50、18 kPa で 0.90。低圧では原点を通る直線に近く、高圧では 1 に近づいて飽和する。')
def _():
    f = Fig(400, 280)
    T = f.axes(56, 16, 326, 205, (0, 24), (0, 1.1), xlabel='p [kPa]', ylabel='被覆率 θ', xticks=[0, 2, 6, 12, 18, 24], yticks=[0, 0.5, 0.9, 1.0], tick_size=12, yfmt='{:.1f}')
    th = lambda p: 0.5 * p / (1 + 0.5 * p)
    f.line(*T(0, 1), *T(24, 1), w=1, color=SOFT, dash='4 3')
    f.line(*T(0, 0), *T(2.1, 1.05), w=1.4, dash='6 4')
    f.poly(curve(T, th, 0, 24, 300), w=2.5, color=ACC)
    for p in (2, 18):
        x, y = T(p, th(p))
        f.line(x, y, x, T(0, 0)[1], w=1, color=SOFT, dash='3 3')
        f.line(T(0, 0)[0], y, x, y, w=1, color=SOFT, dash='3 3')
        f.dot(x, y, r=4, color=ACC2)
    f.text(T(3.2, 0)[0], T(0, 0.30)[1], '低圧の極限 θ ≈ Kp は破線', size=13, anchor='start')
    f.text(T(5.2, 0)[0], T(0, 0.60)[1], '圧力 9 倍で 0.50 → 0.90', size=13, anchor='start', color=ACC2)
    return f


@fig('bc-hill', alt='酸素飽和度と酸素分圧の曲線。P50 はどちらも 26 Torr。ヒル係数 2.8 の曲線は S 字形で、40 Torr で 0.770、100 Torr で 0.978。ヒル係数 1 の曲線は双曲線で、40 Torr で 0.606、100 Torr で 0.794。')
def _():
    f = Fig(400, 300)
    T = f.axes(56, 16, 326, 225, (0, 110), (0, 1), xlabel='酸素分圧 p [Torr]', ylabel='飽和度 Y', xticks=[0, 26, 40, 60, 80, 100], yticks=[0, 0.25, 0.5, 0.75, 1.0], tick_size=12)
    Y = lambda n: (lambda p: p ** n / (26 ** n + p ** n))
    for p, s in ((40, '組織'), (100, '肺')):
        f.line(*T(p, 0), *T(p, 1), w=1, color=SOFT, dash='3 3')
        f.text(T(p, 0)[0] + 5, T(0, 0.06)[1], s, size=13, anchor='start')
    f.poly(curve(T, Y(1), 0, 110), w=2.1, dash='7 4')
    f.poly(curve(T, Y(2.8), 0, 110), w=2.5, color=ACC)
    f.dot(*T(26, 0.5), r=4)
    for n, c in ((2.8, ACC2), (1, INK)):
        for p in (40, 100):
            f.dot(*T(p, Y(n)(p)), r=4, color=c)
    f.text(*T(62, 0.985), 'n = 2.8', size=13, color=ACC)
    f.text(*T(70, 0.63), 'n = 1', size=13)
    f.text(T(26, 0)[0] + 5, T(0, 0.42)[1], 'P_{50}', size=13, anchor='start')
    return f


def sn2_ligands(d):
    """SN2 の図の置換基の位置 {名前: (x, y（上が正）, z（手前が正）)}。d=-1 出発物・+1 生成物"""
    t = 15 * d
    return {'C2H5': (t, 38, 0), 'CH3': (t + 14, -24, -30), 'H': (t - 9, -34, 30), ('Br' if d < 0 else 'OH'): (-40 * d, 0, 0)}


@fig('or-sn2', alt='(R)-2-ブロモブタンの SN2 反応の図。水酸化物イオンが臭素の反対側から炭素を攻撃し、O−C 結合ができながら C−Br 結合が切れる遷移状態を経て、(S)-2-ブタノールと臭化物イオンになる。三つの置換基は傘が裏返るように反転する。')
def _():
    f = Fig(452, 200)
    # 中心炭素：C2H5 は紙面，H は手前（くさび），CH3 は奥（破線のくさび）。Br は右，OH は左から
    def wedge(x, y, x2, y2, solid=True):
        a = math.atan2(y2 - y, x2 - x)
        nx, ny = -math.sin(a) * 4.5, math.cos(a) * 4.5
        if solid:
            f.poly([(x, y), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny)], w=0.8, fill=INK, close=True)
        else:
            for i in range(1, 7):
                t = i / 6
                f.line(x + (x2 - x) * t + nx * t, y + (y2 - y) * t + ny * t, x + (x2 - x) * t - nx * t, y + (y2 - y) * t - ny * t, w=1.4)

    def center(cx, cy, d):
        """d=-1：置換基が左へ傾く（出発物），+1：右へ傾く（生成物），0：遷移状態"""
        L = sn2_ligands(d)
        for name, lab, (dx, dy) in (('C2H5', 'C_2H_5', (0, -11)), ('H', 'H', (-4, 11)), ('CH3', 'CH_3', (13, 11))):
            x, y, z = L[name]
            if z:
                wedge(cx, cy, cx + x, cy - y, solid=z > 0)
            else:
                f.line(cx, cy, cx + x, cy - y, w=1.9)
            f.text(cx + x + dx, cy - y + dy, lab, size=13)
    cy = 88
    f.text(22, cy, 'HO^-', size=15, color=ACC)
    center(92, cy, -1)
    f.line(92, cy, 122, cy, w=1.9)
    f.text(134, cy, 'Br', size=15, color=ACC2)
    # 電子対の移動：O の非共有電子対 → C，C−Br の結合電子対 → Br
    f.poly([(28, cy - 11), (44, cy - 32), (66, cy - 30), (84, cy - 9)], w=1.5, color=ACC, smooth=True)
    f.arrow(80, cy - 14, 86, cy - 6, w=1.5, color=ACC, head=7)
    f.poly([(107, cy - 3), (111, cy - 20), (126, cy - 22), (133, cy - 13)], w=1.5, color=ACC2, smooth=True)
    f.arrow(131, cy - 17, 134, cy - 10, w=1.5, color=ACC2, head=7)
    f.arrow(152, cy, 176, cy)
    # 遷移状態
    f.text(202, cy, 'HO', size=14, color=ACC)
    f.line(215, cy, 238, cy, w=1.8, dash='3 4', color=ACC)
    center(243, cy, 0)
    f.line(248, cy, 272, cy, w=1.8, dash='3 4', color=ACC2)
    f.text(284, cy, 'Br', size=14, color=ACC2)
    f.poly([(190, 26), (184, 26), (184, 150), (190, 150)], w=1.4)
    f.poly([(294, 26), (300, 26), (300, 150), (294, 150)], w=1.4)
    f.text(313, 30, '−  ‡', size=14)
    f.arrow(308, cy, 330, cy)
    f.text(346, cy, 'HO', size=14, color=ACC)
    f.line(358, cy, 380, cy, w=1.9)
    center(380, cy, 1)
    f.text(84, 182, '(R)', size=15, weight='bold')
    f.text(242, 182, '遷移状態', size=13)
    f.text(382, 182, '(S) ＋ Br^-', size=15, weight='bold')
    return f


@fig('st-three-level', alt='エネルギー 0、ε、2ε の3準位の占有率を3つの温度で比べた図。kBT=0.3ε では基底準位が 0.964、kBT=ε では 0.665、0.245、0.090、kBT=10ε では 0.367、0.332、0.301 とほぼ均等になる。')
def _():
    f = Fig(420, 230)
    for k, t in enumerate((0.3, 1, 10)):
        x0 = 44 + k * 128
        w = [math.exp(-j / t) for j in range(3)]
        q = sum(w)
        for j in range(3):
            y = 160 - j * 54
            f.rect(x0, y - 11, 72 * w[j] / q, 22, color='none', fill=ACC if k != 1 else ACC2, sw=0)
            f.line(x0, y - 15, x0, y + 15, w=1.4)
            f.text(x0 + 72 * w[j] / q + 5, y, f'{w[j] / q:.3f}', size=12, anchor='start')
            if k == 0:
                f.text(x0 - 8, y, ('0', 'ε', '2ε')[j], size=14, anchor='end')
        f.text(x0 + 42, 196, f'k_BT = {t if t != 1 else ""}ε', size=14)
        f.text(x0 + 42, 217, f'q = {q:.3f}', size=13, color=SOFT)
    f.text(210, 16, '占有率（棒の長さ）', size=13)
    return f


@fig('ma-calibration', alt='吸光度の検量線。濃度 1、2、3、4 μmol/L の測定点と、最小二乗法で当てはめた傾き 0.0994、切片 0.0035 の直線。直線は重心（2.5, 0.252）を通る。吸光度 0.250 を横に読むと濃度 2.48。')
def _():
    f = Fig(400, 290)
    T = f.axes(62, 16, 320, 215, (0, 5), (0, 0.5), xlabel='濃度 c [μmol/L]', ylabel='吸光度 A', xticks=range(0, 6), yticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5], yfmt='{:.1f}', tick_size=12)
    m, n = 0.0994, 0.0035
    f.poly([T(1, m + n), T(4, 4 * m + n)], w=2.3, color=ACC)
    for a, b in ((0, 1), (4, 5)):
        f.poly([T(a, a * m + n), T(b, b * m + n)], w=1.6, color=ACC, dash='4 4')
    for c, A in ((1, .105), (2, .198), (3, .304), (4, .401)):
        f.dot(*T(c, A), r=4.5)
    xu = (0.250 - n) / m
    x, y = T(xu, 0.250)
    f.line(T(0, 0)[0], y, x, y, w=1.2, color=ACC2, dash='4 3')
    f.arrow(x, y, x, T(0, 0)[1], w=1.2, color=ACC2, head=7)
    f.text(T(0, 0)[0] + 6, y - 11, 'A = 0.250', size=13, anchor='start', color=ACC2)
    f.text(x + 7, T(0, 0.03)[1], '2.48', size=13, anchor='start', color=ACC2)
    f.text(T(2.75, 0)[0], T(0, 0.17)[1], '実線：測った範囲（内挿）', size=12.5, anchor='start')
    f.text(T(2.75, 0)[0], T(0, 0.13)[1], '破線：範囲の外（外挿）', size=12.5, anchor='start')
    return f


@fig('po-flory', alt='反応率 0.99 の逐次重合の最確分布。横軸は重合度。数の割合は重合度 1 から単調に減り、質量の割合は重合度 100 付近で最大になる。数平均重合度は 100、重量平均重合度は 199。')
def _():
    f = Fig(400, 290)
    T = f.axes(52, 16, 330, 215, (0, 600), (0, 1.08), xlabel='重合度 x', ylabel='割合（最大値を 1 とする）', xticks=[0, 100, 200, 300, 400, 500, 600], yticks=[0, 0.5, 1.0], yfmt='{:.1f}', tick_size=12)
    p = 0.99
    xm = -1 / math.log(p)
    f.poly(curve(T, lambda x: p ** (x - 1), 1, 600), w=2.1, dash='7 4')
    W = lambda x: x * p ** x / (xm * p ** xm)
    f.poly(curve(T, W, 1, 600), w=2.5, color=ACC)
    for x, s, y in ((100, 'x_n = 100', 1.0), (199, 'x_w = 199', 0.8)):
        f.line(*T(x, 0), *T(x, W(x)), w=1.1, color=ACC2, dash='4 3')
        f.dot(*T(x, W(x)), r=4, color=ACC2)
        f.text(T(x, 0)[0] + 9, T(0, W(x))[1] - 9, s, size=13, anchor='start', color=ACC2)
    f.text(*T(330, 0.62), '質量の割合 ∝ xp^{x−1}', size=13, anchor='start', color=ACC)
    f.text(*T(207, 0.17), '数の割合 ∝ p^{x−1}', size=13, anchor='start')
    return f


# ================================================================ 2026-12-30 追加：有機の反応機構
# 緑の曲がった矢印は電子対の移動。反応の前後の原子と電荷の数は描くときに確かめる（tools/mechsk.py の balance）
@fig('or-hbr-markov', alt='プロペンへの臭化水素の付加の2つの道筋。上は過酸化物がない場合で、二重結合が水素を受け取って第二級カルボカチオンになり、臭化物イオンが結合して 2-ブロモプロパンになる。下は過酸化物がある場合で、臭素ラジカルが先に端の炭素に付いて第二級ラジカルになり、1-ブロモプロパンになる。')
def _():
    f = Fig(452, 282)

    def propene(y):
        return sk(f, 34, y, {1: (0, 0, 'H_2C', 'e'), 2: (36, 0, 'CH'), 3: (76, 0, 'CH_3', 's')}, [(1, 2, 2), (2, 3)])
    y = 84
    f.text(10, 16, '過酸化物なし（イオンの反応）', size=13, anchor='start', weight='bold')
    a = propene(y)
    hb = sk(f, 34, y - 34, {1: (0, 0, 'H'), 2: (34, 0, 'Br')}, [(1, 2)], color={2: ACC2})
    push(f, (52, y - 6), (37, y - 25), 9)
    push(f, (50, y - 38), (64, y - 41), 8, color=ACC2)
    f.arrow(142, y, 170, y)
    c = sk(f, 196, y, {1: (0, 0, 'H_3C', 'e'), 2: (32, 0, 'CH^+'), 3: (76, 0, 'CH_3', 's')}, [(1, 2), (2, 3)])
    br = word(f, 230, y - 38, 'Br^-', color=ACC2)
    push(f, (222, y - 30), (224, y - 11), 8, color=ACC2)
    f.arrow(304, y, 332, y)
    d = sk(f, 360, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'CH'), 3: (60, 0, 'CH_3', 's'), 4: (28, -32, 'Br')}, [(1, 2), (2, 3), (2, 4)], color={4: ACC2})
    balance('HBr の付加 1', [a, hb], [c, br])
    balance('HBr の付加 2', [c, br], [d])
    f.text(230, y + 26, '第二級カチオン', size=12.5)
    f.text(390, y + 26, '2-ブロモプロパン', size=12.5)
    f.line(10, 132, 442, 132, w=0.8, color=GRID)
    y = 214
    f.text(10, 152, '過酸化物あり（ラジカルの反応）', size=13, anchor='start', weight='bold')
    a = propene(y)
    b0 = sk(f, 34, y - 30, {1: (0, 0, 'Br')}, [], rad=(1,), color={1: ACC2})
    f.arrow(142, y, 170, y)
    r = sk(f, 216, y, {1: (0, 0, 'BrCH_2', 'e'), 2: (28, 0, 'CH'), 3: (60, 0, 'CH_3', 's')}, [(1, 2), (2, 3)], rad=(2,))
    f.arrow(306, y, 342, y, label='HBr', size=12.5)
    hbr = chem('HBr')
    e = sk(f, 390, y, {1: (0, 0, 'BrCH_2', 'e'), 2: (27, 0, 'CH_2', 's'), 3: (27, 32, 'CH_3', 's')}, [(1, 2), (2, 3)])
    b1 = sk(f, 328, y + 20, {1: (0, 0, 'Br')}, [], rad=(1,), color={1: ACC2}, size=12.5)
    f.text(312, y + 20, '−', size=13)
    balance('ラジカル付加 1', [a, b0], [r])
    balance('ラジカル付加 2', [r, hbr], [e, b1])
    f.text(230, y + 26, '第二級ラジカル', size=12.5)
    f.text(390, y + 56, '1-ブロモプロパン', size=12.5)
    return f


BR_ADD = {}   # ブロモニウムイオンから生じる 2,3-ジブロモブタンの立体（(cis・trans, 攻撃された炭素) → (C2, C3) の R/S）


def br_center(left, br_up, me_front):
    """2,3-ジブロモブタンの C2（left）・C3 の置換基の向き（x 右・y 上・z 手前）。Br が上なら残りの2つは下向き"""
    s, t = (-1 if left else 1), (-1 if br_up else 1)
    z = 1 if me_front else -1
    return {'Br': (0, -t, 0), 'C': (-s, 0, 0), 'CH3': (0.6 * s, 0.5 * t, 0.8 * z), 'H': (0.6 * s, 0.5 * t, -0.8 * z)}


def chirality(L, rank):
    """置換基の向きと順位（高い順）から R/S。x 右・y 上・z 手前"""
    a, b, c = (L[k] for k in rank[:3])
    det = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return 'S' if det > 0 else 'R'


@fig('or-bromonium', alt='ブロモニウムイオンへの臭化物イオンの攻撃の図。三員環の反対側から C2 または C3 が攻撃され、2つの臭素は互いに反対側に付く。cis-2-ブテンからは (2R,3R) と (2S,3S) が等しい量でき、trans-2-ブテンからはどちらを攻撃してもメソ体 (2R,3S) になる。')
def _():
    f = Fig(472, 372)

    def arms(x, y, left, down, front):
        """メチル基と H を1つの炭素に付ける。手前はくさび，奥は破線"""
        s, t = (-1 if left else 1), (1 if down else -1)
        me = (x + 24 * s, y + 13 * t) if front else (x + 11 * s, y + 25 * t)
        h = (x + 11 * s, y + 25 * t) if front else (x + 24 * s, y + 13 * t)
        return me, h

    def draw(ox, oy, sides, br, cation):
        """sides：C2・C3 のメチル基が手前か。br：C2・C3 の Br が上か（cation では三員環）"""
        at, bo = {2: (0, 0, None), 3: (36, 0, None)}, [(2, 3)]
        if cation:
            at['b'] = (18, -34, 'Br^+')
            bo += [(2, 'b'), (3, 'b')]
        for c, x, left, front, up in ((2, 0, True, sides[0], br[0]), (3, 36, False, sides[1], br[1])):
            me, h = arms(x, 0, left, up, front)
            at[f'm{c}'] = (me[0], me[1] + (0 if front else 5 if up else -5), *(('H_3C', 'e') if left else ('CH_3', 's')))
            at[f'h{c}'] = (*h, 'H')
            bo += [(c, f'm{c}', 'w' if front else 'h'), (c, f'h{c}', 'h' if front else 'w')]
            if not cation:
                at[f'b{c}'] = (x, -32 if up else 32, 'Br')
                bo.append((c, f'b{c}'))
        return sk(f, ox, oy, at, bo, color={'b': ACC2, 'b2': ACC2, 'b3': ACC2})
    for kind, oy, name in (('cis', 70, 'cis-2-ブテンから'), ('trans', 252, 'trans-2-ブテンから')):
        front = (True, kind == 'cis')
        f.text(10, oy - 56, name, size=13.5, anchor='start', weight='bold')
        ion = draw(62, oy, front, (True, True), True)
        nu = word(f, 80, oy + 62, 'Br^-', color=ACC2)
        push(f, (74, oy + 53), (66, oy + 8), -5)
        push(f, (86, oy + 53), (94, oy + 8), 5)
        f.text(60, oy + 44, 'a', size=13, italic=True, color=ACC)
        f.text(100, oy + 44, 'b', size=13, italic=True, color=ACC)
        f.arrow(150, oy, 186, oy)
        for i, (hit, ox) in enumerate(((2, 230), (3, 386))):
            up = (hit != 2, hit != 3)
            pr = draw(ox, oy, front, up, False)
            balance('臭素の付加', [ion, nu], [pr])
            rs = tuple(chirality(br_center(j == 0, up[j], front[j]), ('Br', 'C', 'CH3', 'H')) for j in (0, 1))
            BR_ADD[kind, hit] = rs
            f.text(ox + 18, oy + 66, f'{"ab"[i]}：(2{rs[0]},3{rs[1]})', size=13)
        f.text(326, oy + 66, '＋' if kind == 'cis' else '＝', size=16)
        f.text(326, oy + 90, '鏡像異性体が 1:1（ラセミ体）' if kind == 'cis' else '同じ物質（メソ体）', size=13, color=ACC)
    f.line(10, 178, 462, 178, w=0.8, color=GRID)
    return f


@fig('or-methyl-shift', alt='3,3-ジメチル-1-ブテンに水素イオンが付いてできる第二級カルボカチオンの図。隣の炭素のメチル基が電子対ごと移ると第三級カルボカチオンになる。第二級のまま塩化物イオンが結合すると 3-クロロ-2,2-ジメチルブタン、転位のあとに結合すると 2-クロロ-2,3-ジメチルブタンになる。')
def _():
    f = Fig(440, 268)
    y = 62

    def neo(ox, oy, right, bonds, col=None):
        """H3C–CH(…)–C(…) の骨格"""
        return sk(f, ox, oy, {1: (0, 0, 'H_3C', 'e'), **right}, bonds, color=col)
    a = neo(36, y, {2: (34, 0, 'CH^+'), 3: (76, 0, 'C'), 4: (76, -36, 'CH_3', 's'), 5: (76, 36, 'CH_3', 's'), 6: (110, 0, 'CH_3', 's')},
            [(1, 2), (2, 3), (3, 4), (3, 5), (3, 6)], {4: ACC})
    push(f, (108, y - 22), (72, y - 11), -11)
    f.arrow(180, y, 246, y, label='転位', below='*k*_r')
    b = neo(286, y, {2: (34, 0, 'CH'), 4: (34, -36, 'CH_3', 's'), 3: (72, 0, 'C^+', 's'), 5: (72, 36, 'CH_3', 's'), 6: (112, 0, 'CH_3', 's')},
            [(1, 2), (2, 4), (2, 3), (3, 5), (3, 6)], {4: ACC})
    f.text(66, y - 44, '第二級', size=13, weight='bold')
    f.text(396, y - 44, '第三級（安定）', size=13, weight='bold')
    balance('メチル転位', [a], [b])
    cl = word(f, 40, 128, 'Cl^-', color=ACC2)
    f.arrow(66, 104, 66, 156)
    f.text(82, 130, '*k*_c', size=13, anchor='start')
    cl2 = word(f, 330, 128, 'Cl^-', color=ACC2)
    f.arrow(358, 116, 358, 156)
    y = 204
    c = neo(36, y, {2: (30, 0, 'CH'), 7: (30, -34, 'Cl'), 3: (68, 0, 'C'), 4: (68, -34, 'CH_3', 's'), 5: (68, 34, 'CH_3', 's'), 6: (102, 0, 'CH_3', 's')},
            [(1, 2), (2, 7), (2, 3), (3, 4), (3, 5), (3, 6)], {4: ACC, 7: ACC2})
    d = neo(286, y, {2: (34, 0, 'CH'), 4: (34, 34, 'CH_3', 's'), 3: (72, 0, 'C'), 7: (72, -34, 'Cl'), 5: (72, 34, 'CH_3', 's'), 6: (106, 0, 'CH_3', 's')},
            [(1, 2), (2, 4), (2, 3), (3, 7), (3, 5), (3, 6)], {4: ACC, 7: ACC2})
    balance('第二級の捕捉', [a, cl], [c])
    balance('第三級の捕捉', [b, cl2], [d])
    f.text(96, 258, '3-クロロ-2,2-ジメチルブタン', size=12.5)
    f.text(346, 258, '2-クロロ-2,3-ジメチルブタン', size=12.5)
    return f


@fig('or-hydroboration', alt='1-メチルシクロヘキセンのヒドロホウ素化と酸化の図。ホウ素と水素が環の同じ面（手前）から同時に付き、ホウ素は C2、水素は C1 に付く。メチル基は奥を向く。酸化で、ホウ素が立体を保ったまま OH に置き換わり、OH とメチル基は trans になる。')
def _():
    f = Fig(456, 196)
    R = ring(27, start=-30)   # 0：右上（C1），1：右下（C2）
    cy = 84

    def ringat(ox, extra, bonds, dbl=False, col=None):
        at = {k: (x, y, None) for k, (x, y) in R.items()}
        at.update(extra)
        return sk(f, ox, cy, at, [(k, (k + 1) % 6, 2 if dbl and k == 0 else 1) for k in range(6)] + bonds, color=col)
    x0, y0, x1, y1 = *R[0], *R[1]
    # 遷移状態：C1・C2・B・H の四員環（点線）。原子価には数えないので，左の物質として釣り合いを見る
    a = ringat(44, {'m': (x0 + 4, y0 - 32, 'CH_3', 's'), 'h': (x0 + 34, y0 + 1, 'H'), 'b': (x1 + 42, y1 + 1, 'BH_2', 's')},
               [(0, 'm'), (0, 'h', 'p'), (1, 'b', 'p'), ('h', 'b')], dbl=True, col={'h': ACC, 'b': ACC2})
    f.text(44 + x0 - 11, cy + y0 + 5, '1', size=11, color=SOFT)
    f.text(44 + x1 - 11, cy + y1 - 4, '2', size=11, color=SOFT)
    f.arrow(152, cy, 180, cy)
    b = ringat(222, {'m': (x0 + 8, y0 - 32, 'CH_3', 's'), 'h': (x0 + 28, y0 - 6, 'H'), 'b': (x1 + 24, y1 + 14, 'BH_2', 's')},
               [(0, 'm', 'h'), (0, 'h', 'w'), (1, 'b', 'w')], col={'h': ACC, 'b': ACC2})
    balance('シン付加', [a], [b])
    f.arrow(296, cy, 350, cy, label='H_2O_2', below='NaOH', size=12.5)
    ringat(386, {'m': (x0 + 4, y0 - 32, 'CH_3', 'm'), 'h': (x0 + 28, y0 - 6, 'H'), 'b': (x1 + 14, y1 + 26, 'OH', 's')},
           [(0, 'm', 'h'), (0, 'h', 'w'), (1, 'b', 'w')], col={'h': ACC, 'b': ACC2})
    f.text(72, 160, '同じ面から付く', size=13)
    f.text(236, 160, 'H と B は cis', size=13)
    f.text(390, 160, 'CH_3 と OH は trans', size=12.5)
    f.text(228, 184, '（鏡像異性体の一方だけを描いた）', size=12, color=SOFT)
    return f


def arenium(f, ox, oy, sub, lab, plus, bad=None):
    """σ 錯体の共鳴構造。0 番（上）に NO2 と H，sub 番に置換基 lab，plus 番に正電荷"""
    R = ring(25)
    at = {k: (x, y, None) for k, (x, y) in R.items()}
    at['n'], at['h'] = (-15, -50, 'O_2N', 'e'), (15, -50, 'H', 's')
    u = R[sub]
    at['s'] = (u[0] * 2.0, u[1] * 2.0, lab, 's' if u[0] > 1 else 'm')
    dbl = {1: [(2, 3), (4, 5)], 3: [(1, 2), (4, 5)], 5: [(1, 2), (3, 4)]}[plus]
    bo = [(k, (k + 1) % 6, 2 if (k, (k + 1) % 6) in dbl else 1) for k in range(6)]
    p = R[plus]
    k = 0.52   # ＋は環の内側に書く（置換基と重ならない）
    return sk(f, ox, oy, at, bo + [(0, 'n'), (0, 'h'), (sub, 's')], charge={plus: (1, p[0] * k - p[0], p[1] * k - p[1])},
              color={'n': ACC, 's': ACC2 if plus == sub else INK})


@fig('or-sigma-complex', alt='芳香族ニトロ化の中間体（シグマ錯体）の共鳴構造を3つずつ並べた図。ニトロベンゼンのパラ位への攻撃では、正電荷がニトロ基の付いた炭素に来る不利な構造が1つある。メタ位への攻撃では、正電荷はニトロ基の付いた炭素に来ない。トルエンのパラ位への攻撃では、正電荷がメチル基の付いた炭素に来て安定になる構造が1つある。')
def _():
    f = Fig(440, 470)
    rows = (('ニトロベンゼンのパラ位を攻撃', 3, 'NO_2', '不利（＋が NO_2 の隣）'), ('ニトロベンゼンのメタ位を攻撃', 2, 'NO_2', None), ('トルエンのパラ位を攻撃', 3, 'CH_3', '有利（＋を CH_3 が支える）'))
    for r, (name, sub, lab, note) in enumerate(rows):
        top = 156 * r
        f.text(10, top + 16, name, size=13.5, anchor='start', weight='bold')
        S = []
        for i, plus in enumerate((1, 3, 5)):
            ox, oy = 80 + 140 * i, top + 86
            if plus == sub:
                f.rect(ox - 52, oy - 62, 104, 124, color=ACC2 if lab == 'NO_2' else ACC, sw=1.2, r=8, dash='4 4')
            S.append(arenium(f, ox, oy, sub, lab, plus))
            if i:
                f.arrow(ox - 84, oy, ox - 56, oy, double=True, head=7, w=1.4)
                balance('共鳴', [S[0]], [S[i]])
        if note:
            f.text(430, top + 16, note, size=12.5, anchor='end', color=ACC2 if lab == 'NO_2' else ACC)
        else:
            f.text(430, top + 16, '＋は NO_2 の付いた炭素に来ない', size=12.5, anchor='end', color=ACC)
        if r:
            f.line(10, top, 430, top, w=0.8, color=GRID)
    return f


@fig('or-fc-mech', alt='フリーデル＝クラフツアシル化の機構の図。塩化アルミニウムが塩化アセチルから塩化物イオンを引き抜いてアシリウムイオンができる。ベンゼンの π 電子がその炭素を攻撃してシグマ錯体になり、水素イオンがとれてアセトフェノンになる。')
def _():
    f = Fig(440, 262)
    y = 48
    a = sk(f, 34, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, None), 3: (28, -30, 'O'), 4: (56, 0, 'Cl', 's')}, [(1, 2), (2, 3, 2), (2, 4)], color={4: ACC2})
    f.text(120, y, '+', size=17)
    al = word(f, 152, y, 'AlCl_3')
    push(f, (97, y - 9), (134, y - 9), 12, color=ACC2)
    f.arrow(188, y, 226, y)
    b = sk(f, 262, y, {1: (0, 0, 'H_3C', 'e'), 2: (32, 0, 'C'), 3: (66, 0, 'O^+', 's')}, [(1, 2), (2, 3, 3)])
    f.text(362, y, '+', size=17)
    c = word(f, 402, y, 'AlCl_4^-', color=ACC2)
    balance('アシリウムイオン', [a, al], [b, c])
    f.text(296, y + 26, 'アシリウムイオン', size=12.5)
    f.line(10, 92, 430, 92, w=0.8, color=GRID)
    y, R = 182, ring(26)
    ben = sk(f, 44, y, {k: (*p, None) for k, p in R.items()}, [(k, (k + 1) % 6, 2 - k % 2) for k in range(6)])
    ac = sk(f, 92, y - 58, {1: (56, 0, 'CH_3', 's'), 2: (24, 0, 'C'), 3: (-12, 0, 'O^+', 'e')}, [(1, 2), (2, 3, 3)])
    push(f, (58, y - 22), (112, y - 49), -14)
    f.arrow(140, y, 172, y)
    s = sk(f, 222, y, {**{k: (*p, None) for k, p in R.items()}, 'h': (-19, -48, 'H'), 'c': (20, -44, None), 'o': (20, -74, 'O'), 'm': (46, -34, 'CH_3', 's')},
           [(0, 1), (1, 2), (2, 3, 2), (3, 4), (4, 5, 2), (5, 0), (0, 'h'), (0, 'c'), ('c', 'o', 2), ('c', 'm')], charge={1: (1, -10, 6)}, color={'h': ACC2})
    balance('π 電子の攻撃', [ben, ac], [s])
    push(f, (211, y - 38), (231, y - 17), -9, color=ACC2)
    f.arrow(284, y, 334, y, label='−H^+', size=12.5)
    p = sk(f, 376, y, {**{k: (*q, None) for k, q in R.items()}, 'c': (0, -54, None), 'o': (-26, -68, 'O'), 'm': (24, -68, 'CH_3', 's')},
           [(k, (k + 1) % 6, 2 - k % 2) for k in range(6)] + [(0, 'c'), ('c', 'o', 2), ('c', 'm')])
    balance('脱プロトン', [s], [p, chem('H^+')])
    f.text(222, 236, 'σ 錯体', size=12.5)
    f.text(376, 236, 'アセトフェノン', size=12.5)
    return f


@fig('or-benzyne', alt='標識したクロロベンゼンとアミドイオンの反応の図。アミドイオンが塩素の隣の水素を引き抜き、塩化物イオンがとれてベンザインになる。ベンザインの三重結合の2つの炭素は同じように攻撃され、アミノ基が標識炭素に付いたアニリンと、隣の炭素に付いたアニリンが 50 % ずつできる。')
def _():
    f = Fig(452, 238)
    R = ring(27, start=-30)   # 0：右上（標識した C1），1：右下（C2）

    def arene(ox, oy, extra, bonds, yne=False, col=None):
        at = {k: (*p, None) for k, p in R.items()}
        at.update(extra)
        o = {0: 3 if yne else 2, 2: 2, 4: 2}
        m = sk(f, ox, oy, at, [(k, (k + 1) % 6, o.get(k, 1)) for k in range(6)] + bonds, color=col)
        f.dot(ox + R[0][0], oy + R[0][1], r=4.6, color=ACC2)
        return m
    y = 100
    (x0, y0), (x1, y1) = R[0], R[1]
    a = arene(44, y, {'x': (x0 + 25, y0 - 15, 'Cl', 's'), 'h': (x1 + 25, y1 + 15, 'H')}, [(0, 'x'), (1, 'h')])
    n = word(f, 118, y + 62, 'NH_2^-', color=ACC)
    push(f, (108, y + 53), (102, y + 33), 6)
    push(f, (44 + x1 + 11, y + y1 + 6), (44 + x1 - 2, y + 2), -12)
    push(f, (44 + x0 + 12, y + y0 - 7), (44 + x0 + 30, y + y0 - 24), 9)
    f.arrow(130, y, 178, y)
    f.text(152, y - 32, '−Cl^-', size=12.5)
    f.text(152, y - 14, '−NH_3', size=12.5)
    b = arene(222, y, {}, [], yne=True)
    balance('ベンザイン', [a, n], [b, chem('Cl^-'), chem('NH_3')])
    f.text(222, y + 48, 'ベンザイン', size=13)
    f.arrow(268, y - 14, 322, y - 38)
    f.arrow(268, y + 14, 322, y + 40)
    f.text(284, y - 42, 'NH_2^-, H^+', size=12)
    f.text(284, y + 46, 'NH_2^-, H^+', size=12)
    c = arene(362, y - 46, {'n': (x0 + 26, y0 - 9, 'NH_2', 's')}, [(0, 'n')], col={'n': ACC})
    d = arene(362, y + 58, {'n': (x1 + 26, y1 + 9, 'NH_2', 's')}, [(1, 'n')], col={'n': ACC})
    for z in (c, d):
        balance('付加', [b, chem('NH_2^-'), chem('H^+')], [z])
    f.text(434, y - 34, '50 %', size=13, anchor='end')
    f.text(434, y + 46, '50 %', size=13, anchor='end')
    f.dot(20, 222, r=4.6, color=ACC2)
    f.text(30, 222, '＝ ^{14}C で標識した炭素', size=12.5, anchor='start')
    return f


@fig('or-aldol-mech', alt='アセトアルデヒドのアルドール反応の機構の図。水酸化物イオンが α 水素を引き抜いてエノラートができる。エノラートの炭素がもう1分子のカルボニル炭素を攻撃してアルコキシドになり、水から水素イオンを受け取って 3-ヒドロキシブタナールになる。')
def _():
    f = Fig(452, 274)
    y = 62
    oh = word(f, 24, y - 34, 'HO^-', color=ACC)
    a = sk(f, 40, y, {1: (0, 0, 'H'), 2: (30, 0, 'CH_2', 's'), 3: (68, 0, 'C'), 4: (68, -34, 'O'), 5: (96, 0, 'H')}, [(1, 2), (2, 3), (3, 4, 2), (3, 5)])
    push(f, (24, y - 25), (34, y - 8), -7)
    push(f, (54, y - 4), (91, y - 5), 13)
    push(f, (114, y - 18), (118, y - 34), -9)
    f.arrow(156, y, 204, y, label='−H_2O', size=12.5)
    e1 = sk(f, 236, y, {2: (0, 0, 'H_2C', 'e'), 3: (30, 0, 'C'), 4: (30, -34, 'O^-', 's'), 5: (58, 0, 'H')}, [(2, 3, 2), (3, 4), (3, 5)])
    f.arrow(310, y, 338, y, double=True, head=7, w=1.4)
    e2 = sk(f, 382, y, {2: (0, 0, 'H_2C^{−}', 'e'), 3: (28, 0, 'C'), 4: (28, -34, 'O'), 5: (54, 0, 'H')}, [(2, 3), (3, 4, 2), (3, 5)])
    balance('エノラート', [oh, a], [e1, chem('H_2O')])
    balance('エノラートの共鳴', [e1], [e2])
    f.text(324, y + 28, 'エノラート（共鳴）', size=12.5)
    f.line(10, 112, 442, 112, w=0.8, color=GRID)
    y = 196
    al = sk(f, 34, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (28, -34, 'O'), 4: (28, 30, 'H')}, [(1, 2), (2, 3, 2), (2, 4)])
    en = sk(f, 110, y, {2: (0, 0, '^{−}CH_2', 's'), 3: (46, 0, 'CHO', 's')}, [(2, 3)])
    push(f, (106, y - 9), (71, y - 6), -13)
    push(f, (59, y - 17), (54, y - 33), 9)
    f.arrow(192, y, 216, y)
    ak = sk(f, 248, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'CH'), 3: (28, -34, 'O^-', 's'), 4: (56, 0, 'CH_2', 's'), 5: (56, 32, 'CHO', 's')}, [(1, 2), (2, 3), (2, 4), (4, 5)])
    balance('C–C 結合', [al, en], [ak])
    f.arrow(334, y, 374, y, label='H_2O', below='−OH^-', size=12)
    pr = sk(f, 398, y, {1: (0, 0, 'H_3C', 'e'), 2: (22, 0, 'CH', 's'), 3: (22, -34, 'OH', 's'), 4: (22, 32, 'CH_2', 's'), 5: (22, 58, 'CHO', 's')}, [(1, 2), (2, 3), (2, 4), (4, 5)], color={3: ACC})
    balance('プロトン化', [ak, chem('H_2O')], [pr, chem('OH^-')])
    f.text(270, y + 54, 'アルコキシド', size=12.5)
    f.text(384, y + 44, 'A', size=15, weight='bold')
    return f


@fig('or-ester-hydrolysis', alt='エステルの塩基性加水分解の機構の図。水酸化物イオンがカルボニル炭素に付加して四面体中間体ができ、エトキシドイオンが抜けてカルボン酸になり、最後にカルボン酸イオンとエタノールになる。切れるのはカルボニル炭素と酸素の間の結合で、エトキシ基の酸素はエタノールに残る。')
def _():
    f = Fig(440, 262)
    y = 66
    oh = word(f, 66, y + 48, 'HO^-', color=ACC)
    a = sk(f, 26, y, {1: (0, 0, 'Ar'), 2: (36, 0, 'C'), 3: (36, -36, 'O'), 4: (66, 0, 'O'), 5: (92, 0, 'C_2H_5', 's')}, [(1, 2), (2, 3, 2), (2, 4), (4, 5)], color={4: ACC2})
    push(f, (62, y + 39), (60, y + 9), 8)
    push(f, (67, y - 18), (72, y - 36), -9)
    f.eq_arrow(168, y, 206, label='遅い', size=12.5)
    t = sk(f, 246, y, {1: (0, 0, 'Ar'), 2: (36, 0, 'C'), 3: (36, -36, 'O^-', 's'), 6: (36, 36, 'OH', 's'), 4: (66, 0, 'O'), 5: (92, 0, 'C_2H_5', 's')},
           [(1, 2), (2, 3), (2, 6), (2, 4), (4, 5)], color={4: ACC2, 6: ACC})
    push(f, (277, y - 32), (279, y - 12), -9)
    push(f, (297, y - 3), (313, y - 9), 11, color=ACC2)
    balance('付加', [oh, a], [t])
    f.text(290, y + 60, '四面体中間体', size=13)
    f.poly([(228, y - 48), (222, y - 48), (222, y + 46), (228, y + 46)], w=1.3)
    f.poly([(378, y - 48), (384, y - 48), (384, y + 46), (378, y + 46)], w=1.3)
    f.line(10, 142, 430, 142, w=0.8, color=GRID)
    y = 218
    f.arrow(14, y, 40, y)
    b = sk(f, 60, y, {1: (0, 0, 'Ar'), 2: (34, 0, 'C'), 3: (34, -34, 'O'), 6: (64, 0, 'OH', 's')}, [(1, 2), (2, 3, 2), (2, 6)], color={6: ACC})
    f.text(156, y, '+', size=17)
    g = sk(f, 182, y, {4: (0, 0, '^{−}O', 'e'), 5: (24, 0, 'C_2H_5', 's')}, [(4, 5)], color={4: ACC2})
    balance('脱離', [t], [b, g])
    f.arrow(244, y, 272, y)
    c = sk(f, 286, y, {1: (0, 0, 'ArCOO^-', 's')}, [])
    f.text(350, y, '+', size=17)
    e = sk(f, 380, y, {4: (0, 0, 'HO', 'e'), 5: (24, 0, 'C_2H_5', 's')}, [(4, 5)], color={4: ACC2})
    balance('プロトンの移動', [b, g], [c, e])
    f.text(10, 162, 'エトキシ基の O は C_2H_5 に付いたまま抜ける', size=12.5, anchor='start', color=ACC2)
    return f


@fig('or-grignard-ester', alt='酢酸エチルと臭化フェニルマグネシウムの反応の図。1分子目のフェニル基が付加した四面体中間体からエトキシ基が抜けてアセトフェノンになる。アセトフェノンにすぐ2分子目が付加し、酸で処理すると 1,1-ジフェニルエタノールになる。')
def _():
    f = Fig(440, 262)
    y = 62
    g1 = word(f, 46, y + 44, 'PhMgBr', color=ACC)
    a = sk(f, 34, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (28, -34, 'O'), 4: (56, 0, 'OC_2H_5', 's')}, [(1, 2), (2, 3, 2), (2, 4)], color={4: ACC2})
    push(f, (43, y + 35), (59, y + 9), -8)
    f.arrow(140, y, 172, y, below='1分子目', size=12)
    t = sk(f, 202, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (28, -34, 'OMgBr', 's'), 5: (28, 34, 'Ph', 's'), 4: (56, 0, 'OC_2H_5', 's')},
           [(1, 2), (2, 3), (2, 5), (2, 4)], color={4: ACC2, 5: ACC})
    balance('1回目の付加', [a, g1], [t])
    push(f, (244, y - 4), (261, y - 8), 9, color=ACC2)
    f.arrow(310, y, 356, y, below='−C_2H_5OMgBr', size=12)
    k = sk(f, 390, y, {1: (0, 0, 'H_3C', 'e'), 2: (26, 0, 'C'), 3: (26, -34, 'O'), 5: (26, 34, 'Ph', 's')}, [(1, 2), (2, 3, 2), (2, 5)], color={5: ACC})
    balance('脱離', [t], [k, chem('C_2H_5OMgBr')])
    f.text(434, y + 56, 'アセトフェノン', size=12.5, anchor='end')
    f.line(10, 134, 430, 134, w=0.8, color=GRID)
    y = 200
    f.text(10, 152, 'エステルより反応しやすいので、すぐ2分子目が付く', size=12.5, anchor='start', color=ACC)
    f.arrow(14, y, 80, y, label='PhMgBr', below='2分子目', size=12)
    u = sk(f, 118, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (28, -30, 'OMgBr', 's'), 5: (28, 32, 'Ph', 's'), 6: (56, 0, 'Ph', 's')}, [(1, 2), (2, 3), (2, 5), (2, 6)], color={5: ACC, 6: ACC})
    balance('2回目の付加', [k, g1], [u])
    f.arrow(206, y, 262, y, label='H_3O^+', size=12.5)
    sk(f, 300, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (28, -30, 'OH', 's'), 5: (28, 32, 'Ph', 's'), 6: (56, 0, 'Ph', 's')}, [(1, 2), (2, 3), (2, 5), (2, 6)], color={5: ACC, 6: ACC})
    f.text(344, 252, '1,1-ジフェニルエタノール', size=12.5)
    return f


@fig('or-pinacol', alt='ピナコール転位の機構の図。プロトン化した OH が水として抜けて第三級カルボカチオンができる。隣の炭素のメチル基が電子対ごと移り、正電荷を酸素が支えるオキソカルベニウムイオンになる。水素イオンがとれて 3,3-ジメチル-2-ブタノン（ピナコロン）になる。')
def _():
    f = Fig(440, 284)
    y = 64

    def six(ox, oy, L, Rr, extra, bonds, col=None):
        at = {1: (0, 0, 'H_3C', 'e'), 2: (30, 0, L), 3: (30, 34, 'CH_3', 's'), 4: (74, 0, Rr), 5: (106, 0, 'CH_3', 's')}
        at.update(extra)
        return sk(f, ox, oy, at, [(1, 2), (2, 3), (2, 4), (4, 5)] + bonds, color=col)
    a = six(38, y, 'C', 'C', {6: (30, -34, 'OH_2^+', 's'), 7: (74, 34, 'CH_3', 's'), 8: (74, -34, 'OH', 's')}, [(2, 6), (4, 7), (4, 8)], {6: ACC2, 7: ACC})
    push(f, (62, y - 17), (62, y - 36), 10, color=ACC2)
    f.arrow(182, y, 234, y, label='−H_2O', size=12.5)
    b = six(270, y, 'C^+', 'C', {7: (74, 34, 'CH_3', 's'), 8: (74, -34, 'OH', 's')}, [(4, 7), (4, 8)], {7: ACC})
    balance('脱水', [a], [b, chem('H_2O')])
    push(f, (342, y + 20), (308, y + 10), 9)
    f.text(330, y + 66, '第三級カチオン', size=12.5)
    f.line(10, 146, 430, 146, w=0.8, color=GRID)
    y = 212
    f.arrow(10, y, 54, y, label='メチル基', below='が移る', size=11.5)
    c = six(94, y, 'C', 'C', {7: (30, -34, 'CH_3', 's'), 8: (74, -34, 'OH^+', 's')}, [(2, 7), (4, 8, 2)], {7: ACC})
    balance('転位', [b], [c])
    f.arrow(234, y, 272, y, label='−H^+', size=12.5)
    d = six(306, y, 'C', 'C', {7: (30, -34, 'CH_3', 's'), 8: (74, -34, 'O')}, [(2, 7), (4, 8, 2)], {7: ACC})
    balance('脱プロトン', [c], [d, chem('H^+')])
    f.text(142, 270, 'オキソカルベニウムイオン', size=12.5)
    f.text(362, 270, 'ピナコロン', size=12.5)
    return f


def menthyl(neo):
    """塩化メンチル（環反転した配座）・塩化ネオメンチル（安定な配座）の置換基。{炭素番号: {'a': アキシアル, 'e': エクアトリアル}}"""
    if neo:
        return {1: {'a': 'H', 'e': 'CH_3'}, 2: {'a': 'H', 'e': 'H'}, 3: {'a': 'Cl', 'e': 'H'}, 4: {'a': 'H', 'e': 'iPr'}}
    return {1: {'a': 'CH_3', 'e': 'H'}, 2: {'a': 'H', 'e': 'H'}, 3: {'a': 'Cl', 'e': 'H'}, 4: {'a': 'iPr', 'e': 'H'}}


def beta_axial(sub):
    """アキシアルの Cl（C3）とアンチペリプラナーな H をもつ隣の炭素"""
    return [c for c in (2, 4) if sub[3]['a'] == 'Cl' and sub[c]['a'] == 'H']


@fig('or-e2-menthyl', alt='塩化ネオメンチルと塩化メンチルの E2 脱離の配座の図。ネオメンチルは安定な配座で塩素がアキシアルにあり、C2 と C4 の両方に反対向きのアキシアル水素がある。メンチルは環反転して塩素、メチル基、イソプロピル基がすべてアキシアルになった不安定な配座で反応し、反対向きのアキシアル水素は C2 にしかない。')
def _():
    f = Fig(456, 284)
    turn, tilt = math.radians(-75), math.radians(17)
    at3 = {3: 0, 2: 5, 1: 4, 4: 1}   # 炭素番号 → chair_atoms の番号（C3 は偶数なのでアキシアルが上向き）
    A = chair_atoms()

    def proj3(p, ox, oy, s=37):
        x, y, z = p
        u, v = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        return ox + s * u, oy - s * (z * math.cos(tilt) + v * math.sin(tilt))
    for neo, ox, name in ((True, 108, '塩化ネオメンチル'), (False, 344, '塩化メンチル')):
        sub, oy = menthyl(neo), 118
        ok = beta_axial(sub)
        f.poly([proj3(c, ox, oy) for c, _a, _e in A], w=2.2, close=True)
        for c, k in at3.items():
            p, ax, eq = A[k]
            for kind, d in (('a', ax), ('e', eq)):
                lab = sub[c][kind]
                if lab == 'H' and not (kind == 'a' and c in (2, 4)) and not (c == 4 and kind == 'e' and not neo):
                    continue
                use = lab == 'Cl' or (kind == 'a' and c in ok)
                col = ACC2 if lab == 'Cl' else ACC if use else SOFT if lab == 'H' else INK
                e = proj3([p[i] + 0.85 * d[i] for i in range(3)], ox, oy)
                t = proj3([p[i] + 1.18 * d[i] for i in range(3)], ox, oy)
                f.line(*proj3(p, ox, oy), *e, w=2.2 if use else 1.5, color=col)
                f.text(t[0], t[1], lab, size=13, color=col, weight='bold' if use else 'normal')
        for c, k in at3.items():
            x, y = proj3([q * 0.72 for q in A[k][0]], ox, oy)
            f.text(x, y, str(c), size=10.5, color=SOFT)
        f.text(ox, 18, name, size=14, weight='bold')
        f.text(ox, 206, '安定な配座のまま（速い）' if neo else '環反転した不安定な配座（遅い）', size=12.5)
        f.text(ox, 226, 'C2 と C4 の H が使える' if ok == [2, 4] else 'C2 の H だけが使える', size=12.5, color=ACC)
        f.text(ox, 248, '→ 主に 3-メンテン' if ok == [2, 4] else '→ 2-メンテンだけ', size=13.5, weight='bold')
    f.line(226, 10, 226, 252, w=0.8, color=GRID)
    f.text(228, 270, 'iPr：イソプロピル基。環反転すると、アキシアルとエクアトリアルが入れ替わる', size=12, color=SOFT)
    return f


# ---------------------------------------------------------------- 有機の図の残り7枚（2026-12-30）
ORG_OUT = {}   # 図の中の生成物の原子の数（図 → {名前: Counter}）。答えとの照合に使う


@fig('or-epoxide-opening', alt='2,2-ジメチルオキシランの開環の比較。上は塩基性で、メトキシドイオンが空いた CH2 の炭素を酸素の反対側から攻撃し、1-メトキシ-2-メチル-2-プロパノールになる。下は酸性で、プロトン化した環のメチル基が2つ付いた炭素をメタノールが攻撃し、2-メトキシ-2-メチル-1-プロパノールになる。')
def _():
    f = Fig(456, 300)

    def epoxide(ox, oy, o):
        return sk(f, ox, oy, {1: (0, 0, 'C'), 2: (42, 0, 'CH_2', 's'), 3: (21, -32, o, 's'), 4: (-30, -14, 'H_3C', 'e'), 5: (-30, 14, 'H_3C', 'e')},
                  [(1, 2), (1, 3), (2, 3), (1, 4), (1, 5)], color={3: ACC2})

    def opened(ox, oy, left, right, top, down='CH_3', col=None):
        at = {1: (0, 0, left, 'e'), 2: (28, 0, 'C'), 3: (58, 0, 'CH_2', 's'), 4: (28, -32, top, 's'), 5: (28, 32, down, 's'), 6: (68, -30, right, 's')}
        bonds = [(1, 2), (2, 3), (2, 4), (2, 5), (3, 6)]
        if down == 'OH^+':   # オキソニウムイオン
            at[7] = (74, 32, 'CH_3', 's')
            bonds.append((5, 7))
        return sk(f, ox, oy, at, bonds, color=col)
    f.text(10, 14, '塩基性：空いている炭素を攻撃', size=13, anchor='start', weight='bold')
    y = 76
    a = epoxide(62, y, 'O')
    n = word(f, 134, y + 42, 'CH_3O^-', color=ACC)
    push(f, (124, y + 32), (109, y + 10), 7)
    push(f, (99, y - 18), (92, y - 35), -9, color=ACC2)
    f.arrow(148, y, 176, y)
    b = opened(204, y, 'H_3C', 'OCH_3', 'O^-', col={6: ACC, 4: ACC2})
    balance('塩基性の開環', [a, n], [b])
    f.arrow(294, y, 324, y, below='CH_3OH', size=11.5)
    c = opened(348, y, 'H_3C', 'OCH_3', 'OH', col={6: ACC, 4: ACC2})
    balance('プロトン化', [b, chem('CH_3OH')], [c, chem('CH_3O^-')])
    f.line(10, 140, 446, 140, w=0.8, color=GRID)
    f.text(10, 160, '酸性：＋を支えられる炭素を攻撃', size=13, anchor='start', weight='bold')
    y = 220
    a = epoxide(62, y, 'OH^+')
    n = word(f, 54, y + 52, 'CH_3OH', color=ACC)
    push(f, (72, y + 42), (64, y + 11), 7)
    push(f, (70, y - 19), (74, y - 36), 9, color=ACC2)
    f.arrow(148, y, 176, y)
    b = opened(204, y, 'H_3C', 'OH', 'CH_3', 'OH^+', col={6: ACC2, 5: ACC, 7: ACC})
    balance('酸性の開環', [a, n], [b])
    f.arrow(294, y, 324, y, below='−H^+', size=12)
    d = opened(348, y, 'H_3C', 'OH', 'CH_3', 'OCH_3', col={6: ACC2, 5: ACC})
    balance('脱プロトン', [b], [d, chem('H^+')])
    ORG_OUT['or-epoxide-opening'] = {'塩基性': c.count, '酸性': d.count}
    return f


HBR_DIENE = {'TS': 3.0, 'P': 5.0}   # 問題 OR-05-008 で与えた差（kJ/mol）：遷移状態は 1,4 が高い，生成物は 1,4 が安定


@fig('or-hbr-diene', alt='1,3-ブタジエンへの臭化水素の付加。上はアリルカチオンの2つの共鳴構造で、正電荷は C2 と C4 にある。下はエネルギーの模式図で、中央のアリルカチオンから左の 1,2-付加体への山は右の 1,4-付加体への山より 3.0 kJ/mol 低く、右の 1,4-付加体は左の 1,2-付加体より 5.0 kJ/mol 安定。')
def _():
    f = Fig(456, 330)
    y = 34
    d = sk(f, 26, y, {1: (0, 0, 'H_2C', 'e'), 2: (30, 0, 'CH'), 3: (64, 0, 'CH'), 4: (94, 0, 'CH_2', 's')}, [(1, 2, 2), (2, 3), (3, 4, 2)])
    f.arrow(148, y, 174, y, label='H^+', size=12.5)
    a = sk(f, 200, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'CH^+'), 3: (64, 0, 'CH'), 4: (92, 0, 'CH_2', 's')}, [(1, 2), (2, 3), (3, 4, 2)], color={2: ACC}, size=13)
    f.arrow(313, y, 335, y, double=True, head=6)
    b = sk(f, 362, y, {1: (0, 0, 'H_3C', 'e'), 2: (24, 0, 'CH'), 3: (52, 0, 'CH'), 4: (52, 30, 'CH_2^+', 's')}, [(1, 2), (2, 3, 2), (3, 4)], color={4: ACC2}, size=13)
    balance('プロトン化', [d, chem('H^+')], [a])
    balance('共鳴', [a], [b])
    f.text(248, y + 26, 'アリルカチオン', size=12.5)
    P = [(78, 238), (152, 122), (228, 178), (304, 104), (378, 268)]   # 高さは模式
    pts = []
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        pts += [(x0 + (x1 - x0) * i / 24, y0 + (y1 - y0) * (1 - math.cos(math.pi * i / 24)) / 2) for i in range(25)]
    k = 49
    f.poly([(40, 238)] + pts[:k + 1], w=2.3, color=ACC)
    f.poly(pts[k + 1:] + [(416, 268)], w=2.3, color=ACC2)
    f.line(152, 122, 266, 122, w=1, color=SOFT, dash='3 3')
    f.line(266, 104, 304, 104, w=1, color=SOFT, dash='3 3')
    f.arrow(262, 121, 262, 105, w=1.1, head=5, double=True)
    f.text(256, 104, f'{HBR_DIENE["TS"]:.1f}', size=12.5, anchor='end')
    f.line(78, 238, 348, 238, w=1, color=SOFT, dash='3 3')
    f.arrow(338, 239, 338, 267, w=1.1, head=5, double=True)
    f.line(330, 268, 378, 268, w=1, color=SOFT, dash='3 3')
    f.text(332, 254, f'{HBR_DIENE["P"]:.1f}', size=12.5, anchor='end')
    f.text(228, 196, 'カチオン ＋ Br^-', size=12.5)
    f.text(76, 130, '山が低い', size=12.5, color=ACC)
    f.text(76, 146, '→ 速くできる', size=12.5, color=ACC)
    f.text(398, 224, '谷が深い', size=12.5, color=ACC2)
    f.text(398, 240, '→ 安定', size=12.5, color=ACC2)
    p12 = sk(f, 34, 262, {1: (0, 0, 'H_3C', 'e'), 2: (35, 0, 'CHBr'), 3: (76, 0, 'CH'), 4: (102, 0, 'CH_2', 's')}, [(1, 2), (2, 3), (3, 4, 2)], size=12.5)
    p14 = sk(f, 322, 292, {1: (0, 0, 'H_3C', 'e'), 2: (26, 0, 'CH'), 3: (56, 0, 'CH'), 4: (82, 0, 'CH_2Br', 's')}, [(1, 2), (2, 3, 2), (3, 4)], size=12.5)
    balance('1,2-付加', [a, chem('Br^-')], [p12])
    balance('1,4-付加', [b, chem('Br^-')], [p14])
    f.text(88, 284, '1,2-付加体', size=13, weight='bold', color=ACC)
    f.text(366, 314, '1,4-付加体', size=13, weight='bold', color=ACC2)
    f.text(180, 314, '縦はエネルギー（単位 kJ/mol の模式図）', size=12, color=SOFT)
    return f


@fig('or-enol-chelate', alt='2,4-ペンタンジオンのケト形とエノール形の平衡。エノール形では、OH の水素がもう一方のカルボニル基の酸素と水素結合をつくって六員環になり、炭素の二重結合が残りのカルボニル基と共役している。')
def _():
    f = Fig(440, 220)
    y = 96
    k = sk(f, 42, y, {1: (0, 0, 'H_3C', 'e'), 2: (28, 0, 'C'), 3: (62, 0, 'CH_2'), 4: (98, 0, 'C'), 5: (126, 0, 'CH_3', 's'), 6: (28, -34, 'O'), 7: (98, -34, 'O')},
           [(1, 2), (2, 3), (3, 4), (4, 5), (2, 6, 2), (4, 7, 2)])
    f.eq_arrow(204, y, 242)
    e = sk(f, 332, y, {1: (-66, 26, 'H_3C', 'e'), 2: (-34, 10, 'C'), 3: (0, 32, 'CH'), 4: (34, 10, 'C'), 5: (66, 26, 'CH_3', 's'),
                       6: (-34, -28, 'O'), 7: (34, -28, 'O'), 8: (-4, -44, 'H')},
           [(1, 2), (2, 3, 2), (3, 4), (4, 5), (2, 6), (4, 7, 2), (6, 8), (8, 7, 'p')], color={8: ACC}, bcolor={(2, 3): ACC2, (3, 4): ACC2, (4, 7): ACC2})
    balance('互変異性', [k], [e])
    f.text(110, 158, 'ケト形', size=14, weight='bold')
    f.text(332, 158, 'エノール形', size=14, weight='bold')
    f.text(332, 26, '② 分子内の水素結合（六員環）', size=12.5, color=ACC)
    f.text(332, 180, '① C=C と C=O が共役', size=12.5, color=ACC2)
    f.text(220, 206, 'K = [エノール]/[ケト] = 4.0 のとき、ケト形 0.20、エノール形 0.80', size=12.5, color=SOFT)
    ORG_OUT['or-enol-chelate'] = {'ケト': k.count, 'エノール': e.count}
    return f


@fig('or-hofmann-curtius', alt='ホフマン転位とクルチウス転位の比較。ホフマン転位ではアミドが N-ブロモアミドの陰イオンになり、臭化物イオンが抜けるのと同時に R が窒素へ移る。クルチウス転位ではアシルアジドから窒素分子が抜けるのと同時に R が窒素へ移る。どちらもイソシアナートになり、水が付いて二酸化炭素が抜けるとアミンになる。')
def _():
    f = Fig(456, 330)

    def acyl(ox, oy, lab, extra=(), bonds=(), col=None):
        at = {1: (0, 0, 'R'), 2: (30, 0, 'C'), 3: (30, -34, 'O'), 4: (62, 0, lab, 's')}
        at.update(extra)
        return sk(f, ox, oy, at, [(1, 2), (2, 3, 2), (2, 4)] + list(bonds), color={1: ACC, **(col or {})})

    def iso(ox, oy):
        return sk(f, ox, oy, {1: (0, 0, 'R'), 2: (28, 0, 'N'), 3: (60, 0, 'C'), 4: (92, 0, 'O')}, [(1, 2), (2, 3, 2), (3, 4, 2)], color={1: ACC})
    f.text(10, 14, 'ホフマン転位', size=13, anchor='start', weight='bold')
    y = 70
    a = acyl(20, y, 'NH_2')
    f.arrow(114, y, 156, y, label='Br_2', below='OH^-', size=12.5)
    b = acyl(178, y, 'N^-', {5: (100, 0, 'Br', 's')}, [(4, 5)], {5: ACC2})
    balance('N-ブロモ化と脱プロトン', [a, chem('Br_2'), chem('OH^-'), chem('OH^-')], [b, chem('Br^-'), chem('H_2O'), chem('H_2O')])
    push(f, (193, y + 5), (238, y + 11), -13)
    push(f, (264, y - 5), (278, y - 11), 10, color=ACC2)
    f.arrow(302, y, 338, y, label='−Br^-', size=12.5)
    c = iso(350, y)
    balance('ホフマンの転位', [b], [c, chem('Br^-')])
    f.line(10, 112, 446, 112, w=0.8, color=GRID)
    f.text(10, 130, 'クルチウス転位', size=13, anchor='start', weight='bold')
    y = 186
    d = acyl(178, y, 'N^-', {5: (100, 0, 'N_2^+', 's')}, [(4, 5)], {5: ACC2})
    f.text(84, y, 'アシルアジド', size=12.5)
    push(f, (193, y + 5), (238, y + 11), -13)
    push(f, (264, y - 5), (278, y - 11), 10, color=ACC2)
    f.arrow(304, y, 338, y, label='−N_2', below='加熱', size=12.5)
    c2 = iso(350, y)
    balance('クルチウスの転位', [d], [c2, chem('N_2')])
    f.text(396, y + 24, 'イソシアナート', size=12.5)
    f.text(234, y + 34, 'R が N へ移る', size=12.5, color=ACC)
    f.line(10, 236, 446, 236, w=0.8, color=GRID)
    f.text(10, 254, 'イソシアナートと水', size=13, anchor='start', weight='bold')
    y = 288
    g = iso(20, y)
    f.arrow(128, y, 168, y, label='H_2O', size=12.5)
    h = sk(f, 186, y, {1: (0, 0, 'R'), 2: (32, 0, 'NH'), 3: (66, 0, 'COOH', 's')}, [(1, 2), (2, 3)], color={1: ACC})
    f.arrow(302, y, 344, y, label='−CO_2', size=12.5)
    m = sk(f, 362, y, {1: (0, 0, 'R'), 2: (30, 0, 'NH_2', 's')}, [(1, 2)], color={1: ACC})
    balance('水の付加', [g, chem('H_2O')], [h])
    balance('脱炭酸', [h], [m, chem('CO_2')])
    f.text(228, y + 24, 'カルバミン酸', size=12.5)
    f.text(380, y + 24, 'アミン', size=12.5)
    f.text(74, y + 24, 'R = C_5H_{11}', size=12.5, color=ACC)
    ORG_OUT['or-hofmann-curtius'] = {'アミン': m.count, 'イソシアナート': c.count}
    return f


@fig('or-mclafferty', alt='2つのケトンのマクラファティ転位の図。六員環の形で、γ 位の水素がカルボニルの酸素に移り、α 炭素と β 炭素の間の結合が切れる。2-ヘキサノンからは m/z 58 のイオンとプロペン、3-メチル-2-ペンタノンからは m/z 72 のイオンとエチレンができる。')
def _():
    f = Fig(456, 340)

    def bracket(x0, x1, y0, y1):
        for x, s in ((x0, 1), (x1, -1)):
            f.poly([(x + 6 * s, y0), (x, y0), (x, y1), (x + 6 * s, y1)], w=1.4)
        f.text(x1 + 4, y0 + 1, '+•', size=12, anchor='start')

    def row(oy, name, al, ga, al_me, ga_me, enol_l, ene_r, ion, lost, ene_name):
        at = {1: (-32, -16, 'C'), 2: (0, -34, 'O'), 3: (32, -16, 'H'), 4: (32, 20, ga, 's'), 5: (0, 40, 'CH_2'), 6: (-32, 20, al, 'e' if al_me else 'm'), 7: (-62, -34, 'H_3C', 'e')}
        bonds = [(1, 2, 2), (2, 3, 'p'), (3, 4), (4, 5), (5, 6), (6, 1), (1, 7)]
        if al_me:
            at[6] = (-32, 20, 'CH')
            at[8] = (-62, 36, 'H_3C', 'e')
            bonds.append((6, 8))
        if ga_me:
            at[9] = (62, 36, 'CH_3', 's')
            bonds.append((4, 9))
        ox = 112
        s = sk(f, ox, oy, at, bonds, color={2: ACC, 3: ACC}, bcolor={(5, 6): ACC2})
        bracket(18, 206, oy - 52, oy + 56)
        for t, x, y in (('α', -40, 3), ('β', 14, 56), ('γ', 52, 6)):
            f.text(ox + x, oy + y, t, size=12, color=SOFT)
        f.text(18, oy - 66, name, size=13, anchor='start', weight='bold')
        f.arrow(228, oy, 256, oy)
        x = 300
        e = sk(f, x, oy, {1: (0, 0, 'C'), 2: (0, -34, 'OH', 's'), 3: (28, 16, 'CH_3', 's'), 4: (0, 34, enol_l, 's')}, [(1, 2), (1, 3), (1, 4, 2)], color={2: ACC}) if not al_me else sk(
            f, x, oy, {1: (0, 0, 'C'), 2: (0, -34, 'OH', 's'), 3: (28, 16, 'CH_3', 's'), 4: (0, 34, 'CH', 's'), 5: (32, 44, 'CH_3', 's')}, [(1, 2), (1, 3), (1, 4, 2), (4, 5)], color={2: ACC})
        bracket(280, 364, oy - 48, oy + 56)
        f.text(322, oy + 70, f'*m/z* {ion}', size=13.5, weight='bold')
        f.text(386, oy, '+', size=15)
        n = sk(f, 420, oy - 17, {1: (0, 0, 'CH_2'), 2: (0, 34, ene_r, 's' if ga_me else 'm')} | ({3: (0, 66, 'CH_3', 's')} if ga_me else {}), [(1, 2, 2)] + ([(2, 3)] if ga_me else []))
        balance(name, [s], [e, n])
        f.text(414, oy + 70, f'{ene_name} {lost}', size=12.5)
        ORG_OUT.setdefault('or-mclafferty', {})[ion] = e.count
    row(84, '2-ヘキサノン（100）', 'CH_2', 'CH', False, True, 'CH_2', 'CH', 58, 42, 'プロペン')
    f.line(10, 170, 446, 170, w=0.8, color=GRID)
    row(258, '3-メチル-2-ペンタノン（100）', 'CH', 'CH_2', True, False, 'CH', 'CH_2', 72, 28, 'エチレン')
    return f


def norbornene(endo, stretch=0.0):
    """シクロペンタジエン＋無水マレイン酸の付加物の座標（模式的な長さ）。stretch>0 で，できかけの2本の結合を伸ばす"""
    A = {'C1': (-1.12, 0, .33), 'C4': (1.12, 0, .33), 'C7': (0, 0, 1.2), 'C5': (.67, 1.25, -.45), 'C6': (-.67, 1.25, -.45)}
    s = (0, -.84 * stretch, -.54 * stretch)
    d = (-.01, -.99) if endo else (-.91, .40)   # 置換基の向き (y, z)：下向きがエンド
    for k, sx in (('2', -1), ('3', 1)):
        B = {'C': (.78 * sx, -1.2, -.45)}
        B['Q'] = (1.13 * sx, -1.2 + 1.45 * d[0], -.45 + 1.45 * d[1])
        B['O'] = (2.05 * sx, -1.2 + 2.2 * d[0], -.45 + 2.2 * d[1])
        A.update({n + k: tuple(v[i] + s[i] for i in range(3)) for n, v in B.items()})
    A['Oa'] = (s[0], -1.2 + 2.25 * d[0] + s[1], -.45 + 2.25 * d[1] + s[2])
    return A


@fig('or-endo-exo', alt='シクロペンタジエンと無水マレイン酸のディールス＝アルダー反応の、エンドとエキソの遷移状態と生成物の比較。エンドの遷移状態では無水物のカルボニル炭素がジエンの内側の炭素の下に来て、二次軌道相互作用がはたらく。エキソでは無水物が反対側の CH2 の側を向き、この重なりがない。')
def _():
    f = Fig(456, 400)
    th, ti = math.radians(38), math.radians(3)

    def P(p, ox, oy, s=30):
        x, y, z = p
        u, v = -y * math.cos(th) + x * math.sin(th), x * math.cos(th) + y * math.sin(th)
        return ox + s * u, oy - s * (z * math.cos(ti) - v * math.sin(ti))

    def draw(endo, ts, ox, oy):
        A = norbornene(endo, 0.75 if ts else 0)
        q = {k: P(v, ox, oy) for k, v in A.items()}

        def bond(a, b, n=1, **kw):
            (x1, y1), (x2, y2) = q[a], q[b]
            if b[0] == 'O' or b == 'Oa' or a == 'Oa':
                if a == 'Oa':
                    x1, y1 = x1 + (x2 - x1) * .3, y1 + (y2 - y1) * .3
                else:
                    x2, y2 = x1 + (x2 - x1) * .68, y1 + (y2 - y1) * .68
            L = math.dist((x1, y1), (x2, y2)) or 1
            nx, ny = -(y2 - y1) / L, (x2 - x1) / L
            for g in ((0,) if n == 1 else (-2.1, 2.1)):
                f.line(x1 + nx * g, y1 + ny * g, x2 + nx * g, y2 + ny * g, **{'w': 1.7, **kw})
        for a, b in (('C1', 'C7'), ('C4', 'C7')):
            bond(a, b)
        bond('C5', 'C6', 1 if ts else 2)
        bond('C1', 'C6', 2 if ts else 1)
        bond('C4', 'C5', 2 if ts else 1)
        bond('C2', 'C3', 2 if ts else 1)
        for a, b in (('C1', 'C2'), ('C4', 'C3')):
            bond(a, b, color=ACC, **({'dash': '4 4', 'w': 1.7} if ts else {'w': 2.6}))
        for k in '23':
            bond('C' + k, 'Q' + k)
            bond('Q' + k, 'O' + k, 2, color=ACC2)
            bond('Oa', 'Q' + k)
            f.text(*q['O' + k], 'O', size=12.5, color=ACC2)
        f.text(*q['Oa'], 'O', size=12.5)
        if ts and endo:
            for a, b in (('Q2', 'C6'), ('Q3', 'C5')):
                f.line(*q[a], *q[b], w=2, dash='1 5', color=ACC2)
    for endo, ox in ((True, 118), (False, 344)):
        f.text(ox, 16, 'エンド' if endo else 'エキソ', size=15, weight='bold')
        x0 = ox - (12 if endo else 42)
        draw(endo, True, x0, 84)
        f.arrow(ox, 200, ox, 224)
        draw(endo, False, x0, 270)
        f.text(ox, 366, '速くできる（低い温度で主）' if endo else '安定（長時間の加熱で増える）', size=12.5, weight='bold')
    f.line(228, 10, 228, 372, w=0.8, color=GRID)
    f.text(228, 389, '緑：新しくできる2本の σ 結合　　橙の点線：二次軌道相互作用', size=12, color=SOFT)
    return f


COPE_AT = {3: 0, 4: 1, 5: 2, 6: 3, 1: 4, 2: 5}   # ヘキサジエンの炭素の番号 → chair_atoms の番号
COPE = {'メソ体': {3: 'e', 4: 'a'}, 'ラセミ体': {3: 'e', 4: 'e'}}   # C3・C4 のメチル基の向き


def cope(me):
    """いす形の座標から，出発物の C3・C4 の R/S と，生成物の二重結合の E/Z を求める"""
    A = chair_atoms()
    sub = lambda a, b: [a[i] - b[i] for i in range(3)]
    cr = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    pos = lambda c: A[COPE_AT[c]][0]
    rs, ez = [], []
    for c, partner, vinyl, end in ((3, 4, 2, 1), (4, 3, 5, 6)):
        m = A[COPE_AT[c]][1 if me[c] == 'a' else 2]
        v1, v2 = sub(pos(partner), pos(c)), sub(pos(vinyl), pos(c))   # 順位：もう一方の不斉炭素 > ビニル > CH3 > H
        rs.append('S' if dot(cr(v1, v2), m) > 0 else 'R')
        ax = sub(pos(vinyl), pos(c))
        n1, n2 = cr(m, ax), cr(ax, sub(pos(end), pos(vinyl)))
        ez.append('Z' if dot(n1, n2) < 0 else 'E')
    return tuple(rs), tuple(ez)


@fig('or-cope-chair', alt='コープ転位のいす形の遷移状態の図。メソ体では2つのメチル基の一方がエクアトリアル、他方がアキシアルになり、(E,Z)-2,6-オクタジエンができる。ラセミ体では両方のメチル基がエクアトリアルになり、(E,E)-2,6-オクタジエンが主にできる。')
def _():
    f = Fig(456, 330)
    A, turn, tilt = chair_atoms(), math.radians(-75), math.radians(17)

    def proj(p, ox, oy, s=37):
        x, y, z = p
        u, v = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        return ox + s * u, oy - s * (z * math.cos(tilt) + v * math.sin(tilt))
    for (name, me), ox in zip(COPE.items(), (112, 344)):
        oy = 104
        q = {c: proj(A[k][0], ox, oy) for c, k in COPE_AT.items()}
        for a, b in ((1, 2), (2, 3), (4, 5), (5, 6)):
            (x1, y1), (x2, y2) = q[a], q[b]
            f.line(x1, y1, x2, y2, w=2.2)
            cx, cy = ox - (x1 + x2) / 2, oy - (y1 + y2) / 2
            L = math.hypot(cx, cy)
            dx, dy = cx / L * 5, cy / L * 5
            f.line(x1 + dx, y1 + dy, x2 + dx, y2 + dy, w=1.4, dash='3 3')
        f.line(*q[3], *q[4], w=2, dash='4 4', color=ACC2)
        f.line(*q[1], *q[6], w=2, dash='4 4', color=ACC)
        for c in (3, 4):
            p, ax, eq = A[COPE_AT[c]]
            d = ax if me[c] == 'a' else eq
            f.line(*q[c], *proj([p[i] + .8 * d[i] for i in range(3)], ox, oy), w=1.8)
            f.text(*proj([p[i] + 1.2 * d[i] for i in range(3)], ox, oy), 'CH_3', size=13, weight='bold')
        for c, (dx, dy) in {1: (-9, -5), 2: (-9, 7), 3: (-9, 11), 4: (11, 8 if me[4] == 'e' else -2), 5: (8, -8), 6: (0, -11)}.items():
            f.text(q[c][0] + dx, q[c][1] + dy, str(c), size=11, color=SOFT)
        rs, ez = cope(me)
        f.text(ox, 16, f'{name}から', size=14, weight='bold')
        f.text(ox, 184, 'エクアトリアルとアキシアル' if 'a' in me.values() else '両方エクアトリアル', size=12.5)
        f.arrow(ox, 198, ox, 220)
        # 生成物 CH3-CH=CH-CH2-CH2-CH=CH-CH3（折れ線。二重結合の両側の線が反対なら E，同じ側なら Z）
        h, w = 13, 23
        pts = [(0, 0), (w, -h), (2 * w, 0), (3 * w, -h), (4 * w, 0), (5 * w, -h)]
        pts += [(6 * w, 0), (7 * w, -h)] if ez[1] == 'E' else [(5 * w + 26, -h), (6 * w + 26, 0)]   # C6=C7：E はジグザグのまま，Z は同じ側へ折る
        X0 = ox - (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
        Q = [(X0 + x, 262 + y) for x, y in pts]
        f.poly(Q, w=1.8)
        for i, z in ((1, ez[0]), (5, ez[1])):
            (x1, y1), (x2, y2) = Q[i], Q[i + 1]
            L = math.dist(Q[i], Q[i + 1])
            nx, ny = -(y2 - y1) / L * 4.5, (x2 - x1) / L * 4.5
            f.line(x1 + (x2 - x1) * .12 + nx, y1 + (y2 - y1) * .12 + ny, x1 + (x2 - x1) * .88 + nx, y1 + (y2 - y1) * .88 + ny, w=1.8)
            f.text((x1 + x2) / 2, 262 - h - 15, z, size=13, color=ACC, weight='bold')
        f.text(ox, 290, f'({ez[0]},{ez[1]})-2,6-オクタジエン', size=13, weight='bold')
    f.line(228, 10, 228, 300, w=0.8, color=GRID)
    f.text(228, 318, '橙：切れる結合（C3–C4）　　緑：できる結合（C1–C6）', size=12, color=SOFT)
    return f


# ================================================================ 2026-12-30 追加：図鑑だけで使う図（問題には付けない）
# 式と，下の定数から計算して描く。定数は 2026-12-30 に資料と照合した（docs/improvement/autonomous-improvement-progress.md の第17回）。温度によらず一定とした。Cs は 200〜273 K の平均
R_GAS = 8.314
WATER = {'Tf': 273.15, 'Tb': 373.15, 'Hf': 6010.0, 'Hv': 40700.0, 'Cs': 32.8, 'Cl': 75.3, 'Cg': 36.0}   # J/mol，J/(K mol)
AMMONIA = {'H': -92.2e3, 'S': -198.8}    # N2 + 3H2 → 2NH3（298 K の標準値，式どおりの 1 mol あたり）
N2O4 = {'H': 57.2e3, 'S': 175.8}         # N2O4 → 2NO2
VAPOR = {'水': (40.7e3, 373.15), 'ジエチルエーテル': (26.5e3, 307.7)}   # 蒸発エンタルピー，標準沸点（1.013 bar）


def water_entropy(T, T0=200.0):
    """1.013 bar の水のエントロピー（T0 を 0 とする）。転移の温度では高温側の値"""
    w = WATER
    s = w['Cs'] * math.log(min(T, w['Tf']) / T0)
    if T >= w['Tf']:
        s += w['Hf'] / w['Tf'] + w['Cl'] * math.log(min(T, w['Tb']) / w['Tf'])
    if T >= w['Tb']:
        s += w['Hv'] / w['Tb'] + w['Cg'] * math.log(T / w['Tb'])
    return s


def dG(rx, T):
    """反応の標準ギブズエネルギー（J/mol）"""
    return rx['H'] - T * rx['S']


def lnK(rx, T):
    return -dG(rx, T) / (R_GAS * T)


def vapor_p(name, T):
    """クラウジウス＝クラペイロンの式による蒸気圧（bar）"""
    h, tb = VAPOR[name]
    return 1.013 * math.exp(-h / R_GAS * (1 / T - 1 / tb))


def quotient(b0, t, kf=0.30, kr=0.10):
    """A⇌B の反応商 [B]/[A]。はじめの B の割合 b0"""
    b = kf / (kf + kr) + (b0 - kf / (kf + kr)) * math.exp(-(kf + kr) * t)
    return b / (1 - b)


def chain_abc(t, k1=1.0, k2=10.0):
    """A→I→P の厳密な解と，定常状態近似の [I]"""
    a = math.exp(-k1 * t)
    i = k1 / (k2 - k1) * (a - math.exp(-k2 * t))
    return a, i, 1 - a - i, k1 / k2 * a


def nernst_shift(logq, n, T=298.15):
    """E − E°（mV）"""
    return -R_GAS * T * math.log(10) / (n * 96485) * logq * 1000


@fig('th-entropy-water', alt='1.013 bar の水のエントロピーを温度に対して描いた図。200 K を 0 とする。氷、水、水蒸気のどの範囲でも温度とともにゆるやかに増え、273 K の融解で 22、373 K の蒸発で 109 J/(K mol) だけ垂直に跳び上がる。')
def _():
    f = Fig(420, 290)
    T = f.axes(64, 18, 326, 214, (200, 450), (0, 200), xlabel='温度 [K]', ylabel='S − S(200 K) [J/(K mol)]', xticks=range(200, 451, 50), yticks=range(0, 201, 50), tick_size=12)
    w, e = WATER, 1e-9
    for a, b in ((200, w['Tf'] - e), (w['Tf'], w['Tb'] - e), (w['Tb'], 450)):
        f.poly(curve(T, water_entropy, a, b, 60), w=2.6, color=ACC)
    for t, h, lab, dx, up in ((w['Tf'], w['Hf'], '融解', 9, 4), (w['Tb'], w['Hv'], '蒸発', -10, 0)):
        lo, hi = T(t, water_entropy(t - e)), T(t, water_entropy(t))
        f.line(*lo, *hi, w=2.2, color=ACC2, dash='5 4')
        f.text(lo[0] + dx, (lo[1] + hi[1]) / 2 + up, f'{lab} ＋{h / t:.0f}', size=13, color=ACC2, anchor='start' if dx > 0 else 'end')
    f.text(*T(232, 22), '氷', size=14, weight='bold')
    f.text(*T(318, 60), '水', size=14, weight='bold')
    f.text(*T(414, 186), '水蒸気', size=14, weight='bold')
    return f


@fig('th-gibbs-melting', alt='氷の融解の ΔH、TΔS、ΔG を温度に対して描いた図。ΔH は 6.01 kJ/mol で一定、TΔS は温度に比例して増え、273 K で ΔH と等しくなる。その差の ΔG は 273 K より低い温度で正、273 K で 0、高い温度で負になる。')
def _():
    f = Fig(420, 292)
    w = WATER
    ds = w['Hf'] / w['Tf']
    T = f.axes(56, 18, 300, 216, (200, 350), (-2, 8), xlabel='温度 [K]', ylabel='[kJ/mol]', xticks=(200, 250, 300, 350), yticks=range(-2, 9, 2), tick_size=12)
    f.line(*T(200, 0), *T(350, 0), w=1, color=SOFT)
    f.line(*T(w['Tf'], -2), *T(w['Tf'], 8), w=1, color=SOFT, dash='3 3')
    f.line(*T(200, w['Hf'] / 1e3), *T(350, w['Hf'] / 1e3), w=2)
    f.line(*T(200, 200 * ds / 1e3), *T(350, 350 * ds / 1e3), w=2, dash='7 4')
    f.line(*T(200, (w['Hf'] - 200 * ds) / 1e3), *T(350, (w['Hf'] - 350 * ds) / 1e3), w=2.6, color=ACC)
    f.dot(*T(w['Tf'], 0), r=4.5, color=ACC2)
    f.text(T(350, 0)[0] + 7, T(0, w['Hf'] / 1e3)[1], 'Δ*H*', size=14, anchor='start')
    f.text(T(350, 0)[0] + 7, T(0, 350 * ds / 1e3)[1], '*T*Δ*S*', size=14, anchor='start')
    f.text(T(350, 0)[0] + 7, T(0, (w['Hf'] - 350 * ds) / 1e3)[1], 'Δ*G*', size=14, anchor='start', color=ACC)
    f.text(*T(236, 2.9), '氷が安定', size=13)
    f.text(*T(236, 2.3), 'Δ*G* > 0', size=12.5, color=ACC)
    f.text(*T(314, 2.9), '水が安定', size=13)
    f.text(*T(314, 2.3), 'Δ*G* < 0', size=12.5, color=ACC)
    f.text(T(w['Tf'], 0)[0] + 7, T(0, -1.5)[1], '273 K', size=13, color=ACC2, anchor='start')
    return f


MU = {'固体': (1.0, 0.0), '液体': (1.9, -0.36), '気体': (4.2, -2.08)}   # 模式図の化学ポテンシャル：−(傾き)·x − 切片（x は 0〜1 の温度）


def mu(phase, x):
    s, c = MU[phase]
    return -s * x - c


@fig('th-mu-phases', alt='一定の圧力で、固体、液体、気体の化学ポテンシャルを温度に対して描いた模式図。どれも右下がりの直線で、傾きは固体、液体、気体の順に急になる。固体と液体の線が交わる点が融点、液体と気体の線が交わる点が沸点で、いちばん低い線の相が安定。')
def _():
    f = Fig(420, 286)
    T = f.axes(44, 20, 320, 216, (0, 1), (-2.45, 0.35), xlabel='温度', ylabel='')
    f.text(24, 20, 'μ', size=16, italic=True)
    xm = (MU['固体'][1] - MU['液体'][1]) / (MU['液体'][0] - MU['固体'][0])
    xb = (MU['液体'][1] - MU['気体'][1]) / (MU['気体'][0] - MU['液体'][0])
    for ph, a, b, c in (('固体', 0, xm, INK), ('液体', xm, xb, ACC), ('気体', xb, 0.985, ACC2)):
        lo = max(0, (-0.35 - MU[ph][1]) / MU[ph][0])
        hi = min(1, (2.45 - MU[ph][1]) / MU[ph][0])
        f.line(*T(lo, mu(ph, lo)), *T(hi, mu(ph, hi)), w=1.4, color=c, dash='5 4')
        f.line(*T(a, mu(ph, a)), *T(min(b, hi), mu(ph, min(b, hi))), w=3, color=c)
    for x, ph, lab in ((xm, '固体', '融点'), (xb, '液体', '沸点')):
        p = T(x, mu(ph, x))
        f.line(*p, p[0], T(0, -2.45)[1], w=1, color=SOFT, dash='3 3')
        f.dot(*p, r=4)
        f.text(p[0] - 6, T(0, -2.3)[1], lab, size=13, anchor='end')
    f.text(*T(0.12, -0.36), '固体', size=14, weight='bold')
    f.text(*T(0.52, -0.92), '液体', size=14, weight='bold', color=ACC)
    f.text(*T(0.90, -2.18), '気体', size=14, weight='bold', color=ACC2)
    f.text(372, 30, '太線：安定な相', size=12.5, anchor='end')
    return f


@fig('th-equilibrium-q', alt='可逆反応 A⇌B の反応商 [B]/[A] の時間変化。平衡定数は 3。はじめに A だけの場合は 0 から増え、1 から始めると 1 から増え、9 から始めると減り、どれも同じ値 3 に近づく。')
def _():
    f = Fig(420, 286)
    T = f.axes(52, 16, 336, 214, (0, 15), (0, 9), xlabel='時間（任意の単位）', ylabel='*Q* = [B]/[A]', xticks=(0, 5, 10, 15), yticks=(0, 1, 3, 5, 7, 9), tick_size=12)
    f.line(*T(0, 3), *T(15, 3), w=1.3, color=ACC2, dash='6 4')
    for b0, c in ((0.0, INK), (0.5, ACC), (0.9, '#3b5b92')):
        f.poly(curve(T, lambda t: quotient(b0, t), 0, 15), w=2.4, color=c)
        f.dot(*T(0, quotient(b0, 0)), r=4, color=c)
    f.text(*T(14.9, 3.55), '*K* = 3', size=14, color=ACC2, anchor='end')
    f.text(*T(2.6, 7.3), 'B が多い状態から：*Q* > *K* なので B が減る', size=12.5, anchor='start', color='#3b5b92')
    f.text(*T(0.3, 2.52), '[A] = [B] から', size=12, anchor='start', color=ACC)
    f.text(*T(4.4, 0.6), 'A だけから：*Q* < *K* なので B が増える', size=12.5, anchor='start')
    return f


@fig('th-dg-lnk', alt='298 K での標準反応ギブズエネルギーと平衡定数の常用対数の関係。右下がりの直線で、ΔG° が 0 のとき K は 1。ΔG° が 5.7 kJ/mol 小さくなるごとに K は 10 倍になる。ΔG° が正でも K は 0 にはならない。')
def _():
    f = Fig(420, 290)
    T = f.axes(60, 18, 330, 214, (-40, 40), (-8, 8), xlabel='Δ_rG° [kJ/mol]', ylabel='log_{10} *K*', xticks=range(-40, 41, 20), yticks=range(-8, 9, 4), tick_size=12)
    g = lambda x: -x * 1e3 / (R_GAS * 298.15 * math.log(10))
    f.line(*T(-40, 0), *T(40, 0), w=1, color=SOFT)
    f.line(*T(0, -8), *T(0, 8), w=1, color=SOFT)
    f.line(*T(-40, g(-40)), *T(40, g(40)), w=2.6, color=ACC)
    f.dot(*T(0, 0), r=4.5, color=ACC2)
    f.text(*T(2, 1.1), 'Δ_rG° = 0 で *K* = 1', size=13, color=ACC2, anchor='start')
    a, b = -22.8, -22.8 + R_GAS * 298.15 * math.log(10) / 1e3   # 5.7 kJ/mol の段
    f.poly([T(a, g(a)), T(a, g(b)), T(b, g(b))], w=1.5)
    f.text(T(a, 0)[0] - 6, T(0, (g(a) + g(b)) / 2)[1], '10 倍', size=12.5, anchor='end')
    f.text((T(a, 0)[0] + T(b, 0)[0]) / 2, T(0, g(b))[1] + 13, '5.7', size=12.5)
    f.text(*T(-38, -5.4), '生成物が多い（*K* > 1）', size=12.5, anchor='start')
    f.text(*T(38, 5.4), '反応物が多い（*K* < 1）', size=12.5, anchor='end')
    return f


@fig('th-gibbs-helmholtz', alt='アンモニア合成を例に、左は標準反応ギブズエネルギーを温度に対して、右はそれを温度で割った値を温度の逆数に対して描いた図。どちらも直線で、左の傾きは −ΔS°、右の傾きは ΔH° になる。')
def _():
    f = Fig(456, 270)
    rx = AMMONIA
    T = f.axes(58, 40, 150, 170, (300, 600), (-40, 40), xlabel='*T* [K]', ylabel='', xticks=(300, 450, 600), yticks=(-40, -20, 0, 20, 40), tick_size=11)
    f.line(*T(300, 0), *T(600, 0), w=1, color=SOFT)
    f.line(*T(300, dG(rx, 300) / 1e3), *T(600, dG(rx, 600) / 1e3), w=2.5, color=ACC)
    f.text(133, 18, 'Δ*G*° [kJ/mol]', size=13)
    f.text(128, 58, '傾き −Δ*S*°', size=13, color=ACC2)
    U = f.axes(292, 40, 150, 170, (1.6, 3.4), (-120, 80), xlabel='1000 / *T* [K^{−1}]', ylabel='', xticks=(2.0, 2.5, 3.0), yticks=(-120, -80, -40, 0, 40, 80), fmt='{:.1f}', yfmt='{:g}', tick_size=11)
    f.line(*U(1.6, 0), *U(3.4, 0), w=1, color=SOFT)
    h = lambda u: dG(rx, 1000 / u) * u / 1000
    f.line(*U(1000 / 600, h(1000 / 600)), *U(1000 / 300, h(1000 / 300)), w=2.5, color=ACC)
    f.text(367, 18, 'Δ*G*° / *T* [J/(K mol)]', size=13)
    f.text(392, 74, '傾き Δ*H*°', size=13, color=ACC2)
    f.text(392, 92, '（発熱なので負）', size=12, color=ACC2)
    return f


@fig('th-vant-hoff', alt='平衡定数の自然対数を温度の逆数に対して描いた図。発熱反応のアンモニア合成は右上がりの直線、吸熱反応の四酸化二窒素の解離は右下がりの直線。横軸は左へ行くほど高温で、高温にすると発熱反応の K は小さく、吸熱反応の K は大きくなる。')
def _():
    f = Fig(420, 296)
    T = f.axes(52, 34, 340, 206, (2.0, 3.6), (-5, 20), xlabel='1000 / *T* [K^{−1}]', ylabel='ln *K*', xticks=(2.0, 2.4, 2.8, 3.2, 3.6), yticks=(-5, 0, 5, 10, 15, 20), fmt='{:.1f}', yfmt='{:g}', tick_size=12)
    f.line(*T(2.0, 0), *T(3.6, 0), w=1, color=SOFT)
    for rx, c in ((AMMONIA, ACC2), (N2O4, ACC)):
        f.line(*T(2.0, lnK(rx, 500)), *T(3.6, lnK(rx, 1000 / 3.6)), w=2.6, color=c)
    f.text(*T(2.98, 15.4), '発熱（Δ*H*° < 0）', size=13, color=ACC2, anchor='end')
    f.text(*T(2.98, 13.4), 'N_2 + 3H_2 → 2NH_3', size=12.5, color=ACC2, anchor='end')
    f.text(*T(2.98, 5.6), '吸熱（Δ*H*° > 0）', size=13, color=ACC, anchor='start')
    f.text(*T(2.98, 3.6), 'N_2O_4 → 2NO_2', size=12.5, color=ACC, anchor='start')
    f.arrow(130, 16, 62, 16, w=1.4)
    f.text(138, 16, '高温', size=12.5, anchor='start')
    f.arrow(314, 16, 382, 16, w=1.4)
    f.text(306, 16, '低温', size=12.5, anchor='end')
    return f


@fig('th-clausius-clapeyron', alt='水とジエチルエーテルの蒸気圧の自然対数を温度の逆数に対して描いた図。どちらも右下がりの直線で、蒸発エンタルピーの大きい水の方が傾きが急。1.013 bar の水平な線と交わる温度が標準沸点で、水は 373 K、エーテルは 308 K。')
def _():
    f = Fig(420, 290)
    T = f.axes(52, 18, 340, 216, (2.5, 3.6), (-5, 2), xlabel='1000 / *T* [K^{−1}]', ylabel='ln (*p* / bar)', xticks=(2.6, 2.8, 3.0, 3.2, 3.4, 3.6), yticks=range(-5, 3), fmt='{:.1f}', yfmt='{:g}', tick_size=12)
    y0 = math.log(1.013)
    f.line(*T(2.5, y0), *T(3.6, y0), w=1.2, color=SOFT, dash='5 4')
    f.text(*T(3.59, 0.36), '1.013 bar', size=12.5, color=SOFT, anchor='end')
    for name, c, a, b in (('水', ACC, 2.5, 3.6), ('ジエチルエーテル', ACC2, 2.69, 3.6)):
        g = lambda u: math.log(vapor_p(name, 1000 / u))
        f.line(*T(a, g(a)), *T(b, g(b)), w=2.6, color=c)
        f.dot(*T(1000 / VAPOR[name][1], y0), r=4.5, color=c)
    f.text(*T(2.70, -0.75), '373 K', size=13, color=ACC, anchor='end')
    f.text(*T(3.27, 0.62), '308 K', size=13, color=ACC2)
    f.text(*T(2.90, -2.5), '水（40.7 kJ/mol）', size=13, color=ACC, anchor='end')
    f.text(*T(2.84, 1.6), 'エーテル（26.5 kJ/mol）', size=13, color=ACC2, anchor='start')
    return f


@fig('ki-steady-state', alt='A→I→P の濃度の時間変化。k2 は k1 の 10 倍。A は減り、P は増え、中間体 I は少ないままゆっくり減る。定常状態近似で求めた I の破線は、はじめの短い誘導期間を除いて厳密な曲線とほぼ重なる。')
def _():
    f = Fig(420, 290)
    T = f.axes(56, 16, 334, 216, (0, 4), (0, 1), xlabel='*k*_1 *t*', ylabel='濃度 / [A]_0', xticks=range(5), yticks=(0, 0.25, 0.5, 0.75, 1.0), tick_size=12)
    x0, y1 = T(0, 0)
    f.rect(x0, T(0, 1)[1], T(0.4, 0)[0] - x0, y1 - T(0, 1)[1], color='none', fill=BAND, sw=0)
    f.poly(curve(T, lambda t: chain_abc(t)[0], 0, 4), w=2.2)
    f.poly(curve(T, lambda t: chain_abc(t)[2], 0, 4), w=2.2, color=ACC)
    f.poly(curve(T, lambda t: chain_abc(t)[1], 0, 4, 320), w=2.6, color=ACC2)
    f.poly(curve(T, lambda t: chain_abc(t)[3], 0, 4), w=1.6, dash='5 4')
    f.text(*T(1.05, 0.44), 'A', size=15, weight='bold')
    f.text(*T(2.2, 0.80), 'P', size=15, weight='bold', color=ACC)
    f.text(*T(1.62, 0.085), 'I', size=15, weight='bold', color=ACC2)
    f.text(*T(3.95, 0.16), '破線：定常状態近似の [I]', size=12.5, anchor='end')
    f.text(*T(0.46, 0.95), '誘導期間', size=12.5, anchor='start', color=SOFT)
    return f


@fig('ec-nernst', alt='25 °C での電位の標準値からのずれを、反応商の常用対数に対して描いた図。Q=1 でずれは 0。右下がりの直線で、Q が 10 倍になるごとに、電子1個の反応では 59 mV、2個の反応では 30 mV 下がる。')
def _():
    f = Fig(420, 290)
    T = f.axes(64, 18, 320, 214, (-3, 3), (-200, 200), xlabel='log_{10} *Q*', ylabel='*E* − *E*° [mV]', xticks=range(-3, 4), yticks=range(-200, 201, 100), tick_size=12)
    f.line(*T(-3, 0), *T(3, 0), w=1, color=SOFT)
    f.line(*T(0, -200), *T(0, 200), w=1, color=SOFT)
    for n, c in ((1, ACC2), (2, ACC)):
        f.line(*T(-3, nernst_shift(-3, n)), *T(3, nernst_shift(3, n)), w=2.6, color=c)
    f.dot(*T(0, 0), r=4.5)
    f.text(*T(0.15, 28), '*Q* = 1 で *E* = *E*°', size=13, anchor='start')
    f.text(*T(-2.1, 168), '*n* = 1', size=14, color=ACC2, anchor='start')
    f.text(*T(-2.7, 42), '*n* = 2', size=14, color=ACC, anchor='start')
    f.text(*T(0.3, 176), '*Q* が 10 倍になるごとに', size=12.5, anchor='start')
    f.text(*T(0.3, 146), '*n* = 1 で 59 mV 下がる', size=12.5, anchor='start', color=ACC2)
    f.text(*T(0.3, 116), '*n* = 2 で 30 mV 下がる', size=12.5, anchor='start', color=ACC)
    return f


def main():
    want = sys.argv[1:]
    n = 0
    for name, fn in FIGS.items():
        if want and not any(w in name for w in want):
            continue
        fn().save(name, ALT[name])
        n += 1
    print(f'{n}枚の図を figs/ に書き出しました')


if __name__ == '__main__':
    main()
