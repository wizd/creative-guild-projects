import {
  computeTimeOnAirMs,
  deriveChannelKeys,
  encryptAndSignFrame,
  estimateRxSensitivityDbm,
  estimateStandbyDays,
  generateRandomPskHex,
  REGION_PRESETS,
  verifyAndDecryptFrame,
  type DeviceConfig,
  type RegionCode,
} from './protocol/meshCrypto.js';
import {
  isWebSerialSupported,
  VirtualMeshDeckTransport,
  WebSerialTransport,
  type MeshSerialTransport,
  type SerialResponse,
} from './serial/transport.js';
import {
  computeLinks,
  createScenario,
  simulateManagedFlood,
  type FloodSimResult,
  type ScenarioId,
  type TerrainScenario,
} from './sim/topologySim.js';

const $ = <T extends Element>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing DOM element #${id}`);
  return el as unknown as T;
};

let transport: MeshSerialTransport | null = null;
let currentConfig: DeviceConfig = {
  node_id: 0x4d440001,
  callsign: 'BASE-01',
  region: 'EU868',
  freq_hz: 869_525_000,
  sf: 9,
  bw_khz: 125,
  cr: 5,
  tx_power_dbm: 14,
  max_hops: 3,
  beacon_interval_s: 120,
  sleep_timeout_s: 60,
  channel_name: 'PRIMARY',
  channel_hash: 0,
  psk_hex: generateRandomPskHex(),
};

let scenario: TerrainScenario = createScenario('ridge');
let originNodeId = 1;
let selectedNodeId = 1;
let lastSim: FloodSimResult | null = null;
let lastFrameWire: Uint8Array | null = null;
let msgCounter = 1;

// E-Ink Hardware Deck State
interface EpdMsg { sender: string; text: string; hops: number; isSos: boolean }
const epdMessages: EpdMsg[] = [
  { sender: 'RIDGE-07', text: 'Trail clear. See you at camp.', hops: 2, isSos: false },
];
let epdDraft = '';
let epdFullCount = 1;
let epdPartialCount = 0;
let kbdShift = false;
let kbdNum = false;

function appendSerialLog(dir: 'TX' | 'RX' | 'SYS', text: string): void {
  const box = $<HTMLPreElement>('serial-log');
  const ts = new Date().toTimeString().slice(0, 8);
  box.textContent += `[${ts}] ${dir} ${text}\n`;
  box.scrollTop = box.scrollHeight;
}

async function refreshKpis(): Promise<void> {
  const sf = Number($<HTMLSelectElement>('cfg-sf').value);
  const bw = Number($<HTMLSelectElement>('cfg-bw').value);
  const beacon = Number($<HTMLInputElement>('cfg-beacon').value);
  const psk = $<HTMLInputElement>('cfg-psk').value.trim();
  const ch = $<HTMLInputElement>('cfg-channel').value.trim() || 'PRIMARY';

  $<HTMLElement>('kpi-sens').textContent = `${estimateRxSensitivityDbm(sf, bw).toFixed(1)} dBm`;
  $<HTMLElement>('kpi-toa').textContent = `${computeTimeOnAirMs(sf, bw, 5, 64).toFixed(1)} ms`;
  $<HTMLElement>('kpi-battery').textContent = `${estimateStandbyDays(3200, beacon)} 天`;

  if (/^[0-9a-fA-F]{64}$/.test(psk)) {
    const derived = await deriveChannelKeys(psk, ch);
    $<HTMLElement>('kpi-hash').textContent = `0x${derived.channelHash.toString(16).padStart(4, '0').toUpperCase()}`;
  } else {
    $<HTMLElement>('kpi-hash').textContent = 'INVALID PSK';
  }
}

function populateForm(cfg: DeviceConfig): void {
  $<HTMLInputElement>('cfg-callsign').value = cfg.callsign;
  $<HTMLInputElement>('cfg-channel').value = cfg.channel_name;
  $<HTMLSelectElement>('cfg-region').value = cfg.region;
  $<HTMLInputElement>('cfg-freq').value = String(cfg.freq_hz);
  $<HTMLSelectElement>('cfg-sf').value = String(cfg.sf);
  $<HTMLSelectElement>('cfg-bw').value = String(cfg.bw_khz);
  $<HTMLInputElement>('cfg-power').value = String(cfg.tx_power_dbm);
  $<HTMLInputElement>('cfg-hops').value = String(cfg.max_hops);
  $<HTMLInputElement>('cfg-beacon').value = String(cfg.beacon_interval_s);
  $<HTMLInputElement>('cfg-sleep').value = String(cfg.sleep_timeout_s);
  $<HTMLInputElement>('cfg-psk').value = cfg.psk_hex;
  void refreshKpis();
}

