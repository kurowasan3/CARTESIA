// 化学式・化学反応式・構造式（SMILES）の読み取りと照合
//
//   化学式   … 元素ごとの原子の数と電荷が同じなら正解（書く順番は問わない）。
//              Fe2(SO4)3、[Fe(CN)6]^4-、SO4^2-、NH4+、CuSO4·5H2O、H_2O、Fe^{3+} など
//   反応式   … 左辺・右辺の物質（化学式として同じもの）と係数が同じなら正解（物質を書く順番は問わない）。
//              2H2 + O2 -> 2H2O、Cu^2+ + 2e- -> Cu、N2 + 3H2 <=> 2NH3（(aq) (s) (l) (g) は無視）
//   構造式   … SMILES。原子のつながり方（各原子の元素・結合している H の数）と全体の電荷が同じなら正解。
//              結合の次数の書き方（ケクレ構造と芳香族の小文字・共鳴構造の電荷の置き方）と立体（@ / \）は問わない。
//              同位体の指定（[13C]・[2H]）は区別する（標識した位置がちがえば別の構造）。

const ELEMENTS = ('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr '
  + 'Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir '
  + 'Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og D').split(' ');
const ELSET = new Set(ELEMENTS);
// 元素の並び（ヒル方式：C，H，そのほかはアルファベット順。C が無ければすべてアルファベット順）
function hillOrder(counts) {
  const ks = Object.keys(counts).filter(k => counts[k]);
  const hasC = ks.includes('C');
  return ks.sort((a, b) => {
    if (hasC) {
      if (a === 'C') return -1; if (b === 'C') return 1;
      if (a === 'H') return -1; if (b === 'H') return 1;
    }
    return a < b ? -1 : a > b ? 1 : 0;
  });
}

// ---------------------------------------------------------------- 化学式
const SUP = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁺': '+', '⁻': '-' };
const SUB = { '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9' };

function normText(s) {
  let t = String(s).trim().replace(/\\mathrm\{([^{}]*)\}/g, '$1').replace(/\\ce\{([\s\S]*)\}/, '$1').replace(/\$/g, '');
  // 上付き（⁺²）→ ^2+ 、下付き（₂）→ 2
  t = t.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+/g, m => '^' + [...m].map(c => SUP[c]).join('')).replace(/[₀-₉]/g, c => SUB[c]);
  return t.replace(/[−–—]/g, '-').replace(/＋/g, '+').replace(/（/g, '(').replace(/）/g, ')').replace(/\\cdot|・|∙|⋅|\*/g, '·').replace(/\\,|\\ /g, ' ');
}

// 電荷の部分を読む：'^2+' '^{2-}' '^+' '+' '-' '++' ' 2-'（空白のあと）
function splitCharge(t) {
  let m = t.match(/\^\{?\s*(\d*)\s*([+-]+)\s*\}?$/) || t.match(/\^\{?\s*([+-])\s*(\d+)\s*\}?$/);
  if (m) {
    const [num, sign] = /\d/.test(m[1]) || m[1] === '' ? [m[1], m[2]] : [m[2], m[1]];
    const n = num ? +num * (sign.length === 1 ? 1 : NaN) : sign.length;
    return { body: t.slice(0, m.index), charge: (sign[0] === '+' ? 1 : -1) * n };
  }
  m = t.match(/^([A-Z][a-z]?)(\d+)([+-])$/);   // 単原子イオン「Fe3+」「S2-」は数字を電荷として読む（O2- は酸化物イオン O^2-）
  if (m && ELSET.has(m[1])) return { body: m[1], charge: (m[3] === '+' ? 1 : -1) * +m[2] };
  m = t.match(/\s+(\d+)([+-])$/);   // 「SO4 2-」
  if (m) return { body: t.slice(0, m.index), charge: (m[2] === '+' ? 1 : -1) * +m[1] };
  m = t.match(/([+-]+)$/);           // 「NH4+」「Cl-」「Fe+++」（数字の電荷は ^ を付ける）
  if (m && t.length > m[1].length) return { body: t.slice(0, m.index), charge: (m[1][0] === '+' ? 1 : -1) * m[1].length * (new Set(m[1]).size === 1 ? 1 : NaN) };
  return { body: t, charge: 0 };
}

function addTo(a, b, k = 1) { for (const [e, n] of Object.entries(b)) a[e] = (a[e] || 0) + n * k; return a; }

