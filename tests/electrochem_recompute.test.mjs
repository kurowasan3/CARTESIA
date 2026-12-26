// 電位・ネルンスト係数を使う問題の独立検算（CARTESIA v0.3.1.1）
//   問題文に与えられた値だけから答えを計算し直し、入力用の答え（許容誤差つき）で正解になることを確かめる。
//   対象：2.303RT/F・RT/F・0.0592・0.05916・61.5 mV・2.22RT/nF を使う問題（docs/improvement/issues.md A-1・EC-04-005）
import fs from 'fs';
import { parseSpec, checkField } from '../js/answer.js';

let passed = 0;
const fail = (...a) => { console.log('FAIL', ...a); process.exitCode = 1; };
const P = {};
for (const f of fs.readdirSync('content/problems').filter(f => f.endsWith('.json'))) {
  for (const p of JSON.parse(fs.readFileSync('content/problems/' + f, 'utf8'))) P[p.id] = p;
}
const field = (id, n, i = 0) => {
  const part = parseSpec(P[id].grading.spec).parts.find(p => String(p.n) === String(n));
  if (!part) throw new Error(`${id} (${n}) が無い`);
  return part.fields[i];
};
const accepts = (id, n, value, i = 0, want = true) => {
  const r = checkField(field(id, n, i), { mode: 'plain', text: String(value) });
  if (r.ok === want) passed++; else fail(id, `(${n})`, value, 'want', want, 'got', JSON.stringify(r));
};
const R = 8.314, F = 96485, LN10 = Math.log(10);
const nernst = (T) => R * T * LN10 / F;     // 2.303RT/F [V]

// ---- 係数そのもの
{
  // 問題文の 0.05916 V は 25 °C＝298.15 K の値（298 K ちょうどでは 0.05913 V。差は 0.05% で慣例どおり）
  const k298 = nernst(298.15), k310 = nernst(310);
  if (Math.abs(k298 - 0.05916) < 5e-6) passed++; else fail('2.303RT/F (298.15 K)', k298);
  if (Math.abs(nernst(298) - 0.05916) / 0.05916 < 1e-3) passed++; else fail('298 K と 298.15 K の差が 0.1% を超える');
  if (Math.abs(k310 * 1000 - 61.5) < 0.05) passed++; else fail('2.303RT/F (310 K) = 61.5 mV', k310);
  if (Math.abs(2.218 * R * 298 / F * 1000 - 57.0) < 0.1) passed++; else fail('2.218RT/F (298 K) = 57.0 mV');
}

// ---- EC-04-005 サイクリックボルタンメトリー
{
  const A = 7.07e-6, c = 1.0, D = 7.6e-10, v = 0.10, T = 298;
  const ip = 0.4463 * F * A * c * Math.sqrt(F * v * D / (R * T)) * 1e6;   // μA
  accepts('EC-04-005', 1, ip.toFixed(2));
  accepts('EC-04-005', 2, 2);
  const dE_limit = 2.218 * R * T / F * 1000;    // 反転電位が十分遠い極限（2.22RT/nF）= 57.0 mV
  const dE_conv = LN10 * R * T / F * 1000;       // 慣用値 2.303RT/nF = 59.2 mV
  accepts('EC-04-005', 3, dE_limit.toFixed(1));
  accepts('EC-04-005', 3, 57);
  accepts('EC-04-005', 3, 58);
  accepts('EC-04-005', 3, 59);
  accepts('EC-04-005', 3, dE_conv.toFixed(1));  // 59.2
  accepts('EC-04-005', 3, 60, 0, false);         // 範囲外
  accepts('EC-04-005', 3, 118, 0, false);        // n を取り違えた値
  accepts('EC-04-005', 3, 25.7, 0, false);       // RT/F だけ
  // 解説の係数と答えの値が食い違わない（2.22RT/nF と書いたら値は 57 mV）
  const sol = P['EC-04-005'].solutions[0].tex;
  if (/2\.22/.test(sol) && /57\\,\\mathrm\{mV\}/.test(sol) && !/\\boldsymbol\{59/.test(sol)) passed++;
  else fail('EC-04-005 の解説で係数と値が合わない');
  if (/57/.test(P['EC-04-005'].answer.tex)) passed++; else fail('EC-04-005 の答えの表示');
}

// ---- 同じ係数を使う問題
{
  const k = 0.0592, ks = 0.05916;
  // AN-03-005 当量点電位（式量電位 0.68、1.51 V、0.0592 V）
  accepts('AN-03-005', 1, ((0.68 + 5 * 1.51) / 6).toFixed(3));
  accepts('AN-03-005', 2, ((0.68 + 5 * 1.51) / 6 - 8 / 6 * k * 1).toFixed(3));
  // BC-03-005 プロトン駆動力（310 K、61.5 mV）
  accepts('BC-03-005', 1, (150 + 61.5 * 0.75).toFixed(1));
  // CO-04-005 マーカスの交差関係 K12
  accepts('CO-04-005', 1, Math.pow(10, 0.30 / ks).toPrecision(3));
  // EC-02-002 濃度の違うダニエル電池
  accepts('EC-02-002', 1, (1.10 - k / 2 * Math.log10(100)).toFixed(3));
  accepts('EC-02-002', 2, Math.pow(10, 2 * 1.10 / k).toPrecision(3));
  // EC-02-003 標準電極電位から平衡定数（0.771−0.151）
  accepts('EC-02-003', 1, (0.771 - 0.151).toFixed(3));
  accepts('EC-02-003', 2, Math.pow(10, 2 * 0.620 / ks).toPrecision(3));
  // EC-02-004 ラティマー図（Cu2+/Cu+ 0.153、Cu+/Cu 0.521）
  accepts('EC-02-004', 3, Math.pow(10, (0.521 - 0.153) / ks).toPrecision(3));
  // EC-02-005 プールベ図
  accepts('EC-02-005', 1, (1.229 - ks * 7).toFixed(4));
  accepts('EC-02-005', 2, (-ks * 7).toFixed(4));
  accepts('EC-02-005', 3, (-ks * 3 / 1).toFixed(4));
  // EC-03-004 濃淡電池・膜電位（310 K）
  accepts('EC-03-004', 1, (ks * Math.log10(0.10 / 0.0010)).toFixed(4));
  accepts('EC-03-004', 2, (R * 310 / F * Math.log(5 / 140) * 1000).toFixed(2));
  // EC-04-002 ターフェル勾配（α=0.50、298 K）
  const b = LN10 * R * 298 / (0.50 * F);
  accepts('EC-04-002', 1, b.toFixed(4));
  // EC-04-003 電荷移動抵抗 RT/(F i0)（i0 = 1.0e-3 A/cm2）
  accepts('EC-04-003', 3, (R * 298 / (F * 1.0e-3)).toFixed(2));
}

console.log(`electrochem_recompute.test: ${passed} 件 OK${process.exitCode ? '（失敗あり）' : ''}`);
