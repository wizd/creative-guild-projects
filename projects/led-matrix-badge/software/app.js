import * as P from './protocol.js';

const $ = (id) => document.getElementById(id);
const COLORS = ['#ff4d5e', '#ff9a1f', '#ffe14d', '#35d46a', '#2fb7ff', '#a064ff', '#ffffff'];
const OFF = '#000000';
const PRESETS = {
  爱心: ['........', '.##..##.', '########', '########', '########', '.######.', '..####..', '...##...'],
  笑脸: ['..####..', '.#....#.', '#.#..#.#', '#......#', '#.#..#.#', '#..##..#', '.#....#.', '..####..'],
  闪电: ['....##..', '...##...', '..##....', '.######.', '...##...', '..##....', '.##.....', '.#......'],
  对勾: ['........', '.......#', '......##', '#....##.', '##..##..', '.####...', '..##....', '........'],
};

let brush = COLORS[0];
const pixels = Array(P.PIXELS).fill(OFF);

// ---------- 画板 ----------

const cells = pixels.map((_, i) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.setAttribute('role', 'gridcell');
  b.addEventListener('click', (e) => { if (e.detail === 0) paint(i); }); // 键盘
  $('grid').append(b);
  return b;
});

function paint(i, color = brush) {
  pixels[i] = color;
  cells[i].style.setProperty('--c', color === OFF ? '' : color);
  cells[i].setAttribute('aria-label', `第 ${(i >> 3) + 1} 行第 ${(i & 7) + 1} 列，${color === OFF ? '灭' : color}`);
}
const paintAll = (list) => list.forEach((c, i) => paint(i, c));
paintAll(pixels);

let drawing = false;
const paintAt = (e) => {
  const i = cells.indexOf(document.elementFromPoint(e.clientX, e.clientY));
  if (i >= 0) paint(i);
};
$('grid').addEventListener('pointerdown', (e) => { drawing = true; paintAt(e); });
addEventListener('pointermove', (e) => { if (drawing) paintAt(e); });
addEventListener('pointerup', () => { drawing = false; });
addEventListener('pointercancel', () => { drawing = false; });

function pick(color, custom = false) {
  brush = color;
  for (const s of $('palette').children) s.setAttribute('aria-checked', String(!custom && s.dataset.color === color));
  document.querySelector('.custom').classList.toggle('on', custom);
}
for (const c of [...COLORS, OFF]) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = c === OFF ? 'swatch off' : 'swatch';
  b.dataset.color = c;
  b.style.setProperty('--c', c);
  b.setAttribute('role', 'radio');
  b.setAttribute('aria-label', c === OFF ? '橡皮' : c);
  b.addEventListener('click', () => pick(c));
  $('palette').append(b);
}
pick(brush);
$('color').addEventListener('input', (e) => pick(e.target.value, true));
$('fill').addEventListener('click', () => paintAll(pixels.map(() => brush)));
$('clear').addEventListener('click', () => paintAll(pixels.map(() => OFF)));

for (const [name, rows] of Object.entries(PRESETS)) {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = name;
  b.addEventListener('click', () => paintAll([...rows.join('')].map((c) => (c === '#' ? (brush === OFF ? COLORS[0] : brush) : OFF))));
  $('presets').append(b);
}

$('file').addEventListener('change', async (e) => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  try {
    const img = await createImageBitmap(file);
    const side = Math.min(img.width, img.height);
    // 居中裁成方形，再逐级减半缩到 8×8，避免一步缩小时丢像素
    let size = 256;
    let cv = new OffscreenCanvas(size, size);
    cv.getContext('2d').drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, size, size);
    while (size > 8) {
      const next = new OffscreenCanvas(size / 2, size / 2);
      next.getContext('2d').drawImage(cv, 0, 0, size / 2, size / 2);
      cv = next;
      size /= 2;
    }
    const d = cv.getContext('2d').getImageData(0, 0, 8, 8).data;
    paintAll(pixels.map((_, i) => P.rgbToHex([0, 1, 2].map((k) => Math.round((d[i * 4 + k] * d[i * 4 + 3]) / 255)))));
  } catch {
    notify('这个文件打不开，换一张 PNG 或 JPG 试试。', true);
  }
});

// ---------- 蓝牙 ----------

