// 网页 ↔ 固件协议端到端测试。navigator.bluetooth 换成桩，数据包交给 tests/sim.cpp（编译固件真实代码）解析。
// 运行：node --test tests/web.test.mjs   需要 playwright（可用 PLAYWRIGHT_DIR 指定安装目录）、chromium、g++
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { extname, join } from 'node:path';
import { createInterface } from 'node:readline';
import { after, before, test } from 'node:test';
import * as P from '../web/protocol.js';

const root = new URL('..', import.meta.url).pathname;
const { chromium } = createRequire(join(process.env.PLAYWRIGHT_DIR || root, 'x.js'))('playwright');
const SHOTS = process.env.SHOTS;

let server, browser, sim, url;
const waiting = [];
let last;

before(async () => {
  const bin = join(mkdtempSync(join(tmpdir(), 'badge-')), 'sim');
  const lib = join(root, 'firmware/lib/badge_core/src');
  execFileSync('g++', ['-std=c++17', '-I', lib, join(root, 'tests/sim.cpp'), ...['frame', 'anim', 'protocol'].map((f) => join(lib, f + '.cpp')), '-o', bin]);
  sim = spawn(bin);
  createInterface({ input: sim.stdout }).on('line', (l) => waiting.shift()(l));
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
  server = createServer((q, r) => {
    const f = q.url === '/' ? '/index.html' : q.url;
    try {
      const body = readFileSync(join(root, 'web', f));
      r.writeHead(200, { 'content-type': types[extname(f)] }).end(body);
    } catch { r.writeHead(404).end(); }
  }).listen(0, '127.0.0.1');
  await new Promise((r) => server.once('listening', r));
  url = `http://127.0.0.1:${server.address().port}/`;
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
});
after(async () => { await browser?.close(); server?.close(); sim?.kill(); });

async function firmware(hex) {
  const line = await new Promise((r) => { waiting.push(r); sim.stdin.write(hex + '\n'); });
  const [result, status, picture, ...text] = line.split(' ');
  last = { result: +result, status, picture, text: text.join(' ') };
  assert.notEqual(last.result, 0, `固件拒绝了 ${hex}`);
  return status;
}

