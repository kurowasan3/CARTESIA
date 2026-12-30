// 選択式の選択肢を作る：入力用の答え（grading.spec）の各欄に、まちがいの選択肢を3つ足す
//   node tools/make_choices.mjs [content フォルダ]        … content/choices.json を作り直す
//   node tools/make_choices.mjs [content] --check          … 書き出さずに、今の choices.json と同じか調べる
//
// 作り方（AI ではなく決まった手順なので、何度実行しても同じ結果）：
//   数だけの答えは、その量で起こりやすい間違い（2倍・半分・桁・1−x・符号など。scalarRule）から選ぶ。
//   正解に近すぎる値（1000 に対する 999）・範囲の外の値・細かすぎる桁は作らない。正解の大小の順位も偏らせない（scalarPick）。
//   式の答えの多くは、手で書いた誤答（tools/choice_hand.json）を使う。答えを直したら、そこも直す（正解が合わない分は使われず、テストが知らせる）。
//   ほかの式・組・比・分数は、書き方（例 2sqrt(3)/3）の数字を1つ変える・符号を変える・不等号の等号を付け外しする などで候補を作り、
//   1. アプリの採点（answer.js の checkField）で「不正解」になること
//   2. 候補どうし・正解と、表示も値も重ならないこと
//   3. √4 や 2/4 のような、見ただけで不自然とわかる形でないこと
//   を確かめて、残ったものから3つ選ぶ。2つしか作れない欄は選択肢3つ、1つ以下の欄は選択肢なし（その欄は入力式）。
// choices.json：{ 問題ID: { spec: 入力用の答え, f: [ [正解のTeX, 誤答のTeX, …] | null, …（欄の順） ] } }
// 入力用の答えが変わった問題は spec が合わなくなるので、build_app_data.py は使わない（ここを実行し直す）。
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { parseSpec, checkField, fieldTeX, fieldToText } from '../js/answer.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2).filter(a => !a.startsWith('--'));
const content = path.resolve(args[0] || path.join(ROOT, 'content'));
const CHECK = process.argv.includes('--check');

// ---- 決まった乱数（問題ID と欄の番号から）
function seedOf(s) { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed) { let x = seed || 1; return () => { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; return x / 4294967296; }; }