// 括弧つきの組成式を読む（電荷・水和水を除いた部分）
function parseGroups(src) {
  let i = 0;
  const s = src.replace(/[_{}\s]/g, '');
  function num() { const m = s.slice(i).match(/^\d+/); if (!m) return 1; i += m[0].length; return +m[0]; }
  function seq(close) {
    const out = {};
    while (i < s.length) {
      const c = s[i];
      if (c === '(' || c === '[') {
        i++;
        const inner = seq(c === '(' ? ')' : ']');
        if (s[i] !== (c === '(' ? ')' : ']')) throw new Error('括弧が閉じていません');
        i++;
        addTo(out, inner, num());
      } else if (c === ')' || c === ']') {
        if (!close) throw new Error('括弧の対応がおかしいです');
        return out;
      } else if (/[A-Z]/.test(c)) {
        const two = s.slice(i, i + 2);
        let sym = /^[A-Z][a-z]$/.test(two) && ELSET.has(two) ? two : c;
        if (!ELSET.has(sym)) throw new Error(`元素記号「${/^[A-Z][a-z]$/.test(two) ? two : c}」がありません`);
        i += sym.length;
        addTo(out, { [sym]: 1 }, num());
      } else if (/[a-z]/.test(c)) {
        throw new Error(`元素記号は大文字で始めます（「${s.slice(Math.max(0, i - 1), i + 1)}」）`);
      } else throw new Error(`読めない文字「${c}」があります`);
    }
    if (close) throw new Error('括弧が閉じていません');
    return out;
  }
  const r = seq(null);
  return r;
}