async function open(viewport, { bluetooth = true } = {}) {
  const page = await browser.newPage({ viewport, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  await page.exposeFunction('__firmware', firmware);
  await page.addInitScript((on) => {
    const bytes = (h) => new DataView(Uint8Array.from(h.match(/../g), (x) => parseInt(x, 16)).buffer);
    let current = '01000350a00f02';
    const dev = new EventTarget(), status = new EventTarget();
    let busy = false;
    Object.assign(status, { startNotifications: async () => {}, readValue: async () => bytes(current) });
    const command = {
      async writeValueWithResponse(p) {
        if (busy) throw new Error('GATT operation already in progress.');
        busy = true;
        current = await window.__firmware([...p].map((b) => b.toString(16).padStart(2, '0')).join(''));
        await new Promise((r) => setTimeout(r, 15));
        busy = false;
        status.value = bytes(current);
        status.dispatchEvent(new Event('characteristicvaluechanged'));
      },
    };
    const service = { getCharacteristic: async (u) => (u.includes('0002') ? command : status) };
    dev.name = 'LED-Badge-1A2B';
    dev.gatt = { connect: async () => ({ getPrimaryService: async () => service }), disconnect: () => dev.dispatchEvent(new Event('gattserverdisconnected')) };
    Object.defineProperty(navigator, 'bluetooth', { value: on ? { requestDevice: async () => dev } : undefined });
  }, bluetooth);
  await page.goto(url);
  return { page, errors };
}

test('协议编码与非法输入', () => {
  assert.throws(() => P.picture([], true));
  assert.throws(() => P.text('你好', [1, 2, 3]));
  assert.throws(() => P.text('', [1, 2, 3]));
  assert.throws(() => P.text('x'.repeat(65), [1, 2, 3]));
  assert.equal(P.picture(Array(64).fill([1, 2, 3]), true).length, 5);
});

test('手机：连接、画图、发送、动画、亮度、文字、断开', async () => {
  const { page, errors } = await open({ width: 390, height: 844 });
  assert.ok(await page.locator('#send').isDisabled());
  await page.click('#connect');
  await page.waitForFunction(() => document.querySelector('#status').textContent.includes('电量 80%'));

  await page.click('text=清空');
  const box = await page.locator('#grid').boundingBox();
  const at = (c, r) => [box.x + 10 + (box.width - 20) * (c + 0.5) / 8, box.y + 10 + (box.height - 20) * (r + 0.5) / 8];
  await page.click('[aria-label="#35d46a"]');
  await page.mouse.move(...at(0, 0));
  await page.mouse.down();
  await page.mouse.move(...at(7, 0), { steps: 30 }); // 拖一整行
  await page.mouse.up();
  await page.click('[aria-label="#2fb7ff"]');
  await page.mouse.click(...at(3, 5));
  await page.click('#send');
  await page.waitForFunction(() => document.querySelector('#notice').textContent === '图片已发送。');
  const px = last.picture.match(/.{6}/g);
  px.forEach((c, i) => assert.equal(c, i < 8 ? '35d46a' : i === 43 ? '2fb7ff' : '000000', `像素 ${i}`));
  assert.equal(last.result & 4, 4); // 要求存入闪存
  assert.equal(last.status.slice(2, 4), '05');

  for (const [i, name] of P.MODES.entries()) {
    await page.click(`#modes >> text=${name}`);
    await page.waitForFunction((k) => document.querySelector('#modes').children[k].getAttribute('aria-pressed') === 'true', i);
    assert.equal(last.status.slice(2, 4), `0${i}`);
  }
  await page.locator('#brightness').fill('5');
  await page.waitForFunction(() => document.querySelector('#level').value === '5');
  await page.waitForTimeout(80);
  assert.equal(last.status.slice(4, 6), '05');

  await page.fill('#text', '你好 hi');
  assert.match(await page.textContent('#texthint'), /没有这些字符：你 好/);
  await page.click('text=显示文字');
  await page.fill('#text', 'Hello, Maker 2027!');
  await page.click('text=显示文字');
  await page.waitForFunction(() => document.querySelector('#notice').textContent === '文字已发送。');
  assert.equal(last.text, 'Hello, Maker 2027!');

  await page.click('#presets >> text=爱心');
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390); // 无横向滚动
  if (SHOTS) await page.screenshot({ path: join(SHOTS, 'web-mobile.png'), fullPage: true });
  await page.click('#connect');
  assert.equal(await page.textContent('#status'), '未连接');
  assert.ok(await page.locator('#send').isDisabled());
  assert.deepEqual(errors, []);
  await page.close();
});

test('桌面：导入图片缩成 8×8', async () => {
  const { page, errors } = await open({ width: 1280, height: 800 });
  await page.click('#connect');
  // 左半红、右半蓝的 400×200 图
  const png = await page.evaluate(async () => {
    const c = new OffscreenCanvas(400, 200), g = c.getContext('2d');
    g.fillStyle = '#f00'; g.fillRect(0, 0, 200, 200); g.fillStyle = '#00f'; g.fillRect(200, 0, 200, 200);
    return [...new Uint8Array(await (await c.convertToBlob()).arrayBuffer())];
  });
  await page.setInputFiles('#file', { name: 'a.png', mimeType: 'image/png', buffer: Buffer.from(png) });
  await page.waitForFunction(() => document.querySelector('#grid').children[0].getAttribute('aria-label').includes('#ff0000'));
  await page.uncheck('#save');
  await page.click('#send');
  await page.waitForFunction(() => document.querySelector('#notice').textContent === '图片已发送。');
  Buffer.from(last.picture, 'hex').forEach((v, i) => { // 缩放插值允许差几级
    const want = i % 3 === ((i / 3 | 0) % 8 < 4 ? 0 : 2) ? 255 : 0;
    assert.ok(Math.abs(v - want) <= 3, `字节 ${i}：${v}，应为 ${want}`);
  });
  assert.equal(last.result & 4, 0);
  if (SHOTS) {
    await page.click('#presets >> text=笑脸');
    await page.screenshot({ path: join(SHOTS, 'web-desktop.png') });
  }
  await page.setInputFiles('#file', { name: 'b.png', mimeType: 'image/png', buffer: Buffer.from('nope') });
  await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('打不开'));
  assert.deepEqual(errors, []);
  await page.close();
});

test('不支持蓝牙的浏览器给出替代方案', async () => {
  const { page } = await open({ width: 390, height: 844 }, { bluetooth: false });
  assert.ok(await page.locator('#connect').isDisabled());
  assert.match(await page.textContent('#notice'), /Bluefy/);
  await page.close();
});
