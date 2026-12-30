"""反応機構の図を描く道具（tools/figsrc.py から使う。rdkit は要らない）。

構造を「原子の位置・文字・結合」で書くと，線と文字を描き，同時に分子式と電荷を数える。
反応の前後で原子と電荷の数が合わない図，原子価の合わない図は，描くときに止まる（balance・sk）。

    a = sk(f, 20, 40, {1: (0, 0, 'H_3C', 'e'), 2: (30, 0, 'CH_2', 's')}, [(1, 2)])
    文字の寄せ：'m' 真ん中・'s' 1文字目が原子の位置・'e' 最後の原子が原子の位置。文字が None なら線だけの炭素（H は自動で数える）
    結合：(a, b) 単結合・(a, b, 2) 二重・(a, b, 3) 三重・(a, b, 'w') 手前・(a, b, 'h') 奥・(a, b, 'p') 切れかけ／できかけ（原子価に数えない）
"""
import math
import re
from collections import Counter

from chemfig import ACC, INK

VAL = {'C': 4, 'N': 3, 'O': 2, 'H': 1, 'Cl': 1, 'Br': 1, 'B': 3, 'Mg': 2}
GROUP = {'Ph': {'C': 6, 'H': 5}, 'Ar': {'Ar': 1}, 'R': {'C': 5, 'H': 11}}   # R は or-hofmann-curtius のペンチル基
TOK = re.compile(r'(Ph|Ar|Cl|Br|Mg|Al|[CHNOBR])(?:_(\d))?')


def formula(s):
    """'C_2H_5O^-' → (Counter, 電荷)。{} は外して読む"""
    q = 0
    m = re.search(r'\^\{?([−+•-]+)\}?', s)
    if m:
        q = m.group(1).count('+') - m.group(1).count('−') - m.group(1).count('-')
        s = s[:m.start()] + s[m.end():]
    c, pos = Counter(), 0
    for t in TOK.finditer(s):
        if t.start() != pos:
            raise ValueError(f'式を読めない：{s}')
        pos = t.end()
        k = int(t.group(2) or 1)
        for e, v in GROUP.get(t.group(1), {t.group(1): 1}).items():
            c[e] += v * k
    if pos != len(s):
        raise ValueError(f'式を読めない：{s}')
    return c, q


def width(s, size):
    """文字の幅の見積もり（結合の線を文字の手前で止めるため）"""
    w = 0
    for m in re.finditer(r'[_^](\{[^}]*\}|.)|(.)', s):
        t = m.group(1).strip('{}') if m.group(1) else m.group(2)
        w += sum(0.42 if m.group(1) else 0.28 if ch in 'li' else 0.72 if ch.isupper() else 0.56 for ch in t)
    return w * size


class Species:
    def __init__(self, f, atoms, count, charge):
        self.f, self.atoms, self.count, self.charge = f, atoms, count, charge

    def at(self, k):
        return self.atoms[k][:2]

    def mid(self, a, b, t=0.5):
        (x1, y1), (x2, y2) = self.at(a), self.at(b)
        return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t


def _clip(p, q, box):
    """p から q への線のうち，文字の枠 box（p を含む）の外に出る点"""
    if not box:
        return p
    x0, y0, x1, y1 = box
    dx, dy = q[0] - p[0], q[1] - p[1]
    t = min([1] + [((x1 if dx > 0 else x0) - p[0]) / dx for _ in (0,) if dx] + [((y1 if dy > 0 else y0) - p[1]) / dy for _ in (0,) if dy])
    return p[0] + dx * t, p[1] + dy * t