// ---- 候補づくり（書式の文字列のまま変える）
const NUM = /\d+(\.\d+)?/g;
const trim = (x, d) => +x.toFixed(d);
// 数だけの答え（多数）は下の scalarPick。ここは式・組・比・分数の中の数を1か所変える
function numberTweaks(s, label = '', kind = '') {
  const out = [];
  for (const m of s.matchAll(NUM)) {
    const before = s.slice(0, m.index), after = s.slice(m.index + m[0].length);
    if (/[.\d]$/.test(before) || /^[.\d]/.test(after)) continue;
    if (/_\{?$/.test(before)) continue;                              // k_1 の添え字は変えない（k_2+k_2 のような式になる）
    const v = Number(m[0]), d = (m[0].split('.')[1] || '').length;
    let alts;
    if (v === 0 && /^set/.test(kind)) continue;
    if (/sqrt\($/.test(before)) alts = [v + 1, v - 1, v + 3, v * 3];
    else if (kind === 'tuple') alts = [v + 1, v - 1, ...(v > 3 ? [v + 2, v - 2] : [])];
    else if (/\^\(?-?$/.test(before)) alts = [v + 1, v - 1];               // 指数
    else if (/^m\/z/.test(label)) alts = [v + 14, v - 14, v + 15, v - 15];   // 質量スペクトル：CH2・CH3 の違い
    else if (d) alts = [v * 2, v / 2, v * 1.5].map(x => trim(x, d));
    else if (v > 12) alts = [v * 2, v / 2, v * 1.5].filter(Number.isInteger);
    else alts = [v + 1, v - 1, v * 2, v / 2].filter(Number.isInteger);
    for (const w of alts) {
      if (!(w > 0 || (w === 0 && kind === 'tuple')) || w === v) continue;
      let t = before + String(w) + after;
      // 係数の 1 は書かない（1sqrt(3) → sqrt(3)）
      if (w === 1 && /^[a-zA-Zα-ωπ(√]/.test(after) && !/[\^_]$/.test(before)) t = before + after;
      out.push(t);
    }
  }
  return out;
}
// 添え字の 1 と 2 をまるごと入れ替える（k_1/k_2 → k_2/k_1）
function swapTweaks(s) {
  const t = s.replace(/_([12])(?!\d)/g, (_, a) => '_' + (3 - a));
  return /_1(?!\d)/.test(s) && /_2(?!\d)/.test(s) && t !== s ? [t] : [];
}
// 組・比：並べ替えの答え（1〜n を1回ずつ）は順を変える。左右対称の比は対称のまま変える。大きな2つの数は間隔を変える
const dist = (t, v) => { const [a, b] = t.split(':').map(Number); return Math.abs(Math.log((a / b) / (v[0] / v[1]))); };
function listTweaks(f, s) {
  const q = f.kind === 'expr' && s.match(/^(-?)(\d+)\/(\d+)$/);
  if (q) {                                                             // 分数：分子の1つ違い・2倍・半分・逆数。約分した形で書く
    const a = +q[2], b = +q[3], out = [];
    for (const [x, y] of [[a + 1, b], [a - 1, b], [a + 2, b], [a - 2, b], [2 * a, b], [a, 2 * b], [b, a], [a, b + 1], [b - a, b]]) {
      if (x <= 0) continue;
      const g = gcd(x, y);
      if (y / g > 1) out.push(`${q[1]}${x / g}/${y / g}`);
    }
    if (q[1]) out.push(s.slice(1));
    return out;
  }
  const paren = f.kind === 'tuple' ? s.match(/^\((.*)\)$/) : null;
  const xs = (paren ? paren[1].split(',') : f.kind === 'ratio' ? s.split(':') : []).map(x => x.trim());
  if (!xs.length || xs.some(x => !/^-?\d+$/.test(x))) return null;
  const v = xs.map(Number), n = v.length, w = (a) => (paren ? `(${a.join(', ')})` : a.join(':'));
  if (f.kind === 'ratio' && n === 2) return ['1:1', '2:1', '1:2', '3:1', '1:3', '3:2', '2:3'].filter(x => x !== s).sort((a, b) => dist(a, v) - dist(b, v)).slice(0, 5);
  const swap = (i, j) => { const a = [...v]; [a[i], a[j]] = [a[j], a[i]]; return a; };
  if (n >= 3 && [...v].sort((a, b) => a - b).every((x, i) => x === i + 1)) {
    const out = [[...v].reverse()];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) out.push(swap(i, j));
    return out.map(w);
  }
  if (f.kind === 'ratio' && n >= 3 && v.every((x, i) => x === v[n - 1 - i])) {
    const out = [Array(n).fill(1)];
    for (const k of [2, 3, 4, 6]) out.push(v.map((x, i) => (i === 0 || i === n - 1 ? x : k)));
    return out.map(w);
  }
  if (n === 2 && v.every(x => x >= 1000)) {
    const c = (v[0] + v[1]) / 2, h = (v[1] - v[0]) / 2;
    return [swap(0, 1), [c - 2 * h, c + 2 * h], [c - h / 2, c + h / 2], [v[0], c + 2 * h]].map(a => w(a.map(Math.round)));
  }
  return null;
}

// ---- 数だけの答え：その量で実際に起こりやすい間違い（2倍・半分・桁・自然対数と常用対数・1−x・符号）から作る。
// 正解とほとんど同じ値（1000 に対する 999）、量としてありえない値（1を超える割合・100 % を超える百分率）、桁の細かさの違う値は作らない。
const SCALAR = /^-?\d+(\.\d+)?(e[+-]?\d+)?$/;
const sigOf = (src) => {
  const m = src.replace(/^-/, '').split('e')[0], dec = m.includes('.');
  const d = m.replace('.', '').replace(/^0+/, '');
  return Math.max(2, (dec ? d : d.replace(/0+$/, '')).length);
};
function scalarRule(label, src) {
  const v = Number(src), a = Math.abs(v), L = label || '', unit = (L.match(/\[([^\]]*)\]\s*$/) || [])[1] || '';
  const int = /^-?\d+$/.test(src), sig = sigOf(src);
  const round = (x) => (int ? Math.round(+x.toPrecision(Math.max(sig, 2))) : +x.toPrecision(sig));
  const mul = (ks) => (x) => ks.map(k => round(x * k));
  const add = (ks, d) => (x) => ks.map(k => trim(x + k, d));
  const ratioSep = (r) => (x, y) => (Math.sign(x) !== Math.sign(y) ? true : Math.max(Math.abs(x), Math.abs(y)) >= r * Math.min(Math.abs(x), Math.abs(y)));
  const dec = (src.split('e')[0].split('.')[1] || '').length;
  if (/^(pH|pI|pK_?a|pCa|ln )/.test(L)) {
    const p = /^(pH|pI|pK_?a|pCa)/.test(L);
    return { first: (x) => [...add((p ? [0.3, -0.3, 0.5, -0.5, 1, -1, 2, -2] : [1, -1, 2, -2, 2.3, -2.3, 4.6, -4.6]).filter(k => dec || Number.isInteger(k)), dec)(x), ...(p ? [trim(14 - x, dec)] : [])], ok: (x) => !p || (x > 0 && x <= 14), sep: (x, y) => Math.abs(x - y) >= 0.25, span: 0 };
  }
  if (/^m\/z/.test(L)) return { first: add([14, -14, 15, -15, 28, -28], 0), ok: (x) => x > 0, sep: (x, y) => x !== y, span: 0 };
  if (int && a <= 20 && (!unit || a < 10)) {       // 個数・次数・量子数など
    const lo = v < 0 ? -99 : v <= 1 ? 0 : 1;
    return { first: (x) => [x + 1, x - 1, x + 2, x - 2, x * 2, ...(x % 2 ? [] : [x / 2]), ...(v < 0 ? [-x] : [])], ok: (x) => x >= lo && (v < 0 || x <= Math.max(4, 2 * a)), sep: (x, y) => x !== y, span: 0 };
  }
  if (unit === '%' && a <= 100) {
    if (a > 90 && a < 100) return { first: (x) => [2, 0.5, 5, 3, 0.2].map(k => trim(100 - (100 - x) * k, dec)), ok: (x) => x > 0 && x < 100, sep: (x, y) => ratioSep(1.3)(100 - x, 100 - y), span: 0 };
    return { first: (x) => [...mul([2, 0.5, 1.5, 2 / 3, 0.8, 1.25])(x), trim(100 - x, dec)], ok: (x) => x > 0 && x <= 100, sep: ratioSep(1.1), span: 10 };
  }
  if (unit === '°') return { first: (x) => [x * 2, x / 2, 90 - x, 180 - x, x + 15, x - 15].map(y => trim(y, dec)), ok: (x) => x > 0 && x <= 180, sep: (x, y) => Math.abs(x - y) >= 3, span: 0 };
  if ((unit === 'K' && !/^Δ/.test(L) || unit === '°C') && a >= 100) return { first: mul([0.8, 0.9, 1.1, 1.25, 1.5, 2 / 3, 0.5]), ok: (x) => x > 0, sep: ratioSep(1.08), span: 5 };
  if (!unit && v > 0.9 && v < 1 && !/^(A|E|K|q|t|S|g)($|_)/.test(L)) return { first: (x) => [2, 0.5, 5, 10, 3, 20, 50, 100].map(k => trim(1 - (1 - x) * k, dec)), ok: (x) => x > 0 && x < 1, sep: (x, y) => ratioSep(1.3)(1 - x, 1 - y), span: 0 };
  if (!unit && v > 0.05 && v <= 0.9) return { first: (x) => [...mul([2, 0.5, 1.5, 2 / 3, 3, 1 / 3, 0.8, 1.25])(x), trim(1 - x, dec)], ok: (x) => x > 0 && x < 1, sep: ratioSep(1.1), span: 10 };
  const sci = a >= 1e4 || a < 1e-2;
  const signed = v < 0 || /^(Δ[A-Z]|w|W |Q |U )/.test(L) && !/^Δ[λNT]/.test(L);
  const ks = sci ? [10, 0.1, 2, 0.5, 3, 1 / 3, 4, 0.25]
    : unit === 'V' ? [0.8, 1.25, 1.5, 2 / 3, 2, 0.5]
      : [2, 0.5, 1.5, 2 / 3, 3, 1 / 3, 4, 0.25, 0.8, 1.25];
  return { first: (x) => [...mul(ks)(x), ...(signed ? [-x, -round(x / 2), -round(x * 2)] : [])], ok: (x) => x !== 0 && (signed || x > 0), sep: ratioSep(1.2), span: sci ? 1000 : unit === 'V' ? 4 : 8 };
}
// 正解の大きさの順位（小さい方から何番目か）を決まった乱数で選び、「真ん中が正解」のような癖を付けない
function scalarPick(f, base, seed, tryCand) {
  const plus = /^\+/.test(f.value.src), src = String(f.value.src).replace(/^\+/, ''), v = Number(src);
  if (!SCALAR.test(src) || Number(base) !== v) return null;
  const R = scalarRule(f.label, src), r = rng(seed);
  if (plus) { const a = R.first; R.first = (x) => [...a(x), -x]; R.ok = (x) => Math.abs(x) <= Math.max(4, 3 * v); }   // 酸化数・電荷（+1 と書く答え）
  const good = (x) => Number.isFinite(x) && x !== v && R.ok(x) && R.sep(x, v);
  const first = [...new Set(R.first(v))].filter(good);
  const second = [...new Set(first.flatMap(x => R.first(x)))].filter(good);
  const pool = [...new Set([...first, ...second])].map(x => [x, tryCand(String(x))]).filter(x => x[1]);
  const firstOK = pool.filter(x => first.includes(x[0]));
  const start = Math.floor(r() * 4);
  const rand = (xs) => xs[Math.floor(r() * xs.length)];
  for (let turn = 0; turn < 4; turn++) {
    const want = (start + turn) % 4;                                   // 誤答のうち正解より小さいものの数
    for (let t = 0; t < 400 && firstOK.length && pool.length >= 3; t++) {
      const c = [rand(firstOK), rand(pool), rand(pool)], xs = c.map(x => x[0]);
      if (xs.filter(x => x < v).length !== want) continue;
      if (!R.sep(xs[0], xs[1]) || !R.sep(xs[0], xs[2]) || !R.sep(xs[1], xs[2]) || new Set(xs).size < 3) continue;
      const abs = [v, ...xs].map(Math.abs);
      if (R.span && Math.max(...abs) > R.span * Math.min(...abs)) continue;
      if (new Set(c.map(x => x[1].t)).size < 3) continue;
      return c.map(x => x[1]);
    }
  }
  return null;
}
function signTweaks(s) {
  const out = [];
  // 先頭の符号
  // （数だけの答え・単位つきの答えは、符号を変えると見ただけで違うとわかるので変えない）
  const numeric = /^[\d.\/\s]+$/.test(s) || /[^\x00-\x7Fπα-ω√]$/.test(s);
  if (/^-/.test(s)) out.push(s.slice(1));
  else if (!numeric && /^[^<>=≦≧,{(]+$/.test(s) && !/[+]|(?<!^)-/.test(s)) out.push('-' + s);
  // かっこの外の + と - を入れ替える（1か所ずつ）
  // （直前が数・文字・閉じかっこのときだけ＝2項の演算。x^-1 や (-3 のような単項の符号は変えない）
  for (let i = 1; i < s.length; i++) {
    const c = s[i];
    if ((c === '+' || c === '-') && /[\w)πα-ω]/.test(s[i - 1])) {
      out.push(s.slice(0, i) + (c === '+' ? '-' : '+') + s.slice(i + 1));
    }
  }
  return out;
}
function constTweaks(s) {
  const out = [];
  if (/π/.test(s)) { out.push(s.replace(/(?<![\d.])π/, '2π')); out.push(s.replace(/(\d*)π\/(\d+)/, (m, a, b) => `${a}π/${+b * 2}`)); }
  if (/log\(/.test(s)) out.push(s.replace(/log\(([^()]*)\)/, 'log($1)/2'));
  return out;
}
function rangeTweaks(s) {
  const out = [];
  // 等号の付け外し（1か所ずつ）
  const re = /<=|>=|≦|≧|<|>/g;
  for (const m of s.matchAll(re)) {
    const swap = { '<=': '<', '>=': '>', '≦': '<', '≧': '>', '<': '<=', '>': '>=' }[m[0]];
    out.push(s.slice(0, m.index) + swap + s.slice(m.index + m[0].length));
  }
  // a<x<b ⇔ x<a または b<x（範囲の内と外）
  const m = s.match(/^\s*([^<>=]+?)\s*(<=?)\s*([A-Za-zα-ω])\s*(<=?)\s*([^<>=]+?)\s*$/);
  if (m) {
    const flip = (op) => (op === '<' ? '<=' : '<');
    out.push(`${m[3]}${flip(m[2])}${m[1]} または ${m[5]}${flip(m[4])}${m[3]}`);
  }
  const n = s.match(/^\s*([A-Za-zα-ω])\s*(<=?)\s*([^<>=]+?)\s*または\s*([^<>=]+?)\s*(<=?)\s*([A-Za-zα-ω])\s*$/);
  if (n && n[1] === n[6]) {
    const flip = (op) => (op === '<' ? '<=' : '<');
    out.push(`${n[3]}${flip(n[2])}${n[1]}${flip(n[5])}${n[4]}`);
  }
  return out;
}

// ---- 不自然な形を除く
const HAND = JSON.parse(fs.readFileSync(new URL('./choice_hand.json', import.meta.url), 'utf8'));   // 式の答えの、手で書いた誤答（問題ID#欄 → {a: 正解, w: 誤答3つ}）
function gcd(a, b) { while (b) [a, b] = [b, a % b]; return a; }
function looksOdd(s) {
  if (/^\d+(:\d+)+$/.test(s) && s.split(':').map(Number).reduce(gcd) > 1) return true;                       // 2:2 のような、まだ簡単にできる比
  for (const m of s.matchAll(/(?<![\w.^)])(\d+)[^()\/+\-,:\d.][^()\/+\-,:]*\/\(?(\d+)(?![\d.])/g)) if (gcd(+m[1], +m[2]) > 1) return true;   // 6R/3
  if (/(?<![\w.])(\d+)\/sqrt\(\1\)/.test(s)) return true;                 // 2/√2 のような、まだ簡単にできる形
  for (const m of s.matchAll(/sqrt\((\d+)\)/g)) {
    const v = +m[1]; if (v < 2) return true;
    for (let k = 2; k * k <= v; k++) if (v % (k * k) === 0) return true;   // √4, √8 のような、まだ簡単にできる形
  }
  for (const m of s.matchAll(/(?<![\w.^)])(\d+)\/(\d+)(?![\w.(])/g)) {
    const a = +m[1], b = +m[2];
    if (b === 1 || gcd(a, b) > 1) return true;
  }
  if (/(?<![\d.])0(?=[a-zA-Zα-ωπ(])|\/0(?!\.)|\^1(?!\d)|\^0/.test(s)) return true;
  if (/π\/1(?!\d)|\/1(?![\d.])|log\(1\)|\(1\)\^/.test(s)) return true;
  return false;
}

function emptyRange(g) {
  const c = g.cond;
  if (c.kind !== 'cond' || c.vars.size !== 1) return false;
  const v = [...c.vars][0];
  for (let i = -4000; i <= 4000; i++) {
    const x = i / 40;
    try { if (c.test({ [v]: x })) return false; } catch { return false; }
  }
  return true;
}
function lineFor(f, text) { return (f.label ? `${f.label}：` : '') + text; }
function asInput(g) {
  if (g.kind === 'cases') return { mode: 'cases', rows: g.cases.map(c => ({ cond: c.condSrc, val: c.valSrc })) };
  if (g.kind === 'set') return { mode: 'plain', text: g.items.map(i => i.src).join(', ') };
  if (g.kind === 'expr') return { mode: 'plain', text: g.value.src + (g.value.unit || '') };
  return { mode: 'plain', text: g.src };
}
function reparse(f, text) {
  const sp = parseSpec(lineFor(f, text));
  if (!sp || sp.parts.length !== 1 || sp.parts[0].fields.length !== 1) return null;
  const g = sp.parts[0].fields[0];
  return g.kind === f.kind ? g : null;
}
function same(a, b) { const r = checkField(a, asInput(b)); return r.ok === true; }

function choicesFor(f, seed, key) {
  if (f.kind === 'self' || f.kind === 'formula' || f.kind === 'reaction' || f.kind === 'smiles') return null;   // 化学式・反応式・構造式は数を変えた誤答が化学的に意味をなさないので，選択式にしない（入力で答える）
  const base = fieldToText({ ...f, label: null });
  // 正解も誤答と同じ道筋（文字列 → 読み直し → TeX）で書く。元の書き方のままだと、掛け算の点の有無などで正解だけ見分けられる
  const tidy = (t) => t.replace(/\\cdot (?=[{A-Za-z\\])/g, '');
  const g0 = reparse(f, base);
  let correctTeX = tidy(g0 && same(g0, f) ? fieldTeX(g0) : fieldTeX(f));
  if (f.tol && !correctTeX.startsWith('\\approx')) correctTeX = '\\approx ' + correctTeX;
  let cands = [];
  if (f.kind === 'range') cands = [...rangeTweaks(base), ...numberTweaks(base)];
  else cands = listTweaks(f, base) || [...signTweaks(base), ...swapTweaks(base), ...numberTweaks(base, f.label || '', f.kind), ...constTweaks(base)];
  // 候補の順番を決まった乱数で混ぜる（符号・定数の候補は前寄りに残す）
  const r = rng(seed);
  cands = [...new Set(cands)].map((c, i) => [c, i < 2 ? r() * 0.5 : r()]).sort((a, b) => a[1] - b[1]).map(x => x[0]);
  const picked = [], texs = new Set([correctTeX]);
  function tryCand(c, hand = false) {
    if (c === base || (!hand && looksOdd(c))) return null;
    let g;
    try { g = reparse(f, c); } catch { return null; }
    if (!g) return null;
    if (f.tol) { g.tol = f.tol; }                                         // 比べるときの幅をそろえる（10^-14 のような小さな値どうしが「同じ」にならないように）
    const res = checkField(f, asInput(g));
    if (res.ok !== false || res.syntax || res.error) return null;          // 正解と区別できない・読めないものは使わない
    if (same(g, f)) return null;
    if (g.kind === 'range' && emptyRange(g)) return null;                 // 「5/12<r<5/24」のような、解のない範囲は使わない
    let t;
    try { t = tidy(fieldTeX(g)); } catch { return null; }
    // 近似値（≈）の欄は、誤答にも ≈ を付ける（正解だけに ≈ があると見分けられてしまう）
    if (t && f.tol && !t.startsWith('\\approx')) t = '\\approx ' + t;
    if (!t || texs.has(t)) return null;
    if (picked.some(p => same(p.g, g) || same(g, p.g))) return null;
    return { g, t };
  }
  if (HAND[key] && HAND[key].a === base) {                             // 正解が変わった・別の問題になった欄には使わない
    for (const c of HAND[key].w) {
      const p = tryCand(c, true);
      if (!p) throw new Error(`tools/choice_hand.json の ${key} の誤答「${c}」は使えません（正解と同じ・読めない・ほかの誤答と同じ）`);
      picked.push(p); texs.add(p.t);
    }
    return [correctTeX, ...picked.map(p => p.t)];
  }
  if (f.kind === 'expr') {
    const p = scalarPick(f, base, seed, tryCand);
    if (p) return [correctTeX, ...p.map(x => x.t)];
  }
  // 先頭に − を付けただけの誤答は、ほかに作れないときだけ使う（3R に対する −3R など、見ただけで外せる）
  const weak = (c) => !/^-/.test(base) && c === '-' + base;
  cands = [...cands.filter(c => !weak(c)), ...cands.filter(weak)];
  for (const c of cands) {
    if (picked.length >= 3) break;
    const p = tryCand(c);
    if (p) { picked.push(p); texs.add(p.t); }
  }
  // 3つ目は、選んだ誤答をさらに1か所変えたものを優先する（正解だけが「全員の真ん中」にならないように）
  if (picked.length >= 2 && !listTweaks(f, base)) {
    const r2 = rng(seed ^ 0x9e3779b9);
    const from = picked[Math.floor(r2() * 2)];
    const src = fieldToText({ ...from.g, label: null });
    const more = f.kind === 'range' ? [...rangeTweaks(src), ...numberTweaks(src)] : [...numberTweaks(src, f.label || '', f.kind), ...signTweaks(src)];
    for (const c of more.map(c => [c, r2()]).sort((a, b) => a[1] - b[1]).map(x => x[0])) {
      const p = tryCand(c);
      if (p) { picked.splice(2, 1, p); break; }
    }
  }
  if (picked.length < 2) return null;
  return [correctTeX, ...picked.map(p => p.t)];
}

// ---- 実行
const pdir = path.join(content, 'problems');
const out = {};
let nProb = 0, nField = 0, nChoice = 0, nWithAll = 0;
for (const file of fs.readdirSync(pdir).filter(f => f.endsWith('.json') && f !== 'builtin.json').sort()) {
  for (const p of JSON.parse(fs.readFileSync(path.join(pdir, file), 'utf8'))) {
    const spec = p.grading && p.grading.format === 'lemma-input/1' ? p.grading.spec : null;
    if (!spec) continue;
    let sp;
    try { sp = parseSpec(spec); } catch { continue; }
    const fields = sp.parts.flatMap(x => x.fields);
    const f = fields.map((fl, k) => { if (fl.kind !== 'self') nField++; return choicesFor(fl, seedOf(p.id + '#' + k), p.id + '#' + k); });
    const got = f.filter(Boolean).length;
    if (!got) continue;
    nProb++; nChoice += got;
    if (got === fields.filter(x => x.kind !== 'self').length) nWithAll++;
    out[p.id] = { spec, f };
  }
}
const ids = Object.keys(out).sort();
const text = '{\n' + ids.map(id => JSON.stringify(id) + ':' + JSON.stringify(out[id])).join(',\n') + '\n}\n';
const dest = path.join(content, 'choices.json');
if (CHECK) {
  const same = fs.existsSync(dest) && fs.readFileSync(dest, 'utf8') === text;
  console.log('content/choices.json：', same ? '同じ' : '違いがあります');
  process.exit(same ? 0 : 1);
}
fs.writeFileSync(dest, text);
console.log(`選択肢：${nProb}問（自動採点の欄 ${nField} のうち ${nChoice} 欄、すべての欄に選択肢がある問題 ${nWithAll}問） → ${path.relative(process.cwd(), dest)}`);
