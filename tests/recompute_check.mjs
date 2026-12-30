// 数値の答えの独立検算で共通に使う照合。W は { 問題ID: [欄ごとの計算し直した値（文字式・記述・組の欄は null）] }。
//   計算し直した値を答えと同じ桁数に丸めて一致しなければ失敗にする（途中の丸めによるずれが 0.3 % 以内なら認める）。
//   STRICT=1 を付けると、認めた丸めのずれも一覧に出す（合否は変わらない）。
//   数値の欄のある問題が W に無いとき、欄の数が違うとき、W の問題が content/ に無いときも失敗にする。
import fs from 'node:fs';
import { parseSpec } from '../js/answer.js';
export function checkRecompute(name, prefix, W) {
  const bad = []; let n = 0; const seen = new Set();
  for (const f of fs.readdirSync('content/problems').filter(x => prefix.test(x))) for (const p of JSON.parse(fs.readFileSync(`content/problems/${f}`, 'utf8'))) {
    const fields = parseSpec(p.grading.spec).parts.flatMap(x => x.fields), w = W[p.id];
    seen.add(p.id);
    const digits = (s) => s.replace(/^-/, '').split(/[e/]/)[0].replace('.', '').replace(/^0+/, '').length || 1;
    const val = fields.map(q => { const s = q.kind === 'expr' ? String(q.value.src).replace(/^\+/, '') : ''; const m = s.match(/^(-?[\d.]+(?:e[+-]?\d+)?)(?:\/(\d+))?$/); return m ? Number(m[1]) / Number(m[2] || 1) : null; });
    if (!w) { if (val.some(x => x !== null)) bad.push(`${p.id}：計算し直す式が無い`); continue; }
    if (w.length !== fields.length) { bad.push(`${p.id}：欄の数 ${fields.length} と式の数 ${w.length} が違う`); continue; }
    w.forEach((x, i) => {
      if ((x === null) !== (val[i] === null)) return bad.push(`${p.id} 欄${i + 1}：数値の欄かどうかが合わない（${fields[i].src}）`);
      if (x === null) return;
      n++;
      const d = Math.max(2, digits(String(fields[i].value.src).replace(/^\+/, ''))), rounded = Number(x.toPrecision(d));
      // 絶対値のゆるみを付けるのは答えが 0 のときだけ（付けると 1e-20 のような小さな答えが何でも通ってしまう）
      const zero = val[i] === 0 ? 1e-12 : 0;
      if (process.env.STRICT && Math.abs(rounded - val[i]) > 1e-9 * Math.abs(x) + zero) console.log(`  丸めが違う ${p.id} 欄${i + 1}：${val[i]} / ${x.toPrecision(5)}`);
      if (Math.abs(rounded - val[i]) > 1e-9 * Math.abs(x) + zero && Math.abs(x - val[i]) > 0.003 * Math.abs(x) + zero) bad.push(`${p.id} 欄${i + 1}：答え ${val[i]}、計算し直すと ${x.toPrecision(5)}`);
    });
  }
  for (const k of Object.keys(W)) if (!seen.has(k)) bad.push(`${k} が content/ に無い`);
  bad.forEach(b => console.log('✗ ' + b));
  console.log(`${name}: ${seen.size}問・${n} 欄${bad.length ? `、不一致 ${bad.length} 件` : ' すべて一致'}`);
  process.exit(bad.length ? 1 : 0);
}
