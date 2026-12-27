// 近似値（≈）の許容誤差のテスト（CARTESIA v0.3.1）
//   ・従来の相対誤差（≈x は 2%、≈x (5%) は 5%）の意味が変わっていないこと
//   ・新しい絶対誤差の書式「≈x ±dabs」：|入力−正答| ≦ d なら正解（境界を含む）。d を少しでも超えたら不正解
//     （浮動小数点の丸めで境界の値が不正解にならないこと：8.75−8.72＝0.030000000000001）
//   ・pH 8.72 の欄で 8.55 が不正解になること（課題 A-1 の再現）
import fs from 'fs';
import { parseSpec, checkField, fieldTeX } from '../js/answer.js';
import { makeProblem } from '../js/drill.js';

let passed = 0;
const fail = (...a) => { console.log('FAIL', ...a); process.exitCode = 1; };
const field = (line) => parseSpec(line).parts[0].fields[0];
const T = (line, input, want) => {
  const r = checkField(field(line), { mode: 'plain', text: input });
  if (r.ok === want) passed++; else fail(line, JSON.stringify(input), 'want', want, 'got', JSON.stringify(r));
};
const throws = (line, why) => {
  try { parseSpec(line); fail('読めてしまった（不正な書式）', line, why); } catch { passed++; }
};

// ---- 1. 絶対誤差：必須の境界（正答 8.72、±0.03）
const PH = '(1) pH：≈8.72 ±0.03abs';
T(PH, '8.72', true);
T(PH, '8.74', true);
T(PH, '8.70', true);
T(PH, '8.75', true);      // 上側の境界（ちょうど 0.03。浮動小数点では 0.030000000000001）
T(PH, '8.69', true);      // 下側の境界
T(PH, '8.76', false);     // 境界の外（0.04）
T(PH, '8.68', false);
T(PH, '8.7501', false);   // 境界をわずかに超える
T(PH, '8.6899', false);
T(PH, '8.55', false);     // 監査の再現例（[H+] で 1.48 倍）
T(PH, '8.53', false);
T(PH, '8.749', true);
T(PH, '8.691', true);
T(PH, 'pH=8.73', true);   // 左辺つき（従来どおり外す）
T(PH, '≈8.73', true);
T(PH, '9', false);

// ---- 2. 読み取り
{
  const f = field(PH);
  if (f.kind !== 'expr') fail('kind', f.kind);
  else if (f.tolAbs !== 0.03) fail('tolAbs', f.tolAbs);
  else if (f.value.src !== '8.72') fail('src', f.value.src);
  else if (!f.tol) fail('≈ の印（tol）が無いと正解の表示に ≈ が付かない');
  else passed++;
  if (!fieldTeX(f).startsWith('\\approx')) fail('fieldTeX', fieldTeX(f)); else passed++;
  // 空白の有無・全角の±の前後
  T('(1) ≈8.72±0.03abs', '8.74', true);
  T('(1) ≈ 8.72  ± 0.03 abs', '8.75', true);
  T('(1) ≈ 8.72  ± 0.03 abs', '8.76', false);
  T('(1) 約8.72 ±0.03abs', '8.74', true);
}

// ---- 3. 負の数・0 付近・指数表記
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.041', true);
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.039', true);
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.044', true);    // 境界（負の数）
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.038', true);
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.045', false);
T('(1) E [V]：≈-0.041 ±0.003abs', '-0.037', false);
T('(1) E [V]：≈-0.041 ±0.003abs', '0.041', false);   // 符号の誤り
T('(1) ≈0 ±0.01abs', '0', true);
T('(1) ≈0 ±0.01abs', '0.005', true);
T('(1) ≈0 ±0.01abs', '-0.009', true);
T('(1) ≈0 ±0.01abs', '0.02', false);
T('(1) ≈0 ±0.01abs', '0.01', true);      // 0 の境界
T('(1) ≈0 ±0.01abs', '-0.01', true);
T('(1) ≈0 ±0.01abs', '0.0101', false);
T('(1) ≈0.002 ±0.001abs', '0.0015', true);
T('(1) ≈0.002 ±0.001abs', '0.0035', false);
T('(1) ≈1.0e-3 ±2e-4abs', '1.1e-3', true);
T('(1) ≈1.0e-3 ±2e-4abs', '1.3×10^(-3)', false);
T('(1) ≈1.0e-3 ±2e-4abs', '1.2e-3', true);   // 指数表記の境界
T('(1) ≈1.0e-3 ±2e-4abs', '8e-4', true);
T('(1) ≈1.0e-3 ±2e-4abs', '1.21e-3', false);
T('(1) ≈1.0e-3 ±2e-4abs', '0.00085', true);
T('(1) ≈-89.0 ±0.5abs', '-89.4', true);
T('(1) ≈-89.0 ±0.5abs', '-89.6', false);
T('(1) ≈-89.0 ±0.5abs', '-89.5', true);
T('(1) ≈-89.0 ±0.5abs', '-88.5', true);