let device = null;
let command = null;
let queue = Promise.resolve();

function notify(msg, error = false) {
  $('notice').textContent = msg;
  $('notice').hidden = !msg;
  $('notice').classList.toggle('error', error);
}

function setConnected(on) {
  document.querySelectorAll('[data-needs-device]').forEach((e) => { e.disabled = !on; });
  $('connect').textContent = on ? '断开' : '连接徽章';
  $('connect').classList.toggle('primary', !on);
  if (!on) $('status').textContent = '未连接';
}

function onStatus(view) {
  const s = P.parseStatus(view);
  if (s.version !== P.VERSION) notify(`徽章固件协议版本是 ${s.version}，本页面支持 ${P.VERSION}，请更新固件。`, true);
  $('status').textContent = `${device.name} · 电量 ${s.battery}%${s.dimmed ? ' · 静止，已降亮' : ''}${s.imuOk ? '' : ' · 重力传感器无应答'}`;
  $('brightness').value = s.brightness;
  $('level').value = s.brightness;
  [...$('modes').children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === s.mode)));
}

function onDisconnect() {
  command = null;
  setConnected(false);
}

async function connect() {
  try {
    device = await navigator.bluetooth.requestDevice({ filters: [{ services: [P.SERVICE] }] });
  } catch (e) {
    if (e.name !== 'NotFoundError') notify(`打不开蓝牙：${e.message}`, true); // NotFoundError = 用户关掉了选择框
    return;
  }
  $('connect').disabled = true;
  $('status').textContent = '正在连接…';
  try {
    device.removeEventListener('gattserverdisconnected', onDisconnect);
    device.addEventListener('gattserverdisconnected', onDisconnect);
    const service = await (await device.gatt.connect()).getPrimaryService(P.SERVICE);
    const status = await service.getCharacteristic(P.STATUS);
    const cmd = await service.getCharacteristic(P.COMMAND);
    status.addEventListener('characteristicvaluechanged', (e) => onStatus(e.target.value));
    await status.startNotifications();
    command = cmd;
    notify('');
    setConnected(true);
    onStatus(await status.readValue());
  } catch (e) {
    device.gatt.disconnect();
    onDisconnect();
    notify(`连接失败：${e.message}。靠近徽章再试一次。`, true);
  } finally {
    $('connect').disabled = false;
  }
}

/** GATT 同一时刻只允许一个写操作，所以全部排队。返回是否全部写入成功。 */
function send(...packets) {
  const job = queue.then(async () => {
    if (!command) return false;
    try {
      for (const p of packets) await command.writeValueWithResponse(p);
      return true;
    } catch (e) {
      notify(`发送失败：${e.message}`, true);
      return false;
    }
  });
  queue = job;
  return job;
}

$('connect').addEventListener('click', () => (command ? device.gatt.disconnect() : connect()));

P.MODES.forEach((name, i) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = name;
  b.dataset.needsDevice = '';
  b.setAttribute('aria-pressed', 'false');
  b.addEventListener('click', () => send(P.setMode(i)));
  $('modes').append(b);
});

$('brightness').addEventListener('input', (e) => { $('level').value = e.target.value; });
$('brightness').addEventListener('change', (e) => send(P.setBrightness(+e.target.value)));

$('send').addEventListener('click', async () => {
  $('send').disabled = true;
  const ok = await send(...P.picture(pixels.map(P.hexToRgb), $('save').checked));
  $('send').disabled = !command;
  if (ok) notify('图片已发送。');
});

const HINT = $('texthint').textContent;
function checkText() {
  const bad = P.unsupportedChars($('text').value);
  $('texthint').textContent = bad.length ? `徽章字库没有这些字符：${bad.join(' ')}` : HINT;
  $('texthint').classList.toggle('bad', bad.length > 0);
  return !bad.length && $('text').value.length > 0;
}
$('text').addEventListener('input', checkText);
$('textform').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!checkText()) return $('text').focus();
  if (await send(P.text($('text').value, P.hexToRgb($('textcolor').value)))) notify('文字已发送。');
});

setConnected(false);
if (!navigator.bluetooth) {
  $('connect').disabled = true;
  notify('这个浏览器不支持网页蓝牙。安卓和电脑请用 Chrome 或 Edge，iPhone 请用 Bluefy 浏览器打开本页。');
}
