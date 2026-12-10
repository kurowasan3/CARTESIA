"""化学式・反応式の読み取り（js/chem.js の Python 版。crosscheck_answers.py で「答え」列と入力用の答えを照合するのに使う）"""
import re
from collections import Counter
from fractions import Fraction

ELEMENTS = set(('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr '
                'Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir '
                'Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr D').split())
KEYWORD = re.compile(r'^(化学式|組成式|分子式|イオン式|反応式|化学反応式|イオン反応式|構造式|SMILES)\s*[:：]?\s+(.+)$')


def tex_to_plain(t):
    """\\mathrm{Fe_2(SO_4)_3} → Fe2(SO4)3、\\longrightarrow → ->"""
    t = re.sub(r'\\(longrightarrow|rightarrow|to)(?![A-Za-z])', ' -> ', t)
    t = re.sub(r'\\(rightleftarrows|rightleftharpoons|leftrightarrows)(?![A-Za-z])', ' <=> ', t)
    t = re.sub(r'\\(tfrac|dfrac|frac)\{(\d+)\}\{(\d+)\}', r'\2/\3', t)
    t = re.sub(r'\\(mathrm|text|boldsymbol|mathbf)\s*', '', t)
    t = t.replace('\\lbrack', '[').replace('\\rbrack', ']').replace('\\cdot', '·').replace('\\,', ' ').replace('\\ ', ' ')
    t = re.sub(r'\^\{([^{}]*)\}', r'^\1 ', t)
    t = re.sub(r'_\{([^{}]*)\}', r'\1', t)
    t = t.replace('_', '').replace('{', '').replace('}', '')
    return re.sub(r'\s+', ' ', t).strip()


def split_charge(t):
    m = re.search(r'\^\s*(\d*)\s*([+-]+)\s*$', t) or re.search(r'\^\s*([+-])\s*(\d+)\s*$', t)
    if m:
        num, sign = (m.group(1), m.group(2)) if (m.group(1) == '' or m.group(1).isdigit()) else (m.group(2), m.group(1))
        n = int(num) if num else len(sign)
        return t[:m.start()], (1 if sign[0] == '+' else -1) * n
    m = re.fullmatch(r'([A-Z][a-z]?)(\d+)([+-])', t)
    if m and m.group(1) in ELEMENTS:
        return m.group(1), (1 if m.group(3) == '+' else -1) * int(m.group(2))
    m = re.search(r'\s+(\d+)([+-])$', t)
    if m:
        return t[:m.start()], (1 if m.group(2) == '+' else -1) * int(m.group(1))
    m = re.search(r'([+-]+)$', t)
    if m and len(t) > len(m.group(1)) and len(set(m.group(1))) == 1:
        return t[:m.start()], (1 if m.group(1)[0] == '+' else -1) * len(m.group(1))
    return t, 0


def _groups(s):
    s = re.sub(r'\s', '', s)
    i = 0

    def num():
        nonlocal i
        m = re.match(r'\d+', s[i:])
        if not m:
            return 1
        i += m.end()
        return int(m.group())

    def seq(close):
        nonlocal i
        out = Counter()
        while i < len(s):
            c = s[i]
            if c in '([':
                i += 1
                inner = seq(')' if c == '(' else ']')
                if i >= len(s) or s[i] != (')' if c == '(' else ']'):
                    raise ValueError('括弧が閉じていない')
                i += 1
                k = num()
                for e, n in inner.items():
                    out[e] += n * k
            elif c in ')]':
                if not close:
                    raise ValueError('括弧の対応')
                return out
            elif c.isupper():
                two = s[i:i + 2]
                sym = two if re.fullmatch(r'[A-Z][a-z]', two) and two in ELEMENTS else c
                if sym not in ELEMENTS:
                    raise ValueError(f'元素記号 {sym}')
                i += len(sym)
                out[sym] += num()
            else:
                raise ValueError(f'読めない文字 {c}')
        if close:
            raise ValueError('括弧が閉じていない')
        return out
    return seq(None)


def parse_formula(text):
    t = re.sub(r'\((aq|s|l|g)\)$', '', text.strip()).strip()
    if re.fullmatch(r'e\^?-', t):
        return (frozenset(), -1)
    body, charge = split_charge(t)
    counts = Counter()
    for part in body.split('·'):
        part = part.strip()
        m = re.match(r'^(\d+)(?=[A-Z(\[])', part)
        k = int(m.group(1)) if m else 1
        for e, n in _groups(part[m.end():] if m else part).items():
            counts[e] += n * k
    if not counts:
        raise ValueError('元素がない')
    return (frozenset(counts.items()), charge)


def split_species(side):
    out, last = [], 0
    for i, c in enumerate(side):
        if c != '+':
            continue
        prev, nxt = side[i - 1] if i else '', side[i + 1] if i + 1 < len(side) else ''
        spaced = prev.isspace() and nxt.isspace()
        starts = bool(re.match(r'[0-9A-Z(\[]', nxt)) or bool(re.match(r'e\^?-', side[i + 1:]))
        if spaced or (starts and prev not in '^{' and i > last):
            out.append(side[last:i])
            last = i + 1
    out.append(side[last:])
    return [x.strip() for x in out if x.strip()]


def parse_reaction(text):
    sides = re.split(r'\s*(?:->|→|<=>|⇌|=)\s*', text.strip())
    if len(sides) != 2:
        raise ValueError('矢印が1つでない')
    res = []
    for s in sides:
        c = Counter()
        for term in split_species(s):
            m = re.match(r'^(\d+(?:/\d+)?)\s*(?=[A-Z(\[e])', term)
            coef = Fraction(m.group(1)) if m else Fraction(1)
            c[parse_formula(term[m.end():] if m else term)] += coef
        res.append(c)
    return tuple(res)


def same_reaction(a, b):
    return a[0] == b[0] and a[1] == b[1]
