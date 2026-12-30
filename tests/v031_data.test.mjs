// CARTESIA v0.3.1 の応急修正（データ側）のテスト
//   A-8  頻出度：全問に登録があり、問題文のハッシュが合い、v0.1 の判定（科目×難易度）と一致する
//   A-10 計算トレーニング：化学の7種目が残り、微分・積分が一覧にもミックスにも出ない（drill.js は共通のまま）
//   A-16 SP-02-004 (3)：「最大の v」と「準位の数」の2つの欄で採点する
import fs from 'fs';
import crypto from 'crypto';
import { parseSpec, checkField } from '../js/answer.js';

let passed = 0;
const fail = (...a) => { console.log('FAIL', ...a); process.exitCode = 1; };
const ok = (cond, ...msg) => { if (cond) passed++; else fail(...msg); };

const P = {};
for (const f of fs.readdirSync('content/problems').filter(f => f.endsWith('.json'))) {
  for (const p of JSON.parse(fs.readFileSync('content/problems/' + f, 'utf8'))) {
    ok(!P[p.id], '問題 ID の重複', p.id);
    P[p.id] = p;
  }
}

// ---- A-8 頻出度
{
  const V = JSON.parse(fs.readFileSync('content/values.json', 'utf8'));
  const ids = Object.keys(P), vids = Object.keys(V);
  const missing = ids.filter(i => !V[i]), extra = vids.filter(i => !P[i]);
  ok(missing.length === 0, '頻出度が無い問題', missing.join(','));
  ok(extra.length === 0, '存在しない問題の頻出度', extra.join(','));
  // v0.1 の判定：中心科目は 基礎〜院試＝高(3)・院試難関＝低(1)、周辺科目は 基礎〜演習＝中(2)・院試以上＝低(1)
  const CORE = new Set(['AN', 'CO', 'EC', 'GC', 'IN', 'KI', 'OR', 'QC', 'SP', 'TH']);
  const rule = (id, lv) => CORE.has(id.split('-')[0]) ? (lv === 4 ? 1 : 3) : (lv >= 3 ? 1 : 2);
  let stale = 0, off = 0;
  for (const [id, e] of Object.entries(V)) {
    if (!P[id]) continue;
    const h = crypto.createHash('sha1').update(P[id].statement.tex, 'utf8').digest('hex').slice(0, 12);
    if (e.h !== h) stale++;
    if (![1, 2, 3].includes(e.v) || e.v !== rule(id, P[id].level)) off++;
  }
  ok(stale === 0, '問題文と合わない頻出度（ハッシュ）', stale);
  ok(off === 0, 'v0.1 の判定と違う頻出度', off);
  // アプリ用データに反映されている（2＝中は書かない仕様）
  const idx = JSON.parse(fs.readFileSync('data/index.json', 'utf8'));
  const flat = JSON.stringify(idx);
  ok(/"AN-01-006"/.test(flat), 'data/index.json に AN-01-006 が無い');
}

// ---- A-10 計算トレーニング
{
  // tools.js は画面の部品を読み込むので、ここでは同じ処理（config の DRILL_HIDDEN で TOPICS から外す）を確かめる
  const D = await import('../js/drill.js');
  const src = fs.readFileSync('js/tools.js', 'utf8');
  const hm = src.match(/export const DRILL_HIDDEN = (\[[^\]]*\]);/);
  const DRILL_HIDDEN = hm ? JSON.parse(hm[1].replace(/'/g, '"')) : null;
  ok(JSON.stringify(DRILL_HIDDEN) === JSON.stringify(['diff', 'int']), 'js/tools.js の DRILL_HIDDEN', DRILL_HIDDEN);
  ok(/DRILL_TOPICS\.splice/.test(src), 'js/tools.js が一覧から外していない');
  ok(!/DRILL_HIDDEN/.test(fs.readFileSync('js/config.js', 'utf8')), 'js/config.js（差し替え用）に種目の設定を置かない');
  for (let i = D.TOPICS.length - 1; i >= 0; i--) if (DRILL_HIDDEN.includes(D.TOPICS[i].id)) D.TOPICS.splice(i, 1);
  const ids = D.TOPICS.map(t => t.id);
  for (const t of ['mol', 'ph', 'gas', 'kin', 'thermo', 'spec', 'mat']) {
    ok(ids.includes(t), '化学の種目が無い', t);
    try { const p = D.makeProblem(t); ok(p.topic === t, '種目の問題', t); } catch (e) { fail('問題を作れない', t, e.message); }
  }
  ok(!ids.includes('diff') && !ids.includes('int'), '微分・積分が残っている', ids);
  let bad = 0;
  for (let i = 0; i < 300; i++) if (['diff', 'int'].includes(D.makeProblem('mix').topic)) bad++;
  ok(bad === 0, 'ミックスに微分・積分が出る', bad);
  // 計算の台帳（content/tools.json）の calc. は化学の7種目のまま
  const T = JSON.parse(fs.readFileSync('content/tools.json', 'utf8')).tools.filter(t => t.kind === 'calc').map(t => t.open.drill);
  ok(JSON.stringify(T.sort()) === JSON.stringify(['gas', 'kin', 'mat', 'mol', 'ph', 'spec', 'thermo']), 'tools.json の計算', T);
}

// ---- A-16 SP-02-004
{
  const sp = parseSpec(P['SP-02-004'].grading.spec);
  const p3 = sp.parts.find(p => p.n == 3).fields;
  ok(p3.length === 2, 'SP-02-004 (3) の欄の数', p3.length);
  const c = (i, t) => checkField(p3[i], { mode: 'plain', text: t }).ok;
  ok(p3[0].label === '最大の v' && p3[1].label === '準位の数', 'SP-02-004 (3) のラベル', p3.map(f => f.label));
  ok(c(0, '17') === true && c(0, '18') === false, 'SP-02-004 (3) 最大の v');
  ok(c(1, '18') === true && c(1, '18個') === true && c(1, '17') === false && c(1, '19') === false, 'SP-02-004 (3) 準位の数');
  // 正答の根拠：G(v+1)−G(v)=ω−2ωx(v+1)>0 を満たす最大の v、準位は v=0..v_max
  const w = 4401, wx = 121.3;
  let vmax = -1; for (let v = 0; v < 100; v++) if (w - 2 * wx * (v + 1) > 0) vmax = v;
  ok(vmax === 17, '最大の v の計算', vmax);
  ok(/v=17/.test(P['SP-02-004'].answer.tex) && /18/.test(P['SP-02-004'].answer.tex), 'SP-02-004 の「答え」の表示');
  const ch = JSON.parse(fs.readFileSync('content/choices.json', 'utf8'))['SP-02-004'];
  ok(ch && ch.f.length === 4, 'SP-02-004 の選択肢の欄の数', ch && ch.f.length);
}

// ---- C-4 版の表示：設定画面と sw.js が同じ版
{
  const sw = fs.readFileSync('sw.js', 'utf8').match(/const VERSION = 'cartesia-(v[\d.]+)'/), app = fs.readFileSync('js/app.js', 'utf8').match(/CARTESIA (v[\d.]+)（エンジン/);
  ok(sw && app && sw[1] === app[1], '設定画面の版と sw.js の版が違う', app && app[1], sw && sw[1]);
}

console.log(`v031_data.test: ${passed} 件 OK${process.exitCode ? '（失敗あり）' : ''}`);