function readFormConfig(): DeviceConfig {
  return {
    ...currentConfig,
    callsign: $<HTMLInputElement>('cfg-callsign').value.trim(),
    channel_name: $<HTMLInputElement>('cfg-channel').value.trim(),
    region: $<HTMLSelectElement>('cfg-region').value as RegionCode,
    freq_hz: Number($<HTMLInputElement>('cfg-freq').value),
    sf: Number($<HTMLSelectElement>('cfg-sf').value),
    bw_khz: Number($<HTMLSelectElement>('cfg-bw').value) as 125 | 250 | 500,
    tx_power_dbm: Number($<HTMLInputElement>('cfg-power').value),
    max_hops: Number($<HTMLInputElement>('cfg-hops').value),
    beacon_interval_s: Number($<HTMLInputElement>('cfg-beacon').value),
    sleep_timeout_s: Number($<HTMLInputElement>('cfg-sleep').value),
    psk_hex: $<HTMLInputElement>('cfg-psk').value.trim().toLowerCase(),
  };
}

function setConnUi(connected: boolean, label: string): void {
  const pill = $<HTMLElement>('conn-pill');
  pill.textContent = label;
  pill.className = `pill ${connected ? 'online' : 'offline'}`;
  $<HTMLButtonElement>('btn-disconnect').classList.toggle('hidden', !connected);
}

async function connectTransport(next: MeshSerialTransport): Promise<void> {
  if (transport?.connected) await transport.disconnect();
  transport = next;
  await transport.connect();
  setConnUi(true, next.mode === 'virtual' ? '虚拟终端 · VIRTUAL' : '已连接 · WEBSERIAL');
  appendSerialLog('SYS', `Connected via ${next.mode.toUpperCase()} (115200 8N1)`);

  const ping = await sendAndLog({ cmd: 'PING' });
  if (ping.ok && ping.data && typeof ping.data === 'object') {
    const d = ping.data as { fw?: string; hw?: string };
    $<HTMLElement>('fw-badge').textContent = `FW: ${d.fw || '?'} / ${d.hw || '?'}`;
  }
  const cfgRes = await sendAndLog({ cmd: 'GET_CONFIG' });
  if (cfgRes.ok && cfgRes.data) {
    currentConfig = cfgRes.data as DeviceConfig;
    populateForm(currentConfig);
    renderMap();
    renderEpd();
  }
  await sendAndLog({ cmd: 'GET_NEIGHBORS' });
}

async function sendAndLog(cmd: Record<string, unknown>): Promise<SerialResponse> {
  appendSerialLog('TX', JSON.stringify(cmd));
  if (!transport?.connected) {
    const err: SerialResponse = { ok: false, error: 'Not connected' };
    appendSerialLog('RX', JSON.stringify(err));
    return err;
  }
  const res = await transport.sendCommand(cmd);
  appendSerialLog('RX', JSON.stringify(res));
  return res;
}

async function runCryptoLab(): Promise<void> {
  const cfg = readFormConfig();
  const pt = $<HTMLInputElement>('lab-plaintext').value;
  try {
    const res = await encryptAndSignFrame({
      originId: cfg.node_id,
      destId: 0xffffffff,
      msgId: msgCounter++,
      hopLimit: cfg.max_hops,
      isSos: false,
      plaintext: pt,
      pskHex: cfg.psk_hex,
      channelName: cfg.channel_name,
    });
    lastFrameWire = res.wire;
    $<HTMLElement>('lab-hdr').textContent = res.headerHex;
    $<HTMLElement>('lab-ct').textContent = res.ciphertextHex || '(empty)';
    $<HTMLElement>('lab-tag').textContent = res.tagHex;

    // Simulate relay decrementing hop_limit and verify decryption succeeds
    const relayed = res.wire.slice();
    if (relayed[14] > 0) relayed[14] -= 1;
    const verified = await verifyAndDecryptFrame(relayed, cfg.psk_hex, cfg.channel_name);
    const out = $<HTMLElement>('lab-verify-out');
    if (verified.ok) {
      out.className = 'verify-banner ok';
      out.textContent = `VERIFIED OK (${res.wire.length}B frame, relay TTL=${verified.hopLimit}) → "${verified.plaintext}"`;
    } else {
      out.className = 'verify-banner err';
      out.textContent = `VERIFY FAILED: ${verified.error}`;
    }
  } catch (e) {
    const out = $<HTMLElement>('lab-verify-out');
    out.className = 'verify-banner err';
    out.textContent = `ERROR: ${(e as Error).message}`;
  }
}

