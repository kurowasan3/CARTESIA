// 計算トレーニング：テンプレートから問題をその場で作り、入力した答えを自動採点する
import { parse, toTeX } from './parser.js';
import { parseSpec, checkField } from './answer.js';

export const FILE_VERSION = '0.34.0';

// ---------------------------------------------------------------- 乱数・分数
const ri = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
const nz = (a, b) => { let v; do v = ri(a, b); while (v === 0); return v; };
const gcd = (a, b) => { a = Math.abs(a); b = Math.abs(b); while (b) [a, b] = [b, a % b]; return a || 1; };
function frac(n, d) { if (d < 0) { n = -n; d = -d; } const g = gcd(n, d); return { n: n / g, d: d / g }; }
const fplain = (f) => f.d === 1 ? `${f.n}` : `${f.n}/${f.d}`;
const ftex = (f) => f.d === 1 ? `${f.n}` : `${f.n < 0 ? '-' : ''}\\dfrac{${Math.abs(f.n)}}{${f.d}}`;
const tex = (plain) => { try { return toTeX(parse(plain)); } catch { return plain; } };

// 係数つきの項（TeX）：c=1 は省略、-1 は - だけ
function term(c, body, first = false) {
  if (c === 0) return '';
  const sign = c < 0 ? '-' : first ? '' : '+';
  const a = Math.abs(c);
  return `${sign}${a === 1 && body ? '' : a}${body}`;
}
function poly(cs, v = 'x') { // 係数（高次から）→ TeX
  const n = cs.length - 1;
  let out = '', first = true;
  cs.forEach((c, i) => {
    const p = n - i;
    const body = p === 0 ? '' : p === 1 ? v : `${v}^{${p}}`;
    const t = term(c, body, first);
    if (t) { out += t; first = false; }
  });
  return out || '0';
}
const lin = (a, b, v = 'x') => poly([a, b], v); // ax+b
const pplain = (cs, v = 'x') => { const n = cs.length - 1; return cs.map((c, i) => `(${c})*${v}^${n - i}`).join('+'); };

