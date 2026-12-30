"""問題の図（SVG）を描く小さな道具。figs/<id>.svg に書き出す（図の定義は tools/figsrc.py）。

    f = Fig(360, 200)
    f.mol('CC(=O)O', 10, 10, 120, 90)        # 構造式（RDKit で描く）
    f.arrow(140, 55, 200, 55, label='H^+')   # 矢印（上に試薬などの文字）
    f.text(20, 180, 'Zn^{2+}')               # 文字（_2 で下付き，^{2+} で上付き）
    f.save('OR-xx')

色は黒の線と少しの強調色だけにして，アプリの明るい表示・暗い表示のどちらでも読めるように白い台紙の上に置く（css の .qfig）。
"""
import html
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'figs'
INK = '#1d2b2a'
ACC = '#0e7366'     # アプリの主色（強調）
ACC2 = '#c2410c'    # 2つ目の強調（橙）
GRID = '#c9d6d4'
FONT = "'Helvetica Neue', Arial, 'Hiragino Sans', 'Noto Sans JP', sans-serif"


def _rich(s):
    """'H_2O' 'Zn^{2+}' 'E_a' → tspan。_x / _{..} は下付き，^x / ^{..} は上付き。*...* は斜体"""
    out, i = [], 0
    pat = re.compile(r'([_^])(\{[^}]*\}|.)|\*([^*]+)\*')
    for m in pat.finditer(s):
        out.append(html.escape(s[i:m.start()]))
        if m.group(3):
            out.append(f'<tspan font-style="italic">{html.escape(m.group(3))}</tspan>')
        else:
            body = m.group(2)[1:-1] if m.group(2).startswith('{') else m.group(2)
            dy = '0.32em' if m.group(1) == '_' else '-0.45em'
            back = '-0.32em' if m.group(1) == '_' else '0.45em'
            out.append(f'<tspan dy="{dy}" font-size="72%">{html.escape(body)}</tspan><tspan dy="{back}">&#8203;</tspan>')
        i = m.end()
    out.append(html.escape(s[i:]))
    return ''.join(out)