async function runTamperTest(): Promise<void> {
  if (!lastFrameWire) await runCryptoLab();
  if (!lastFrameWire) return;
  const cfg = readFormConfig();
  const tampered = lastFrameWire.slice();
  tampered[20] ^= 0x01; // Flip 1 bit in ciphertext
  const check = await verifyAndDecryptFrame(tampered, cfg.psk_hex, cfg.channel_name);
  const out = $<HTMLElement>('lab-verify-out');
  if (!check.ok) {
    out.className = 'verify-banner err';
    out.textContent = `TAMPER BLOCKED (1-bit flipped at byte 20): ${check.error}`;
  }
}

// --- TAB 2: OFFLINE TOPOLOGY MAP ---
function kmToSvg(xKm: number, yKm: number): [number, number] {
  return [xKm * 60, yKm * 60];
}

function renderMap(): void {
  const svg = $<SVGSVGElement>('topo-svg');
  const cfg = readFormConfig();
  const links = computeLinks(scenario.nodes, {
    freqHz: cfg.freq_hz,
    sf: cfg.sf,
    bwKhz: cfg.bw_khz,
    txPowerDbm: cfg.tx_power_dbm,
    envLossDbPerKm: scenario.envLossDbPerKm,
  });
  $<HTMLElement>('sim-link-count').textContent = `${links.length} RF Links`;

  const reachedSet = new Set(lastSim?.reachedNodeIds || []);
  const activeEdges = new Set(
    (lastSim?.events || [])
      .filter((e) => e.status === 'relayed' || e.status === 'delivered')
      .map((e) => `${Math.min(e.fromId, e.toId)}-${Math.max(e.fromId, e.toId)}`),
  );

  const parts: string[] = [];
  // Grid lines (every 1 km)
  for (let gx = 1; gx < 12; gx++) {
    parts.push(`<line x1="${gx * 60}" y1="0" x2="${gx * 60}" y2="480" stroke="#132a35" stroke-width="1"/>`);
  }
  for (let gy = 1; gy < 8; gy++) {
    parts.push(`<line x1="0" y1="${gy * 60}" x2="720" y2="${gy * 60}" stroke="#132a35" stroke-width="1"/>`);
  }
  // Topographic elevation contours
  for (const c of scenario.contours) {
    const [cx, cy] = kmToSvg(c.cx, c.cy);
    for (const s of [1.0, 0.72, 0.45]) {
      parts.push(
        `<ellipse cx="${cx}" cy="${cy}" rx="${c.rx * 60 * s}" ry="${c.ry * 60 * s}" fill="none" stroke="#1d4252" stroke-dasharray="4 3" stroke-width="1.2"/>`,
      );
    }
    parts.push(`<text x="${cx}" y="${cy - 4}" fill="#4d7888" font-size="10" font-family="monospace" text-anchor="middle">${c.label}</text>`);
  }

  // RF Links
  for (const l of links) {
    const na = scenario.nodes.find((n) => n.id === l.a)!;
    const nb = scenario.nodes.find((n) => n.id === l.b)!;
    const [x1, y1] = kmToSvg(na.xKm, na.yKm);
    const [x2, y2] = kmToSvg(nb.xKm, nb.yKm);
    const edgeKey = `${Math.min(l.a, l.b)}-${Math.max(l.a, l.b)}`;
    const isActive = activeEdges.has(edgeKey);
    const stroke = isActive ? (lastSim?.isSos ? '#f97316' : '#10b981') : '#295769';
    const width = isActive ? 3 : 1.5;
    parts.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}" stroke-opacity="${isActive ? 0.95 : 0.65}"/>`);
    if (isActive || links.length <= 12) {
      parts.push(`<text x="${(x1 + x2) / 2}" y="${(y1 + y2) / 2 - 4}" fill="${isActive ? '#fde68a' : '#6f96a6'}" font-size="9.5" font-family="monospace" text-anchor="middle">${l.distanceKm}km · ${l.rssiDbm}dBm</text>`);
    }
  }

  // Nodes
  for (const n of scenario.nodes) {
    const [nx, ny] = kmToSvg(n.xKm, n.yKm);
    let fill = '#2ea1ad';
    if (!n.online) fill = '#475569';
    else if (!n.sameKey) fill = '#a855f7';
    else if (n.id === originNodeId) fill = '#f59e0b';
    else if (reachedSet.has(n.id)) fill = '#10b981';

    const ring = n.id === selectedNodeId ? `<circle cx="${nx}" cy="${ny}" r="22" fill="none" stroke="#f8fafc" stroke-dasharray="3 2" stroke-width="1.5"/>` : '';
    parts.push(
      `<g class="sim-node" data-node-id="${n.id}" style="cursor:pointer">
        ${ring}
        <circle cx="${nx}" cy="${ny}" r="15" fill="${fill}" stroke="#081319" stroke-width="2.5"/>
        <text x="${nx}" y="${ny + 4}" fill="#081319" font-size="10" font-weight="bold" font-family="monospace" text-anchor="middle">${n.id}</text>
        <text x="${nx}" y="${ny + 28}" fill="#e6f0f2" font-size="11" font-weight="600" font-family="monospace" text-anchor="middle">${n.callsign}</text>
        <text x="${nx}" y="${ny + 40}" fill="#8ea9b3" font-size="9.5" font-family="monospace" text-anchor="middle">${n.altM}m · ${n.online ? (n.sameKey ? 'AES' : 'DIFF-KEY') : 'OFFLINE'}</text>
      </g>`,
    );
  }

  svg.innerHTML = parts.join('');
  updateSelectedNodeBox();
}