// ---------------------------------------------------------------- 問題テンプレート
// 各関数は { q: 問題の TeX, ask: 問い方, ans: 採点用の答え（入力書式）, a: 答えの TeX, form?: 'factor'|'expand' }
const D = '\\dfrac{d}{dx}';
const GEN = {
  diff: [
    () => { const n = ri(1, 3), a = nz(-3, 3);
      return { q: `y=x^{${n}}e^{${a === 1 ? '' : a === -1 ? '-' : a}x}`.replace('x^{1}', 'x'), ask: '$y\'$ を求めよ',
        ans: `x^(${n - 1})*e^((${a})x)*(${n}+(${a})x)`, a: `${n === 1 ? '' : n === 2 ? 'x' : `x^{${n - 1}}`}e^{${a === 1 ? '' : a === -1 ? '-' : a}x}(${lin(a, n)})` }; },
    () => { const a = ri(1, 4), b = ri(1, 4);
      return { q: `y=\\sin ${a === 1 ? '' : a}x\\cos ${b === 1 ? '' : b}x`, ask: '$y\'$ を求めよ',
        ans: `(${a})cos((${a})x)cos((${b})x)-(${b})sin((${a})x)sin((${b})x)`,
        a: `${a === 1 ? '' : a}\\cos ${a === 1 ? '' : a}x\\cos ${b === 1 ? '' : b}x-${b === 1 ? '' : b}\\sin ${a === 1 ? '' : a}x\\sin ${b === 1 ? '' : b}x` }; },
    () => { const a = ri(1, 6);
      return { q: `y=\\log(x^2+${a})`, ask: '$y\'$ を求めよ', ans: `2x/(x^2+${a})`, a: `\\dfrac{2x}{x^2+${a}}` }; },
    () => { let a, b, c, d; do { a = nz(-4, 4); b = ri(-5, 5); c = ri(1, 4); d = nz(-5, 5); } while (a * d - b * c === 0);
      return { q: `y=\\dfrac{${lin(a, b)}}{${lin(c, d)}}`, ask: '$y\'$ を求めよ', ans: `(${a * d - b * c})/((${c})x+(${d}))^2`, a: `\\dfrac{${a * d - b * c}}{(${lin(c, d)})^2}` }; },
    () => { const a = ri(1, 4), b = ri(1, 6);
      return { q: `y=\\sqrt{${a === 1 ? '' : a}x^2+${b}}`, ask: '$y\'$ を求めよ', ans: `(${a})x/sqrt((${a})x^2+${b})`, a: `\\dfrac{${a === 1 ? '' : a}x}{\\sqrt{${a === 1 ? '' : a}x^2+${b}}}` }; },
    () => { const a = nz(-3, 3), b = ri(1, 4);
      const ea = a === 1 ? '' : a === -1 ? '-' : a, bb = b === 1 ? '' : b;
      return { q: `y=e^{${ea}x}\\sin ${bb}x`, ask: '$y\'$ を求めよ', ans: `e^((${a})x)*((${a})sin((${b})x)+(${b})cos((${b})x))`,
        a: `e^{${ea}x}(${term(a, `\\sin ${bb}x`, true)}${term(b, `\\cos ${bb}x`)})` }; },
    () => { const n = ri(1, 3);
      return { q: `y=${n === 1 ? 'x' : `x^{${n}}`}\\log x`, ask: '$y\'$ を求めよ', ans: `x^(${n - 1})*((${n})log(x)+1)`, a: `${n === 1 ? '' : n === 2 ? 'x' : `x^{${n - 1}}`}(${n === 1 ? '' : n}\\log x+1)` }; },
    () => { const a = nz(-4, 5), n = ri(2, 5);
      return { q: `y=(x^2${a > 0 ? '+' : ''}${a})^{${n}}`, ask: '$y\'$ を求めよ', ans: `${2 * n}x(x^2+(${a}))^(${n - 1})`, a: `${2 * n}x(x^2${a > 0 ? '+' : ''}${a})${n - 1 === 1 ? '' : `^{${n - 1}}`}` }; },
    () => { const a = ri(1, 4), aa = a === 1 ? '' : a;
      return { q: `y=\\tan ${aa}x`, ask: '$y\'$ を求めよ', ans: `(${a})/cos((${a})x)^2`, a: `\\dfrac{${a}}{\\cos^2 ${aa}x}` }; },
    () => { const a = ri(1, 6);
      return { q: `y=\\dfrac{1}{x^2+${a}}`, ask: '$y\'$ を求めよ', ans: `-2x/(x^2+${a})^2`, a: `-\\dfrac{2x}{(x^2+${a})^2}` }; },
  ],
  int: [
    () => { const a = nz(-3, 3), b = ri(-4, 4), c = ri(-5, 5); let p = ri(-2, 1), q = ri(p + 1, 3);
      // ∫_p^q (ax^2+bx+c) dx を分数で
      const N = 2 * a * (q ** 3 - p ** 3) + 3 * b * (q ** 2 - p ** 2) + 6 * c * (q - p), f = frac(N, 6);
      return { q: `\\displaystyle\\int_{${p}}^{${q}}(${poly([a, b, c])})\\,dx`, ask: '値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const al = ri(-4, 2), be = ri(al + 1, 5), f = frac(-((be - al) ** 3), 6);
      return { q: `\\displaystyle\\int_{${al}}^{${be}}(${lin(1, -al)})(${lin(1, -be)})\\,dx`, ask: '値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const n = ri(2, 6);
      let num = 1, den = 1; for (let k = n - 1; k >= 1; k -= 2) num *= k; for (let k = n; k >= 1; k -= 2) den *= k;
      const f = frac(num, den), even = n % 2 === 0;
      return { q: `\\displaystyle\\int_0^{\\frac{\\pi}{2}}\\sin^{${n}}x\\,dx`, ask: '値を求めよ', ans: even ? `(${fplain(f)})*π/2` : fplain(f), a: even ? `\\dfrac{${f.n === 1 ? '' : f.n}\\pi}{${2 * f.d}}` : ftex(f) }; },
    () => { const a = pick([1, 2, 3, -1, -2]);
      return { q: `\\displaystyle\\int_0^1 xe^{${a === 1 ? '' : a === -1 ? '-' : a}x}\\,dx`, ask: '値を求めよ', ans: `(e^(${a})*(${a}-1)+1)/(${a})^2`,
        a: a === 1 ? '1' : tex(`(e^(${a})*(${a - 1})+1)/${a * a}`) }; },
    () => { const n = ri(0, 3);
      return { q: `\\displaystyle\\int_1^e ${n === 0 ? '' : n === 1 ? 'x' : `x^{${n}}`}\\log x\\,dx`, ask: '値を求めよ', ans: `(${n}*e^(${n + 1})+1)/${(n + 1) ** 2}`,
        a: n === 0 ? '1' : `\\dfrac{${n === 1 ? '' : n}e^{${n + 1}}+1}{${(n + 1) ** 2}}` }; },
    () => pick([
      { q: '\\displaystyle\\int_0^{\\pi}x\\sin x\\,dx', ask: '値を求めよ', ans: 'π', a: '\\pi' },
      { q: '\\displaystyle\\int_0^{\\frac{\\pi}{2}}x\\cos x\\,dx', ask: '値を求めよ', ans: 'π/2-1', a: '\\dfrac{\\pi}{2}-1' },
      { q: '\\displaystyle\\int_0^{\\frac{\\pi}{4}}\\tan x\\,dx', ask: '値を求めよ', ans: 'log(2)/2', a: '\\dfrac{1}{2}\\log 2' },
      { q: '\\displaystyle\\int_0^{1}\\dfrac{dx}{1+x^2}', ask: '値を求めよ', ans: 'π/4', a: '\\dfrac{\\pi}{4}' },
      { q: '\\displaystyle\\int_0^{\\pi}\\sin^2 x\\,dx', ask: '値を求めよ', ans: 'π/2', a: '\\dfrac{\\pi}{2}' },
      { q: '\\displaystyle\\int_1^{e}\\dfrac{\\log x}{x}\\,dx', ask: '値を求めよ', ans: '1/2', a: '\\dfrac12' },
    ]),
    () => { const a = ri(1, 4);
      return { q: `\\displaystyle\\int_0^{${a}}\\sqrt{${a * a}-x^2}\\,dx`, ask: '値を求めよ', ans: `${a * a}π/4`, a: `\\dfrac{${a * a === 1 ? '' : a * a}\\pi}{4}` }; },
    () => { const a = ri(1, 3), b = ri(-4, 4), n = ri(2, 5);
      return { q: `\\displaystyle\\int(${lin(a, b)})^{${n}}\\,dx`, ask: '不定積分を求めよ（積分定数は C）', ans: `((${a})x+(${b}))^(${n + 1})/(${a * (n + 1)})+C`,
        a: `\\dfrac{(${lin(a, b)})^{${n + 1}}}{${a * (n + 1)}}+C` }; },
    () => { const a = pick([1, 2, 3, -1]);
      const ea = a === 1 ? '' : a === -1 ? '-' : a;
      return { q: `\\displaystyle\\int xe^{${ea}x}\\,dx`, ask: '不定積分を求めよ（積分定数は C）', ans: `e^((${a})x)*(x/(${a})-1/(${a})^2)+C`,
        a: tex(`e^(${a}x)*(x/${a}-1/${a * a})`).replace(/\\cdot\s*/g, '') + '+C' }; },
    () => { const a = ri(1, 6);
      return { q: `\\displaystyle\\int\\dfrac{2x}{x^2+${a}}\\,dx`, ask: '不定積分を求めよ（積分定数は C）', ans: `log(x^2+${a})+C`, a: `\\log(x^2+${a})+C` }; },
  ],
  lim: [
    () => { const a = ri(1, 6), b = ri(1, 6), f = frac(a, b);
      return { q: `\\displaystyle\\lim_{x\\to 0}\\dfrac{\\sin ${a === 1 ? '' : a}x}{${b === 1 ? '' : b}x}`, ask: '極限値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const a = nz(-4, 5);
      return { q: `\\displaystyle\\lim_{x\\to 0}\\dfrac{e^{${a === 1 ? '' : a === -1 ? '-' : a}x}-1}{x}`, ask: '極限値を求めよ', ans: `${a}`, a: `${a}` }; },
    () => { const a = nz(-3, 4);
      return { q: `\\displaystyle\\lim_{n\\to\\infty}\\left(1${a > 0 ? '+' : '-'}\\dfrac{${Math.abs(a)}}{n}\\right)^{n}`, ask: '極限値を求めよ', ans: `e^(${a})`, a: `e^{${a}}` }; },
    () => { const a = nz(-6, 6), f = frac(a, 2);
      return { q: `\\displaystyle\\lim_{n\\to\\infty}\\left(\\sqrt{n^2${a > 0 ? '+' : '-'}${Math.abs(a) === 1 ? '' : Math.abs(a)}n}-n\\right)`, ask: '極限値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const a = ri(1, 5), f = frac(a * a, 2);
      return { q: `\\displaystyle\\lim_{x\\to 0}\\dfrac{1-\\cos ${a === 1 ? '' : a}x}{x^2}`, ask: '極限値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const a = nz(-5, 5), b = ri(-5, 5), c = ri(-5, 5), d = ri(1, 5), e = ri(-5, 5), f = frac(a, d);
      return { q: `\\displaystyle\\lim_{n\\to\\infty}\\dfrac{${poly([a, b, c], 'n')}}{${poly([d, 0, e], 'n')}}`, ask: '極限値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const a = nz(-4, 5);
      return { q: `\\displaystyle\\lim_{x\\to 0}\\dfrac{\\log(1${a > 0 ? '+' : '-'}${Math.abs(a) === 1 ? '' : Math.abs(a)}x)}{x}`, ask: '極限値を求めよ', ans: `${a}`, a: `${a}` }; },
  ],
  poly: [
    () => { let a, b, c, d; do { a = ri(1, 3); b = nz(-6, 6); c = ri(1, 3); d = nz(-6, 6); } while (gcd(a, b) !== 1 || gcd(c, d) !== 1);
      return { q: poly([a * c, a * d + b * c, b * d]), ask: '因数分解せよ', ans: `((${a})x+(${b}))((${c})x+(${d}))`, a: `(${lin(a, b)})(${lin(c, d)})`, form: 'factor' }; },
    () => { const a = ri(1, 4), s = pick([1, -1]);
      return { q: `x^3${s > 0 ? '+' : '-'}${a ** 3}`, ask: '因数分解せよ', ans: `(x+(${s * a}))(x^2-(${s * a})x+${a * a})`, a: `(${lin(1, s * a)})(x^2${s > 0 ? '-' : '+'}${a === 1 ? '' : a}x+${a * a})`, form: 'factor' }; },
    () => { const a = nz(-5, 5), b = nz(-5, 5);
      return { q: `x^2${term(-(a + b), 'xy')}${term(a * b, 'y^2')}`, ask: '因数分解せよ', ans: `(x-(${a})y)(x-(${b})y)`, a: `(x${term(-a, 'y')})(x${term(-b, 'y')})`, form: 'factor' }; },
    () => { const a = nz(-4, 4), b = nz(-4, 4), c = nz(-4, 4);
      const cs = [1, a + b + c, a * b + b * c + c * a, a * b * c];
      return { q: `(${lin(1, a)})(${lin(1, b)})(${lin(1, c)})`, ask: '展開せよ', ans: pplain(cs), a: poly(cs), form: 'expand' }; },
    () => { const a = ri(1, 3), b = nz(-4, 4);
      const cs = [a ** 3, 3 * a * a * b, 3 * a * b * b, b ** 3];
      return { q: `(${lin(a, b)})^3`, ask: '展開せよ', ans: pplain(cs), a: poly(cs), form: 'expand' }; },
  ],
  trig: [
    () => { // 15°刻みの角の三角関数の値
      const SIN = { 0: '0', 15: '(sqrt(6)-sqrt(2))/4', 30: '1/2', 45: 'sqrt(2)/2', 60: 'sqrt(3)/2', 75: '(sqrt(6)+sqrt(2))/4', 90: '1' };
      const TAN = { 0: '0', 15: '2-sqrt(3)', 30: 'sqrt(3)/3', 45: '1', 60: 'sqrt(3)', 75: '2+sqrt(3)' };
      let k, fn; do { k = ri(1, 23); fn = pick(['sin', 'cos', 'tan']); } while (fn === 'tan' && k % 12 === 6 || [0, 6, 12, 18].includes(k) && fn !== 'tan' && Math.random() < 0.7);
      const deg = k * 15, rad = `${frac(k, 12).n === 1 ? '' : frac(k, 12).n}\\pi/${frac(k, 12).d}`.replace('/1', '');
      const red = (d) => { // 第1象限の角と符号
        const q = Math.floor(d / 90) % 4, r = d % 90;
        if (fn === 'tan') { const ref = d % 180 <= 90 ? d % 180 : 180 - d % 180; return { v: TAN[ref], s: d % 180 <= 90 ? 1 : -1 }; }
        const sinRef = (x) => (x % 180 <= 90 ? x % 180 : 180 - x % 180);
        if (fn === 'sin') return { v: SIN[sinRef(d)], s: d % 360 < 180 || d % 360 === 0 ? 1 : -1 };
        const c = (d + 90) % 360; return { v: SIN[sinRef(c)], s: c < 180 || c === 0 ? 1 : -1 };
      };
      const { v, s } = red(deg);
      const ans = s < 0 && v !== '0' ? `-(${v})` : v;
      const radTeX = (() => { const f = frac(k, 12); return `\\dfrac{${f.n === 1 ? '' : f.n}\\pi}{${f.d}}`.replace('\\dfrac{\\pi}{1}', '\\pi'); })();
      return { q: `\\${fn}${radTeX}`, ask: '値を求めよ', ans, a: tex(ans) };
    },
    () => { const [p, q, r] = pick([[3, 4, 5], [5, 12, 13], [8, 15, 17], [7, 24, 25]]);
      const which = pick(['sin', 'cos']);
      const s = frac(p, r), sin2 = frac(2 * p * q, r * r), cos2 = frac(q * q - p * p, r * r);
      return { q: `0<\\theta<\\dfrac{\\pi}{2},\\ \\sin\\theta=${ftex(s)}`, ask: `$\\${which} 2\\theta$ を求めよ`, ans: fplain(which === 'sin' ? sin2 : cos2), a: ftex(which === 'sin' ? sin2 : cos2) }; },
  ],
  explog: [
    () => { const b = pick([2, 3, 5]), k = ri(1, 4), m = pick([3, 5, 6, 7, 10].filter(x => x % b !== 0));
      return { q: `\\log_{${b}}${b ** k * m}-\\log_{${b}}${m}`, ask: '値を求めよ', ans: `${k}`, a: `${k}` }; },
    () => { const c = pick([2, 3]), p = ri(2, 3), q = nz(-4, 5);
      const f = frac(q, p);
      return { q: `\\log_{${c ** p}}${c}^{${q}}`.replace(`^{1}`, ''), ask: '値を求めよ', ans: fplain(f), a: ftex(f) }; },
    () => { const c = pick([2, 3]), p = ri(2, 3), q = nz(-3, 3), f = frac(q, p);
      const base = c ** p, val = q > 0 ? `${c ** q}` : `1/${c ** -q}`;
      return { q: `${base}^{${f.d === 1 ? f.n : `${f.n < 0 ? '-' : ''}\\frac{${Math.abs(f.n)}}{${f.d}}`}}`, ask: '値を求めよ', ans: val, a: tex(val) }; },
    () => { const a = pick([2, 3, 5]), b = pick([3, 5, 7].filter(x => x !== a)), k = ri(2, 4);
      return { q: `\\log_{${a}}${b}\\cdot\\log_{${b}}${a ** k}`, ask: '値を求めよ', ans: `${k}`, a: `${k}` }; },
    () => { const b = pick([2, 3]), k = ri(2, 6), m = nz(-2, 3);
      return { q: `${b}^{x${m > 0 ? '+' : '-'}${Math.abs(m)}}=${b ** k}`, ask: '$x$ を求めよ', ans: `${k - m}`, a: `x=${k - m}` }; },
  ],

  // ---------------- 化学向け（CARTESIA）
  // 数値の答えは有効数字3桁で表示し，入力は相対誤差 2% まで正解（≈）
  mol: [
    () => { const [nm, M, tx] = pick([['NaCl', 58.44, '\\mathrm{NaCl}'], ['グルコース', 180.16, '\\mathrm{C_6H_{12}O_6}'], ['NaOH', 40.00, '\\mathrm{NaOH}'], ['CuSO₄・5H₂O', 249.69, '\\mathrm{CuSO_4\\cdot5H_2O}'], ['KMnO₄', 158.03, '\\mathrm{KMnO_4}']]);
      const m = pick([0.250, 1.00, 2.50, 5.85, 10.0]), V = pick([100, 250, 500, 1000]), c = m / M / (V / 1000);
      return { q: `${tx}\\ (M=${M})\\ ${m}\\,\\mathrm g\\ \\text{を水に溶かして}\\ ${V}\\,\\mathrm{mL}`, ask: 'モル濃度は何 mol/L か', ans: `≈${c.toPrecision(3)}`, a: `${c.toPrecision(3)}\\,\\mathrm{mol/L}` }; },
    () => { const c1 = pick([1.00, 0.500, 2.00, 6.00, 12.0]), V2 = pick([100, 250, 500]), c2 = pick([0.100, 0.0500, 0.200, 0.0100]), V1 = c2 * V2 / c1;
      return { q: `${c1}\\,\\mathrm{mol/L}\\ \\text{の溶液から}\\ ${c2}\\,\\mathrm{mol/L}\\ \\text{を}\\ ${V2}\\,\\mathrm{mL}\\ \\text{つくる}`, ask: 'もとの溶液を何 mL 取ればよいか', ans: `≈${V1.toPrecision(3)}`, a: `${V1.toPrecision(3)}\\,\\mathrm{mL}` }; },
    () => { const w = pick([10, 20, 37, 70, 98]), d = pick([1.05, 1.10, 1.19, 1.42, 1.84]), M = pick([36.46, 63.01, 98.08]), c = 1000 * d * w / 100 / M;
      return { q: `\\text{質量パーセント}\\ ${w}\\,\\%,\\ \\text{密度}\\ ${d}\\,\\mathrm{g/cm^3},\\ M=${M}`, ask: 'モル濃度は何 mol/L か', ans: `≈${c.toPrecision(3)}`, a: `${c.toPrecision(3)}\\,\\mathrm{mol/L}` }; },
  ],
  ph: [
    () => { const c = pick([1.0e-1, 5.0e-2, 1.0e-2, 2.0e-3, 1.0e-3]), base = Math.random() < 0.5, pH = base ? 14 + Math.log10(c) : -Math.log10(c);
      return { q: `${tex(String(c))}\\,\\mathrm{mol/L}\\ ${base ? '\\mathrm{NaOH}' : '\\mathrm{HCl}'}`, ask: 'pH を求めよ（$K_w=1.0\\times10^{-14}$）', ans: `≈${pH.toFixed(2)} ±0.02abs`, a: `\\mathrm{pH}=${pH.toFixed(2)}` }; },
    () => { const [nm, Ka] = pick([['酢酸', 1.8e-5], ['ギ酸', 1.8e-4], ['安息香酸', 6.3e-5], ['HCN', 6.2e-10], ['フッ化水素', 6.8e-4]]), c = pick([0.10, 0.010, 0.050, 0.20]);
      const h = (-Ka + Math.sqrt(Ka * Ka + 4 * Ka * c)) / 2, pH = -Math.log10(h);
      return { q: `${c}\\,\\mathrm{mol/L}\\ \\text{${nm}}\\ (K_a=${tex(String(Ka))})`, ask: 'pH を求めよ（電離の2次方程式を解く）', ans: `≈${pH.toFixed(2)} ±0.02abs`, a: `\\mathrm{pH}=${pH.toFixed(2)}` }; },
    () => { const pKa = pick([4.76, 7.20, 9.25, 3.75]), r = pick([0.25, 0.5, 2, 4, 10]), pH = pKa + Math.log10(r);
      return { q: `\\mathrm pK_a=${pKa},\\quad [\\mathrm{A^-}]/[\\mathrm{HA}]=${r}`, ask: '緩衝液の pH を求めよ', ans: `≈${pH.toFixed(2)} ±0.02abs`, a: `\\mathrm{pH}=${pH.toFixed(2)}` }; },
  ],
  gas: [
    () => { const n = pick([0.500, 1.00, 2.00]), T = pick([273, 298, 300, 350, 400]), V = pick([1.00, 5.00, 10.0, 22.4]), p = n * 8.314 * T / (V / 1000) / 1000;
      return { q: `n=${n}\\,\\mathrm{mol},\\ T=${T}\\,\\mathrm K,\\ V=${V}\\,\\mathrm L`, ask: '理想気体の圧力は何 kPa か（$R=8.314$）', ans: `≈${p.toPrecision(3)}`, a: `${p.toPrecision(3)}\\,\\mathrm{kPa}` }; },
    () => { const [nm, M] = pick([['H_2', 2.016], ['He', 4.003], ['N_2', 28.01], ['O_2', 32.00], ['CO_2', 44.01]]), T = pick([200, 298, 500, 1000]), v = Math.sqrt(8 * 8.314 * T / (Math.PI * M / 1000));
      return { q: `\\mathrm{${nm}}\\ (M=${M}\\,\\mathrm{g/mol}),\\ T=${T}\\,\\mathrm K`, ask: '平均の速さ $\\sqrt{8RT/\\pi M}$ は何 m/s か', ans: `≈${v.toPrecision(3)}`, a: `${v.toPrecision(3)}\\,\\mathrm{m/s}` }; },
  ],
  kin: [
    () => { const k = pick([1.0e-3, 2.5e-3, 5.0e-2, 0.10, 0.35]), t = Math.LN2 / k;
      return { q: `k=${tex(String(k))}\\,\\mathrm{s^{-1}}\\ \\text{（1次反応）}`, ask: '半減期は何秒か', ans: `≈${t.toPrecision(3)}`, a: `${t.toPrecision(3)}\\,\\mathrm s` }; },
    () => { const k = pick([0.010, 0.020, 0.050]), t = pick([10, 30, 60, 100]), f = Math.exp(-k * t);
      return { q: `k=${k}\\,\\mathrm{s^{-1}},\\ t=${t}\\,\\mathrm s\\ \\text{（1次反応）}`, ask: '残っている反応物の割合を求めよ', ans: `≈${f.toPrecision(3)}`, a: `${f.toPrecision(3)}` }; },
    () => { const Ea = pick([40, 50, 60, 80, 100]), T1 = pick([298, 300]), T2 = T1 + pick([10, 20, 50]), r = Math.exp(Ea * 1000 / 8.314 * (1 / T1 - 1 / T2));
      return { q: `E_a=${Ea}\\,\\mathrm{kJ/mol},\\ ${T1}\\,\\mathrm K\\to${T2}\\,\\mathrm K`, ask: '速度定数は何倍になるか（$R=8.314$）', ans: `≈${r.toPrecision(3)}`, a: `${r.toPrecision(3)}\\ \\text{倍}` }; },
  ],
  thermo: [
    () => { const H = pick([-92.2, 178.3, -285.8, 57.2, 131.3]), S = pick([-198.7, 160.6, -163.3, 175.8, 133.7]), T = pick([298, 500, 1000]), G = H - T * S / 1000;
      return { q: `\\Delta H^\\circ=${H}\\,\\mathrm{kJ/mol},\\ \\Delta S^\\circ=${S}\\,\\mathrm{J\\,K^{-1}mol^{-1}},\\ T=${T}\\,\\mathrm K`, ask: '$\\Delta G^\\circ$ は何 kJ/mol か', ans: `≈${G.toPrecision(3)} (1%)`, a: `${G.toPrecision(3)}\\,\\mathrm{kJ/mol}` }; },
    () => { const G = pick([-20, -10, -5.7, 5.7, 10, 20]), T = 298, K = Math.exp(-G * 1000 / (8.314 * T));
      return { q: `\\Delta G^\\circ=${G}\\,\\mathrm{kJ/mol},\\ T=298\\,\\mathrm K`, ask: '平衡定数を求めよ（$R=8.314$）', ans: `≈${K.toPrecision(3)}`, a: tex(String(+K.toPrecision(3))) }; },
    () => { const n = pick([1, 2, 3, 6]), E = pick([0.10, 0.34, 0.62, 1.10, 1.23]), G = -n * 96485 * E / 1000;
      return { q: `n=${n},\\ E^\\circ=${E}\\,\\mathrm V`, ask: '$\\Delta G^\\circ=-nFE^\\circ$ は何 kJ/mol か（$F=96485$）', ans: `≈${G.toPrecision(3)}`, a: `${G.toPrecision(3)}\\,\\mathrm{kJ/mol}` }; },
  ],
  spec: [
    () => { const l = pick([200, 254, 300, 400, 500, 680]), E = 1239.84 / l;
      return { q: `\\lambda=${l}\\,\\mathrm{nm}`, ask: '光子のエネルギーは何 eV か（$hc=1240\\,\\mathrm{eV\\,nm}$）', ans: `≈${E.toPrecision(3)}`, a: `${E.toPrecision(3)}\\,\\mathrm{eV}` }; },
    () => { const w = pick([1715, 2100, 2900, 3400, 1600, 700]), l = 1e4 / w;
      return { q: `\\tilde\\nu=${w}\\,\\mathrm{cm^{-1}}`, ask: '波長は何 μm か', ans: `≈${l.toPrecision(3)}`, a: `${l.toPrecision(3)}\\,\\mu\\mathrm m` }; },
    () => { const eps = pick([1.0e3, 5.0e3, 1.5e4, 2.0e4]), A = pick([0.20, 0.35, 0.50, 0.80]), c = A / eps;
      return { q: `A=${A},\\ \\varepsilon=${tex(String(eps))}\\,\\mathrm{L\\,mol^{-1}cm^{-1}},\\ l=1\\,\\mathrm{cm}`, ask: '濃度は何 mol/L か', ans: `≈${c.toPrecision(3)}`, a: tex(String(+c.toPrecision(3))) + '\\,\\mathrm{mol/L}' }; },
  ],
  mat: [
    () => { const a = ri(-4, 4), d = ri(-4, 4), b = nz(-3, 3);
      const m = `(${a}+(${d}))/2`, r = `sqrt(((${a})-(${d}))^2/4+(${b})^2)`;
      const D = (a - d) ** 2 + 4 * b * b, sq = Math.round(Math.sqrt(D));
      const aT = sq * sq === D ? (() => { const x = frac(a + d + sq, 2), y = frac(a + d - sq, 2); return `${ftex(x)},\\ ${ftex(y)}`; })()
        : `\\dfrac{${a + d === 0 ? '' : a + d}\\pm\\sqrt{${D}}}{2}`;
      return { q: `\\begin{pmatrix}${a}&${b}\\\\${b}&${d}\\end{pmatrix}`, ask: '固有値をすべて求めよ（カンマで区切る）',
        ans: `{${m}+${r}, ${m}-${r}}`, a: aT }; },
    () => { const M = [[ri(-3, 3), ri(-3, 3), ri(-3, 3)], [ri(-3, 3), ri(-3, 3), ri(-3, 3)], [ri(-3, 3), ri(-3, 3), ri(-3, 3)]];
      const det = M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0]) + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]);
      return { q: `\\det\\begin{pmatrix}${M.map(r => r.join('&')).join('\\\\')}\\end{pmatrix}`, ask: '値を求めよ', ans: `${det}`, a: `${det}` }; },
    () => { const k = ri(1, 3);
      return { q: `\\begin{pmatrix}0&${k}&0\\\\${k}&0&${k}\\\\0&${k}&0\\end{pmatrix}`, ask: '固有値をすべて求めよ',
        ans: `{0, ${k}sqrt(2), -${k}sqrt(2)}`, a: `0,\\ \\pm${k === 1 ? '' : k}\\sqrt2` }; },
    () => { const a = nz(-3, 3), b = nz(-3, 3), c = nz(-3, 3);
      return { q: `\\boldsymbol{n}\\cdot\\boldsymbol{\\sigma},\\quad \\boldsymbol{n}=(${a},${b},${c})`, ask: '固有値をすべて求めよ（$\\boldsymbol{\\sigma}$ はパウリ行列）',
        ans: `{sqrt(${a * a + b * b + c * c}), -sqrt(${a * a + b * b + c * c})}`,
        a: Number.isInteger(Math.sqrt(a * a + b * b + c * c)) ? `\\pm${Math.sqrt(a * a + b * b + c * c)}` : `\\pm\\sqrt{${a * a + b * b + c * c}}` }; },
  ],
};
export const TOPICS = [
  { id: 'mol', name: '物質量と濃度', sub: 'モル濃度・希釈・質量パーセント', icon: 'mol' },
  { id: 'ph', name: 'pH', sub: '強酸・弱酸・緩衝液', icon: 'pH' },
  { id: 'gas', name: '気体', sub: '状態方程式・分子の速さ', icon: 'pV' },
  { id: 'kin', name: '反応速度', sub: '半減期・残存率・アレニウス', icon: 'k' },
  { id: 'thermo', name: '熱力学', sub: 'ΔG・平衡定数・起電力', icon: 'ΔG' },
  { id: 'spec', name: '分光', sub: '光子のエネルギー・波数・吸光度', icon: 'hν' },
  { id: 'mat', name: '行列と固有値', sub: '永年行列式・対角化', icon: 'λ' },
  { id: 'diff', name: '微分', sub: '積・商・合成関数', icon: 'd/dx' },
  { id: 'int', name: '積分', sub: '定積分・不定積分', icon: '∫dx' },
  { id: 'mix', name: 'ミックス', sub: 'すべての分野から', icon: '∗' },
];
export function makeProblem(topic) {
  const t = topic === 'mix' ? pick(TOPICS.map(x => x.id).filter(x => x !== 'mix')) : topic;
  for (let tries = 0; tries < 20; tries++) {
    const p = pick(GEN[t])();
    try {
      const spec = parseSpec(p.ans);
      const f = spec.parts[0].fields[0];
      if (checkField(f, { mode: 'plain', text: f.kind === 'expr' ? f.value.src : f.src }).ok !== true) continue;
      return { ...p, topic: t, field: f };
    } catch { /* 作り直す */ }
  }
  throw new Error('問題を作れませんでした');
}

// 「因数分解せよ」は積の形、「展開せよ」は和の形で答えているか
function formOK(text, form) {
  if (!form) return true;
  let ast;
  try { ast = parse(text.replace(/^[^=]*=(?!=)/, '')); } catch { return true; }
  while (ast.t === 'neg') ast = ast.a;
  if (form === 'factor') return ast.t === 'bin' && (ast.op === '*' || ast.op === '^');
  if (form === 'expand') {
    const noProd = (a) => a.t === 'num' || a.t === 'var' || (a.t === 'bin' && a.op === '^' && a.a.t === 'var') || (a.t === 'neg' && noProd(a.a)) ||
      (a.t === 'bin' && a.op === '*' && (a.a.t === 'num' || a.a.t === 'var' || a.a.t === 'bin' && a.a.op === '^') && (a.b.t === 'var' || a.b.t === 'bin' && a.b.op === '^' && a.b.a.t === 'var' || a.b.t === 'num'));
    const terms = (a) => a.t === 'bin' && (a.op === '+' || a.op === '-') ? [...terms(a.a), ...terms(a.b)] : [a];
    return terms(ast).every(noProd);
  }
  return true;
}

// ---------------------------------------------------------------- 画面
const KEYS = ['^', '(', ')', '/', '√', 'π', 'e', 'sin', 'cos', 'log', 'x', 'a', 'r', '+C', '{', '}', ','];

export function renderDrillHome(view, ctx) {
  const st = ctx.state.drill || (ctx.state.drill = { size: 10, best: {} });
  view.innerHTML = `
    <div class="fade-in">
      <div class="kicker">計算トレーニング</div>
      <h1>計算</h1>
      <p class="sub">化学でくり返し使う計算を、その場で作る問題で反復します。数値の答えは有効数字3桁（2%以内で正解）。</p>
      <div class="toolbar"><span class="muted">1セット</span>
        <select id="dsize">${[5, 10, 20].map(n => `<option value="${n}" ${n === st.size ? 'selected' : ''}>${n}問</option>`).join('')}</select></div>
      <div class="drill-grid">${TOPICS.map(t => {
        const b = st.best[t.id];
        return `<button class="drill-card" data-t="${t.id}">
          <span class="dicon">${t.icon}</span>
          <b>${t.name}</b><span>${t.sub}</span>
          <small>${b ? `ベスト ${b.ok}/${b.n}・${fmtTime(b.ms)}` : 'まだ記録なし'}</small>
        </button>`;
      }).join('')}</div>
    </div>`;
  view.querySelector('#dsize').addEventListener('change', (e) => { st.size = +e.target.value; ctx.save(); });
  view.querySelectorAll('.drill-card').forEach(b => b.addEventListener('click', () => runDrill(view, ctx, b.dataset.t)));
}

function fmtTime(ms) { const s = Math.round(ms / 1000); return `${Math.floor(s / 60)}分${String(s % 60).padStart(2, '0')}秒`; }

function runDrill(view, ctx, topic) {
  const st = ctx.state.drill;
  const n = st.size || 10;
  const probs = [];
  for (let i = 0; i < n; i++) probs.push(makeProblem(topic));
  const res = [];
  const t0 = Date.now();
  let i = 0;
  ctx.setImmersive(true);
  const T = TOPICS.find(t => t.id === topic);

  function show() {
    const p = probs[i];
    view.innerHTML = `
      <div class="fade-in drill">
        <div class="player-top"><button class="icon-btn" id="dquit" aria-label="やめる">×</button>
          <div class="progress"><div style="width:${Math.round(i / n * 100)}%"></div></div>
          <span class="count">${i + 1} / ${n}</span></div>
        <div class="kicker">${T.name}</div>
        <div class="dq"><div class="dask">${p.ask.replace(/\$([^$]+)\$/g, (_, m) => `<span class="m">$${m}$</span>`)}</div><div class="dexpr" id="dexpr"></div></div>
        <div class="answer-row"><input class="answer-input" id="dans" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="${p.form === 'factor' ? '例：(x+1)(2x-3)' : p.form === 'expand' ? '例：x^3+2x^2-x+5' : '答えを入力'}"></div>
        <div class="preview" id="dpv"></div>
        <div class="keypad" id="dkp">${KEYS.map(k => `<button type="button" data-k="${k}">${k}</button>`).join('')}</div>
        <div class="btn-row"><button class="btn primary" id="dgo">判定</button></div>
        <div id="dfb"></div>
      </div>`;
    ctx.tex(view.querySelector('#dexpr'), p.q, true);
    ctx.math(view.querySelector('.dask'));
    const inp = view.querySelector('#dans'), pv = view.querySelector('#dpv');
    inp.focus({ preventScroll: true });
    inp.addEventListener('input', () => {
      const v = inp.value.trim();
      if (!v) { pv.textContent = ''; return; }
      try { ctx.tex(pv, toTeX(parse(v.replace(/^[^=]*=(?!=)/, '')))); pv.className = 'preview'; } catch { pv.textContent = '…'; pv.className = 'preview err'; }
    });
    inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); view.querySelector('#dgo')?.click(); } });
    view.querySelectorAll('#dkp button').forEach(b => {
      b.addEventListener('mousedown', (e) => e.preventDefault());
      b.addEventListener('click', () => {
        const k = b.dataset.k, ins = { sin: 'sin(', cos: 'cos(', log: 'log(', '√': 'sqrt(' }[k] ?? k;
        const s = inp.selectionStart ?? inp.value.length, e2 = inp.selectionEnd ?? s;
        inp.value = inp.value.slice(0, s) + ins + inp.value.slice(e2);
        inp.focus(); inp.setSelectionRange(s + ins.length, s + ins.length);
        inp.dispatchEvent(new Event('input'));
      });
    });
    view.querySelector('#dquit').addEventListener('click', () => { ctx.setImmersive(false); renderDrillHome(view, ctx); });
    view.querySelector('#dgo').addEventListener('click', () => {
      const v = inp.value.trim();
      if (!v) return;
      const r = checkField(p.field, { mode: 'plain', text: v });
      if (r.syntax) { view.querySelector('#dfb').innerHTML = `<div class="inline-err">${ctx.esc(r.error || '書き方を確かめてください')}</div>`; return; }
      let ok = r.ok === true, note = '';
      if (ok && !formOK(v, p.form)) { ok = false; note = p.form === 'factor' ? '値は合っていますが、因数分解した形（積の形）で答えます。' : '値は合っていますが、展開した形（和の形）で答えます。'; }
      res.push(ok);
      ctx.play(ok ? 'correct' : 'wrong');
      inp.readOnly = true;
      view.querySelector('#dgo').remove();
      const fb = view.querySelector('#dfb');
      fb.innerHTML = `<div class="result ${ok ? 'ok' : 'ng'} fade-in"><span class="mark">${ok ? ctx.ICON.ok : ctx.ICON.ng}</span><div>${ok ? '正解' : '違います'}${note ? `<small>${note}</small>` : ''}</div></div>
        ${ok ? '' : `<div class="solution"><div class="title">答</div><div class="dans" id="dkey"></div></div>`}
        <button class="btn primary block" id="dnext" style="margin-top:12px">${i + 1 < n ? '次へ' : '結果を見る'}</button>`;
      if (!ok) ctx.tex(fb.querySelector('#dkey'), p.a, true);
      const next = () => { i++; i < n ? show() : finish(); };
      fb.querySelector('#dnext').addEventListener('click', next);
      if (ok) setTimeout(() => { if (document.body.contains(fb) && fb.querySelector('#dnext')) next(); }, 650);
    });
  }

  function finish() {
    const ms = Date.now() - t0, ok = res.filter(Boolean).length;
    const prev = st.best[topic];
    const better = !prev || ok / n > prev.ok / prev.n || (ok / n === prev.ok / prev.n && ms < prev.ms);
    if (better) st.best[topic] = { ok, n, ms, at: Date.now() };
    ctx.save();
    ctx.play('finish');
    view.innerHTML = `
      <div class="fade-in">
        <div class="kicker">${T.name}</div>
        <h1>${ok} / ${n} 正解</h1>
        <div class="stat-row">
          <div class="stat"><b>${Math.round(ok / n * 100)}%</b><span>正答率</span></div>
          <div class="stat"><b>${fmtTime(ms)}</b><span>かかった時間</span></div>
          <div class="stat"><b>${Math.round(ms / n / 1000)}秒</b><span>1問あたり</span></div>
        </div>
        ${better ? '<p class="sub">自己ベストを更新しました。</p>' : ''}
        <div class="btn-row"><button class="btn" id="dagain">もう一度</button><button class="btn primary" id="dhome">計算トップへ</button></div>
      </div>`;
    ctx.setImmersive(false);
    const pick = (a) => a[Math.floor(Math.random() * a.length)];
    ctx.birdSay(pick(ok === n
      ? ['全問正解！ 計算が安定してきました。', 'パーフェクト！ 手が覚えてきましたね。', '全問正解です。次は時間を少し縮めてみよう。']
      : ok >= n * 0.7
        ? ['いい調子です。間違えた形を、次はゆっくり確かめよう。', 'あと少しで全問正解！ 間違えた1問を見直そう。', 'だいぶ安定してきました。ミスの形をメモしておくと減らせます。']
        : ['計算はまず正確さから。符号と係数を1つずつ確認しよう。', '焦らなくて大丈夫。途中式を1行ずつ書くとミスが減ります。', 'ゆっくりでいいので、まずは全部合わせることを目指そう。']), { sound: false });
    view.querySelector('#dagain').addEventListener('click', () => runDrill(view, ctx, topic));
    view.querySelector('#dhome').addEventListener('click', () => renderDrillHome(view, ctx));
  }
  show();
}
