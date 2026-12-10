// 画面の測定（tests/e2e_ui.mjs）と画面写真（tools/ui_shots.mjs）で共通に使う部品
//   静的サーバー・ブラウザの文脈・決まった記録（tests/fixtures/state-ui.json）・主な画面への移り方
// 配信物（dist/）には入らない。
import fs from 'fs';
import http from 'http';
import path from 'path';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';

const require = createRequire(import.meta.url);
export const { chromium } = require('playwright');
export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' };

// dir：配信するフォルダ（既定はこのリポジトリ）。前後の写真を撮るときは、前の版を書き出したフォルダを渡す
export async function startServer(dir = root) {
  const server = http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    if (p.endsWith('/')) p += 'index.html';
    const f = path.join(dir, p);
    if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  });
  await new Promise(r => server.listen(0, r));
  return { url: `http://localhost:${server.address().port}/`, close: () => server.close() };
}

export const UI_STATE = fs.readFileSync(path.join(root, 'tests/fixtures/state-ui.json'), 'utf8');
export const PHONE = { width: 390, height: 844 };
export const PC = { width: 1280, height: 860 };

// 記録あり（seeded）・なしの文脈。Math.random を種の決まった乱数に替え、ルートの吹き出しの言葉や出題の順を毎回同じにする
export async function openPage(browser, { viewport = PHONE, scheme = 'light', seeded = true } = {}) {
  const ctx = await browser.newContext({ viewport, colorScheme: scheme, deviceScaleFactor: 1, serviceWorkers: 'block', reducedMotion: 'reduce' });
  if (seeded) await ctx.addInitScript((s) => { if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); localStorage.setItem('cartesia.v1', s); } }, UI_STATE);
  await ctx.addInitScript(() => { let x = 20261201; Math.random = () => { x = (x * 1103515245 + 12345) % 2147483648; return x / 2147483648; }; });
  const page = await ctx.newPage();
  page.errors = [];
  page.on('pageerror', e => page.errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') page.errors.push(m.text()); });
  page.on('dialog', d => d.accept());
  return { ctx, page };
}

const settle = (page, ms = 900) => page.waitForTimeout(ms);
// 答え合わせ：自己採点の形式なら「答え合わせ」。入力して採点する形式（CARTESIAの問題はすべて入力欄がある）なら、
// 違う答え（0）で一度判定して「答えを見る」（一度判定するまで「答えを見る」は出ない）
async function reveal(page) {
  if (await page.locator('#reveal').count()) { await page.click('#reveal'); return; }
  const inp = page.locator('#inputs input');
  for (let i = 0; i < await inp.count(); i++) await inp.nth(i).fill('0');
  await page.click('#judge'); await page.waitForTimeout(400);
  if (await page.locator('#giveup').count()) await page.click('#giveup');
}
async function quit(page) { if (await page.locator('#quit').count()) { await page.locator('#quit').click(); await settle(page, 300); } }

// 主な画面。go(page, U) でその画面を出す。main：Phase 3 の完了条件の5画面
export const SCREENS = [
  { id: 'home', name: '今日', main: true, go: async (p, U) => { await p.goto(U + '#today'); await settle(p, 1400); } },
  { id: 'problem', name: '演習（入力式）', main: true, go: async (p, U) => { await p.goto(U + '#today'); await settle(p, 1000); await p.evaluate(() => __lemma.open(['OR-10-001'])); await settle(p, 1200); } },
  { id: 'solution', name: '解説', main: true, go: async (p, U) => {
    await p.goto(U + '#today'); await settle(p, 1000); await p.evaluate(() => __lemma.open(['OR-05-001'])); await settle(p, 1200);
    await p.locator('#conf button').nth(1).click(); await reveal(p); await settle(p, 1400);
  } },
  { id: 'search', name: '検索', main: true, go: async (p, U) => { await p.goto(U + '#search=平衡定数'); await settle(p, 1400); } },
  { id: 'map', name: '定着度', main: true, go: async (p, U) => { await p.goto(U + '#map'); await settle(p, 1400); } },
  { id: 'summary', name: '結果', go: async (p, U) => {
    await p.goto(U + '#today'); await settle(p, 1000); await p.evaluate(() => __lemma.open(['OR-10-002', 'OR-10-003'])); await settle(p, 1000);
    for (let i = 0; i < 2; i++) {
      await p.locator('#conf button').nth(2).click(); await reveal(p); await settle(p, 300);
      if (await p.locator('#self button').count()) { await p.locator('#self button').nth(i ? 1 : 2).click(); await settle(p, 300); }
      await p.click('#next'); await settle(p, 700);
    }
  } },
  { id: 'search_id', name: '番号検索', go: async (p, U) => { await p.goto(U + '#search=TH-01-005'); await settle(p, 1400); } },
  { id: 'techs', name: '解法', go: async (p, U) => { await p.goto(U + '#techs'); await settle(p, 1400); } },
  { id: 'settings', name: '設定', go: async (p, U) => { await p.goto(U + '#settings'); await settle(p, 1200); } },
  { id: 'graph', name: 'グラフ', go: async (p, U) => { await p.goto(U + '#tools=graph'); await settle(p, 1400); } },
  { id: 'drill', name: '計算', go: async (p, U) => { await p.goto(U + '#tools=drill'); await settle(p, 1200); } },
  { id: 'tools', name: 'ツール', go: async (p, U) => { await p.goto(U + '#tools'); await settle(p, 1200); } },
  { id: 'atlas', name: '図鑑', go: async (p, U) => { await p.goto(U + '#atlas'); await settle(p, 1200); } },
  { id: 'atlas_item', name: '図鑑の項目', go: async (p, U) => { await p.goto(U + '#atlas=law.van-t-hoff'); await settle(p, 1400); await p.locator('.rel-panel summary').click(); await settle(p, 300); } },
];
export { quit, reveal };