function updateSelectedNodeBox(): void {
  const n = scenario.nodes.find((x) => x.id === selectedNodeId) || scenario.nodes[0];
  if (!n) return;
  selectedNodeId = n.id;
  $<HTMLElement>('sel-node-title').textContent =
    `选中节点：${n.callsign} (#${n.id} · ${n.altM}m · ${n.online ? '在线' : '已屏蔽'} · ${n.sameKey ? '同频道密钥' : '异密钥'})`;
}

function runFlood(isSos: boolean, customMsg?: string): void {
  const cfg = readFormConfig();
  const msg = customMsg || $<HTMLInputElement>('sim-msg').value.trim() || 'Ping';
  const links = computeLinks(scenario.nodes, {
    freqHz: cfg.freq_hz,
    sf: cfg.sf,
    bwKhz: cfg.bw_khz,
    txPowerDbm: cfg.tx_power_dbm,
    envLossDbPerKm: scenario.envLossDbPerKm,
  });
  lastSim = simulateManagedFlood({
    nodes: scenario.nodes,
    links,
    originId: originNodeId,
    message: msg,
    maxHops: cfg.max_hops,
    isSos,
  });

  $<HTMLElement>('sim-delivery').textContent = `${lastSim.deliveryRatePct}% (${lastSim.reachedNodeIds.length - 1}/${lastSim.eligibleCount})`;
  $<HTMLElement>('sim-max-hops').textContent = `${lastSim.maxHopsUsed} Hops`;
  $<HTMLElement>('sim-air-tx').textContent = `${lastSim.totalAirTx} Frames`;
  $<HTMLElement>('sim-dedup').textContent = `${lastSim.dedupDrops} Drops`;
  $<HTMLElement>('sim-auth-fails').textContent = `Auth Reject: ${lastSim.authFails}`;

  const tbody = $<HTMLTableSectionElement>('sim-log-body');
  if (lastSim.events.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="muted">无可达链路或源节点已离线</td></tr>';
  } else {
    tbody.innerHTML = lastSim.events
      .map((e) => {
        const cls =
          e.status === 'relayed' ? 'tag-relayed'
          : e.status === 'delivered' ? 'tag-delivered'
          : e.status === 'dedup_drop' ? 'tag-dedup' : 'tag-auth';
        return `<tr>
          <td>${e.step}</td>
          <td>${e.timeMs}ms</td>
          <td>${e.fromCallsign} → ${e.toCallsign}</td>
          <td>H${e.hopNumber} / T${e.remainingTtl}</td>
          <td>${e.rssiDbm}</td>
          <td class="${cls}">${e.status.toUpperCase()}</td>
        </tr>`;
      })
      .join('');
  }
  renderMap();
}