def sk(f, ox, oy, atoms, bonds, charge=None, rad=(), size=14, color=None, check=True, bcolor=None):
    """構造を1つ描く。charge={線だけの炭素: (±1, dx, dy)}，rad=ラジカルの原子，color={原子: 色}，bcolor={(a, b): 結合の色}"""
    charge, color, bcolor = charge or {}, color or {}, bcolor or {}
    A, box, count, q, order = {}, {}, Counter(), 0, Counter()
    for a, b, *o in bonds:
        k = o[0] if o and isinstance(o[0], int) else 0 if o and o[0] == 'p' else 1
        order[a] += k
        order[b] += k
    for k, (x, y, lab, *anc) in atoms.items():
        X, Y = ox + x, oy + y
        A[k] = (X, Y, lab)
        if lab is None:
            cq = charge.get(k, (0,))[0]
            h = 4 - order[k] - abs(cq) - (k in rad)
            if h < 0:
                raise ValueError(f'炭素 {k} の結合が多すぎる')
            count.update({'C': 1, 'H': h})
            q += cq
            continue
        anc = anc[0] if anc else 'm'
        w = width(lab, size)
        head = width(re.match(r'Ph|Ar|Cl|Br|Mg|.', lab).group(), size)
        x0 = X - w / 2 if anc == 'm' else X - head / 2 if anc == 's' else X - w + size * 0.36
        box[k] = (x0 - 2.5, Y - size * 0.62, x0 + w + 2.5, Y + size * 0.62)
        f.text(x0, Y, lab, size=size, anchor='start', color=color.get(k, INK))
        c, cq = formula(lab)
        count.update(c)
        q += cq
        core = next((e for e in ('C', 'N', 'O') if c[e]), None)
        if check and core and sum(v for e, v in c.items() if e != 'H') == 1:   # CH_3・OH・O^- など1つの重い原子：原子価を確かめる
            want = VAL[core] + (cq if core != 'C' else -abs(cq)) - (k in rad)
            if order[k] + c['H'] != want:
                raise ValueError(f'{lab} の原子価が合わない（結合 {order[k]}＋H {c["H"]}，期待 {want}）')
    for a, b, *o in bonds:
        o = o[0] if o else 1
        p, r = A[a][:2], A[b][:2]
        p2, r2 = _clip(p, r, box.get(a)), _clip(r, p, box.get(b))
        L = math.dist(p2, r2) or 1
        nx, ny = -(r2[1] - p2[1]) / L, (r2[0] - p2[0]) / L
        if o == 'w':
            f.poly([p2, (r2[0] + nx * 4, r2[1] + ny * 4), (r2[0] - nx * 4, r2[1] - ny * 4)], w=0.8, fill=INK, close=True)
        elif o == 'h':
            for i in range(1, 7):
                t, g = i / 6, 4 * i / 6
                x, y = p2[0] + (r2[0] - p2[0]) * t, p2[1] + (r2[1] - p2[1]) * t
                f.line(x + nx * g, y + ny * g, x - nx * g, y - ny * g, w=1.3)
        elif o == 'p':
            f.line(*p2, *r2, w=1.7, dash='3 4', color=ACC)
        else:
            for d in {1: (0,), 2: (-2.3, 2.3), 3: (-4, 0, 4)}[o]:
                f.line(p2[0] + nx * d, p2[1] + ny * d, r2[0] + nx * d, r2[1] + ny * d, w=1.7 if (a, b) not in bcolor else 2.4, color=bcolor.get((a, b), INK))
    for k, (cq, dx, dy) in charge.items():
        f.text(A[k][0] + dx, A[k][1] + dy, '+' if cq > 0 else '−', size=15, weight='bold')
    for k in rad:
        x0, y0, x1, y1 = box[k]
        f.dot((x0 + x1) / 2 - 3, y0 - 3, r=2.4)
    return Species(f, A, +count, q)


def word(f, x, y, s, size=14, color=INK, anchor='middle'):
    """構造式でなく化学式で書く物質"""
    f.text(x, y, s, size=size, color=color, anchor=anchor)
    return Species(f, {}, *formula(s))


def chem(s):
    """図には書かず，釣り合いの計算にだけ入れる物質（矢印の上に書いた試薬など）"""
    return Species(None, {}, *formula(s))


def balance(name, left, right):
    """反応の前後で原子の数と電荷が合うかを確かめる"""
    L, R = (sum((s.count for s in side), Counter()) for side in (left, right))
    ql, qr = sum(s.charge for s in left), sum(s.charge for s in right)
    if L != R or ql != qr:
        raise ValueError(f'{name}：前後が合わない {dict(L)} {ql:+d} → {dict(R)} {qr:+d}')


def push(f, p, q, bulge=18, color=ACC, w=1.7, head=7):
    """電子対の移動を表す曲がった矢印。bulge の符号で曲がる側を選ぶ（正は進む向きの左）"""
    L = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = uy, -ux
    c1 = (p[0] + ux * L * 0.15 + nx * bulge * 1.3, p[1] + uy * L * 0.15 + ny * bulge * 1.3)
    c2 = (q[0] - ux * L * 0.15 + nx * bulge * 1.3, q[1] - uy * L * 0.15 + ny * bulge * 1.3)
    a = math.atan2(q[1] - c2[1], q[0] - c2[0])
    e = (q[0] - head * 0.75 * math.cos(a), q[1] - head * 0.75 * math.sin(a))
    f.raw(f'<path d="M{p[0]:.1f},{p[1]:.1f} C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {e[0]:.1f},{e[1]:.1f}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round"/>')
    t = [(q[0] - head * math.cos(a + s), q[1] - head * math.sin(a + s)) for s in (-0.45, 0.45)]
    f.raw(f'<path d="M{q[0]:.1f},{q[1]:.1f} L{t[0][0]:.1f},{t[0][1]:.1f} L{t[1][0]:.1f},{t[1][1]:.1f} Z" fill="{color}"/>')


def ring(r=26, start=-90):
    """六員環の頂点 {0..5: (x, y)}（start は頂点0の角度。画面の y は下向き）"""
    return {k: (r * math.cos(math.radians(start + 60 * k)), r * math.sin(math.radians(start + 60 * k))) for k in range(6)}
