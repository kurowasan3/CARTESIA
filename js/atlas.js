// 図鑑（data/atlas.json）と、どの画面にも出す「関連」パネル（data/links.json）
//
// 共通 ID：con. 概念・law. 法則・mol. 分子・rx. 反応・mech. 反応機構・spec. 分光・xtal. 結晶・pg. 点群・poly. 高分子・bio. 生体分子・
//          tech. 解法カード・calc. 計算・sim. シミュレーター・問題は今の ID。リンクは build（tools/atlas.py）が逆向きも計算する
// 関連パネル：relatedSlot(種類, ID) で置き場所を書き、描画のあと mountRelated(root, ctx) で中身を入れる（データは非同期に読む）。
//   種類ごとに最大3件。問題は「要復習 → 未着手 → 解いた」の順。iPhone 幅では折りたたみ、広い画面では右の列。
import { entryById } from './catalog.js';
import { retrievability, TARGET_R } from './scheduler.js';

export const SECTIONS = [
  ['physchem', '物理化学', '法則・式と概念。導出を1段ずつたどり、成り立つ条件を確かめる'],
  ['reactions', '化学反応・反応機構', '反応・機構・官能基の変換'],
  ['molecules', '分子・化学構造', '構造式・官能基・物性'],
  ['spectroscopy', '分光・分析', 'IR・NMR・UV-Vis・MS の特徴'],
  ['inorganic', '無機・固体化学', '結晶構造の型・点群と指標表・錯体'],
  ['biopoly', '生化学・高分子', 'アミノ酸・核酸・代謝・高分子'],
];
export const KIND_NAME = {
  concept: '概念', law: '法則・式', molecule: '分子', reaction: '反応', mechanism: '反応機構', spectral: '分光', crystal: '結晶構造',
  pointgroup: '点群', polymer: '高分子', biomolecule: '生体分子',
};
const WIDE = '(min-width: 1000px)';

let A = null, L = null, loading = null;
export function loadAtlas() {
  if (A && L) return Promise.resolve({ atlas: A, links: L });
  if (!loading) {
    const get = (f) => fetch(f).then(r => { if (!r.ok) throw new Error(`${f} を読めません（${r.status}）`); return r.json(); });
    loading = Promise.all([get('data/atlas.json'), get('data/links.json')])
      .then(([a, l]) => { A = a; L = l; return { atlas: A, links: L }; })
      .catch(e => { loading = null; throw e; });
  }
  return loading;
}
export const atlasData = () => A;
export const linksData = () => L;

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// 解法カードの ID には接頭辞が無いものがある（eq-ice など）ので、索引（links.json の techniques）でも見分ける
const isTech = (id) => id.startsWith('tech.') || !!(L && L.techniques && L.techniques[id]);
const hrefOf = (id) => /^calc\.|^sim\./.test(id) ? `#tools=${id.startsWith('calc.') ? 'calc' : 'sim'}/${encodeURIComponent(id)}`
  : isTech(id) ? `#tech=${encodeURIComponent(id)}` : /^[A-Z]{2,3}-\d{2}-\d{3}$/.test(id) ? `#ids=${encodeURIComponent(id)}` : `#atlas=${encodeURIComponent(id)}`;

// 問題の学習状態：要復習（復習の時期が来た）・未着手・解いた
export function problemStatus(state, pid, now = Date.now()) {
  const st = state && state.pstat && state.pstat[pid];
  if (!st) return 'new';
  return retrievability(st, now) < TARGET_R ? 'due' : 'done';
}
const STATUS_ORDER = { due: 0, new: 1, done: 2 };
const STATUS_NAME = { due: '要復習', new: '未着手', done: '解いた' };