// --- TAB 3: E-INK & 35-KEY HARDWARE DECK ---
const KEY_ROWS: Array<Array<{ label: string; sub?: string; kind?: string }>> = [
  [
    { label: 'Q', sub: '1' }, { label: 'W', sub: '2' }, { label: 'E', sub: '3' },
    { label: 'R', sub: '4' }, { label: 'T', sub: '5' }, { label: 'Y', sub: '6' },
    { label: 'U', sub: '7' }, { label: 'I', sub: '8' }, { label: 'O', sub: '9' }, { label: 'P', sub: '0' },
  ],
  [
    { label: 'A' }, { label: 'S' }, { label: 'D' }, { label: 'F' }, { label: 'G' },
    { label: 'H' }, { label: 'J' }, { label: 'K' }, { label: 'L' },
  ],
  [
    { label: 'SH', kind: 'wide' }, { label: 'Z' }, { label: 'X' }, { label: 'C' },
    { label: 'V' }, { label: 'B' }, { label: 'N' }, { label: 'M' }, { label: 'DEL', kind: 'wide' },
  ],
  [
    { label: 'FN', kind: 'amber wide' }, { label: '123', kind: 'wide' }, { label: ',' },
    { label: 'SPACE', kind: 'space' }, { label: '.' }, { label: 'ALT', kind: 'wide' },
    { label: 'OK', kind: 'amber wide' },
  ],
];

function renderEpd(partial = true): void {
  const canvas = $<HTMLCanvasElement>('epd-canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  if (partial) {
    epdPartialCount++;
    if (epdPartialCount % 8 === 0) epdFullCount++;
  }
  $<HTMLElement>('epd-refresh-badge').textContent = `Full: ${epdFullCount} · Partial: ${epdPartialCount}`;

  // Background warm E-Ink paper
  ctx.fillStyle = '#f1efe1';
  ctx.fillRect(0, 0, 500, 244);

  // Status Bar (0..36)
  ctx.fillStyle = '#14191b';
  ctx.fillRect(0, 0, 500, 36);
  ctx.fillStyle = '#f1efe1';
  ctx.font = 'bold 15px monospace';
  ctx.fillText(`AES-256  ${currentConfig.channel_name.slice(0, 8)}  ${currentConfig.region}`, 12, 23);
  ctx.fillText(`HOPS:${currentConfig.max_hops}  BAT:92%`, 335, 23);

  // Messages area (38..198)
  let y = 62;
  for (const m of epdMessages.slice(-4)) {
    if (m.isSos) {
      ctx.fillStyle = '#14191b';
      ctx.fillRect(8, y - 20, 484, 30);
      ctx.fillStyle = '#f1efe1';
      ctx.font = 'bold 15px monospace';
      ctx.fillText(`!SOS! ${m.sender}: ${m.text.slice(0, 34)}`, 16, y);
    } else {
      ctx.fillStyle = '#14191b';
      ctx.font = 'bold 14px monospace';
      ctx.fillText(`${m.sender} [${m.hops}H]:`, 12, y - 4);
      ctx.font = '15px monospace';
      ctx.fillText(m.text.slice(0, 42), 145, y - 4);
    }
    y += 38;
  }

  // Input Bar (200..244)
  ctx.strokeStyle = '#14191b';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(0, 200);
  ctx.lineTo(500, 200);
  ctx.stroke();
  ctx.fillStyle = '#14191b';
  ctx.font = 'bold 16px monospace';
  ctx.fillText(`> ${epdDraft}_`, 12, 228);
}

function buildQwertyDeck(): void {
  const host = $<HTMLElement>('qwerty-grid');
  host.innerHTML = '';
  for (const row of KEY_ROWS) {
    const rEl = document.createElement('div');
    rEl.className = 'kbd-row';
    for (const k of row) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `kbd-key ${k.kind || ''}`.trim();
      btn.dataset.key = k.label;
      btn.innerHTML = k.sub ? `<small>${k.sub}</small><span>${k.label}</span>` : `<span>${k.label}</span>`;
      btn.addEventListener('click', () => handleDeckKey(k.label, k.sub));
      rEl.appendChild(btn);
    }
    host.appendChild(rEl);
  }
}