// ---- 4. 従来の相対誤差（後方互換：意味を変えない）
T('(1) ≈8.72', '8.55', true);     // 2%：従来どおり（絶対誤差を指定しない欄の挙動は変えない）
T('(1) ≈8.72', '8.53', false);
T('(1) ≈100', '101.9', true);
T('(1) ≈100', '102.1', false);
T('(1) ≈100 (5%)', '104.9', true);
T('(1) ≈100 (5%)', '105.5', false);   // 従来の相対誤差は大きいほうの値に対する割合（105.1 は 5.255 以内で正解のまま）
T('(1) ≈-0.041 (3%)', '-0.0418', true);
T('(1) ≈-0.041 (3%)', '-0.0425', false);
T('(1) 2.5', '2.5', true);         // ≈ の無い欄は厳密
T('(1) 2.5', '2.51', false);
{
  const f = field('(1) ≈100 (5%)');
  if (f.tol !== 0.05 || 'tolAbs' in f) fail('相対誤差の欄に tolAbs が付いた', JSON.stringify(f)); else passed++;
}
// 組・集合でも同じ許容誤差が使われる（従来の相対誤差の挙動と同じ仕組み）
T('(1) ≈(1.00, 2.00) ±0.05abs', '(1.04, 1.96)', true);
T('(1) ≈(1.00, 2.00) ±0.05abs', '(1.06, 2.00)', false);

// ---- 5. 不正な書式（読み込みで止める。黙って厳密な採点や相対誤差に落とさない）
throws('(1) ≈8.72 ±abs', '数が無い');
throws('(1) ≈8.72 ±-0.03abs', '負の許容誤差');
throws('(1) ≈8.72 ±0abs', '0 の許容誤差');
throws('(1) ≈8.72 ±0.03abs (5%)', '相対と絶対の両方');
throws('(1) ≈8.72 (5%) ±0.03abs', '相対と絶対の両方');
throws('(1) 8.72 ±0.03abs', '≈ が無い');
throws('(1) ≈8.72 ±0.03ab', '綴りの誤り');
throws('(1) ≈8.72 ±x abs', '数でない');
// 「±」を含む従来の答え（4±√5 など）は影響を受けない
T('(1) {4+sqrt(5), 4-sqrt(5)}', '4±√5', true);

// ---- 6. 実データ：A-1 の対象の欄がすべて絶対誤差になっていて、pH 8.72 の欄で 8.55 が不正解
{
  const P = {};
  for (const f of fs.readdirSync('content/problems').filter(f => f.endsWith('.json'))) {
    for (const p of JSON.parse(fs.readFileSync('content/problems/' + f, 'utf8'))) P[p.id] = p;
  }
  const fieldOf = (id, n, i = 0) => parseSpec(P[id].grading.spec).parts.find(p => p.n == n).fields[i];
  const chk = (id, n, inp, want) => {
    const r = checkField(fieldOf(id, n), { mode: 'plain', text: inp });
    if (r.ok === want) passed++; else fail(id, n, inp, 'want', want, 'got', JSON.stringify(r));
  };
  chk('AN-01-003', 3, '8.72', true);
  chk('AN-01-003', 3, '8.74', true);
  chk('AN-01-003', 3, '8.75', true);    // 境界を含む
  chk('AN-01-003', 3, '8.76', false);
  chk('AN-01-003', 3, '8.55', false);
  chk('AN-01-003', 3, '8.53', false);
  // 対数の量・電位の欄（docs/improvement/issues.md A-1）は、すべて絶対誤差で採点する
  const ABS = {
    'AN-01-001': [3], 'AN-01-002': [1, 2, 3], 'AN-01-003': [1, 2, 3], 'AN-01-004': [1, 2], 'AN-01-005': [2],
    'AN-01-006': [2, 3], 'AN-02-003': [2], 'AN-02-005': [1], 'BC-01-002': [3], 'OR-03-003': [3], 'X-01-003': [3],
    'PO-03-004': [1], 'KI-03-006': [2],
    'AN-03-005': [1, 2], 'EC-02-002': [1], 'EC-02-004': [1], 'EC-02-005': [1, 2], 'EC-03-004': [1, 2],
    'EC-03-005': [1, 3], 'EC-04-002': [2], 'BC-03-005': [1],
  };
  let n = 0;
  for (const [id, ns] of Object.entries(ABS)) for (const k of ns) {
    const f = fieldOf(id, k);
    if (!(f.tolAbs > 0)) fail('絶対誤差になっていない', id, k, JSON.stringify(f.src));
    else { passed++; n++; }
  }
  if (n !== 31) fail('対象の欄の数', n);
}

// ---- 計算トレーニングの pH：難しさに関係なく絶対誤差 ±0.02（相対誤差 1% だと pH 13 で ±0.13 まで正解になっていた）
for (let i = 0; i < 300; i++) {
  const p = makeProblem('ph'), v = parseFloat(p.ans.replace('≈', '')), f = p.field;
  const at = (x) => checkField(f, { mode: 'plain', text: x.toFixed(2) }).ok;
  if (f.tolAbs === 0.02 && at(v) && at(v + 0.02) && at(v - 0.02) && !at(v + 0.03) && !at(v - 0.03)) passed++;
  else { fail('計算トレーニングの pH の許容誤差', p.ans); break; }
}

console.log(`answer_tolerance.test: ${passed} 件 OK${process.exitCode ? '（失敗あり）' : ''}`);