class Fig:
    def __init__(self, w, h):
        self.w, self.h, self.items, self.defs = w, h, [], set()

    # ---------------------------------------------------------------- 基本の形
    def line(self, x1, y1, x2, y2, w=1.6, color=INK, dash=None, cap='round'):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.items.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}" stroke-linecap="{cap}"{d}/>')

    def poly(self, pts, w=1.6, color=INK, fill='none', close=False, dash=None, smooth=False):
        if smooth and len(pts) > 2:
            d = self._smooth(pts)
        else:
            d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + (' Z' if close else '')
        ds = f' stroke-dasharray="{dash}"' if dash else ''
        self.items.append(f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="{fill}" stroke-linejoin="round" stroke-linecap="round"{ds}/>')

    @staticmethod
    def _smooth(pts):
        # Catmull-Rom → ベジェ
        d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
        for i in range(len(pts) - 1):
            p0 = pts[i - 1] if i else pts[i]
            p1, p2 = pts[i], pts[i + 1]
            p3 = pts[i + 2] if i + 2 < len(pts) else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
        return d

    def rect(self, x, y, w, h, color=INK, fill='none', sw=1.6, r=0, dash=None):
        ds = f' stroke-dasharray="{dash}"' if dash else ''
        self.items.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" stroke="{color}" stroke-width="{sw}" fill="{fill}"{ds}/>')

    def circle(self, x, y, r, color=INK, fill='none', sw=1.6):
        self.items.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" stroke="{color}" stroke-width="{sw}" fill="{fill}"/>')

    def text(self, x, y, s, size=14, anchor='middle', color=INK, weight='normal', italic=False):
        st = ' font-style="italic"' if italic else ''
        self.items.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}"{st} '
                          f'font-family="{FONT}" dominant-baseline="middle">{_rich(s)}</text>')

    def arrow(self, x1, y1, x2, y2, w=1.6, color=INK, head=8, label=None, below=None, double=False, size=13):
        ang = math.atan2(y2 - y1, x2 - x1)
        ex, ey = x2 - head * 0.8 * math.cos(ang), y2 - head * 0.8 * math.sin(ang)
        self.line(x1 if not double else x1 + head * 0.8 * math.cos(ang), y1 if not double else y1 + head * 0.8 * math.sin(ang), ex, ey, w, color)

        def tip(xt, yt, a):
            p = [(xt, yt), (xt - head * math.cos(a - 0.4), yt - head * math.sin(a - 0.4)),
                 (xt - head * math.cos(a + 0.4), yt - head * math.sin(a + 0.4))]
            self.items.append(f'<path d="M{p[0][0]:.1f},{p[0][1]:.1f} L{p[1][0]:.1f},{p[1][1]:.1f} L{p[2][0]:.1f},{p[2][1]:.1f} Z" fill="{color}"/>')
        tip(x2, y2, ang)
        if double:
            tip(x1, y1, ang + math.pi)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if label:
            self.text(mx, my - 13, label, size=size)
        if below:
            self.text(mx, my + 15, below, size=size)

    def eq_arrow(self, x1, y, x2, label=None, below=None, size=13):
        """平衡の矢印 ⇄"""
        self.line(x1, y - 3, x2 - 2, y - 3)
        self.items.append(f'<path d="M{x2:.1f},{y - 3:.1f} L{x2 - 8:.1f},{y - 8:.1f}" stroke="{INK}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
        self.line(x1 + 2, y + 3, x2, y + 3)
        self.items.append(f'<path d="M{x1:.1f},{y + 3:.1f} L{x1 + 8:.1f},{y + 8:.1f}" stroke="{INK}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
        if label:
            self.text((x1 + x2) / 2, y - 14, label, size=size)
        if below:
            self.text((x1 + x2) / 2, y + 15, below, size=size)

    def raw(self, s):
        self.items.append(s)

    # ---------------------------------------------------------------- 構造式（RDKit）
    def mol(self, smiles, x, y, w, h, label=None, scale=None, highlight=None, legend_size=13, atom_labels=None):
        """SMILES の構造式を (x, y, w, h) の枠に描く。label は下に添える名前。atom_labels={原子番号: '文字'} で原子に注記"""
        from rdkit import Chem
        from rdkit.Chem import rdDepictor
        from rdkit.Chem.Draw import rdMolDraw2D
        m = Chem.MolFromSmiles(smiles)
        if m is None:
            raise ValueError(f'SMILES が読めません：{smiles}')
        rdDepictor.SetPreferCoordGen(True)
        rdDepictor.Compute2DCoords(m)
        hh = h - (18 if label else 0)
        d = rdMolDraw2D.MolDraw2DSVG(int(w), int(hh))
        o = d.drawOptions()
        o.clearBackground = False
        o.bondLineWidth = 1.6
        o.useBWAtomPalette()
        o.padding = 0.08
        o.fixedBondLength = scale or 26
        o.minFontSize = 11
        o.maxFontSize = 15
        o.additionalAtomLabelPadding = 0.12
        if atom_labels:
            o.annotationFontScale = 0.9
            for idx, s in atom_labels.items():
                m.GetAtomWithIdx(idx).SetProp('atomNote', s)
        if highlight:
            d.DrawMolecule(m, highlightAtoms=highlight, highlightAtomColors={a: (0.75, 0.9, 0.87) for a in highlight},
                           highlightBonds=[])
        else:
            d.DrawMolecule(m)
        d.FinishDrawing()
        svg = d.GetDrawingText()
        svg = re.sub(r'<\?xml[^>]*>\s*', '', svg)
        svg = re.sub(r'<!-- .*? -->', '', svg)
        svg = re.sub(r'<rect style=\'opacity:1.0;fill:#FFFFFF[^>]*></rect>', '', svg)
        svg = svg.replace('<svg ', f'<svg x="{x:.1f}" y="{y:.1f}" ', 1)
        svg = re.sub(r"xmlns(:\w+)?='[^']*'\s*", '', svg)
        self.items.append(svg)
        if label:
            self.text(x + w / 2, y + h - 8, label, size=legend_size)

    # ---------------------------------------------------------------- グラフの枠
    def axes(self, x, y, w, h, xr, yr, xlabel='', ylabel='', xticks=(), yticks=(), grid=False, fmt='{:g}', yfmt=None, tick_size=11):
        """(x, y) は描画域の左上。xr=(xmin, xmax)。返り値は データ座標 → 画面座標 の関数"""
        X = lambda v: x + (v - xr[0]) / (xr[1] - xr[0]) * w
        Y = lambda v: y + h - (v - yr[0]) / (yr[1] - yr[0]) * h
        if grid:
            for t in xticks:
                self.line(X(t), y, X(t), y + h, w=0.8, color=GRID)
            for t in yticks:
                self.line(x, Y(t), x + w, Y(t), w=0.8, color=GRID)
        self.line(x, y + h, x + w, y + h, w=1.4)
        self.line(x, y, x, y + h, w=1.4)
        for t in xticks:
            self.line(X(t), y + h, X(t), y + h + 4, w=1.2)
            self.text(X(t), y + h + 13, fmt.format(t), size=tick_size)
        for t in yticks:
            self.line(x - 4, Y(t), x, Y(t), w=1.2)
            self.text(x - 7, Y(t), (yfmt or fmt).format(t), size=tick_size, anchor='end')
        if xlabel:
            self.text(x + w / 2, y + h + 30, xlabel, size=13)
        if ylabel:
            self.items.append(f'<g transform="translate({x - 40:.1f},{y + h / 2:.1f}) rotate(-90)">')
            self.text(0, 0, ylabel, size=13)
            self.items.append('</g>')
        return lambda a, b: (X(a), Y(b))

    def dot(self, x, y, r=3.2, color=INK):
        self.circle(x, y, r, color=color, fill=color, sw=0)

    # ---------------------------------------------------------------- 書き出し
    def svg(self, alt=None):
        title = f'<title>{html.escape(alt, quote=False)}</title>' if alt else ''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">' + title
                + ''.join(self.items) + '</svg>\n')

    def save(self, fid, alt=None):
        """alt は <title> に入れる（build_app_data.py が読んで，画面の img の代替テキストにする）"""
        OUT.mkdir(exist_ok=True)
        (OUT / f'{fid}.svg').write_text(self.svg(alt), encoding='utf-8')
        return fid