async function handleDeckKey(label: string, sub?: string): Promise<void> {
  if (label === 'SH') {
    kbdShift = !kbdShift;
  } else if (label === '123') {
    kbdNum = !kbdNum;
  } else if (label === 'DEL') {
    epdDraft = epdDraft.slice(0, -1);
  } else if (label === 'SPACE') {
    epdDraft += ' ';
  } else if (label === 'OK') {
    if (epdDraft.trim()) {
      const text = epdDraft.trim();
      epdMessages.push({ sender: currentConfig.callsign, text, hops: 0, isSos: false });
      epdDraft = '';
      if (transport?.connected) {
        await sendAndLog({ cmd: 'SEND_MSG', text, sos: false });
      }
      runFlood(false, text);
    }
  } else if (label === 'FN' || label === 'ALT') {
    // Modifier reserved for channel/backlight shortcut
  } else {
    const ch = kbdNum && sub ? sub : kbdShift ? label.toUpperCase() : label.toLowerCase();
    epdDraft = (epdDraft + ch).slice(0, 34);
    if (kbdShift) kbdShift = false;
  }
  $<HTMLElement>('kbd-mod-indicator').textContent = kbdNum ? '123' : kbdShift ? 'ABC' : 'abc';
  renderEpd(true);
}

// --- BOOTSTRAP ---
function init(): void {
  // Tab switching
  document.querySelectorAll<HTMLButtonElement>('.tab').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab!;
      document.querySelectorAll('.tab').forEach((t) => {
        t.classList.toggle('active', t === btn);
        t.setAttribute('aria-selected', String(t === btn));
      });
      document.querySelectorAll('.panel').forEach((p) => {
        p.classList.toggle('active', p.id === `panel-${target}`);
      });
      if (target === 'sim') renderMap();
      if (target === 'deck') renderEpd(false);
    });
  });

  // WebSerial & Virtual Connect
  const serialBtn = $<HTMLButtonElement>('btn-connect-serial');
  if (!isWebSerialSupported()) {
    serialBtn.title = '当前浏览器不支持 Web Serial（请使用 Chrome/Edge 或点击启动虚拟终端）';
  }
  serialBtn.addEventListener('click', async () => {
    try {
      await connectTransport(new WebSerialTransport());
    } catch (e) {
      appendSerialLog('SYS', `WebSerial error: ${(e as Error).message}`);
    }
  });
  $<HTMLButtonElement>('btn-connect-virtual').addEventListener('click', async () => {
    await connectTransport(new VirtualMeshDeckTransport(currentConfig.psk_hex));
  });
  $<HTMLButtonElement>('btn-disconnect').addEventListener('click', async () => {
    if (transport) await transport.disconnect();
    transport = null;
    setConnUi(false, '未连接 · OFFLINE');
    appendSerialLog('SYS', 'Disconnected');
  });

  // Region auto-fill frequency & power limits
  $<HTMLSelectElement>('cfg-region').addEventListener('change', (ev) => {
    const code = (ev.target as HTMLSelectElement).value as RegionCode;
    const preset = REGION_PRESETS[code];
    $<HTMLInputElement>('cfg-freq').value = String(preset.defaultFreqHz);
    const pwr = $<HTMLInputElement>('cfg-power');
    if (Number(pwr.value) > preset.maxPowerDbm) pwr.value = String(preset.maxPowerDbm);
    void refreshKpis();
  });

  ['cfg-sf', 'cfg-bw', 'cfg-beacon', 'cfg-psk', 'cfg-channel'].forEach((id) => {
    $<HTMLElement>(id).addEventListener('input', () => void refreshKpis());
  });

  $<HTMLButtonElement>('btn-gen-psk').addEventListener('click', () => {
    $<HTMLInputElement>('cfg-psk').value = generateRandomPskHex();
    void refreshKpis();
  });

  $<HTMLFormElement>('config-form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const next = readFormConfig();
    const st = $<HTMLElement>('config-status');
    if (!/^[0-9a-f]{64}$/.test(next.psk_hex)) {
      st.className = 'status-msg err';
      st.textContent = 'PSK 必须为 64 位十六进制 (256-bit)';
      return;
    }
    const derived = await deriveChannelKeys(next.psk_hex, next.channel_name);
    next.channel_hash = derived.channelHash;
    currentConfig = next;
    if (transport?.connected) {
      const res = await sendAndLog({ cmd: 'SET_CONFIG', config: next });
      st.className = res.ok ? 'status-msg' : 'status-msg err';
      st.textContent = res.ok ? '已写入设备 NVS 并更新密钥' : `失败: ${res.error}`;
    } else {
      st.className = 'status-msg';
      st.textContent = '已保存至本地仿真配置（连接设备后可一键写入）';
    }
    renderMap();
    renderEpd(true);
  });

  $<HTMLButtonElement>('btn-export-json').addEventListener('click', () => {
    const cfg = readFormConfig();
    const redacted = { ...cfg, psk_hex: '<REDACTED_PROVISION_VIA_WEBSERIAL>' };
    appendSerialLog('SYS', `Exported config profile: ${JSON.stringify(redacted)}`);
  });

  $<HTMLButtonElement>('btn-encrypt-frame').addEventListener('click', () => void runCryptoLab());
  $<HTMLButtonElement>('btn-tamper-test').addEventListener('click', () => void runTamperTest());
  $<HTMLButtonElement>('btn-clear-log').addEventListener('click', () => {
    $<HTMLPreElement>('serial-log').textContent = '';
  });

  // Simulator events
  $<HTMLSelectElement>('sim-scenario').addEventListener('change', (ev) => {
    scenario = createScenario((ev.target as HTMLSelectElement).value as ScenarioId);
    originNodeId = scenario.nodes[0].id;
    selectedNodeId = scenario.nodes[0].id;
    lastSim = null;
    renderMap();
  });
  $<HTMLButtonElement>('btn-add-node').addEventListener('click', () => {
    const nextId = Math.max(...scenario.nodes.map((n) => n.id)) + 1;
    scenario.nodes.push({
      id: nextId,
      callsign: `RELAY-${nextId}`,
      xKm: Math.round((2 + ((nextId * 2.3) % 8.5)) * 10) / 10,
      yKm: Math.round((1.5 + ((nextId * 1.9) % 5.2)) * 10) / 10,
      altM: 760,
      batteryPct: 90,
      online: true,
      sameKey: true,
    });
    selectedNodeId = nextId;
    renderMap();
  });
  $<HTMLButtonElement>('btn-reset-sim').addEventListener('click', () => {
    const id = $<HTMLSelectElement>('sim-scenario').value as ScenarioId;
    scenario = createScenario(id);
    originNodeId = scenario.nodes[0].id;
    selectedNodeId = scenario.nodes[0].id;
    lastSim = null;
    renderMap();
  });

  $<SVGSVGElement>('topo-svg').addEventListener('click', (ev) => {
    const target = (ev.target as Element).closest<SVGGElement>('.sim-node');
    if (target?.dataset.nodeId) {
      selectedNodeId = Number(target.dataset.nodeId);
      renderMap();
    }
  });

  $<HTMLButtonElement>('btn-set-origin').addEventListener('click', () => {
    originNodeId = selectedNodeId;
    renderMap();
  });
  $<HTMLButtonElement>('btn-toggle-online').addEventListener('click', () => {
    const n = scenario.nodes.find((x) => x.id === selectedNodeId);
    if (n) { n.online = !n.online; renderMap(); }
  });
  $<HTMLButtonElement>('btn-toggle-key').addEventListener('click', () => {
    const n = scenario.nodes.find((x) => x.id === selectedNodeId);
    if (n) { n.sameKey = !n.sameKey; renderMap(); }
  });
  $<HTMLButtonElement>('btn-run-flood').addEventListener('click', () => runFlood(false));
  $<HTMLButtonElement>('btn-run-sos').addEventListener('click', () => runFlood(true, 'SOS! NEED ASSISTANCE AT RIDGE'));

  $<HTMLButtonElement>('btn-hw-sos').addEventListener('click', () => {
    epdMessages.push({ sender: currentConfig.callsign, text: 'EMERGENCY BEACON SENT', hops: 0, isSos: true });
    renderEpd(true);
    runFlood(true, 'SOS! EMERGENCY BEACON');
  });

  populateForm(currentConfig);
  buildQwertyDeck();
  renderMap();
  renderEpd(false);
  void runCryptoLab();
  appendSerialLog('SYS', 'MeshDeck MD55-A Configurator ready (100% offline). Click "启动虚拟终端" or "连接 WebSerial".');
}

init();
