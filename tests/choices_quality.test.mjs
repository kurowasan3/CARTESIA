// 選択肢（content/choices.json）の誤答が不自然でないことを確かめる。生成の規則は tools/make_choices.mjs。
//   ・4つの選択肢がすべて違う（誤答が採点で不正解になることは、生成のときに checkField で確かめ、--check が一致を見る）
//   ・正解や互いとほとんど同じ値（1000 に対する 999）がない
//   ・正解が割合・百分率・pH の範囲にあるとき、誤答も範囲を出ない
//   ・有効数字の桁数が正解より細かくない ・≈ や掛け算の点の有無で正解が見分けられない
//   ・数の大小で並べたとき、正解の順位に偏りがない
import fs from 'node:fs';
import { parseSpec, fieldToText } from '../js/answer.js';
const ch = JSON.parse(fs.readFileSync(process.argv[2] || 'content/choices.json', 'utf8'));
let n = 0; const bad = [], rank = [0, 0, 0, 0];
const num = (t) => { const m = t.match(/^(?:\\approx )?(-?[\d.]+)(?:\\times 10\^\{(-?\d+)\})?$/); return m ? Number(`${m[1]}e${m[2] || 0}`) : null; };
const digits = (x) => Math.abs(x).toExponential().split('e')[0].replace('.', '').length;
const near = (a, b) => Math.abs(a - b) <= 0.02 * Math.max(Math.abs(a), Math.abs(b));
for (const [id, v] of Object.entries(ch)) {
  const fields = parseSpec(v.spec).parts.flatMap(p => p.fields);
  v.f.forEach((row, i) => {
    if (!row) return;
    n++;
    const f = fields[i], say = (why) => bad.push(`${id} 欄${i + 1}（${f.label || ''}）：${why}：${row.join(' , ')}`);
    if (row.length !== 4) say('選択肢が4つでない');
    if (new Set(row).size !== row.length) say('同じ選択肢がある');
    if (new Set(row.map(t => t.startsWith('\\approx'))).size > 1) say('≈ の有無がそろっていない');
    if (row.some(t => /\\cdot [{A-Za-z\\]/.test(t))) say('掛け算の点が残っている');
    const x = row.map(num);
    if (x.some(y => y === null)) return;
    const a = x[0], L = f.label || '', src = f.value ? String(f.value.src).replace(/^\+/, '') : '';
    const pct = /\[%\]$/.test(L) && a >= 0 && a <= 100, frac = !/\[/.test(L) && !/^-?\d+$/.test(src) && a > 0.05 && a <= 0.9;
    const p = /^(pH|pI|pK_?a|pCa)/.test(L);
    if (pct && x.some(y => y < 0 || y > 100)) say('百分率が 0〜100 の外');
    if (frac && x.some(y => y < 0 || y > 1)) say('割合になりうる値が 0〜1 の外');
    if (p && x.some(y => y <= 0 || y > 14)) say('pH・pKa が 0〜14 の外');
    // 近すぎる値：小さな整数・pH・m/z は差で、1 や 100 % に近い値は 1 からの差で見る
    const y = pct && a > 90 && a < 100 ? x.map(z => 100 - z) : !/\[/.test(L) && a > 0.9 && a < 1 ? x.map(z => 1 - z) : x;
    const smallInt = /^-?\d+$/.test(src) && Math.abs(a) <= 100 || p || /^ln /.test(L) || /^m\/z/.test(L) || /\[°\]/.test(L);
    for (let j = 0; j < 4; j++) for (let k = j + 1; k < 4; k++) if (smallInt ? Math.abs(y[j] - y[k]) < 0.2 : near(y[j], y[k])) say('ほとんど同じ値がある');
    const mant = src.replace(/^-/, '').split('e')[0], sig = mant.includes('.') ? mant.replace('.', '').replace(/^0+/, '').length : mant.length;
    if (!p && x.slice(1).some(z => digits(z) > Math.max(2, sig) + (Math.abs(z) > 90 && Math.abs(z) < 1000 || Math.abs(z) > 0.9 ? 1 : 0))) say('有効数字の桁が正解より細かい');
    rank[x.filter(z => z < a).length]++;
  });
}
const hand = JSON.parse(fs.readFileSync(new URL('../tools/choice_hand.json', import.meta.url), 'utf8'));
for (const [k, h] of Object.entries(hand)) {
  const [id, i] = k.split('#'), f = ch[id] && parseSpec(ch[id].spec).parts.flatMap(p => p.fields)[i];
  if (!f || fieldToText({ ...f, label: null }) !== h.a) bad.push(`tools/choice_hand.json の ${k} の正解「${h.a}」が今の答えと違う（誤答も見直して直す）`);
}
const total = rank.reduce((s, r) => s + r, 0);
if (rank.some(r => r > total * 0.35 || r < total * 0.15)) bad.push(`正解の大小の順位が偏っている：${rank.join(' / ')}`);
bad.slice(0, 40).forEach(b => console.log('✗ ' + b));
console.log(`choices_quality.test: ${n} 欄（数の欄 ${total}、正解の順位 ${rank.join(' / ')}）${bad.length ? `、不自然 ${bad.length} 件` : '、不自然なし'}`);
process.exit(bad.length ? 1 : 0);
