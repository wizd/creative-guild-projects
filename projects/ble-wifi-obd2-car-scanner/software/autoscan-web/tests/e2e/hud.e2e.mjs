import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const REPO_DIR = path.resolve(import.meta.dirname, '..', '..', '..', '..');
const DIST_DIR = path.join(REPO_DIR, 'software', 'autoscan-web', 'dist');
const THUMB_HTML = path.join(REPO_DIR, 'software', 'autoscan-web', 'thumbnail', 'render_thumbnail.html');
const JOB_OUT = path.resolve(REPO_DIR, '..', '..', 'output');
const SHOTS_DIR = path.join(JOB_OUT, 'screenshots');

fs.mkdirSync(SHOTS_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json',
};

function startStaticServer(rootDir) {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const reqPath = (req.url || '/').split('?')[0];
      const safeRel = reqPath === '/' ? 'index.html' : reqPath.replace(/^\/+/, '');
      const full = path.join(rootDir, safeRel);
      if (!full.startsWith(rootDir) || !fs.existsSync(full)) {
        res.writeHead(404);
        res.end('Not Found');
        return;
      }
      const ext = path.extname(full);
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(full).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

async function run() {
  const { server, port } = await startStaticServer(DIST_DIR);
  const url = `http://127.0.0.1:${port}/`;
  const browser = await chromium.launch({
    headless: true,
    executablePath: '/usr/bin/chromium',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const errors = [];
  try {
    // 1. Desktop E2E verification (1440 x 900)
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
    });
    page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));

    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="gauge-val-rpm"]');

    const rpmText = await page.textContent('[data-testid="gauge-val-rpm"]');
    if (!rpmText || Number(rpmText) <= 0) {
      throw new Error(`Expected live RPM > 0 in simulator, got: ${rpmText}`);
    }

    // Verify initial Mode 03 active DTCs rendered
    const dtcList = await page.textContent('[data-testid="active-dtc-list"]');
    if (!dtcList?.includes('P0300') || !dtcList?.includes('随机/多缸失火')) {
      throw new Error('Expected bilingual P0300 DTC card on initial scan');
    }

    // Screenshot desktop HUD
    await page.screenshot({ path: path.join(SHOTS_DIR, 'hud-desktop.png'), fullPage: true });

    // Verify ELM327 AT command execution in terminal
    await page.click('[data-quick-cmd="ATRV"]');
    const termText = await page.textContent('[data-testid="elm-terminal"]');
    if (!termText?.includes('V')) {
      throw new Error(`Expected ATRV voltage response in terminal, got: ${termText}`);
    }

    // Verify Mode 04 KOEO safety interlock (blocked while running -> switch to KOEO -> confirm -> clear)
    await page.click('[data-action="open-clear-modal"]');
    const confirmBtn = page.locator('[data-action="confirm-clear-dtc"]');
    if (!(await confirmBtn.isDisabled())) {
      throw new Error('Mode 04 confirm button MUST be disabled while engine is running!');
    }
    await page.click('[data-action="switch-koeo"]');
    await page.check('#koeo-confirm-cb');
    if (await confirmBtn.isDisabled()) {
      throw new Error('Mode 04 confirm button should be enabled after KOEO + checkbox confirmation');
    }
    await confirmBtn.click();
    const noticeAfterClear = await page.textContent('[data-testid="status-notice"]');
    if (!noticeAfterClear?.includes('Mode 04 清除成功')) {
      throw new Error(`Expected Mode 04 clear success notice, got: ${noticeAfterClear}`);
    }

    // Verify DTC Encyclopedia search
    await page.click('[data-tab="encyclopedia"]');
    await page.fill('#dtc-search-input', 'P0420');
    const encText = await page.textContent('[data-testid="encyclopedia-list"]');
    if (!encText?.includes('三元催化器')) {
      throw new Error('Expected P0420 Chinese explanation in DTC Encyclopedia');
    }
    await page.screenshot({ path: path.join(SHOTS_DIR, 'dtc-encyclopedia.png'), fullPage: false });

    // 2. Mobile responsive verification (390 x 844)
    const mobCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobPage = await mobCtx.newPage();
    mobPage.on('pageerror', (err) => errors.push(`mobile pageerror: ${err.message}`));
    await mobPage.goto(url, { waitUntil: 'networkidle' });
    await mobPage.waitForSelector('[data-testid="gauge-val-rpm"]');
    await mobPage.screenshot({ path: path.join(SHOTS_DIR, 'hud-mobile.png'), fullPage: false });
    await mobCtx.close();

    // 3. Render 16:9 1600x900 product thumbnail cleanly to output/thumbnail.png
    const thumbCtx = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    const thumbPage = await thumbCtx.newPage();
    await thumbPage.goto(`file://${THUMB_HTML}`, { waitUntil: 'load' });
    await thumbPage.screenshot({ path: path.join(JOB_OUT, 'thumbnail.png'), fullPage: false });
    await thumbCtx.close();

    await context.close();
  } finally {
    await browser.close();
    server.close();
  }

  if (errors.length > 0) {
    console.error('E2E console/page errors detected:', errors);
    process.exit(1);
  }
  console.log('PLAYWRIGHT E2E VERIFICATION PASSED (0 console/page errors, desktop/mobile screenshots + 1600x900 thumbnail generated).');
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
