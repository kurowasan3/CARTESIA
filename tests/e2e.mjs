// ブラウザでの通し操作（Playwright・Chromium、iPhone 幅 390×844）
//   node tests/e2e.mjs
// 主な画面と、v0.6 の学習記録の引き継ぎ、一部のデータだけ古いときの警告を確かめる。
import fs from 'fs';
import http from 'http';
import path from 'path';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
import { createMockSupabase } from './mock-supabase.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' };
let fakeDataVersion = null, fakeChunk = null;
const mock = createMockSupabase({ key: 'sb_publishable_e2e' });   // 同期のテスト用（このサーバーの /mock/ で応える）   // Service Worker のテスト用：index.json の dataVersion を差し替える
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  if (p.startsWith('/mock/')) {
    let body = ''; req.on('data', c => { body += c; });
    req.on('end', async () => {
      const r = await mock.handle({ method: req.method, url: req.url, headers: req.headers, body: body || null });
      res.writeHead(r.status, { 'Content-Type': 'application/json' }); res.end(r.body);
    });
    return;
  }
  if (p === '/js/config.js') {
    res.writeHead(200, { 'Content-Type': 'text/javascript' });
    const v = fs.readFileSync(path.join(root, 'js/config.js'), 'utf8').match(/FILE_VERSION = '([^']+)'/)[1];
    return res.end(`export const FILE_VERSION = '${v}';
export const SUPABASE_URL = 'http://localhost:${server.address().port}/mock';
export const SUPABASE_KEY = 'sb_publishable_e2e';`);
  }
  if (fakeDataVersion && p === '/data/index.json') {
    const d = JSON.parse(fs.readFileSync(path.join(root, p), 'utf8')); d.dataVersion = fakeDataVersion;
    if (fakeChunk) d.bodies.chunks[fakeChunk] = 'changed000';
    res.writeHead(200, { 'Content-Type': 'application/json' }); return res.end(JSON.stringify(d));
  }
  const f = path.join(root, p);
  if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
await new Promise(r => server.listen(0, r));
const U = `http://localhost:${server.address().port}/`;

let fail = 0, pass = 0;
const ok = (cond, msg) => { if (cond) pass++; else { fail++; console.log('FAIL', msg); } };
const browser = await chromium.launch();

async function newPage({ state = null, raw = null, route = null, sw = false } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, acceptDownloads: true, serviceWorkers: sw ? 'allow' : 'block' });
  if (state || raw !== null) await ctx.addInitScript((s) => { if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); localStorage.setItem('cartesia.v1', s); } }, raw !== null ? raw : JSON.stringify(state));
  const page = await ctx.newPage();
  page.errors = [];
  page.on('pageerror', e => page.errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') page.errors.push(m.text()); });
  page.on('dialog', d => d.accept());
  if (route) await route(page);
  return page;
}
const next = (page) => page.locator('button:has-text("次")').first().click();

// CARTESIAの問題データから、テストに使う問題（入力用の答えが単純なもの。data/f-*.json で確認済み）
const INDEX = JSON.parse(fs.readFileSync(path.join(root, 'data/index.json'), 'utf8'));
const FIELD_OF = Object.fromEntries(INDEX.problems.map(p => [p.id, p.f]));
const FIELD = Object.fromEntries(INDEX.fields.map(f => [f.key, f]));
const fieldChip = (id) => `${FIELD[FIELD_OF[id]].subject}・${FIELD[FIELD_OF[id]].name}`;
const P1 = 'OR-10-001', P1_ANS = ['3', '1', '2'];      // (1) 3 (2) 1 (3) 2
const P2 = 'OR-05-001', P2_ANS = ['2', '1'];            // (1) 2 (2) 1
const P3 = 'OR-10-002', P3_ANS = ['5', '3', '4'];      // (1) 5 (2) 3 (3) 4
const P1_FILE = `data/f-${FIELD_OF[P1]}.json`;     // 前の版（塊になる前）のアプリが読んでいた分野ごとの本文ファイル（今はサーバーに無い）
const FIXTURE = 'tests/fixtures/state-v0.6.json';       // v0.6 の記録（問題 ID をCARTESIAのものに置き換えた版）
const TECHS = JSON.parse(fs.readFileSync(path.join(root, 'data/techniques.json'), 'utf8')).techniques || [];
const CHUNK_OF = (id) => { const m = /^(.+)-(\d+)$/.exec(id); return m ? `${m[1]}-${Math.floor(+m[2] / INDEX.bodies.size)}` : null; };   // js/catalog.js の bodyFile と同じ規則
const P1_CHUNK = CHUNK_OF(P1);                          // P1 の本文の塊（data/b/<塊>.json）
const BODIES = (() => {   // 本文の塊をすべて読む（問題の図 fg・答えの図 af の有無を調べる）
  const out = {};
  for (const f of fs.readdirSync(path.join(root, 'data/b')).filter(f => f.endsWith('.json'))) {
    const d = JSON.parse(fs.readFileSync(path.join(root, 'data/b', f), 'utf8'));
    for (const [id, b] of Object.entries(d)) if (id !== '_meta') out[id] = b;
  }
  return out;
})();
const FIG_IDS = Object.entries(BODIES).filter(([, b]) => b.fg).map(([id, b]) => ({ id, fg: b.fg }));   // 問題の図（fg）がある問題（今は無い）
const AF_IDS = Object.entries(BODIES).filter(([, b]) => b.af).map(([id]) => id);                      // 答えの図（af）がある問題（今は無い）

