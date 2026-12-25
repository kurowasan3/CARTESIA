// 「ツール」タブ：計算ワークベンチ・シミュレーター・計算トレーニング・自由グラフの入口（v0.3）
//   #tools              ハブ
//   #tools=drill        計算トレーニング（js/drill.js をそのまま使う）
//   #tools=graph        自由グラフ（app.js の graphWorkspace）
//   #tools=calc/<ID>    計算（v0.3 は計算トレーニングの種目を開く）
//   #tools=sim/<ID>     シミュレーター（v0.3 はグラフの化学の例を開き、下に「関連」パネル）
// ID は content/tools.json（calc. と sim.）。開き先の検査は tools/atlas.py
import { loadAtlas, atlasData, relatedSlot, mountRelated } from './atlas.js';
import { TOPICS as DRILL_TOPICS } from './drill.js';

// 計算トレーニング（js/drill.js、Lemma 系と共通）の種目のうち、CARTESIA では出さないもの（v0.3.1）。
// drill.js は変えず、読み込み時に一覧（TOPICS）から外す。「ミックス」にも出ない。過去の記録（state.drill.best）は消さない。
// （js/config.js は接続先だけを書く差し替え用のファイルなので、ここに置く）
export const DRILL_HIDDEN = ['diff', 'int'];
for (let i = DRILL_TOPICS.length - 1; i >= 0; i--) if (DRILL_HIDDEN.includes(DRILL_TOPICS[i].id)) DRILL_TOPICS.splice(i, 1);

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// ctx：{ view, state, openDrill(topic?), openGraph(root), applyPreset(name, mode) → bool, techName? }
export async function renderTools(view, ctx, arg = '') {
  if (arg === 'drill') return ctx.openDrill();
  if (arg === 'graph') return ctx.openGraphPage();
  view.innerHTML = '<p class="muted" style="padding:40px 4px">読み込んでいます…</p>';
  let A = null;
  try { await loadAtlas(); A = atlasData(); } catch { A = null; }
  const m = arg.match(/^(calc|sim)\/(.+)$/);
  if (m) return openTool(view, ctx, A, m[1], decodeURIComponent(m[2]));
  return renderHub(view, A);
}

function renderHub(view, A) {
  const tools = A ? Object.values(A.tools) : [];
  const sims = tools.filter(t => t.kind === 'sim');
  const calcs = tools.filter(t => t.kind === 'calc');
  view.innerHTML = `<div class="fade-in tools">
      <div class="kicker">計算とシミュレーション</div>
      <h1>ツール</h1>
      <p class="sub">計算の練習と、式を動かして確かめるための道具です。どの道具からも、使う法則（図鑑）と関連する問題へ進めます。</p>
      <div class="tools-grid">
        <a class="tool-card" href="#tools=drill"><b>計算トレーニング</b><span>化学でくり返し使う計算を、その場で作る問題で反復</span></a>
        <a class="tool-card" href="#tools=graph"><b>自由グラフ</b><span>式を書いて描く（平面・空間）。文字はスライダーで動かせる</span></a>
        <div class="tool-card is-soon" aria-disabled="true"><b>計算ワークベンチ</b><span>使った式・仮定・適用条件・有効数字・誤差まで示す計算（準備中）</span></div>
      </div>
      ${sims.length ? `<h2>シミュレーター</h2><p class="muted small">化学でよく見る関数の形を、パラメータを動かして確かめます。</p>
        <div class="tool-list">${sims.map(t => `<a class="tech-row" href="#tools=sim/${encodeURIComponent(t.id)}"><span class="nm">${esc(t.name)}</span><span class="muted small">›</span></a>`).join('')}</div>` : ''}
      ${calcs.length ? `<h2>計算トレーニングの種目</h2>
        <div class="tool-list">${calcs.map(t => `<a class="tech-row" href="#tools=calc/${encodeURIComponent(t.id)}"><span class="nm">${esc(t.name)}</span><span class="muted small">›</span></a>`).join('')}</div>` : ''}
    </div>`;
}

function openTool(view, ctx, A, kind, id) {
  const t = A && A.tools[id];
  if (!t || t.kind !== kind) {
    view.innerHTML = `<div class="fade-in"><a class="back-link" href="#tools">‹ ツール</a><h1>見つかりません</h1><p class="muted">「${esc(id)}」というツールはありません。</p></div>`;
    return;
  }
  if (kind === 'calc') return ctx.openDrill(t.open.drill);
  if (!ctx.applyPreset(t.open.preset, t.open.mode || '2d')) {
    view.innerHTML = `<div class="fade-in"><a class="back-link" href="#tools">‹ ツール</a><h1>${esc(t.name)}</h1><p class="muted">このシミュレーターの式が見つかりません。</p></div>`;
    return;
  }
  view.innerHTML = `<div class="fade-in sim-head"><a class="back-link" href="#tools">‹ ツール</a><div class="kicker">シミュレーター</div><h1>${esc(t.name)}</h1>
      ${t.desc ? `<p class="sub">${esc(t.desc)}</p>` : ''}</div>
    <div class="graph-page fade-in" id="gwrap"></div>
    ${relatedSlot('sim', id)}`;
  ctx.openGraph(view.querySelector('#gwrap'));
  mountRelated(view, ctx);
}