// ---------------------------------------------------------------- 関連（種類ごとの一覧を作る。画面に依らない）
// kind：'problem' | 'atlas' | 'calc' | 'sim'。戻り値：{ seeds, groups: [{ key, title, items: [{ id, name, sub?, status? }] }] }
export function relatedGroups(kind, id, { state = null, techName = null, max = 3, now = Date.now() } = {}) {
  if (!A || !L) return null;
  const node = (i) => L.nodes[i] || {};
  let seeds = [];
  if (kind === 'problem') { const p = L.problems[id]; seeds = p ? p.a : []; }
  else if (kind === 'atlas') seeds = A.items[id] ? [id] : [];
  else seeds = node(id).atlas || [];
  const seen = new Set([id, ...(kind === 'atlas' ? [] : seeds)]);
  const collect = (keys) => {
    const out = [];
    for (const s of seeds) for (const k of keys) for (const x of node(s)[k] || []) if (!seen.has(x) && !out.includes(x)) out.push(x);
    return out;
  };
  const itemOf = (i) => {
    if (A.items[i]) return { id: i, name: A.items[i].name, sub: KIND_NAME[A.items[i].kind] || '' };
    if (A.tools[i]) return { id: i, name: A.tools[i].name, sub: A.tools[i].kind === 'calc' ? '計算' : 'シミュレーター' };
    if (isTech(i)) return { id: i, name: techName ? techName(i) : i, sub: '解法カード' };
    const e = entryById.get(i);
    return { id: i, name: e && e.th ? e.th.replace(/<[^>]+>/g, '') : i, sub: i };
  };
  const groups = [];
  const push = (key, title, ids) => { const items = ids.slice(0, max).map(itemOf); if (items.length) groups.push({ key, title, items, more: Math.max(0, ids.length - max) }); };
  if (kind !== 'atlas') push('seeds', kind === 'problem' ? 'この問題の図鑑' : '使う法則・概念', seeds.filter(i => A.items[i]));
  push('requires', '前提の概念・法則', collect(['requires']));
  push('related', kind === 'atlas' ? '関連する項目' : '関連する項目', collect(kind === 'atlas' ? ['uses', 'related', 'contrasts', 'requiredBy', 'usedBy', 'exampleOf'] : ['related', 'contrasts', 'uses']));
  // 問題：要復習 → 未着手 → 解いた（同じ状態の中では難易度の低い順＝build の並び）
  const probs = collect(['problems']).filter(p => entryById.has(p))
    .map((p, n) => ({ p, n, st: problemStatus(state, p, now) })).sort((a, b) => STATUS_ORDER[a.st] - STATUS_ORDER[b.st] || a.n - b.n);
  if (probs.length) {
    groups.push({ key: 'problems', title: 'この内容の問題', items: probs.slice(0, max).map(x => ({ ...itemOf(x.p), status: x.st })), more: Math.max(0, probs.length - max), all: probs.map(x => x.p) });
  }
  push('techniques', '解法カード', collect(['techniques']));
  push('calc', '計算', collect(['calc']));
  push('sim', 'シミュレーター', collect(['sim']));
  return { seeds, groups };
}

// ---------------------------------------------------------------- 関連パネル（どの画面でも同じ部品）
export const relatedSlot = (kind, id) => `<aside class="rel-panel" data-rk="${esc(kind)}" data-rid="${esc(id)}" hidden></aside>`;

export function relatedHTML(r) {
  const n = r.groups.reduce((s, g) => s + g.items.length, 0);
  return `<details class="rel"><summary><span>関連</span><span class="muted small">${n}件</span></summary><div class="rel-body">
    ${r.groups.map(g => `<div class="rel-group" data-g="${g.key}"><h3>${esc(g.title)}</h3>
      ${g.items.map(x => `<a class="rel-row" href="${hrefOf(x.id)}"><span class="rel-name">${esc(x.name)}</span>${x.status ? `<span class="chip rel-st st-${x.status}">${STATUS_NAME[x.status]}</span>` : `<span class="muted small">${esc(x.sub || '')}</span>`}</a>`).join('')}
      ${g.more ? (g.all ? `<a class="rel-more small" href="#ids=${encodeURIComponent(g.all.slice(0, 30).join(','))}">ほか ${g.more}問もまとめて解く ›</a>` : `<span class="muted small rel-more">ほか ${g.more}件</span>`) : ''}
    </div>`).join('')}</div></details>`;
}

// root の中の置き場所（.rel-panel）に中身を入れる。広い画面では view の右の列に移す
export async function mountRelated(root, ctx = {}) {
  const slots = [...root.querySelectorAll('.rel-panel[data-rk]')].filter(s => !s.dataset.done);
  if (!slots.length) return;
  try { await loadAtlas(); } catch { return; }   // 読めなければ出さない（オフラインで未取得など）
  if (ctx.loadTech) await ctx.loadTech().catch(() => {});   // 解法カードの名前（読めなければ ID のまま出す）
  for (const s of slots) {
    if (!s.isConnected) continue;
    s.dataset.done = '1';
    const r = relatedGroups(s.dataset.rk, s.dataset.rid, { state: ctx.state, techName: ctx.techName });
    if (!r || !r.groups.length) { s.remove(); continue; }
    s.innerHTML = relatedHTML(r);
    s.hidden = false;
    layout(s, ctx.view || document.getElementById('view'));
  }
}