try {
  // 1. 起動・今日・入力採点・判定がおかしい？・3問目の分野チップ（CARTESIAに内蔵問題は無い）
  {
    const page = await newPage();
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    ok(await page.locator('#lv').count() === 0 && (await page.locator('#lvopen').innerText()).includes('出題の設定'), 'ホームの難易度は「出題の設定」の行にまとめる');
    await page.click('#lvopen'); await page.waitForTimeout(300);
    ok(await page.locator('.c-sheet [role="dialog"]').count() === 1 && await page.evaluate(() => document.activeElement.closest('#lv') !== null), '出題の設定のシートが開き、フォーカスがシートの中へ');
    ok(await page.locator('#lv button').count() === 5, '難易度ボタンが5つ（基礎〜院試難関）');
    ok((await page.locator('#lv button').allInnerTexts()).join() === '基礎,標準,演習,院試,院試難関', `難易度名（${await page.locator('#lv button').allInnerTexts()}）`);
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    ok(await page.locator('.c-sheet').count() === 0 && await page.evaluate(() => document.activeElement.id) === 'lvopen', 'Esc でシートを閉じ、フォーカスが「出題の設定」に戻る');
    ok(await page.locator('.banner').count() === 0, '起動時に警告が出ない');
    await page.evaluate(`__lemma.open(['${P1}', '${P2}', '${P3}'])`); await page.waitForTimeout(800);
    ok((await page.locator('.chip').allInnerTexts()).some(t => t.includes('入力して採点')), '入力して採点のチップ');
    ok((await page.locator('.chip.val').allInnerTexts()).some(t => /頻出度 [高中低]/.test(t)), '頻出度のチップ');
    ok((await page.locator('.chip').allInnerTexts()).some(t => t.includes(fieldChip(P1))), `分野チップ（${fieldChip(P1)}）`);
    await page.locator('#conf button').nth(2).click();
    const inputs = page.locator('#inputs input');
    ok(await inputs.count() === P1_ANS.length, `${P1} の入力欄が ${P1_ANS.length}つ`);
    for (let i = 0; i < P1_ANS.length; i++) await inputs.nth(i).fill(P1_ANS[i]);
    await page.click('#judge'); await page.waitForTimeout(500);
    ok((await page.locator('.verdict').innerText()).includes('完答'), `${P1} を正しく答えて完答`);
    await next(page); await page.waitForTimeout(600);
    await page.locator('#conf button').nth(1).click();
    await page.locator('#inputs input').nth(0).fill(P2_ANS[0]);
    await page.locator('#inputs input').nth(1).fill('2');   // 2つ目だけ違う
    await page.click('#judge'); await page.waitForTimeout(400);
    ok((await page.locator('#feedback').innerText()).includes('2つのうち1つ正解'), '一部だけ正しいと「2つのうち1つ正解」');
    await page.click('#giveup'); await page.waitForTimeout(400);
    await page.locator('.dispute').first().click(); await page.waitForTimeout(300);
    ok((await page.locator('.verdict').innerText()).includes('完答'), '判定がおかしい？で完答に変わる');
    await next(page); await page.waitForTimeout(600);
    ok((await page.locator('.chip').allInnerTexts()).some(t => t.includes(fieldChip(P3))), `3問目 ${P3} の分野チップ（${fieldChip(P3)}）`);
    ok(await page.locator('#conf button').count() === 3, '3問目にも自信度ボタン');
    const st = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')));
    ok(st.pstat[P1] && st.pstat[P2], '結果が問題ID で記録される');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 2. 基礎だけのセット・計算・設定（テーマ・CSV）・グラフ・定着度
  {
    const page = await newPage();
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    // 出題の設定のシートで、基礎（data-l=0）だけを選んだ状態にする
    await page.click('#lvopen'); await page.waitForTimeout(300);
    if (!(await page.locator('#lv button[data-l="0"].on').count())) await page.click('#lv button[data-l="0"]');
    for (const k of ['1', '2', '3', '4']) if (await page.locator(`#lv button[data-l="${k}"].on`).count()) await page.click(`#lv button[data-l="${k}"]`);
    ok((await page.locator('#lv button.on').allInnerTexts()).join() === '基礎', '難易度を基礎だけにできる');
    ok((await page.locator('#lvopen').innerText()).includes('基礎・'), `シートで変えるとホームの要約も変わる（${await page.locator('#lvopen').innerText()}）`);
    await page.click('#lvdone'); await page.waitForTimeout(200);
    await page.click('#todaygo'); await page.waitForTimeout(1200);
    ok((await page.locator('.chip').allInnerTexts()).includes('基礎'), '基礎だけ選ぶと基礎の問題が出る');
    await page.goto(U + '#tools=drill'); await page.waitForTimeout(600);
    await page.locator('.drill-card').first().click(); await page.waitForTimeout(500);
    ok(await page.locator('.drill input').count() > 0, '計算トレーニングが始まる');
    await page.goto(U + '#settings'); await page.waitForTimeout(600);
    await page.locator('.segment.theme button:has-text("ダーク")').click();
    ok(await page.evaluate(() => document.documentElement.dataset.theme) === 'dark', 'ダークモード');
    await page.goto(U + '#tools=graph'); await page.waitForTimeout(800);
    ok(await page.locator('canvas').count() > 0, 'グラフ画面');
    await page.goto(U + '#map'); await page.waitForTimeout(600);
    ok((await page.locator('#view').innerText()).includes('定着度'), '定着度画面');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 3. v0.6 の学習記録を入れた端末
  {
    const old = JSON.parse(fs.readFileSync(path.join(root, FIXTURE), 'utf8'));
    const page = await newPage({ state: old });
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.goto(U + '#map'); await page.waitForTimeout(600);
    await page.goto(U + '#settings'); await page.waitForTimeout(600);
    const dl = page.waitForEvent('download');
    await page.click('#csvall');
    const csv = fs.readFileSync(await (await dl).path(), 'utf8');
    ok(csv.split('\n').filter(l => l.trim()).length === old.log.length + 1, `CSV に v0.6 の記録 ${old.log.length}件がすべて出る`);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(800);
    await page.locator('#conf button').nth(1).click();
    const all = page.locator('#inputs input');
    const wrong = ['4', ...P1_ANS.slice(1)];   // 1つ目だけ違う
    for (let i = 0; i < wrong.length; i++) await all.nth(i).fill(wrong[i]);
    await page.click('#judge'); await page.waitForTimeout(300);
    await page.click('#giveup'); await page.waitForTimeout(300);
    const st = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')));
    ok(Object.keys(old.pstat).every(k => st.pstat[k]), 'v0.6 の復習状態がすべて残る');
    ok(st.practice.fields.join() === old.practice.fields.join(), '選んでいた分野が残る');
    ok(st.log.length === old.log.length + 1, '学習記録が続きに足される');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 4. 一部の data/ だけ古い（P1 の本文の塊 b/<塊>.json の中身のハッシュが一覧と違う）
  {
    const page = await newPage({ route: (p) => p.route(`**/data/b/${P1_CHUNK}.json*`, async (r) => {
      const res = await r.fetch(); const d = await res.json(); d._meta = { h: 'old0000000' };
      await r.fulfill({ response: res, body: JSON.stringify(d) });
    }) });
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(800);
    const b = page.locator('.banner');
    ok(await b.count() === 1 && (await b.innerText()).includes(`data/b/${P1_CHUNK}.json`), `古い本文ファイル（data/b/${P1_CHUNK}.json）を読むと警告が出る`);
    ok(await page.locator('#inputs input').count() > 0, '警告が出ても問題は解ける');
  }
  // 5. 自己採点の前に解答・解説が出る／設定に「問題データ」が無い
  //    CARTESIAの問題はすべて入力用の答えを持つので、解答の形式を「自己採点」にして確かめる
  {
    const page = await newPage({ state: { settings: { answer: 'self' } } });
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(800);
    ok(await page.locator('#inputs').count() === 0 && (await page.locator('.chip').allInnerTexts()).includes('自己採点'), '自己採点の形式では入力欄なし・「自己採点」のチップ');
    await page.locator('#conf button').nth(1).click();
    await page.click('#reveal'); await page.waitForTimeout(400);
    const order = await page.evaluate(() => { const a = document.querySelector('#solbox'), b = document.querySelector('#self'); return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)); });
    ok(order, '自己採点の問題で、解答・解説が「どうだった？」より前に出る');
    await page.locator('#self button[data-g="full"]').click(); await page.waitForTimeout(300);
    ok(await page.locator('#solbox').count() === 1, '採点後も解答・解説は1つだけ');
    await page.goto(U + '#settings'); await page.waitForTimeout(500);
    ok(!(await page.locator('#view').innerText()).includes('問題データ'), '設定に「問題データ」の項目が無い');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 5a. 主ボタンの文字と背景のコントラスト（ライト・ダーク）：WCAG AA の 4.5:1 に近いこと
  for (const scheme of ['light', 'dark']) {
    const page = await newPage();
    await page.emulateMedia({ colorScheme: scheme });
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    const worst = await page.evaluate(() => {
      const rgb = (s) => s.match(/[\d.]+/g).slice(0, 3).map(Number);
      const lum = (c) => { const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
      return Math.min(...[...document.querySelectorAll('.hero:not(.alt), .btn.primary')].filter(e => e.offsetParent)
        .map(e => { const s = getComputedStyle(e); return cr(rgb(s.color), rgb(s.backgroundColor)); }));
    });
    ok(worst >= (scheme === 'dark' ? 4.5 : 4.2), `主ボタンの文字が読める（${scheme}：最小コントラスト ${worst.toFixed(2)}:1）`);
    await page.context().close();
  }
  // 5b. 今日の学習（v0.16）：今日の演習・中断と再開・自信なしの正解は早めに復習・類題・検索の絞り込み
  {
    const page = await newPage();
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    ok((await page.locator('h1').innerText()).trim() === '今日' && await page.locator('#todaygo').count() === 1, '今日の画面に「今日の演習を始める」');
    ok(await page.locator('#resume').count() === 0, '中断した演習がなければ「前回の続き」は出ない');
    ok(await page.locator('.first-run #firstgo').count() === 1, '初めての利用では「まず8問解いてみる」');
    await page.click('#todaygo'); await page.waitForTimeout(1500);
    ok(await page.locator('#conf button').count() === 3, '今日の演習が始まる');
    const first = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')).steps[0].pid);
    // 1問目：自己採点で「自信なし」→ 正解
    await page.click('#quit'); await page.waitForTimeout(500);
    await page.goto(U + '#settings'); await page.waitForTimeout(800);
    await page.click('#amode [data-m="self"]'); await page.waitForTimeout(300);
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    ok(await page.locator('#resume').count() === 1, 'まだ答えていなくても、始めた演習は「前回の続き」に出る');
    await page.click('#resume'); await page.waitForTimeout(1500);
    const cur = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')));
    ok(cur.i === 0 && cur.steps[0].pid === first, '再開すると1問目から');
    await page.locator('#conf button').nth(0).click();
    await page.click('#reveal'); await page.waitForTimeout(400);
    await page.locator('#self button[data-g="full"]').click(); await page.waitForTimeout(400);
    const g = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.at(-1));
    ok(g.c === 'low' && g.ok && g.g === 2, `自信なしで正解 → 早めに復習（grade ${g.g}）`);
    ok((await page.locator('.conf-note').innerText()).includes('早めに復習'), '自信なしで正解したときの一言');
    const nSteps = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')).steps.length);
    // 類題：同じ分野・難易度の差1以内・共通のタグがある問題（catalog.js の similarTo。解法カードが無いのでタグだけ）。
    // 今日の演習の1問目は毎回変わるので、類題の候補が無い問題なら、ボタンが出ないことを確かめて「次へ」で進む
    const steps0 = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')).steps.map(s => s.pid));
    const e0 = INDEX.problems.find(p => p.id === first);
    const hasSim = INDEX.problems.some(p => p.f === e0.f && !steps0.includes(p.id) && Math.abs(p.lv - e0.lv) <= 1 && (p.tg || []).some(t => (e0.tg || []).includes(t)));
    if (hasSim) {
      ok(await page.locator('#similar').count() === 1, `類題のボタンが出る（${first}）`);
      await page.click('#similar'); await page.waitForTimeout(1200);
      const s2 = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')));
      ok(s2.steps.length === nSteps + 1 && s2.i === 1, '類題を1問追加すると次の問題に入る');
    } else {
      ok(await page.locator('#similar').count() === 0, `類題の候補が無い問題（${first}）では類題のボタンを出さない`);
      await page.click('#next'); await page.waitForTimeout(1200);
    }
    // 中断して再開すると2問目（類題）から
    await page.click('#quit'); await page.waitForTimeout(800);
    ok((await page.locator('#resume').innerText()).includes('2問目から'), '中断すると「前回の続き」が2問目から');
    await page.click('#resume'); await page.waitForTimeout(1500);
    ok(await page.locator('#conf button').count() === 3, '前回の続きから再開できる');
    // 確実なのに不正解 → 注意
    await page.locator('#conf button').nth(2).click();
    await page.click('#reveal'); await page.waitForTimeout(400);
    await page.locator('#self button[data-g="none"]').click(); await page.waitForTimeout(400);
    ok((await page.locator('.conf-note.warn').count()) === 1, '確実なのに不正解のときは思い込みの確認を促す');
    // 検索の絞り込み：間違えた問題
    await page.click('#quit'); await page.waitForTimeout(600);
    await page.goto(U + '#search=' + encodeURIComponent('a')); await page.waitForTimeout(1500);
    await page.selectOption('#sfilter', 'wrong'); await page.waitForTimeout(1200);
    const wrongIds = await page.$$eval('.res-row', els => els.map(x => x.dataset.pid));
    const wrongAll = await page.evaluate(() => { const m = new Map(); for (const l of JSON.parse(localStorage.getItem('cartesia.v1')).log) m.set(l.p, l.g); return [...m].filter(([, g]) => g < 3).map(([p]) => p); });
    ok(wrongAll.length >= 1 && wrongIds.every(id => wrongAll.includes(id)), `検索で「間違えた」に絞れる（${wrongIds.length}件）`);
    await page.selectOption('#sfilter', 'all'); await page.waitForTimeout(800);
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 5c. 解法カード（v0.17）：一覧・カード・カードから演習・解説から解法へ・検索で解法が出る・定着度の解法ごとの習熟
  //     CARTESIAの解法カードは今は 0 枚。カードが無いときは「無いときの正しい振る舞い」を確かめ、
  //     カードが入ったら（data/techniques.json の techniques が空でなくなったら）元の検査が働く
  if (TECHS.length) {
    const T = TECHS.slice().sort((a, b) => (b.main || []).length - (a.main || []).length)[0];   // 主な問題がいちばん多いカード
    const TN = T.name.replace(/\$[^$]*\$/g, '').trim().slice(0, 4) || T.name;                   // 名前の一部（数式は除く）
    const page = await newPage();
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.click('#techlink'); await page.waitForTimeout(1500);
    ok(await page.locator('.tech-row').count() === TECHS.length, `解法の一覧（${await page.locator('.tech-row').count()}枚）`);
    await page.fill('#tq', TN); await page.click('#tform button'); await page.waitForTimeout(800);
    ok(await page.locator('.tech-row').count() >= 1 && (await page.locator('.tech-row').allInnerTexts()).some(t => t.includes(TN)), `解法を名前で探せる（${TN}）`);
    await page.goto(U + '#tech=' + T.id); await page.waitForTimeout(1500);
    ok((await page.locator('h1').innerText()).includes(TN) && await page.locator('.tech-dl dt').count() >= 2, '解法カードに本質・使う場面・発想の起点');
    ok(await page.locator('details.tech-lv').count() >= 1, '難易度別の問題');
    if (await page.locator('.tech-dl a.chip.tech').count()) {
      await page.locator('.tech-dl a.chip.tech').first().click(); await page.waitForTimeout(800);
      ok(page.url().includes('#tech=') && !page.url().endsWith('#tech=' + T.id), '関連する解法へ移れる');
    }
    await page.goto(U + '#settings'); await page.waitForTimeout(800);
    await page.click('#amode [data-m="self"]'); await page.waitForTimeout(300);
    await page.goto(U + '#tech=' + T.id); await page.waitForTimeout(1500);
    await page.click('#tgo'); await page.waitForTimeout(1500);
    const pid = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')).steps[0].pid);
    ok((await page.locator('.why').innerText()).includes(TN), '解法カードからの演習で出題の理由を表示');
    ok(await page.locator('#conf button').count() === 3, `解法カードから演習が始まる（${pid}）`);
    await page.locator('#conf button').nth(1).click(); await page.click('#reveal'); await page.waitForTimeout(600);
    const chips = await page.locator('.tech-chips a').allInnerTexts();
    ok(chips.some(t => t.includes(TN)), `解説に「この問題の解法」（${chips}）`);
    await page.locator('#self button[data-g="none"]').click(); await page.waitForTimeout(400);
    ok(await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.at(-1).k === 't'), '解法カードから解いた記録に k:t');
    await page.click('#quit'); await page.waitForTimeout(500);
    await page.goto(U + '#tech=' + T.id); await page.waitForTimeout(1500);
    ok((await page.locator('.tech-page .panel .chip.st').innerText()).includes('学習中'), '1問解いた解法は「学習中」');
    ok((await page.locator('.tech-page .panel').innerText()).includes('1問を解いた') && await page.locator('#twrong').count() === 1, '解法カードに自分の結果と「間違えた問題を解き直す」');
    await page.goto(U + '#search=' + encodeURIComponent(TN)); await page.waitForTimeout(1500);
    ok(await page.locator('.tech-hits .tech-row').count() >= 1, '検索で解法カードが出る');
    const F = TECHS.find(t => (t.former || []).length);
    if (F) {
      await page.goto(U + '#tech=' + F.former[0]); await page.waitForTimeout(1200);
      ok(page.url().endsWith('#tech=' + F.id), '旧 ID のリンクは新しいカードへ');
    }
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    const plan = await page.locator('#todaygo span').innerText();
    ok(/復習|解法|新しい問題/.test(plan), `今日の演習の説明に中身（${plan}）`);
    await page.click('#todaygo'); await page.waitForTimeout(1500);
    ok((await page.locator('.why').count()) === 1, '今日の演習で出題の理由を表示');
    // 解法の想起（任意）：主な解法がある問題なら解答後に聞き、答えを記録に残す
    let asked = false;
    for (let k = 0; k < 8 && !asked; k++) {
      await page.locator('#conf button').nth(1).click(); await page.click('#reveal'); await page.waitForTimeout(500);
      await page.locator('#self button[data-g="full"]').click(); await page.waitForTimeout(500);
      if (await page.locator('#recall').count()) {
        asked = true;
        await page.locator('#recall [data-r="3"]').click(); await page.waitForTimeout(300);
        ok(await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.at(-1).r === 3), '「解法が浮かばなかった」を記録に残す');
        ok((await page.locator('#recallmsg').innerText()).includes('着眼点'), '浮かばなかったときは着眼点へ案内');
      } else if (await page.locator('#next').count()) { await page.click('#next'); await page.waitForTimeout(1200); }
      else break;
    }
    ok(asked, '主な解法がある問題で、解答後に解法を思いついたかを聞く');
    await page.click('#quit'); await page.waitForTimeout(500);
    await page.goto(U + '#map'); await page.waitForTimeout(1500);
    ok((await page.locator('#view').innerText()).includes('解法の習熟') && await page.locator('.st-counts').count() === 1, '定着度に解法の習熟（状態ごとの数）');
    ok(await page.locator('.next-acts .next-act').count() >= 1 && (await page.locator('.next-acts').innerText()).includes('保留'), '記録が少ないうちは「次にやること」で判定を保留と伝える');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  } else {
    // 解法カードが無いとき：入口を出さない・一覧は準備中・カードの URL は「見つかりません」・
    // 推薦理由・解説・検索に解法が出ない・解法の想起を聞かない・定着度に状態ごとの数を出さない
    const page = await newPage({ state: { settings: { answer: 'self' } } });
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    ok(await page.locator('#techlink').count() === 0, 'カードが無い：ホームに「解法から選ぶ」を出さない');
    await page.goto(U + '#techs'); await page.waitForTimeout(1200);
    ok((await page.locator('#view').innerText()).includes('準備中') && await page.locator('.tech-row').count() === 0 && await page.locator('#tform').count() === 0, 'カードが無い：解法の一覧は「準備中」');
    await page.goto(U + '#tech=energy'); await page.waitForTimeout(1000);
    ok((await page.locator('#view').innerText()).includes('見つかりません'), 'カードが無い：#tech= のリンクは「見つかりません」');
    await page.goto(U + '#search=' + encodeURIComponent('エネルギー')); await page.waitForTimeout(1500);
    ok(await page.locator('.res-row').count() > 0 && await page.locator('.tech-hits').count() === 0, 'カードが無い：検索で問題は出て、解法カードは出ない');
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    const plan = await page.locator('#todaygo span').innerText();
    ok(/復習|新しい問題/.test(plan) && !/要復習の解法|新しい解法|違う文脈/.test(plan), `カードが無い：今日の演習の内訳に解法の分が無い（${plan}）`);
    await page.click('#todaygo'); await page.waitForTimeout(1500);
    ok((await page.locator('.why').count()) === 1, '今日の演習で出題の理由を表示');
    const whys = [];
    let recall = 0, techChips = 0, n = 0;
    for (let k = 0; k < 4; k++) {
      if (!(await page.locator('#conf button').count())) break;
      whys.push(await page.locator('.why').innerText().catch(() => ''));
      await page.locator('#conf button').nth(1).click(); await page.click('#reveal'); await page.waitForTimeout(500);
      techChips += await page.locator('.tech-chips').count();
      await page.locator('#self button').first().click(); await page.waitForTimeout(500);
      recall += await page.locator('#recall').count(); n++;
      if (await page.locator('#next').count()) { await page.click('#next'); await page.waitForTimeout(1200); } else break;
    }
    ok(n >= 2 && whys.every(w => w && !w.includes('解法')), `カードが無い：出題の理由に解法が出ない（${whys.join(' / ')}）`);
    ok(techChips === 0, 'カードが無い：解説に「この問題の解法」を出さない');
    ok(recall === 0, 'カードが無い：解法を思いついたかを聞かない');
    const logK = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.map(l => l.r));
    ok(logK.every(r => r === undefined), 'カードが無い：記録に想起（r）が付かない');
    await page.click('#quit'); await page.waitForTimeout(500);
    await page.goto(U + '#map'); await page.waitForTimeout(1500);
    ok(await page.locator('.st-counts').count() === 0, 'カードが無い：定着度に解法の状態ごとの数を出さない');
    ok(await page.locator('.next-acts .next-act').count() >= 1 && (await page.locator('.next-acts').innerText()).includes('保留'), '記録が少ないうちは「次にやること」で判定を保留と伝える');
    ok(!(await page.locator('.next-acts').innerText()).includes('解法カードを開く'), 'カードが無い：「次にやること」に解法カードを勧めない');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 6. 検索・問題セット・共有リンク・得意苦手の図
  {
    const old = JSON.parse(fs.readFileSync(path.join(root, FIXTURE), 'utf8'));
    const page = await newPage({ state: old });
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    ok((await page.locator('#setslink').innerText()).includes('セット'), '今日の画面に問題セットの行（セットの数）');
    await page.click('#setslink'); await page.waitForTimeout(1200);
    ok(page.url().endsWith('#sets') && await page.locator('#sets .set-card').count() >= 3, '問題セットの一覧（#sets）');
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.click('.subj-cell[data-s="化学熱力学"]'); await page.waitForTimeout(800);
    ok(page.url().endsWith('#practice=' + encodeURIComponent('化学熱力学')) && await page.locator('.unit-row').count() >= 5, 'ホームの科目の格子から、その科目の分野の一覧へ');
    await page.locator('.unit-row').first().click(); await page.waitForTimeout(1200);
    ok(await page.locator('#conf button').count() === 3, '分野を1つ押すとすぐ演習が始まる（以前のホームと同じ）');
    await page.click('#quit'); await page.waitForTimeout(400);
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.fill('#sq', '平衡定数'); await page.press('#sq', 'Enter'); await page.waitForTimeout(1500);
    const n = await page.locator('.res-row').count();
    ok(n > 0 && (await page.locator('#sres').innerText()).includes('見つかりました'), `検索「平衡定数」で結果が出る（${n}件表示）`);
    await page.selectOption('#ssort', 'freq'); await page.waitForTimeout(1200);
    const fr = await page.$$eval('.res-row .chip.val', els => els.map(x => ({ '高': 3, '中': 2, '低': 1 })[x.textContent.slice(-1)]));
    ok(fr.length > 1 && fr.every((v, i) => !i || fr[i - 1] >= v), `頻出度順に並べ替えられる（${fr.join('')}）`);
    await page.selectOption('#ssort', 'hard'); await page.waitForTimeout(1200);
    const lv = await page.$$eval('.res-row .chip[class*="lv"]', els => els.map(x => +x.className.match(/lv(\d)/)[1]));
    ok(lv.length > 1 && lv.every((v, i) => !i || lv[i - 1] >= v), `難しい順に並べ替えられる（${lv.join('')}）`);
    {
      // 難易度を基礎〜演習に絞っても，問題番号で探せば院試難関の問題が出る。絞り込みで外れた数も示す
      const LV4 = INDEX.problems.find(e => e.lv === 4).id, LV2 = INDEX.problems.find(e => e.lv === 2 && e.id !== LV4).id;
      const pr0 = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).practice.levels);
      const offed = [];
      for (const c of ['lv3', 'lv4']) if (await page.locator('.toolbar .tog.on.' + c).count()) { await page.locator('.toolbar .tog.' + c).first().click(); offed.push(c); await page.waitForTimeout(300); }
      await page.goto(U + '#search=' + encodeURIComponent(LV4)); await page.waitForTimeout(1200);
      ok(await page.locator(`.res-row[data-pid="${LV4}"]`).count() === 1, `難易度を絞っていても問題番号の検索で出る（${LV4}）`);
      await page.selectOption('#ssort', 'easy'); await page.waitForTimeout(800);
      await page.goto(U + '#search=' + encodeURIComponent('平衡定数')); await page.waitForTimeout(1200);
      ok((await page.locator('#sres').innerText()).includes('選んでいない難易度に、ほかに'), '難易度で外れた問題の数を示す');
      await page.goto(U + '#search=' + encodeURIComponent(LV2 + ' ')); await page.waitForTimeout(1200);
      ok(await page.locator('.res-row').first().getAttribute('data-pid') === LV2, `並べ方を変えても問題番号の一致が先頭（${LV2}）`);
      for (const c of offed) { await page.locator('.toolbar .tog.' + c).first().click(); await page.waitForTimeout(300); }
      await page.selectOption('#ssort', 'rel'); await page.waitForTimeout(500);
      ok(JSON.stringify(await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).practice.levels)) === JSON.stringify(pr0), `難易度の選択を元に戻した（${pr0}）`);
      await page.goto(U + '#search=' + encodeURIComponent('平衡定数')); await page.waitForTimeout(1200);
      await page.selectOption('#ssort', 'hard'); await page.waitForTimeout(800);
    }
    await page.click('#sgo'); await page.waitForTimeout(1000);
    ok(await page.locator('#conf button').count() === 3, '検索結果から演習が始まる');
    const COL = JSON.parse(fs.readFileSync(path.join(root, 'data/collections.json'), 'utf8')).collections[0].id;
    await page.goto(U + '#set=' + COL); await page.waitForTimeout(1500);
    ok(page.url().endsWith('#today') && await page.locator('#conf button').count() === 3, '#set= のリンクで問題セットが始まる');
    await page.goto(U + `#ids=${P3},q01`); await page.waitForTimeout(1500);   // q01（受験数学版の内蔵問題）はCARTESIAに無いので飛ばされる
    ok((await page.locator('.chip').allInnerTexts()).some(t => t.includes(fieldChip(P3))), '#ids= のリンクで指定の問題が出る');
    ok(await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1')).steps.map(s => s.pid).join()) === P3, '#ids= の無い問題ID（q01）は飛ばす');
    await page.goto(U + '#map'); await page.waitForTimeout(800);
    const fields = JSON.parse(fs.readFileSync(path.join(root, 'data/index.json'), 'utf8')).fields.length;
    ok(await page.locator('.strength svg.radar').count() === 1 && await page.locator('.strength .tile').count() === fields, `得意・苦手の図（レーダー＋${fields}分野のタイル）`);
    await page.locator('.strength .tile').first().click(); await page.waitForTimeout(1000);
    ok(await page.locator('#conf button').count() === 3, 'タイルをタップするとその分野の演習');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
  }
  // 7. Service Worker：データ用キャッシュが版で分かれ、版が変わると古い本文が捨てられる。オフラインでも開いた分野は解ける
  {
    const page = await newPage({ sw: true });
    await page.goto(U + '#today');
    await page.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 15000 }).catch(() => {});
    await page.reload(); await page.waitForTimeout(1200);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(1200);
    const v = JSON.parse(fs.readFileSync(path.join(root, 'data/index.json'), 'utf8')).dataVersion;
    const keys = await page.evaluate(async () => caches.keys());
    ok(keys.includes('cartesia-data-' + v) && keys.some(k => k.startsWith('cartesia-v')), `コード用とデータ用のキャッシュが分かれる ${keys}`);
    const chunkURL = `data/b/${P1_CHUNK}.json?h=${INDEX.bodies.chunks[P1_CHUNK]}`;
    ok(keys.includes('cartesia-chunks') && await page.evaluate(async (u) => !!(await (await caches.open('cartesia-chunks')).match(u)), chunkURL), '開いた問題の本文の塊がキャッシュされる');
    ok(!(await page.evaluate(async (f) => !!(await caches.match(f)), P1_FILE)), '分野ごとの本文ファイルは読まない');
    // キャッシュの塊が壊れていたら（中身のハッシュが一覧と違う）：その項目を消して読み直す。警告は出さず，本文は正しい
    await page.evaluate(async ([u, id]) => { const c = await caches.open('cartesia-chunks'); const d = await (await c.match(u)).json(); d._meta.h = 'broken0000'; d[id].q = '<p>壊れた本文</p>'; await c.put(u, new Response(JSON.stringify(d), { headers: { 'Content-Type': 'application/json' } })); }, [chunkURL, P1]);
    await page.goto(U + '#today'); await page.reload(); await page.waitForTimeout(1200);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(1200);
    ok(!(await page.locator('.qhtml').first().innerText()).includes('壊れた本文') && await page.locator('.banner').count() === 0, '壊れた塊のキャッシュは読み直して使う（警告なし）');
    ok(await page.evaluate(async (u) => (await (await (await caches.open('cartesia-chunks')).match(u)).json())._meta.h, chunkURL) === INDEX.bodies.chunks[P1_CHUNK], '読み直した塊でキャッシュが直る');
    await page.context().setOffline(true);
    await page.goto(U + '#today'); await page.waitForTimeout(1200);
    await page.evaluate(`__lemma.open(['${P1}'])`); await page.waitForTimeout(1200);
    ok(await page.locator('#inputs input').count() === P1_ANS.length, 'オフラインでも開いた分野の問題が解ける');
    // 前の版（塊になる前）のアプリが読む分野ごとの f-*.json：サーバーには無いので，Service Worker が塊から組み立てて返す
    //   P1 の分野は2つの塊にまたがるので，オフラインで P1 の塊しか無いときは組み立てられない
    const nField = INDEX.problems.filter(e => e.f === FIELD_OF[P1]).length;
    // CARTESIA：分野の問題が20問以下なら1つの塊に収まるので，オフラインでも組み立てられる
    const multiChunk = new Set(INDEX.problems.filter(e => e.f === FIELD_OF[P1]).map(e => CHUNK_OF(e.id))).size >= 2;
    const legacyOff = await page.evaluate(async (f) => { const r = await fetch(f); return r.ok ? Object.keys(await r.json()).filter(k => k !== '_meta') : r.status; }, P1_FILE).catch(() => 'error');
    if (multiChunk) ok(legacyOff === 'error', `オフラインで塊がそろわないときは，一部だけの ${P1_FILE} を返さず失敗にする（${legacyOff}）`);
    else ok(Array.isArray(legacyOff) && legacyOff.length === nField, `P1 の分野は1つの塊に収まるので，オフラインでも ${P1_FILE} を組み立てて返す（${legacyOff}）`);
    await page.context().setOffline(false);
    const legacy = await page.evaluate(async (f) => { const r = await fetch(f); const d = await r.json(); return [r.status, Object.keys(d).filter(k => k !== '_meta').length, d._meta && d._meta.dataVersion]; }, P1_FILE);
    ok(legacy[0] === 200 && legacy[1] === nField && legacy[2] === v, `前の版のアプリが読む ${P1_FILE} を塊から組み立てて返す（${legacy[1]}/${nField}問）`);
    fakeDataVersion = 'e2enewversion';
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    await page.evaluate(async () => fetch('data/index.json', { cache: 'no-cache' }));
    await page.waitForTimeout(500);
    const keys2 = await page.evaluate(async () => caches.keys());
    ok(keys2.includes('cartesia-data-e2enewversion') && !keys2.includes('cartesia-data-' + v), `データの版が変わると古いデータ用キャッシュを消す ${keys2}`);
    ok(await page.evaluate(async (u) => !!(await (await caches.open('cartesia-chunks')).match(u)), chunkURL), '中身の変わらない塊は，データの版が変わってもキャッシュに残る');
    fakeChunk = P1_CHUNK;
    await page.evaluate(async () => fetch('data/index.json', { cache: 'no-cache' }));
    await page.waitForTimeout(500);
    ok(!(await page.evaluate(async (u) => !!(await (await caches.open('cartesia-chunks')).match(u)), chunkURL)), '中身が変わった塊の古いキャッシュは消す');
    fakeChunk = null;
    fakeDataVersion = null;
  }
  // 7b. 本文の分割読み込み（v0.32）：必要な塊だけ・二重に読まない・失敗したら再試行・検索は全問題・戻る
  {
    const idx = JSON.parse(fs.readFileSync(path.join(root, 'data/index.json'), 'utf8'));
    const chunkOf = CHUNK_OF;   // CARTESIAに内蔵問題は無いので、すべての問題に本文の塊がある
    const page = await newPage();
    const got = [];
    page.on('request', r => { const u = new URL(r.url()); if (u.pathname.includes('/data/')) got.push(u.pathname.split('/data/')[1]); });
    await page.goto(U + '#today'); await page.waitForTimeout(1500);
    ok(got.every(f => !f.startsWith('b/') && !f.startsWith('f-')), `起動時は本文を読まない（${got.join(' ')}）`);
    got.length = 0;
    await page.click('#firstgo'); await page.waitForTimeout(1500);
    const sess = await page.evaluate(() => JSON.parse(localStorage.getItem('cartesia.session.v1') || 'null'));
    const pids = (sess ? sess.steps : []).map(st => st.pid).filter(Boolean);
    const want = new Set(pids.filter(id => idx.problems.some(e => e.id === id)).map(id => 'b/' + chunkOf(id) + '.json'));
    const read = got.filter(f => f.startsWith('b/') || f.startsWith('f-'));
    ok(pids.length === 8 && read.length && read.length <= 8, `初回の8問で読む本文ファイルは8個まで（${read.length}個）`);
    ok(read.every(f => want.has(f)) && [...want].every(f => read.includes(f)), '読むのは出題する問題の塊だけ（全部そろう）');
    ok(new Set(read).size === read.length, '同じ塊を二度読まない');
    ok(!read.some(f => f.startsWith('f-')), '分野ごとの大きなファイルは読まない');
    const fieldsMixed = new Set(pids.map(id => idx.problems.find(e => e.id === id)?.f).filter(Boolean)).size;
    ok(fieldsMixed >= 3, `分野を混ぜた出題のまま（${fieldsMixed}分野）`);
    const kb = (await Promise.all(read.map(f => fs.promises.stat(path.join(root, 'data', f)).then(x => x.size)))).reduce((a, b) => a + b, 0) / 1024;
    const allKb = fs.readdirSync(path.join(root, 'data/b')).reduce((a, f) => a + fs.statSync(path.join(root, 'data/b', f)).size, 0) / 1024;
    ok(kb < allKb / 5, `初回8問の本文は全体の1/5未満（${Math.round(kb)}KB / ${Math.round(allKb)}KB）`);
    // 同じ問題をもう一度開いても読み直さない
    got.length = 0;
    await page.evaluate((ids) => __lemma.open(ids), pids.slice(0, 3)); await page.waitForTimeout(1000);
    ok(!got.some(f => f.startsWith('b/')), '読み込み済みの問題は通信せずに開く');
    await page.click('#quit').catch(() => {}); await page.waitForTimeout(400);
    // 読み込みに失敗したら，理由と「もう一度読み込む」。押すと読み直して始まる（学習記録はそのまま）
    const logBefore = await page.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    // まだ読んでいない塊の問題を3つ（読み込みの失敗・オフライン・検索）。どれも別の塊
    const usedChunks = new Set(pids.map(chunkOf));
    const fresh = [];
    for (const e of idx.problems) { const c = chunkOf(e.id); if (!usedChunks.has(c) && !fresh.some(x => chunkOf(x) === c)) fresh.push(e.id); if (fresh.length === 3) break; }
    const [target, unread, SID] = fresh;
    await page.route('**/data/b/' + chunkOf(target) + '.json*', r => r.abort());
    await page.evaluate((id) => __lemma.open([id]), target); await page.waitForTimeout(1000);
    ok(await page.locator('.load-failed #lretry').count() === 1 && (await page.locator('.load-failed').innerText()).includes('読み込めませんでした'), '読み込みの失敗を画面に出す（もう一度読み込む）');
    await page.unroute('**/data/b/' + chunkOf(target) + '.json*');
    await page.click('#lretry'); await page.waitForTimeout(1200);
    ok(await page.locator('#conf button').count() === 3 && (await page.locator('.qhtml').first().innerText()).length > 10, '「もう一度読み込む」で問題が開く');
    ok(await page.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length) === logBefore, '失敗と再試行で学習記録は変わらない');
    await page.click('#quit').catch(() => {}); await page.waitForTimeout(400);
    // オフラインで，まだ読んでいない問題：オフラインと分かる表示。「今日の学習へ戻る」
    await page.context().setOffline(true);
    await page.evaluate((id) => __lemma.open([id]), unread); await page.waitForTimeout(1000);
    ok((await page.locator('.load-failed').innerText()).includes('オフライン'), 'オフラインのときはそう表示する');
    await page.click('#lback'); await page.waitForTimeout(800);
    ok(await page.locator('#todaygo, #firstgo').count() >= 1, '「今日の学習へ戻る」で戻れる');
    await page.context().setOffline(false);
    page.errors.length = 0;   // 上でわざと起こした通信の失敗（コンソールの Failed to load resource）は数えない
    // 検索：まだ本文を読んでいない問題も番号・科目名で見つかり，開くとその塊だけ読む
    got.length = 0;
    await page.goto(U + '#search=' + encodeURIComponent(SID)); await page.waitForTimeout(1500);
    ok(await page.locator(`.res-row[data-pid="${SID}"]`).count() === 1 && !got.some(f => f.startsWith('b/')), `検索は本文を読まずに全問題から探す（軽い索引・${SID}）`);
    await page.click(`.res-row[data-pid="${SID}"]`); await page.waitForTimeout(1200);
    ok(got.filter(f => f.startsWith('b/')).join() === 'b/' + chunkOf(SID) + '.json', `検索結果から開くと，その問題の塊だけ読む（${got.filter(f => f.startsWith('b/'))}）`);
    ok((await page.locator('.pid').first().innerText()).includes(SID), '検索結果から正しい問題が開く');
    await page.goBack(); await page.waitForTimeout(1200);
    ok(await page.locator(`.res-row[data-pid="${SID}"]`).count() === 1, 'ブラウザの戻るで検索結果に戻る');
    ok(page.errors.length === 0, `ページのエラーなし ${page.errors}`);
    await page.context().close();
  }
  // 8. アカウントと同期：2台の端末でログインすると記録が合わさる（にせ Supabase）
  {
    const old = JSON.parse(fs.readFileSync(path.join(root, FIXTURE), 'utf8'));
    const login = async (page) => {
      await page.goto(U + '#settings'); await page.waitForTimeout(1500);
      await page.fill('#acct-email', 'me@example.com'); await page.click('#acct-send'); await page.waitForTimeout(500);
      await page.fill('#acct-code', '000000'); await page.click('#acct-verify'); await page.waitForTimeout(500);
      const wrong = await page.locator('#acct-err').innerText();
      await page.fill('#acct-code', '123456'); await page.click('#acct-verify'); await page.waitForTimeout(1500);
      // 端末とアカウントの両方に記録があるときは、合わせるかを聞かれる
      page.asked = await page.locator('.chooser').count() > 0;
      if (page.asked) { await page.click('.chooser [data-k="merge"]'); await page.waitForTimeout(1500); }
      return wrong;
    };
    const A = await newPage({ state: { ...old, log: old.log.slice(0, 25) } });
    const wrong = await login(A);
    ok(/コード/.test(wrong), '違うコードでは日本語のエラーが出る');
    ok((await A.locator('#acct').innerText()).includes('me@example.com') && (await A.locator('#acct-state').innerText()).includes('最後の同期'), '端末A：ログインして同期できる');
    const B = await newPage({ state: { ...old, log: old.log.slice(20) } });
    await login(B);
    ok(!A.asked && B.asked, 'ログイン時：アカウントにも端末にも記録があるときだけ、合わせるかを聞く');
    const nB = await B.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    ok(nB === old.log.length, `端末B：両方の端末の記録が合わさる（${nB}件）`);
    await A.click('#acct-now'); await A.waitForTimeout(1500);
    const nA = await A.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    ok(nA === old.log.length, '端末A：「今すぐ同期」で端末Bの記録も入る');
    // 解いたあとは自動で同期の予約が入る（ここでは画面を閉じたときの同期で確かめる）
    await A.evaluate(`__lemma.open(['${P3}'])`); await A.waitForTimeout(800);
    await A.locator('#conf button').nth(1).click();
    const inp = A.locator('#inputs input');
    for (let i = 0; i < P3_ANS.length; i++) await inp.nth(i).fill(P3_ANS[i]);
    await A.click('#judge'); await A.waitForTimeout(500);
    await A.evaluate(() => { Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); });
    await A.waitForTimeout(1500);
    const srv = [...mock.rows.values()][0].state.log.map(l => l.p);
    ok(srv.includes(P3), 'アプリを閉じるときに、解いた結果がサーバーに送られる');
    await A.goto(U + '#settings'); await A.waitForTimeout(1200);
    await A.click('#acct-out'); await A.waitForTimeout(300);
    await A.click('.chooser [data-k="keep"]'); await A.waitForTimeout(1200);
    ok(await A.locator('#acct-email').count() === 1 && (await A.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length)) > 0, 'ログアウトしても端末の記録は残る');
    await B.goto(U + '#settings'); await B.waitForTimeout(1200);
    await B.click('#acct-del'); await B.waitForTimeout(1200);
    ok(mock.rows.size === 0 && mock.users.size === 0, '退会でサーバーの記録とアカウントが消える');
    const real = (es) => es.filter(e => !/status of 403/.test(e));   // わざと違うコードを入れたときの 403 は除く
    ok(real(A.errors).length === 0 && real(B.errors).length === 0, `ページのエラーなし ${A.errors} ${B.errors}`);
  }
  // 9b. 図鑑・ツール・「関連」パネル（v0.3）
  {
    const page = await newPage();
    await page.goto(U + '#today'); await page.waitForTimeout(1000);
    ok((await page.locator('.tabbar a').evaluateAll(xs => xs.map(x => x.dataset.tab))).join() === 'today,atlas,tools,map,settings', 'タブは 今日・図鑑・ツール・定着度・設定の5つ');
    await page.goto(U + '#drill'); await page.waitForTimeout(800);
    ok(page.url().endsWith('#tools=drill') && await page.locator('.drill-card').count() > 0, '旧 URL #drill は「ツール」の計算トレーニングへ');
    ok(await page.locator('.tabbar a.on').getAttribute('data-tab') === 'tools', '旧 URL #drill で開くと「ツール」のタブが選ばれる');
    // v0.3.1：計算トレーニングは化学の7種目＋ミックス（微分・積分は出さない。drill.js は共通のまま）
    const dk = await page.locator('.drill-card').evaluateAll(xs => xs.map(x => x.dataset.t));
    ok(dk.join() === 'mol,ph,gas,kin,thermo,spec,mat,mix', `計算トレーニング：化学の7種目とミックスだけ（${dk}）`);
    ok(!(await page.locator('.drill-grid').innerText()).includes('微分') && !(await page.locator('.drill-grid').innerText()).includes('積分'), '計算トレーニング：微分・積分が表示されない');
    // v0.3.1：pH の欄は絶対誤差（AN-01-003 (3) pH 8.72 に 8.55 は不正解、8.74 は正解）
    await page.goto(U + '#ids=AN-01-003'); await page.waitForTimeout(1500);
    await page.locator('#conf button').nth(1).click();
    {
      const inp = page.locator('#inputs input');
      ok(await inp.count() === 3, `AN-01-003 の入力欄が3つ（${await inp.count()}）`);
      await inp.nth(0).fill('2.87'); await inp.nth(1).fill('4.74'); await inp.nth(2).fill('8.55');
      await page.click('#judge'); await page.waitForTimeout(400);
      ok((await page.locator('#feedback').innerText()).includes('3つのうち2つ正解'), 'pH 8.72 の欄に 8.55 は不正解（絶対誤差 ±0.03）');
      await page.locator('#inputs input').nth(2).fill('8.74');
      await page.click('#judge'); await page.waitForTimeout(500);
      ok((await page.locator('#feedback').innerText()).includes('正解（2回目以降）'), 'pH 8.72 の欄に 8.74 は正解（(4) は自己採点）');
    }
    // v0.3.1：SP-02-004 (3) は「最大の v」と「準位の数」の2つの欄
    await page.goto(U + '#ids=SP-02-004'); await page.waitForTimeout(1500);
    await page.locator('#conf button').nth(1).click();
    {
      const inp = page.locator('#inputs input');
      ok(await inp.count() === 4, `SP-02-004 の入力欄が4つ（(3) が2つ）（${await inp.count()}）`);
      const txt = await page.locator('#inputs').innerText();
      ok(txt.includes('最大の v') && txt.includes('準位の数'), 'SP-02-004 (3) の欄の名前');
      await inp.nth(0).fill('39920'); await inp.nth(1).fill('4.68'); await inp.nth(2).fill('18'); await inp.nth(3).fill('18');
      await page.click('#judge'); await page.waitForTimeout(400);
      ok((await page.locator('#feedback').innerText()).includes('4つのうち3つ正解'), 'SP-02-004 (3) 最大の v に 18 は不正解');
      await page.locator('#inputs input').nth(2).fill('17');
      await page.click('#judge'); await page.waitForTimeout(500);
      ok((await page.locator('#feedback').innerText()).includes('正解（2回目以降）'), 'SP-02-004 を 17・18 で正解');
    }
    await page.goto(U + '#tools=drill'); await page.waitForTimeout(800);
    // 図鑑：一覧・検索・項目（式・導出を1段ずつ）・関連パネル
    await page.goto(U + '#atlas'); await page.waitForTimeout(1200);
    ok(await page.locator('.atlas-sec').count() === 6, '図鑑：6部門が並ぶ');
    ok(await page.locator('.atlas-row').count() >= 10, `図鑑：項目が並ぶ（${await page.locator('.atlas-row').count()}）`);
    await page.fill('#aq', 'ファントホッフ'); await page.press('#aq', 'Enter'); await page.waitForTimeout(600);
    ok(decodeURIComponent(page.url()).endsWith('#atlas=q=ファントホッフ'), '図鑑：検索の URL');
    ok((await page.locator('.atlas-list').first().locator('.atlas-row__title').allInnerTexts()).some(t => t.startsWith('ファントホッフの式')), '図鑑：名前の一部で見つかる');
    await page.locator('.atlas-list').first().locator('.atlas-row').first().click(); await page.waitForTimeout(1000);
    ok(page.url().endsWith('#atlas=law.van-t-hoff') && (await page.locator('h1').innerText()) === 'ファントホッフの式', '図鑑：項目のページ');
    ok(await page.locator('#atex .katex').count() === 1, '図鑑：代表の式を KaTeX で表示');
    ok(await page.locator('#ader li:visible').count() === 1, '図鑑：導出は1段目だけ見えている');
    await page.click('#dnext'); await page.waitForTimeout(200);
    ok(await page.locator('#ader li:visible').count() === 2, '図鑑：「次の段を開く」で1段ずつ開く');
    await page.waitForSelector('.rel-panel:not([hidden])');
    ok(await page.locator('.rel-panel details').evaluate(d => d.open) === false, '関連パネル：iPhone の幅では折りたたむ');
    ok(await page.locator('#view > .rel-panel').count() === 1, '関連パネル：図鑑の項目の下');
    await page.locator('.rel-panel summary').click(); await page.waitForTimeout(200);
    const groups = await page.locator('.rel-group h3').allInnerTexts();
    ok(groups.includes('前提の概念・法則') && groups.includes('この内容の問題'), `関連パネル：前提と問題（${groups}）`);
    await page.locator('.rel-group[data-g="requires"] .rel-row').first().click(); await page.waitForTimeout(800);
    ok(/#atlas=law\.(dg-k|gibbs-helmholtz)$/.test(page.url()), `関連パネル：前提の項目へ移れる（${page.url()}）`);
    // 解法カードへのリンク（ID に tech. が付かない。名前で出て、カードが開く）
    await page.goto(U + '#atlas=law.mass-action'); await page.waitForTimeout(800);
    await page.waitForSelector('.rel-panel:not([hidden])');
    await page.locator('.rel-panel summary').click(); await page.waitForTimeout(200);
    const tl = page.locator('.rel-group[data-g="techniques"] .rel-row').first();
    ok(/^#tech=/.test(await tl.getAttribute('href')) && !/^[a-z]+-/.test(await tl.locator('.rel-name').innerText()), `関連パネル：解法カードは名前で出る（${await tl.locator('.rel-name').innerText()}）`);
    await tl.click(); await page.waitForTimeout(1000);
    ok(page.url().includes('#tech=') && !(await page.locator('#view').innerText()).includes('見つかりません'), '関連パネル：解法カードが開く');
    // 図のある項目（v0.3.3）
    await page.goto(U + '#atlas=con.frost-diagram'); await page.waitForTimeout(1000);
    ok(await page.locator('.atlas-item figure.qfig img').evaluate(i => i.complete && i.naturalWidth > 0 && i.alt.length > 20), '図鑑：図と代替テキストが出る');
    await page.goto(U + '#atlas=law.nothing'); await page.waitForTimeout(600);
    ok((await page.locator('#view').innerText()).includes('見つかりません'), '図鑑：無い ID は「見つかりません」');
    // 関連の問題の順：要復習 → 未着手 → 解いた（同じ部品を図鑑・問題・シミュレーターで使う）
    const order = await page.evaluate(async () => {
      const A = await import('./js/atlas.js'); const S = await import('./js/scheduler.js');
      await A.loadAtlas();
      const ids = A.linksData().nodes['law.mass-action'].problems;
      const now = Date.now(), DAY = 864e5;
      const st = { pstat: { [ids[0]]: S.review(null, 3, now - 60000), [ids[1]]: S.review(null, 3, now - 400 * DAY) } };
      const g = A.relatedGroups('atlas', 'law.mass-action', { state: st, now }).groups.find(x => x.key === 'problems');
      return { ids: ids.slice(0, 3), got: g.items.map(x => [x.id, x.status]) };
    });
    const rank = { due: 0, new: 1, done: 2 };
    ok(order.got.length === 3 && order.got[0][0] === order.ids[1] && order.got[0][1] === 'due' && !order.got.some(x => x[0] === order.ids[0])
       && order.got.every((x, i) => !i || rank[order.got[i - 1][1]] <= rank[x[1]]), `関連の問題は 要復習 → 未着手 → 解いた の順・最大3件（${JSON.stringify(order.got)}）`);
    const order2 = await page.evaluate(async () => {   // 未着手が無いとき、解いた問題は後ろに
      const A = await import('./js/atlas.js'); const S = await import('./js/scheduler.js');
      const ids = A.linksData().nodes['law.mass-action'].problems, now = Date.now();
      const st = { pstat: Object.fromEntries(ids.map((id, i) => [id, S.review(null, 3, i === 2 ? now - 400 * 864e5 : now - 60000)])) };
      return { ids, got: A.relatedGroups('atlas', 'law.mass-action', { state: st, now }).groups.find(x => x.key === 'problems').items.map(x => [x.id, x.status]) };
    });
    ok(order2.got[0][0] === order2.ids[2] && order2.got[0][1] === 'due' && order2.got.slice(1).every(x => x[1] === 'done'), `要復習が先・解いた問題は後ろ（${JSON.stringify(order2.got)}）`);
    // ツール：ハブ・シミュレーター（グラフの化学の例＋関連）・計算（計算トレーニングの種目）
    await page.goto(U + '#tools'); await page.waitForTimeout(1000);
    ok(await page.locator('.tool-card').count() === 3, 'ツール：計算トレーニング・自由グラフ・計算ワークベンチ（準備中）');
    ok(await page.locator('a[href^="#tools=sim/"]').count() >= 14, 'ツール：シミュレーターの一覧');
    await page.goto(U + '#tools=sim/sim.preset.arrhenius'); await page.waitForTimeout(1400);
    ok(await page.locator('#gwrap canvas').count() > 0 && (await page.locator('h1').innerText()) === 'アレニウスプロット', 'シミュレーター：グラフの例を開く');
    await page.waitForSelector('.rel-panel:not([hidden])');
    ok((await page.locator('.rel-panel .rel-name').allTextContents()).includes('アレニウスの式'), 'シミュレーター：下に関連パネル（使う法則）');
    await page.goto(U + '#tools=calc/calc.drill.ph'); await page.waitForTimeout(1000);
    ok(await page.locator('.drill input').count() > 0, '計算：計算トレーニングの種目が始まる');
    // 問題の解答後：関連パネル（図鑑の結びつきは明示の指定だけ。タグからの自動は v0.3.3 でやめた）
    for (const [pid, atlasId] of [['KI-03-006', 'law.arrhenius'], ['TH-06-003', 'law.van-t-hoff']]) {
      await page.goto(U + '#today'); await page.waitForTimeout(800);
      await page.evaluate(`__lemma.open(['${pid}'])`); await page.waitForTimeout(1000);
      await page.locator('#conf button').nth(0).click();
      ok(await page.locator('.rel-panel:not([hidden])').count() === 0, `問題 ${pid}：解答前は関連パネルを出さない`);
      if (await page.locator('#reveal').count()) await page.click('#reveal');
      else {
        const inp = page.locator('#inputs input');
        for (let i = 0; i < await inp.count(); i++) await inp.nth(i).fill('0');
        await page.click('#judge'); await page.waitForTimeout(400);
        if (await page.locator('#giveup').count()) await page.click('#giveup');
      }
      await page.waitForTimeout(1200);
      if (await page.locator('#self button').count()) { await page.locator('#self button').first().click(); await page.waitForTimeout(800); }
      await page.waitForSelector('.rel-panel:not([hidden])', { timeout: 4000 }).catch(() => {});
      ok(await page.locator('#view > .rel-panel:not([hidden])').count() === 1, `問題 ${pid}：解答後に関連パネル`);
      ok(await page.locator(`.rel-group[data-g="seeds"] a[href="#atlas=${atlasId}"]`).count() === 1, `問題 ${pid}：「図鑑」列で指定した ${atlasId} が出る`);
    }
    // 広い画面（iPad 横・PC）では右の列に置き、開いておく
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(U + '#atlas=law.van-t-hoff'); await page.waitForTimeout(1200);
    await page.waitForSelector('.rel-panel:not([hidden])');
    const lay = await page.evaluate(() => { const v = document.getElementById('view'); const m = v.querySelector('.atlas-item').getBoundingClientRect(), r = v.querySelector('.rel-panel').getBoundingClientRect(); return { cls: v.classList.contains('has-rel'), open: v.querySelector('.rel-panel details').open, right: r.left >= m.right, top: Math.abs(r.top - m.top) < 40 }; });
    ok(lay.cls && lay.open && lay.right && lay.top, `関連パネル：広い画面では右の列に開いて置く ${JSON.stringify(lay)}`);
    await page.goto(U + '#map'); await page.waitForTimeout(800);
    ok(!(await page.evaluate(() => document.getElementById('view').classList.contains('has-rel'))), '関連パネルの無い画面では右の列をやめる');
    ok(page.errors.length === 0, `図鑑・ツール：ページのエラーなし ${page.errors}`);
  }
  // 10. グラフ：平面（ベクトルを含む）・空間のモード（v0.3 で複素数平面と数学の例は画面から外した。エンジンはそのまま）、問題を解きながら開くシート
  {
    const G = await newPage();
    // 旧版の「ベクトル」モードの式は、平面の式へ移る
    await G.goto(U + '#today'); await G.waitForTimeout(600);
    await G.evaluate(() => { const s = JSON.parse(localStorage.getItem('cartesia.v1') || '{}'); s.graphMode = 'vector'; s.graphVExprs = [{ src: 'Q=(3,3)' }]; localStorage.setItem('cartesia.v1', JSON.stringify(s)); });
    await G.reload(); await G.goto(U + '#graph'); await G.waitForTimeout(1200);
    ok(G.url().endsWith('#tools=graph'), `旧 URL #graph は「ツール」の自由グラフへ（${G.url()}）`);
    ok(await G.locator('.tabbar a.on').getAttribute('data-tab') === 'tools', '旧 URL #graph で開くと「ツール」のタブが選ばれる');
    ok(await G.locator('.gmode button').count() === 2, 'グラフ：平面・空間の2モード');
    ok((await G.locator('.gmode button').allInnerTexts()).join() === '平面,空間', 'グラフ：モードの名前（複素数平面は出さない）');
    ok(await G.locator('.gmode button.on').innerText() === '平面', '旧版のベクトルモードは平面で開く');
    const mig = await G.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')));
    ok(mig.graphExprs.some(e => e.src === 'Q=(3,3)') && !(mig.graphVExprs && mig.graphVExprs.length), '旧版のベクトルの式は平面の式へ移る');
    // 旧版で複素数平面を選んでいた端末は平面で開く
    await G.evaluate(() => { const s = JSON.parse(localStorage.getItem('cartesia.v1')); s.graphMode = 'complex'; localStorage.setItem('cartesia.v1', JSON.stringify(s)); });
    await G.reload(); await G.goto(U + '#tools=graph'); await G.waitForTimeout(1200);
    ok(await G.locator('.gmode button.on').innerText() === '平面', '旧版の複素数平面のモードは平面で開く');
    const ink = async () => G.evaluate(() => {   // グラフに色の付いた線・点があるか（背景と格子以外の画素）
      const c = document.querySelector('.gp canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      let n = 0; for (let i = 0; i < d.length; i += 4) { const [r, g, b] = [d[i], d[i + 1], d[i + 2]]; if (Math.max(r, g, b) - Math.min(r, g, b) > 80) n++; } return n;
    });
    const MATH = ['球と平面', '鞍点', '楕円面', 'らせん', '円・アポロニウス', '1の3乗根'];
    for (const m of ['3d', '2d']) {
      await G.click(`.gmode button[data-m="${m}"]`); await G.waitForTimeout(400);
      const names = await G.locator('.gpre button').allInnerTexts();
      ok(!names.some(n => MATH.includes(n) || n.startsWith('ベクトル：')), `グラフ（${m}）の例は化学のものだけ（${names.join('・')}）`);
      for (let i = 0; i < names.length; i++) {
        await G.click(`.gpre button[data-i="${i}"]`); await G.waitForTimeout(250);
        const errs = await G.$$eval('.expr-err', xs => xs.filter(x => !x.classList.contains('note')).map(x => x.textContent).filter(Boolean));
        ok(errs.length === 0, `グラフ（${m}）の例 ${i + 1}「${names[i]}」：式のエラーなし ${errs}`);
        ok(await ink() > 200, `グラフ（${m}）の例 ${i + 1}「${names[i]}」：描かれている`);
      }
    }
    // 例を外しても、平面・空間のベクトルの式はエンジンで読める（問題の「図の式」のため）
    await G.evaluate(() => { const s = JSON.parse(localStorage.getItem('cartesia.v1')); s.graphMode = '2d'; s.graphExprs = ['A=(2,1)', 'n=(1,2)', 'n·(p-A)=0', 'n·A'].map(src => ({ src })); s.graph3Exprs = ['a=(2,0,1)', 'b=(0,2,1)', 'a×b', '|a×b|'].map(src => ({ src })); localStorage.setItem('cartesia.v1', JSON.stringify(s)); });
    await G.reload(); await G.goto(U + '#tools=graph'); await G.waitForTimeout(1200);
    ok((await G.locator('.expr-err.note').allInnerTexts()).includes('= 4'), '平面のベクトル：内積 n·A の値を表示');
    await G.click('.gmode button[data-m="3d"]'); await G.waitForTimeout(500);
    ok((await G.locator('.expr-err.note').allInnerTexts()).some(t => /^= 4\.89/.test(t)), '空間ベクトル：|a×b| の値を表示');
    await G.click('.gmode button[data-m="2d"]'); await G.waitForTimeout(300);
    // 問題を解きながら：シートを開いて閉じても、入力中の答え・経過時間はそのまま
    await G.goto(U + '#today'); await G.waitForTimeout(800);
    await G.evaluate(`__lemma.open(['${P3}'])`); await G.waitForTimeout(1000);
    await G.locator('#conf button').nth(1).click();
    await G.locator('#inputs input').nth(0).fill(P3_ANS[0]);
    await G.click('[data-graph-sheet]'); await G.waitForTimeout(700);
    ok(await G.locator('.gsheet canvas').count() === 1, 'シート：問題の画面からグラフを開ける');
    await G.click('.gsheet .gmode button[data-m="3d"]'); await G.waitForTimeout(400);
    ok(await G.locator('.gsheet .gmode button.on').innerText() === '空間', 'シート：モードを切り替えられる');
    await G.keyboard.press('Escape'); await G.waitForTimeout(300);
    ok(await G.locator('.gsheet').count() === 0, 'シート：Esc で閉じる');
    ok(await G.locator('#inputs input').nth(0).inputValue() === P3_ANS[0], 'シートを閉じても、入力中の答えが残る');
    await G.click('[data-graph-sheet]'); await G.waitForTimeout(500);
    await G.click('.gsheet-close'); await G.waitForTimeout(300);
    const inp = G.locator('#inputs input');
    await inp.nth(1).fill(P3_ANS[1]); await inp.nth(2).fill(P3_ANS[2]);
    await G.click('#judge'); await G.waitForTimeout(500);
    ok(await G.locator('#inputs .is-ok').count() >= 1, 'シートを使ったあとも、そのまま採点できる');
    // 問題の図：CARTESIAでは自動の図を作らない（content/figures.json は空）。図のある問題が無いときは、
    // 問題の画面に「問題の図」のボタンが出ないことを確かめる。図が入ったら元の検査（開く・直しても自分のグラフは変わらない・答えになる図は鍵）が働く
    const figPre = FIG_IDS.find(x => !x.fg.a), figAfter = FIG_IDS.find(x => x.fg.a);
    if (!FIG_IDS.length) {
      for (const id of [P1, P3]) {
        await G.goto(U + '#today'); await G.reload(); await G.waitForTimeout(1000);
        await G.evaluate(`__lemma.open(['${id}'])`); await G.waitForTimeout(1000);
        ok(await G.locator('[data-fig-sheet]').count() === 0 && await G.locator('[data-graph-sheet]').count() === 1, `問題の図が無い問題（${id}）：「問題の図」は出ず「グラフ」だけ`);
      }
    }
    if (figPre) {
      await G.goto(U + '#today'); await G.reload(); await G.waitForTimeout(1000);
      await G.evaluate(`__lemma.open(['${figPre.id}'])`); await G.waitForTimeout(1000);
      await G.click('[data-fig-sheet]'); await G.waitForTimeout(700);
      const figExprs = await G.$$eval('.gsheet .expr input', xs => xs.map(x => x.value));
      ok(figExprs.length === figPre.fg.e.length, `問題の図：問題文の式（${figPre.id}：${figExprs}）`);
      ok(await G.locator('.gsheet .gmode').count() === 0 && await G.locator('.gsheet .fig-note').count() === 1, '問題の図：取り出した旨を表示（モード切替なし）');
      const before = await G.evaluate(() => JSON.stringify(JSON.parse(localStorage.getItem('cartesia.v1')).graphExprs));
      await G.locator('.gsheet .expr input').first().fill('x^2+y^2=9'); await G.waitForTimeout(200);
      ok(await G.evaluate(() => JSON.stringify(JSON.parse(localStorage.getItem('cartesia.v1')).graphExprs)) === before, '問題の図：直しても自分のグラフは変わらない');
      await G.click('.gsheet .gcopy'); await G.waitForTimeout(200);
      ok((await G.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).graphExprs.map(e => e.src))).includes('x^2+y^2=9'), '問題の図：「グラフに写す」で自分のグラフへ');
      await G.click('.gsheet-close'); await G.waitForTimeout(300);
    }
    if (figAfter) {   // 図そのものが答えになる問題は、答え合わせのあと
      await G.goto(U + '#today'); await G.reload(); await G.waitForTimeout(1000);
      await G.evaluate(`__lemma.open(['${figAfter.id}'])`); await G.waitForTimeout(1000);
      ok(await G.locator('[data-fig-sheet].locked').count() === 1, '答えになる図：最初は鍵がかかっている');
      await G.click('[data-fig-sheet]'); await G.waitForTimeout(300);
      ok(await G.locator('.gsheet').count() === 0, '答えになる図：答え合わせの前は開かない');
      await G.locator('#conf button').nth(1).click();
      await G.click('#reveal'); await G.waitForTimeout(500);
      await G.click('[data-fig-sheet]'); await G.waitForTimeout(600);
      ok(await G.locator('.gsheet canvas').count() === 1, '答えになる図：答え合わせのあとは開ける');
      await G.click('.gsheet-close'); await G.waitForTimeout(200);
    }
    // 答えの図（管理表の「答えの図」列）：CARTESIAには今は無い。無いときは答え合わせのあとも出ないことを確かめ、
    // 入ったら元の検査（答え合わせの前は出ない・あとで解説の中に描く・「答」の枠には答えだけ）が働く
    const afId = AF_IDS[0] || P1;
    await G.goto(U + '#today'); await G.reload(); await G.waitForTimeout(1000);
    await G.evaluate(`__lemma.open(['${afId}'])`); await G.waitForTimeout(1000);
    ok(await G.locator('.afig').count() === 0, `答えの図：答え合わせの前は出ない（${afId}）`);
    await G.locator('#conf button').nth(1).click();
    if (await G.locator('#reveal').count()) await G.click('#reveal');
    else {   // 入力して採点する形式：違う答えで一度判定してから「答えを見る」
      const inp = G.locator('#inputs input');
      for (let i = 0; i < await inp.count(); i++) await inp.nth(i).fill('0');
      await G.click('#judge'); await G.waitForTimeout(400);
      if (await G.locator('#giveup').count()) await G.click('#giveup');
    }
    await G.waitForTimeout(800);
    if (AF_IDS.length) {
      ok(await G.locator('.afig .afig-host canvas').count() >= 1, '答えの図：答え合わせのあと解説の中に描く');
      ok((await G.locator('.ansrow').last().innerText()).replace(/\s/g, '').length < 20, '「答」の枠には答えだけ（途中の計算は入れない）');
    } else {
      ok(await G.locator('.afig').count() === 0 && await G.locator('#solbox').count() === 1, '答えの図が無い問題：答え合わせのあとも答えの図は出ない');
    }
    ok(G.errors.length === 0, `ページのエラーなし ${G.errors}`);
    await G.evaluate(() => { const s = JSON.parse(localStorage.getItem('cartesia.v1')); s.graphMode = '2d'; localStorage.setItem('cartesia.v1', JSON.stringify(s)); });
  }
  // 9. ブックマーク・記録の消去（ログイン中も効く）・バックアップの読み込み・ログイン時に端末の記録を使わない
  {
    mock.users.clear(); mock.rows.clear();
    const old = JSON.parse(fs.readFileSync(path.join(root, FIXTURE), 'utf8'));
    const P = await newPage();
    await P.goto(U + '#today'); await P.waitForTimeout(1500);
    await P.evaluate("__lemma.open(['OR-10-001'])"); await P.waitForTimeout(1000);
    await P.click('[data-bm="OR-10-001"]'); await P.waitForTimeout(200);
    ok(await P.locator('[data-bm="OR-10-001"].on').count() === 1, 'ブックマーク：問題画面で付けられる');
    await P.goto(U + '#today'); await P.reload(); await P.waitForTimeout(1500);   // 解いている途中のセットを閉じる
    ok((await P.locator('#bmset').innerText()).includes('1問'), 'ブックマーク：ホームに「ブックマークした問題 1問」');
    await P.click('#bmset'); await P.waitForTimeout(1000);
    ok(await P.locator('[data-bm="OR-10-001"]').count() === 1, 'ブックマーク：そこから出題できる');
    await P.click('[data-bm="OR-10-001"]'); await P.waitForTimeout(200);
    const bm = await P.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).bookmarks['OR-10-001']);
    ok(bm && bm.on === false && bm.t > 0, 'ブックマーク：外すと on:false の印が残る（同期でよみがえらない）');
    // バックアップの読み込み：形の違うファイルは断る・置き換えでファイルの記録になる
    await P.goto(U + '#settings'); await P.waitForTimeout(1000);
    await P.setInputFiles('#imp', { name: 'x.json', mimeType: 'application/json', buffer: Buffer.from('{"hello":1}') });
    await P.waitForTimeout(400);
    ok((await P.locator('.toast').innerText()).includes('CARTESIAの学習記録のファイルではありません'), '読み込み：別のファイルは断る');
    await P.setInputFiles('#imp', { name: 'b.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(old)) });
    await P.waitForTimeout(400);
    const askedImp = await P.locator('.chooser [data-k="replace"]').count();
    if (askedImp) await P.click('.chooser [data-k="replace"]');
    await P.waitForTimeout(800);
    ok((await P.locator('.chooser').innerText()).includes('読み込みました'), '読み込み：結果（件数・点検）を表示する');
    await P.click('.chooser [data-k="ok"]'); await P.waitForTimeout(400);
    const st = await P.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')));
    ok(st.log.length === old.log.length && st.resetAt > 0, `読み込み：置き換えるとファイルの記録になり、消した印が付く（${st.log.length}件）`);
    const snaps = await P.evaluate(() => JSON.parse(localStorage.getItem('cartesia.snap.v1') || '[]'));
    ok(snaps.length === 1 && /置き換える前/.test(snaps[0].reason), '読み込み：置き換える前の記録を、端末に控えとして残す');
    // v0.23：書き出し（形式・版・確認用の値つき）→ 読み込み（合わせる）で件数が変わらない
    await P.goto(U + '#settings'); await P.waitForTimeout(800);
    const [exp] = await Promise.all([P.waitForEvent('download'), P.click('#exp')]);
    const bk = JSON.parse(fs.readFileSync(await exp.path(), 'utf8'));
    ok(bk.format === 'cartesia-backup' && bk.version === 1 && bk.schema === 4 && bk.app && /^fnv1a32:/.test(bk.hash) && bk.state.log.length === old.log.length, '書き出し：形式・版・作成時刻・確認用の値つきのバックアップ');
    const tampered = JSON.parse(JSON.stringify(bk)); tampered.state.log.pop();
    await P.setInputFiles('#imp', { name: 't.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(tampered)) });
    await P.waitForTimeout(400);
    ok((await P.locator('.toast').innerText()).includes('壊れているか'), '読み込み：中身が欠けたバックアップは断る');
    await P.setInputFiles('#imp', { name: 'b2.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(bk)) });
    await P.waitForTimeout(400);
    await P.click('.chooser [data-k="merge"]'); await P.waitForTimeout(600);
    await P.click('.chooser [data-k="ok"]'); await P.waitForTimeout(400);
    ok((await P.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length)) === old.log.length, '読み込み：同じバックアップを合わせても記録は重複しない');
    // 控えの時点に戻す（設定の「自動の控え」）
    await P.goto(U + '#settings'); await P.waitForTimeout(800);
    ok(await P.locator('.snap-back').count() >= 1 && (await P.locator('.integrity summary').innerText()).includes('記録の点検'), '設定：記録の点検と自動の控えが見える');
    // ログインして同期 → 「記録をすべて消す」でアカウントの記録も消える
    const login = async (page, email) => {
      await page.goto(U + '#settings'); await page.waitForTimeout(1200);
      await page.fill('#acct-email', email); await page.click('#acct-send'); await page.waitForTimeout(400);
      await page.fill('#acct-code', '123456'); await page.click('#acct-verify'); await page.waitForTimeout(1500);
    };
    await login(P, 'reset@example.com');
    const srvN = () => { const r = [...mock.rows.values()][0]; return r ? r.state.log.length : -1; };
    ok(srvN() === old.log.length, `同期：アカウントに記録が上がる（${srvN()}件）`);
    const Q = await newPage({ state: { ...old, log: old.log.slice(0, 10) } });
    await login(Q, 'reset@example.com');
    if (await Q.locator('.chooser').count()) { await Q.click('.chooser [data-k="merge"]'); await Q.waitForTimeout(1500); }
    await P.goto(U + '#settings'); await P.waitForTimeout(1000);
    await P.click('#reset'); await P.waitForTimeout(300);
    ok(await P.locator('.chooser [data-k="all"]').count() === 1 && await P.locator('.chooser [data-k="device"]').count() === 1, '消去：ログイン中は「アカウントも」「この端末だけ」を選べる');
    await P.click('.chooser [data-k="all"]'); await P.waitForTimeout(1500);
    ok(srvN() === 0, `消去：アカウントの記録も消える（${srvN()}件）`);
    await Q.goto(U + '#settings'); await Q.waitForTimeout(800);
    await Q.click('#acct-now'); await Q.waitForTimeout(1500);
    const nQ = await Q.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    ok(nQ === 0 && srvN() === 0, `消去：ほかの端末の古い記録も、同期で消える（端末 ${nQ}件・サーバー ${srvN()}件）`);
    // ログイン時に「アカウントの記録だけを使う」：端末の記録は書き出してから消える
    await P.evaluate("__lemma.open(['OR-10-001'])"); await P.waitForTimeout(800);
    await P.goto(U + '#settings'); await P.waitForTimeout(800);
    await P.click('#acct-now'); await P.waitForTimeout(1500);
    const R = await newPage({ state: { ...old, log: old.log.slice(0, 5) } });
    await R.goto(U + '#settings'); await R.waitForTimeout(1200);
    await R.fill('#acct-email', 'reset@example.com'); await R.click('#acct-send'); await R.waitForTimeout(400);
    // 先にサーバーへ1件入れておく（P の端末の解答）
    const r0 = [...mock.rows.values()][0];
    r0.state.log = [{ p: 'OR-10-001', t: Date.now(), g: 3 }]; r0.rev += 1;
    await R.fill('#acct-code', '123456'); await R.click('#acct-verify'); await R.waitForTimeout(1200);
    const [dl] = await Promise.all([R.waitForEvent('download', { timeout: 5000 }).catch(() => null), R.click('.chooser [data-k="remote"]')]);
    await R.waitForTimeout(1500);
    const nR = await R.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.map(l => l.p));
    ok(dl && JSON.stringify(nR) === '["OR-10-001"]', `ログイン時「アカウントの記録だけ」：端末の記録を書き出してから、アカウントの記録になる（${nR}）`);
    // ログアウトで端末の記録も消す
    await R.goto(U + '#settings'); await R.waitForTimeout(800);
    await R.click('#acct-out'); await R.waitForTimeout(300);
    await R.click('.chooser [data-k="wipe"]'); await R.waitForTimeout(1500);
    const nR2 = await R.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    ok(nR2 === 0 && await R.locator('#acct-email').count() === 1, 'ログアウト時に端末の記録も消せる');
    // v0.23：保存されていた記録が壊れていても、上書きせずに退避する
    const BR = await newPage({ raw: '{"log":[{"p":"OR-10-001","t":1700000000000,"g":3}], こわれた' });
    await BR.goto(U + '#today'); await BR.waitForTimeout(1200);
    ok((await BR.locator('.banner').innerText()).includes('読めませんでした'), '壊れた記録：起動時に知らせる');
    const brk = await BR.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('cartesia.v1.broken.')).map(k => JSON.parse(localStorage.getItem(k)).raw));
    ok(brk.length === 1 && brk[0].includes('こわれた'), '壊れた記録：元の文字列を消さずに退避する');
    // 同じ端末の2つのタブで解いても、どちらの記録も残る
    const T1 = await newPage({ state: { settings: { size: 6, newPerDay: 3, answer: 'self' } } });
    await T1.goto(U + '#today'); await T1.waitForTimeout(1000);
    const T2 = await T1.context().newPage(); T2.errors = [];
    await T2.goto(U + '#today'); await T2.waitForTimeout(1000);
    const solve = async (pg, pid) => {
      await pg.evaluate(`__lemma.open(['${pid}'])`); await pg.waitForTimeout(800);
      await pg.locator('#conf button').nth(1).click(); await pg.click('#reveal'); await pg.waitForTimeout(400);
      await pg.locator('#self button[data-g="full"]').click(); await pg.waitForTimeout(300);
    };
    await solve(T1, 'OR-10-002');
    const t1n = await T1.evaluate(() => ((JSON.parse(localStorage.getItem('cartesia.v1') || 'null') || { log: [] }).log || []).length);
    await solve(T2, 'OR-10-003');
    const both = await T2.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.map(l => l.p));
    ok(t1n >= 1 && both.includes('OR-10-002') && both.includes('OR-10-003'), `2つのタブ：あとから保存したタブが、先のタブの記録を消さない（${both}）`);
    // v0.24：新しい版（schema 99）の記録は、古いアプリでは保存しない（解いても上書きされず、再読み込みしても元のまま）
    const newerRaw = JSON.stringify({ ...old, schema: 99, settings: { ...old.settings, answer: 'self' }, future: { x: 1 } });
    const NW = await newPage({ raw: newerRaw });
    await NW.goto(U + '#today'); await NW.waitForTimeout(1200);
    ok((await NW.locator('.banner').innerText()).includes('保存も同期もしません'), '新しい schema：起動時に保存しないことを知らせる');
    await NW.evaluate("__lemma.open(['OR-10-002'])"); await NW.waitForTimeout(800);
    await NW.locator('#conf button').nth(1).click(); await NW.click('#reveal'); await NW.waitForTimeout(400);
    await NW.locator('#self button[data-g="full"]').click(); await NW.waitForTimeout(400);
    ok(await NW.evaluate(() => localStorage.getItem('cartesia.v1')) === newerRaw, '新しい schema：解いても保存された記録は書き換わらない');
    await NW.reload(); await NW.waitForTimeout(1200);
    ok(await NW.evaluate(() => localStorage.getItem('cartesia.v1')) === newerRaw, '新しい schema：再読み込みしても元の内容のまま');
    // 起動時に保存先を読めなかった（一時的な障害）：空の記録で上書きせず、読めるようになったら合わせて保存する
    const RF = await newPage({ state: { ...old, settings: { ...old.settings, answer: 'self' } } });
    await RF.context().addInitScript(() => {
      if (sessionStorage.getItem('rf')) return; sessionStorage.setItem('rf', '1');
      const orig = Storage.prototype.getItem; let n = 0;
      Storage.prototype.getItem = function (k) { if (k === 'cartesia.v1' && n++ === 0) throw new Error('SecurityError'); return orig.call(this, k); };
    });
    await RF.goto(U + '#today'); await RF.waitForTimeout(1200);
    ok((await RF.locator('.banner').innerText()).includes('読めませんでした'), '保存先を読めない：起動時に知らせる');
    await RF.evaluate("__lemma.open(['OR-10-002'])"); await RF.waitForTimeout(800);
    // 起動時に記録（設定の「自己採点」を含む）を読めていないので記述式で出る（CARTESIAの問題はすべて入力欄がある）。正しい答えを入れて判定する
    await RF.locator('#conf button').nth(1).click();
    if (await RF.locator('#reveal').count()) { await RF.click('#reveal'); await RF.waitForTimeout(400); await RF.locator('#self button[data-g="full"]').click(); }
    else { for (let i = 0; i < P3_ANS.length; i++) await RF.locator('#inputs input').nth(i).fill(P3_ANS[i]); await RF.click('#judge'); }
    await RF.waitForTimeout(400);
    const rfLog = await RF.evaluate(() => JSON.parse(localStorage.getItem('cartesia.v1')).log.map(l => l.p));
    ok(rfLog.length === old.log.length + 1 && rfLog.includes('OR-10-002'), `保存先が復旧したら、元の記録（${old.log.length}件）と合わせて保存する（${rfLog.length}件）`);
    const errs = [...P.errors, ...Q.errors, ...R.errors, ...BR.errors, ...T1.errors, ...T2.errors, ...NW.errors, ...RF.errors].filter(e => !/status of 40[13]/.test(e));
    ok(errs.length === 0, `ページのエラーなし ${errs}`);
  }
} finally {
  await browser.close();
  server.close();
}
console.log(`e2e: ${pass} 件 OK${fail ? `、${fail} 件失敗` : ''}`);
process.exitCode = fail ? 1 : 0;