// 化学式 → { counts: {元素: 数}, charge }
export function parseFormula(text) {
  let t = normText(text).replace(/\((aq|s|l|g|sol|cr)\)$/, '').trim();
  if (!t) throw new Error('化学式が空です');
  if (/^e\^?\{?-\}?$|^e⁻$/.test(t)) return { counts: {}, charge: -1, electron: true };
  const { body, charge } = splitCharge(t);
  if (!Number.isFinite(charge)) throw new Error('電荷の書き方がおかしいです（例：SO4^2-、Fe^3+、NH4+）');
  const counts = {};
  for (const part of body.split('·')) {
    const m = part.trim().match(/^(\d+)(?=[A-Z(\[])/);
    const k = m ? +m[1] : 1;
    const rest = m ? part.trim().slice(m[0].length) : part.trim();
    if (!rest) throw new Error('化学式が途中で切れています');
    addTo(counts, parseGroups(rest), k);
  }
  if (!Object.keys(counts).length) throw new Error('元素が見つかりません');
  return { counts, charge };
}
export function sameFormula(a, b) {
  const ks = new Set([...Object.keys(a.counts), ...Object.keys(b.counts)]);
  return a.charge === b.charge && [...ks].every(k => (a.counts[k] || 0) === (b.counts[k] || 0));
}
export function formulaKey(f) {
  return hillOrder(f.counts).map(e => e + (f.counts[e] === 1 ? '' : f.counts[e])).join('') + (f.charge ? `^${Math.abs(f.charge)}${f.charge > 0 ? '+' : '-'}` : '');
}
// 書かれたとおりの形を TeX に（Fe2(SO4)3 → \mathrm{Fe_{2}(SO_{4})_{3}}）
export function formulaTeX(text) {
  let t = normText(text).trim();
  let state = '';
  const sm = t.match(/\((aq|s|l|g)\)$/);
  if (sm) { state = `\\,(\\mathrm{${sm[1]}})`; t = t.slice(0, sm.index).trim(); }
  if (/^e\^?\{?-\}?$/.test(t)) return '\\mathrm{e^{-}}';
  const { body, charge } = splitCharge(t);
  const parts = body.split('·').map(p => {
    const m = p.trim().match(/^(\d+)(?=[A-Z(\[])/);
    const core = (m ? p.trim().slice(m[0].length) : p.trim()).replace(/[_{}\s]/g, '')
      .replace(/([A-Za-z)\]])(\d+)/g, '$1_{$2}').replace(/\[/g, '\\lbrack ').replace(/\]/g, '\\rbrack ');
    return (m ? m[1] : '') + core;
  });
  const ch = Number.isFinite(charge) && charge ? `^{${Math.abs(charge) === 1 ? '' : Math.abs(charge)}${charge > 0 ? '+' : '-'}}` : '';
  return `\\mathrm{${parts.join('\\cdot ')}${ch}}` + state;
}

// ---------------------------------------------------------------- 化学反応式
const ARROW = /\s*(?:->|→|⟶|⇌|<=>|<->|⇄|⟷|==|=)\s*/;
function splitSpecies(side) {
  // 物質の区切りの「+」：前後に空白があるもの，または直後が数字・大文字・括弧・電子 e で，直前が ^ ではないもの
  const out = []; let last = 0;
  const s = side;
  for (let i = 0; i < s.length; i++) {
    if (s[i] !== '+') continue;
    const prev = s[i - 1] || '', next = s[i + 1] || '';
    const spaced = /\s/.test(prev) && /\s/.test(next);
    const startsSpecies = /[0-9A-Z(\[]/.test(next) || (next === 'e' && /^e\^?\{?-/.test(s.slice(i + 1)));
    if (spaced || (startsSpecies && prev !== '^' && prev !== '{' && i > last)) {
      out.push(s.slice(last, i)); last = i + 1;
    }
  }
  out.push(s.slice(last));
  return out.map(x => x.trim()).filter(Boolean);
}
function parseTerm(t) {
  const m = t.match(/^(\d+(?:\/\d+)?|\d*\.\d+)\s*(?=[A-Z(\[e])/);
  let coef = 1, body = t;
  if (m) {
    coef = m[1].includes('/') ? m[1].split('/').reduce((a, b) => +a / +b) : +m[1];
    body = t.slice(m[0].length);
  }
  if (!(coef > 0)) throw new Error(`係数が読めません：${t}`);
  return { coef, f: parseFormula(body), src: body.trim() };
}
export function parseReaction(text) {
  const t = normText(text);
  const sides = t.split(ARROW);
  if (sides.length !== 2) throw new Error('反応式は「->」（または →、<=>）で左辺と右辺を分けます');
  const [L, R] = sides.map(s => {
    const terms = splitSpecies(s).map(parseTerm);
    if (!terms.length) throw new Error('左辺か右辺が空です');
    return terms;
  });
  return { L, R, reversible: /⇌|<=>|<->|⇄|⟷/.test(t) };
}
// 同じ物質をまとめて {key: 係数}
function sideMap(terms) {
  const m = new Map();
  for (const x of terms) {
    const k = formulaKey(x.f) + (x.f.electron ? 'e' : '');
    m.set(k, (m.get(k) || 0) + x.coef);
  }
  return m;
}
export function sameReaction(u, e) {
  const close = (a, b) => Math.abs(a - b) < 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
  const cmp = (U, E, k) => U.size === E.size && [...E].every(([s, c]) => U.has(s) && close(U.get(s) * k, c));
  const [uL, uR, eL, eR] = [sideMap(u.L), sideMap(u.R), sideMap(e.L), sideMap(e.R)];
  if (cmp(uL, eL, 1) && cmp(uR, eR, 1)) return { ok: true };
  // 物質は合っていて係数が定数倍だけちがう
  const [s0, c0] = [...eL][0];
  if (uL.has(s0)) {
    const k = c0 / uL.get(s0);
    if (cmp(uL, eL, k) && cmp(uR, eR, k)) return { ok: false, error: '係数の比は合っています。係数を最も簡単な整数（問題で指定された形）にしてください' };
  }
  if (cmp(uL, eR, 1) && cmp(uR, eL, 1)) return { ok: false, error: '左辺と右辺が逆です' };
  const same = (A, B) => A.size === B.size && [...B.keys()].every(k => A.has(k));
  if (same(uL, eL) && same(uR, eR)) return { ok: false, error: '物質は合っています。係数を見直してください' };
  return { ok: false };
}
export function reactionTeX(text) {
  const t = normText(text);
  const rev = /⇌|<=>|<->|⇄|⟷/.test(t);
  const sides = t.split(ARROW);
  if (sides.length !== 2) return null;
  return sides.map(s => splitSpecies(s).map(term => {
    const m = term.match(/^(\d+(?:\/\d+)?|\d*\.\d+)\s*(?=[A-Z(\[e])/);
    const c = m ? (m[1].includes('/') ? `\\tfrac{${m[1].split('/')[0]}}{${m[1].split('/')[1]}}` : m[1]) : '';
    return c + formulaTeX(m ? term.slice(m[0].length) : term);
  }).join(' + ')).join(rev ? ' \\rightleftarrows ' : ' \\longrightarrow ');
}

// ---------------------------------------------------------------- 構造式（SMILES）
const ORGANIC = { B: [3], C: [4], N: [3, 5], O: [2], P: [3, 5], S: [2, 4, 6], F: [1], Cl: [1], Br: [1], I: [1] };
const AROM = { b: 'B', c: 'C', n: 'N', o: 'O', p: 'P', s: 'S', se: 'Se', as: 'As' };

export function parseSmiles(text) {
  const s = String(text).trim().replace(/\s+/g, '');
  if (!s) throw new Error('SMILES が空です');
  const atoms = [], bonds = [];
  const stack = [], rings = new Map();
  let prev = null, pend = null, i = 0;
  const BOND = { '-': 1, '=': 2, '#': 3, '$': 4, ':': 1.5, '/': 1, '\\': 1 };
  function addAtom(a) {
    atoms.push({ ...a, nb: [] });
    const k = atoms.length - 1;
    if (prev != null) link(prev, k, pend);
    prev = k; pend = null;
  }
  function link(a, b, sym) {
    if (a === b || bonds.some(x => (x.a === a && x.b === b) || (x.a === b && x.b === a))) throw new Error('同じ原子のあいだに結合が2つあります');
    const order = sym != null ? BOND[sym] : (atoms[a].arom && atoms[b].arom ? 1.5 : 1);
    bonds.push({ a, b, order });
    atoms[a].nb.push(b); atoms[b].nb.push(a);
  }
  while (i < s.length) {
    const c = s[i];
    if (c === '(') { if (prev == null) throw new Error('「(」の前に原子がありません'); stack.push(prev); i++; continue; }
    if (c === ')') { if (!stack.length) throw new Error('「)」が多すぎます'); prev = stack.pop(); pend = null; i++; continue; }
    if (c in BOND) { pend = c; i++; continue; }
    if (c === '.') { prev = null; pend = null; i++; continue; }
    if (/\d|%/.test(c)) {
      let key;
      if (c === '%') { key = s.slice(i + 1, i + 3); if (!/^\d\d$/.test(key)) throw new Error('「%」のあとは2桁の番号'); i += 3; } else { key = c; i++; }
      if (prev == null) throw new Error('環の番号の前に原子がありません');
      if (rings.has(key)) {
        const r = rings.get(key); rings.delete(key);
        link(r.atom, prev, pend != null ? pend : r.bond);
        pend = null;
      } else { rings.set(key, { atom: prev, bond: pend }); pend = null; }
      continue;
    }
    if (c === '[') {
      const j = s.indexOf(']', i);
      if (j < 0) throw new Error('「[」が閉じていません');
      const m = s.slice(i + 1, j).match(/^(\d*)([A-Z][a-z]?|se|as|[bcnops])(@*(?:[A-Z]{2}\d+)?)(H\d*)?([+-]+\d*|[+-]\d+)?(:\d+)?$/);
      if (!m) throw new Error(`[ ] の中が読めません：[${s.slice(i + 1, j)}]`);
      const arom = m[2] in AROM && /^[a-z]/.test(m[2]);
      const el = arom ? AROM[m[2]] : m[2];
      if (!ELSET.has(el)) throw new Error(`元素記号「${el}」がありません`);
      let ch = 0;
      if (m[5]) { const sign = m[5][0] === '+' ? 1 : -1; const d = m[5].match(/\d+/); ch = sign * (d ? +d[0] : m[5].length); }
      addAtom({ el, arom, bracket: true, iso: m[1] ? +m[1] : 0, h: m[4] ? (m[4].length > 1 ? +m[4].slice(1) : 1) : 0, charge: ch });
      i = j + 1; continue;
    }
    const two = s.slice(i, i + 2);
    if (two === 'Cl' || two === 'Br') { addAtom({ el: two, arom: false, bracket: false, charge: 0 }); i += 2; continue; }
    if (c in ORGANIC) { addAtom({ el: c, arom: false, bracket: false, charge: 0 }); i++; continue; }
    if (c in AROM) { addAtom({ el: AROM[c], arom: true, bracket: false, charge: 0 }); i++; continue; }
    if (c === '*') throw new Error('「*」（任意の原子）は使えません');
    throw new Error(`SMILES に読めない文字「${c}」があります（元素記号以外は [ ] で囲みます：[Na+]、[Fe]）`);
  }
  if (stack.length) throw new Error('「(」が閉じていません');
  if (rings.size) throw new Error(`環の番号 ${[...rings.keys()].join(',')} が閉じていません`);
  // 暗黙の水素（[ ] の外の原子）
  for (const [k, a] of atoms.entries()) {
    if (a.bracket) continue;
    let sum = 0;
    for (const b of bonds) if (b.a === k || b.b === k) sum += b.order === 1.5 ? 1 : b.order;
    if (a.arom) sum += 1;
    const v = ORGANIC[a.el].find(x => x >= sum);
    a.h = v == null ? 0 : v - sum;
  }
  // [H] の原子は、となりの原子の H にまとめる（H2 のような H だけの分子と、同位体を指定した [2H] などはそのまま）
  const drop = new Set();
  for (const [k, a] of atoms.entries()) {
    if (a.el === 'H' && a.nb.length === 1 && atoms[a.nb[0]].el !== 'H' && !a.charge && !(a.iso > 1)) { atoms[a.nb[0]].h += 1 + a.h; drop.add(k); }
  }
  const idx = new Map(); const out = [];
  atoms.forEach((a, k) => { if (!drop.has(k)) { idx.set(k, out.length); out.push(a); } });
  const adj = out.map(() => new Set());
  for (const b of bonds) if (idx.has(b.a) && idx.has(b.b)) { adj[idx.get(b.a)].add(idx.get(b.b)); adj[idx.get(b.b)].add(idx.get(b.a)); }
  const counts = {}; let charge = 0;
  for (const a of out) { counts[a.el] = (counts[a.el] || 0) + 1; if (a.h) counts.H = (counts.H || 0) + a.h; charge += a.charge; }
  return { atoms: out.map(a => ({ el: a.el, h: a.h, charge: a.charge, iso: a.iso || 0 })), adj, formula: { counts, charge } };
}

// 原子のつながり（元素と H の数で色を付けたグラフ）が同じか
export function sameStructure(u, e) {
  if (!sameFormula(u.formula, e.formula)) return false;
  const n = u.atoms.length;
  if (n !== e.atoms.length) return false;
  const refine = (g) => {
    let col = g.atoms.map(a => `${a.iso || ''}${a.el}${a.h}`);
    let classes = new Set(col).size;
    for (let it = 0; it <= g.atoms.length; it++) {
      const next = col.map((c, k) => c + '|' + [...g.adj[k]].map(j => col[j]).sort().join(','));
      const ids = new Map(); [...new Set(next)].sort().forEach((x, j) => ids.set(x, 'c' + j));
      col = next.map(x => ids.get(x));
      // 色の分け方が細かくならなくなったら終わり
      const c2 = new Set(col).size;
      if (c2 === classes) break;
      classes = c2;
    }
    return col;
  };
  // 2つのグラフで同じ名前の色になるよう、両方まとめて精密化する
  const both = { atoms: [...u.atoms, ...e.atoms], adj: [...u.adj, ...e.adj.map(s => new Set([...s].map(j => j + n)))] };
  const col = refine(both);
  const cu = col.slice(0, n), ce = col.slice(n);
  if ([...cu].sort().join(';') !== [...ce].sort().join(';')) return false;
  // 同じ色の原子どうしで対応をさがす（バックトラック）
  const map = new Array(n).fill(-1), used = new Array(n).fill(false);
  const order = [...Array(n).keys()].sort((a, b) => cu.filter(c => c === cu[a]).length - cu.filter(c => c === cu[b]).length);
  function go(t) {
    if (t === n) return true;
    const a = order[t];
    for (let b = 0; b < n; b++) {
      if (used[b] || ce[b] !== cu[a]) continue;
      let ok = true;
      for (let s = 0; s < t && ok; s++) {
        const x = order[s];
        if (u.adj[a].has(x) !== e.adj[b].has(map[x])) ok = false;
      }
      if (!ok) continue;
      map[a] = b; used[b] = true;
      if (go(t + 1)) return true;
      map[a] = -1; used[b] = false;
    }
    return false;
  }
  return go(0);
}
export function smilesFormulaTeX(sm) {
  const f = parseSmiles(sm).formula;
  const ch = f.charge ? `^{${Math.abs(f.charge) === 1 ? '' : Math.abs(f.charge)}${f.charge > 0 ? '+' : '-'}}` : '';
  return `\\mathrm{${hillOrder(f.counts).map(e => e + (f.counts[e] === 1 ? '' : `_{${f.counts[e]}}`)).join('')}${ch}}`;
}