let mo = null, mq = null;
function layout(panel, view) {
  if (!view) return;
  if (panel.parentElement !== view) view.appendChild(panel);   // 右の列に置けるよう view の直下へ
  view.classList.add('has-rel');
  const d = panel.querySelector('details');
  mq = mq || window.matchMedia(WIDE);
  const sync = () => { if (d && mq.matches) d.open = true; };
  sync();
  mq.onchange = () => { view.querySelectorAll(':scope > .rel-panel details').forEach(x => { if (mq.matches) x.open = true; }); };
  // 画面が描き直されてパネルが消えたら、右の列のレイアウトも外す
  if (mo) mo.disconnect();
  mo = new MutationObserver(() => { if (!view.querySelector(':scope > .rel-panel')) { view.classList.remove('has-rel'); mo.disconnect(); mo = null; } });
  mo.observe(view, { childList: true });
}
export function clearRelatedLayout(view) {
  if (mo) { mo.disconnect(); mo = null; }
  view.classList.remove('has-rel');
}

// ---------------------------------------------------------------- 図鑑の画面
// ctx：{ view, state, math(el), tex(el, src, display), techName? }
export async function renderAtlas(view, ctx, arg = '') {
  view.innerHTML = '<p class="muted" style="padding:40px 4px">図鑑を読み込んでいます…</p>';
  try { await loadAtlas(); } catch (e) {
    view.innerHTML = `<div class="fade-in"><h1>図鑑</h1><p class="muted">図鑑のデータを読めませんでした（${esc(e.message)}）。通信できるところでもう一度開いてください。</p></div>`;
    return;
  }
  if (arg && arg.startsWith('q=')) return renderHome(view, ctx, decodeURIComponent(arg.slice(2)));
  if (arg) return renderItem(view, ctx, arg);
  return renderHome(view, ctx, '');
}

const norm = (s) => String(s || '').normalize('NFKC').toLowerCase().replace(/[・･\s、,／/()（）「」\-−ー~〜＝=]/g, '');
export function searchAtlas(q) {
  if (!A) return [];
  const k = norm(q);
  if (!k) return [];
  const score = (it) => {
    const names = [it.name, ...(it.aliases || [])].map(norm);
    if (names.some(n => n === k)) return 0;
    if (names.some(n => n.includes(k))) return 1;
    if (norm(it.summary).includes(k) || norm(it.id).includes(k)) return 2;
    return 9;
  };
  return Object.values(A.items).map(it => [score(it), it]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).map(x => x[1]);
}

// 式を描かない欄（要約・条件・導出・誤解・図の一言）の V_max・Δ_rG・e^(−kt) を、下付き・上付きで見せる
const SUB = (s) => s.replace(/Δ_(vap|mix|[a-zA-Z])/g, 'Δ<sub>$1</sub>').replace(/([A-Za-zμν)])_([A-Za-z]+)/g, '$1<sub>$2</sub>');
export const plainMath = (s) => SUB(esc(s).replace(/\^(?:\{([^}]*)\}|\(([^)]*)\)|([A-Za-zγ]))/g, (_, a, b, c) => `<sup>${a || b || c}</sup>`));

function itemRow(it) {
  const n = (L.nodes[it.id] || {}).problems?.length || 0;
  return `<a class="atlas-row" href="#atlas=${encodeURIComponent(it.id)}"><span class="atlas-row__body"><span class="atlas-row__title">${esc(it.name)}<span class="chip plain atlas-kind">${esc(KIND_NAME[it.kind] || '')}</span></span><span class="atlas-row__desc">${plainMath(it.summary)}</span></span><span class="muted small">${n ? `${n}問` : ''} ›</span></a>`;
}

function renderHome(view, ctx, q) {
  const have = new Map(A.sections.map(s => [s.section, s]));
  const hits = q ? searchAtlas(q) : null;
  view.innerHTML = `<div class="fade-in atlas">
      <div class="kicker">大学化学の地図</div>
      <h1>図鑑</h1>
      <p class="sub">法則・概念・分子・反応を、前提と関連でつないだ地図です。項目から、導出・成り立つ条件・関連する問題・計算・シミュレーターへ進めます。</p>
      <form class="search" id="aform" role="search"><input id="aq" type="search" placeholder="法則・概念の名前で探す（例：ファントホッフ）" value="${esc(q)}" aria-label="図鑑を検索" autocomplete="off"><button class="btn" type="submit">探す</button></form>
      ${hits ? `<h2>「${esc(q)}」の項目 ${hits.length}件</h2>${hits.length ? `<div class="atlas-list">${hits.map(itemRow).join('')}</div>` : '<p class="muted">見つかりませんでした。別の言い方（略さない名前など）で探してください。</p>'}` : ''}
      ${SECTIONS.map(([key, name, desc]) => {
        const s = have.get(key);
        return `<section class="atlas-sec" data-sec="${key}"><h2>${esc(name)}${s ? `<span class="muted small"> ${s.ids.length}項目</span>` : ''}</h2>
          ${s ? `<p class="muted small atlas-sec__desc">${esc(s.desc || desc)}</p><div class="atlas-list">${s.ids.map(i => itemRow(A.items[i])).join('')}</div>`
            : `<p class="muted small atlas-sec__desc">${esc(desc)}（準備中）</p>`}</section>`;
      }).join('')}
    </div>`;
  view.querySelector('#aform').addEventListener('submit', (ev) => {
    ev.preventDefault();
    const v = view.querySelector('#aq').value.trim();
    location.hash = v ? '#atlas=q=' + encodeURIComponent(v) : '#atlas';
  });
}

function renderItem(view, ctx, id) {
  const it = A.items[id];
  if (!it) {
    view.innerHTML = `<div class="fade-in"><a class="back-link" href="#atlas">‹ 図鑑</a><h1>見つかりません</h1><p class="muted">図鑑に「${esc(id)}」はありません。</p></div>`;
    return;
  }
  const sec = SECTIONS.find(s => s[0] === it._section) || A.sections.find(s => s.ids.includes(id));
  const secName = sec ? (sec[1] || sec.name) : '';
  const link = (x) => `<a href="#atlas=${encodeURIComponent(x)}">${esc(A.items[x] ? A.items[x].name : x)}</a>`;
  const der = it.derivation || [];
  view.innerHTML = `<div class="fade-in atlas-item">
      <a class="back-link" href="#atlas">‹ 図鑑</a>
      <div class="kicker">${esc(secName)}・${esc(KIND_NAME[it.kind] || '')}</div>
      <h1>${esc(it.name)}</h1>
      ${it.aliases && it.aliases.length ? `<p class="muted small atlas-aliases">別名：${it.aliases.map(esc).join('、')}</p>` : ''}
      <p class="atlas-summary">${plainMath(it.summary)}</p>
      ${it.tex ? `<div class="atlas-tex" id="atex"></div>` : ''}
      ${it.figure ? `<figure class="qfig"><img src="figs/${esc(it.figure.id)}.svg" alt="${esc(it.figure.alt)}" loading="lazy" decoding="async"><figcaption>${plainMath(it.figure.caption)}</figcaption></figure>` : ''}
      ${it.conditions && it.conditions.length ? `<h2>成り立つ条件</h2><ul class="atlas-cond">${it.conditions.map(c => `<li>${plainMath(c.text)}</li>`).join('')}</ul>` : ''}
      ${der.length ? `<h2>導出</h2><ol class="atlas-der" id="ader">${der.map((d, i) => `<li ${i ? 'hidden' : ''}><span>${plainMath(d.step)}</span>${d.why ? `<span class="muted small atlas-why">根拠：${link(d.why)}</span>` : ''}</li>`).join('')}</ol>
        ${der.length > 1 ? `<div class="btn-row"><button class="btn small" id="dnext">次の段を開く（1 / ${der.length}）</button><button class="btn ghost small" id="dall">すべて開く</button></div>` : ''}` : ''}
      ${it.misconceptions && it.misconceptions.length ? `<h2>よくある誤解</h2><div class="atlas-mis">${it.misconceptions.map(m => `<div class="atlas-mis__row"><p><b class="mis-x" aria-label="誤り">×</b> ${plainMath(m.wrong)}</p><p class="muted"><b class="mis-o" aria-label="正しくは">○</b> ${plainMath(m.right)}</p></div>`).join('')}</div>` : ''}
      <p class="muted small atlas-src">${it.reviewed ? '' : '内容の確認を受けていません。'}${it.sources && it.sources.length ? `参考：${it.sources.map(esc).join('、')}` : ''}</p>
    </div>
    ${relatedSlot('atlas', id)}`;
  if (it.tex) ctx.tex(view.querySelector('#atex'), it.tex, true);
  const items = [...view.querySelectorAll('#ader li')];
  const next = view.querySelector('#dnext');
  const upd = () => { const k = items.filter(x => !x.hidden).length; if (next) { next.textContent = `次の段を開く（${k} / ${items.length}）`; next.disabled = k >= items.length; } };
  next?.addEventListener('click', () => { const h = items.find(x => x.hidden); if (h) h.hidden = false; upd(); });
  view.querySelector('#dall')?.addEventListener('click', () => { items.forEach(x => { x.hidden = false; }); upd(); });
  mountRelated(view, ctx);
}
