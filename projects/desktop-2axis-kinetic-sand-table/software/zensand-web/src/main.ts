import { ZenSandApiClient, type PlaylistState } from './api/client.ts';
import {
  BUILTIN_PATTERNS,
  generatePattern,
  getPatternDefinition,
  type PatternParams,
  type PatternSlug,
} from './core/patterns.ts';
import {
  RHO_MAX_MM,
  computeThrStats,
  formatDuration,
  parseThr,
  serializeThr,
  type ThrPoint,
} from './core/thr.ts';
import { I18N, type Lang } from './ui/i18n.ts';
import { SandTableRenderer, drawPatternThumbnail } from './ui/sandCanvas.ts';

declare global {
  interface Window {
    __lastExportedThr?: string;
    __zensandDebug?: {
      getPointCount: () => number;
      getPlaylistLength: () => number;
    };
  }
}

const api = new ZenSandApiClient();

let lang: Lang = 'zh';
let activeSlug: PatternSlug | 'custom' = 'lotus_petals';
let activePoints: ThrPoint[] = [];
let playIndex = 0;
let isPlaying = true;
let previewSpeed = 12;

let ledEnabled = true;
let ledBrightness = 82;
let ledMode: 'steady' | 'breathe' = 'steady';
let showArm = false;
let showPath = false;

const playlist: PlaylistState = {
  items: [
    { id: 'q-1', slug: 'lotus_petals', title: '12-Petal Lotus / 十二瓣莲花纹' },
    { id: 'q-2', slug: 'golden_mandala', title: 'Golden-Angle Mandala / 黄金角曼陀罗' },
    { id: 'q-3', slug: 'archimedes_spiral', title: 'Archimedes Spiral / 阿基米德等距螺旋' },
  ],
  loop: true,
  autoClear: true,
  currentIndex: 0,
};

const customThrMap = new Map<string, ThrPoint[]>();

const $ = <T extends HTMLElement>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing DOM element #${id}`);
  return el as T;
};

const renderer = new SandTableRenderer($<HTMLCanvasElement>('sand-canvas'));

function t(key: string): string {
  return I18N[lang][key] ?? key;
}

function applyTranslations(): void {
  $('app-title').textContent = t('appTitle');
  $('app-subtitle').textContent = t('appSubtitle');
  document.querySelectorAll<HTMLElement>('[data-i18n]').forEach((el) => {
    const key = el.dataset.i18n;
    if (key) el.textContent = t(key);
  });
  $('btn-play-pause').textContent = isPlaying ? t('pause') : t('play');
  $('btn-reset').textContent = t('reset');
  $('btn-instant').textContent = t('instant');
  renderLibraryGrid();
  renderPlaylist();
}

function updateTelemetry(): void {
  const stats = computeThrStats(activePoints);
  $('stat-points').textContent = String(stats.pointCount);
  $('stat-length').textContent = `${stats.totalLengthMm.toFixed(0)} mm`;
  $('stat-time').textContent = formatDuration(stats.estimatedDurationSec);

  const idx = Math.min(activePoints.length - 1, Math.max(0, Math.floor(playIndex)));
  const pt = activePoints[idx] ?? { theta: 0, rho: 0 };
  const deg = (((pt.theta * 180) / Math.PI) % 360 + 360) % 360;
  const rhoMm = pt.rho * RHO_MAX_MM;
  $('stat-pose').textContent = `θ ${deg.toFixed(1)}° · ρ ${rhoMm.toFixed(1)} mm`;

  const pct = activePoints.length > 1 ? Math.round((idx / (activePoints.length - 1)) * 100) : 0;
  $<HTMLInputElement>('progress-slider').value = String(Math.round((pct / 100) * 1000));
  $('progress-pct').textContent = `${pct}%`;
}

function loadPatternPoints(
  slug: PatternSlug | 'custom',
  title: string,
  desc: string,
  points: ThrPoint[],
  instant = false,
): void {
  activeSlug = slug;
  activePoints = points;
  $('active-pattern-name').textContent = title;
  $('active-pattern-desc').textContent = desc;

  renderer.setPattern(points);
  playIndex = instant ? Math.max(0, points.length - 1) : Math.min(points.length - 1, Math.floor(points.length * 0.25));
  renderer.renderAtIndex(Math.floor(playIndex), {
    ledBrightness,
    ledEnabled,
    showArm,
    showPath,
  });
  updateTelemetry();
  highlightActiveCard();
}

function loadBuiltin(slug: PatternSlug, instant = false): void {
  const def = getPatternDefinition(slug) ?? BUILTIN_PATTERNS[0];
  const pts = generatePattern(def.slug, def.defaults);
  const title = lang === 'zh' ? def.nameZh : def.nameEn;
  const desc = lang === 'zh' ? def.descZh : def.descEn;
  loadPatternPoints(def.slug, title, desc, pts, instant);
}

function highlightActiveCard(): void {
  document.querySelectorAll<HTMLElement>('.pattern-card').forEach((card) => {
    card.classList.toggle('active', card.dataset.slug === activeSlug);
  });
}

function renderLibraryGrid(): void {
  const grid = $('pattern-grid');
  grid.innerHTML = '';

  for (const def of BUILTIN_PATTERNS) {
    const card = document.createElement('div');
    card.className = `pattern-card${def.slug === activeSlug ? ' active' : ''}`;
    card.dataset.slug = def.slug;
    card.dataset.testid = `pattern-card-${def.slug}`;

    const thumb = document.createElement('canvas');
    thumb.width = 120;
    thumb.height = 120;
    drawPatternThumbnail(thumb, generatePattern(def.slug, def.defaults));

    const label = document.createElement('div');
    label.className = 'p-title';
    label.textContent = lang === 'zh' ? def.nameZh : def.nameEn;

    const addBtn = document.createElement('button');
    addBtn.className = 'p-add';
    addBtn.dataset.testid = `add-queue-${def.slug}`;
    addBtn.textContent = `+ ${t('addToQueue')}`;
    addBtn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      enqueueItem(def.slug, `${def.nameEn} / ${def.nameZh}`);
    });

    card.addEventListener('click', () => {
      isPlaying = true;
      $('btn-play-pause').textContent = t('pause');
      loadBuiltin(def.slug, false);
    });

    card.append(thumb, label, addBtn);
    grid.appendChild(card);
  }
}

function enqueueItem(slug: string, title: string, customPts?: ThrPoint[]): void {
  const id = `q-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
  if (customPts) customThrMap.set(id, customPts);
  playlist.items.push({ id, slug, title });
  renderPlaylist();
  void api.syncPlaylist(playlist);
}

function renderPlaylist(): void {
  const ul = $('playlist-list');
  ul.innerHTML = '';
  if (playlist.items.length === 0) {
    const empty = document.createElement('li');
    empty.className = 'muted small';
    empty.textContent = t('queueEmpty');
    ul.appendChild(empty);
    return;
  }

  playlist.items.forEach((item, idx) => {
    const li = document.createElement('li');
    li.className = `playlist-item${idx === playlist.currentIndex ? ' current' : ''}`;
    li.dataset.testid = `playlist-item-${idx}`;

    const name = document.createElement('span');
    name.className = 'small';
    name.textContent = `${idx + 1}. ${item.title}`;

    const actions = document.createElement('div');
    actions.className = 'playlist-item-actions';

    const playBtn = document.createElement('button');
    playBtn.className = 'icon-btn';
    playBtn.textContent = '▶';
    playBtn.title = t('play');
    playBtn.addEventListener('click', () => {
      playlist.currentIndex = idx;
      const custom = customThrMap.get(item.id);
      if (custom) {
        loadPatternPoints('custom', item.title, 'Custom playlist pattern', custom, false);
      } else {
        loadBuiltin(item.slug as PatternSlug, false);
      }
      renderPlaylist();
      void api.sendCommand('play', item.slug);
    });

    const upBtn = document.createElement('button');
    upBtn.className = 'icon-btn';
    upBtn.textContent = '↑';
    upBtn.disabled = idx === 0;
    upBtn.addEventListener('click', () => {
      if (idx === 0) return;
      [playlist.items[idx - 1], playlist.items[idx]] = [playlist.items[idx], playlist.items[idx - 1]];
      renderPlaylist();
      void api.syncPlaylist(playlist);
    });

    const downBtn = document.createElement('button');
    downBtn.className = 'icon-btn';
    downBtn.textContent = '↓';
    downBtn.disabled = idx === playlist.items.length - 1;
    downBtn.addEventListener('click', () => {
      if (idx >= playlist.items.length - 1) return;
      [playlist.items[idx + 1], playlist.items[idx]] = [playlist.items[idx], playlist.items[idx + 1]];
      renderPlaylist();
      void api.syncPlaylist(playlist);
    });

    const delBtn = document.createElement('button');
    delBtn.className = 'icon-btn';
    delBtn.textContent = '✕';
    delBtn.dataset.testid = `playlist-remove-${idx}`;
    delBtn.addEventListener('click', () => {
      playlist.items.splice(idx, 1);
      if (playlist.currentIndex >= playlist.items.length) {
        playlist.currentIndex = Math.max(0, playlist.items.length - 1);
      }
      renderPlaylist();
      void api.syncPlaylist(playlist);
    });

    actions.append(playBtn, upBtn, downBtn, delBtn);
    li.append(name, actions);
    ul.appendChild(li);
  });
}

function readCreatorParams(): { family: PatternSlug; params: PatternParams } {
  const family = $<HTMLSelectElement>('creator-family').value as PatternSlug;
  const params: PatternParams = {
    turns: Number($<HTMLInputElement>('param-turns').value),
    lobes: Number($<HTMLInputElement>('param-lobes').value),
    amplitude: Number($<HTMLInputElement>('param-amplitude').value),
    innerRho: Number($<HTMLInputElement>('param-inner').value),
    outerRho: Number($<HTMLInputElement>('param-outer').value),
    twist: Number($<HTMLInputElement>('param-twist').value),
    samples: Number($<HTMLInputElement>('param-samples').value),
  };
  return { family, params };
}

function syncCreatorLabels(): void {
  const { params } = readCreatorParams();
  $('val-turns').textContent = String(params.turns);
  $('val-lobes').textContent = String(params.lobes);
  $('val-amplitude').textContent = params.amplitude.toFixed(2);
  $('val-inner').textContent = params.innerRho.toFixed(2);
  $('val-outer').textContent = params.outerRho.toFixed(2);
  $('val-twist').textContent = params.twist.toFixed(2);
  $('val-samples').textContent = String(params.samples);
}

function previewCreatorPattern(): void {
  syncCreatorLabels();
  const { family, params } = readCreatorParams();
  const title = $<HTMLInputElement>('creator-name').value.trim() || 'Custom Pattern';
  const pts = generatePattern(family, params);
  loadPatternPoints('custom', title, `${family} · turns=${params.turns}, lobes=${params.lobes}`, pts, true);
}

function initCreatorControls(): void {
  const sel = $<HTMLSelectElement>('creator-family');
  for (const def of BUILTIN_PATTERNS) {
    const opt = document.createElement('option');
    opt.value = def.slug;
    opt.textContent = `${def.nameZh} (${def.nameEn})`;
    sel.appendChild(opt);
  }
  sel.value = 'golden_mandala';

  const applyDefaults = () => {
    const def = getPatternDefinition(sel.value);
    if (!def) return;
    $<HTMLInputElement>('param-turns').value = String(def.defaults.turns);
    $<HTMLInputElement>('param-lobes').value = String(def.defaults.lobes);
    $<HTMLInputElement>('param-amplitude').value = String(def.defaults.amplitude);
    $<HTMLInputElement>('param-inner').value = String(def.defaults.innerRho);
    $<HTMLInputElement>('param-outer').value = String(def.defaults.outerRho);
    $<HTMLInputElement>('param-twist').value = String(def.defaults.twist);
    $<HTMLInputElement>('param-samples').value = String(def.defaults.samples);
    previewCreatorPattern();
  };

  sel.addEventListener('change', applyDefaults);
  ['param-turns', 'param-lobes', 'param-amplitude', 'param-inner', 'param-outer', 'param-twist', 'param-samples'].forEach((id) => {
    $(id).addEventListener('input', previewCreatorPattern);
  });

  $('btn-export-thr').addEventListener('click', () => {
    const title = $<HTMLInputElement>('creator-name').value.trim() || 'zensand_custom';
    const safeSlug = title.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'zensand_custom';
    const { family, params } = readCreatorParams();
    const pts = generatePattern(family, params);
    const thrText = serializeThr(pts, title, `Parametric ${family} (turns=${params.turns}, lobes=${params.lobes})`);
    window.__lastExportedThr = thrText;

    const blob = new Blob([thrText], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${safeSlug}.thr`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);

    $('creator-feedback').textContent = `${t('exportedOk')}: ${safeSlug}.thr (${pts.length} pts)`;
  });

  $('btn-save-queue').addEventListener('click', () => {
    const title = $<HTMLInputElement>('creator-name').value.trim() || 'Custom Pattern';
    const { family, params } = readCreatorParams();
    const pts = generatePattern(family, params);
    enqueueItem('custom', title, pts);
    $('creator-feedback').textContent = `+ ${title} (${pts.length} pts)`;
  });

  syncCreatorLabels();
}

function wireEvents(): void {
  // Tabs
  document.querySelectorAll<HTMLButtonElement>('.tab').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach((b) => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      $(`panel-${btn.dataset.tab}`).classList.add('active');
      if (btn.dataset.tab === 'creator') {
        previewCreatorPattern();
      }
    });
  });

  // Language switch
  $('lang-toggle').addEventListener('click', () => {
    lang = lang === 'zh' ? 'en' : 'zh';
    applyTranslations();
    if (activeSlug !== 'custom') {
      const def = getPatternDefinition(activeSlug);
      if (def) {
        $('active-pattern-name').textContent = lang === 'zh' ? def.nameZh : def.nameEn;
        $('active-pattern-desc').textContent = lang === 'zh' ? def.descZh : def.descEn;
      }
    }
  });

  // Transport controls
  $('btn-play-pause').addEventListener('click', () => {
    isPlaying = !isPlaying;
    $('btn-play-pause').textContent = isPlaying ? t('pause') : t('play');
    void api.sendCommand(isPlaying ? 'play' : 'pause', activeSlug);
  });

  $('btn-reset').addEventListener('click', () => {
    renderer.resetSandBed();
    playIndex = 0;
    isPlaying = true;
    $('btn-play-pause').textContent = t('pause');
    updateTelemetry();
  });

  $('btn-instant').addEventListener('click', () => {
    playIndex = Math.max(0, activePoints.length - 1);
    isPlaying = false;
    $('btn-play-pause').textContent = t('play');
    renderer.renderAtIndex(playIndex, { ledBrightness, ledEnabled, showArm, showPath });
    updateTelemetry();
  });

  $<HTMLSelectElement>('select-speed').addEventListener('change', (ev) => {
    previewSpeed = Number((ev.target as HTMLSelectElement).value);
  });

  $<HTMLInputElement>('progress-slider').addEventListener('input', (ev) => {
    const frac = Number((ev.target as HTMLInputElement).value) / 1000;
    playIndex = Math.floor(frac * Math.max(0, activePoints.length - 1));
    renderer.renderAtIndex(playIndex, { ledBrightness, ledEnabled, showArm, showPath });
    updateTelemetry();
  });

  $<HTMLInputElement>('toggle-arm').addEventListener('change', (ev) => {
    showArm = (ev.target as HTMLInputElement).checked;
  });

  $<HTMLInputElement>('toggle-path').addEventListener('change', (ev) => {
    showPath = (ev.target as HTMLInputElement).checked;
  });

  // .thr import from file or pasted text
  $<HTMLInputElement>('file-thr').addEventListener('change', async (ev) => {
    const file = (ev.target as HTMLInputElement).files?.[0];
    if (!file) return;
    const text = await file.text();
    $<HTMLTextAreaElement>('thr-paste').value = text;
    parseAndLoadPastedThr(file.name);
  });

  $('btn-parse-thr').addEventListener('click', () => parseAndLoadPastedThr('Imported .thr'));

  // Lighting controls
  const syncLight = () => {
    $('led-pct').textContent = `${ledBrightness}%`;
    void api.updateLight(ledBrightness, ledEnabled, ledMode);
  };

  $<HTMLInputElement>('led-enabled').addEventListener('change', (ev) => {
    ledEnabled = (ev.target as HTMLInputElement).checked;
    syncLight();
  });

  $<HTMLInputElement>('led-brightness').addEventListener('input', (ev) => {
    ledBrightness = Number((ev.target as HTMLInputElement).value);
    syncLight();
  });

  $('led-mode-steady').addEventListener('click', () => {
    ledMode = 'steady';
    $('led-mode-steady').classList.add('active');
    $('led-mode-breathe').classList.remove('active');
    syncLight();
  });

  $('led-mode-breathe').addEventListener('click', () => {
    ledMode = 'breathe';
    $('led-mode-breathe').classList.add('active');
    $('led-mode-steady').classList.remove('active');
    syncLight();
  });

  // Playlist flags & Device motion buttons
  $<HTMLInputElement>('queue-loop').addEventListener('change', (ev) => {
    playlist.loop = (ev.target as HTMLInputElement).checked;
    void api.syncPlaylist(playlist);
  });
  $<HTMLInputElement>('queue-autoclear').addEventListener('change', (ev) => {
    playlist.autoClear = (ev.target as HTMLInputElement).checked;
    void api.syncPlaylist(playlist);
  });

  $('btn-home').addEventListener('click', () => {
    $('motion-status').textContent = t('statusHoming');
    void api.sendCommand('home');
    setTimeout(() => {
      $('motion-status').textContent = t('statusHomed');
    }, 500);
  });

  $('btn-estop').addEventListener('click', () => {
    isPlaying = false;
    $('btn-play-pause').textContent = t('play');
    $('motion-status').textContent = t('statusEstop');
    void api.sendCommand('estop');
  });
}

function parseAndLoadPastedThr(label: string): void {
  const text = $<HTMLTextAreaElement>('thr-paste').value;
  const res = parseThr(text);
  const msg = $('thr-import-msg');
  if (!res.ok) {
    msg.textContent = res.errors[0] ? `Line ${res.errors[0].line}: ${res.errors[0].message}` : 'No valid points';
    return;
  }
  msg.textContent = `${t('importedOk')} (${res.points.length} pts)`;
  loadPatternPoints('custom', label, `Imported .thr (${res.points.length} points)`, res.points, true);
}

let lastFrameTs = performance.now();
function tickAnimation(now: number): void {
  const dt = Math.min(0.1, (now - lastFrameTs) / 1000);
  lastFrameTs = now;

  if (isPlaying && activePoints.length > 1) {
    playIndex += dt * 18 * previewSpeed;
    if (playIndex >= activePoints.length - 1) {
      playIndex = activePoints.length - 1;
      isPlaying = false;
      $('btn-play-pause').textContent = t('play');
    }
    updateTelemetry();
  }

  let effectiveBrightness = ledBrightness;
  if (ledEnabled && ledMode === 'breathe') {
    const wave = 0.55 + 0.45 * Math.sin(now / 700);
    effectiveBrightness = Math.round(ledBrightness * wave);
  }

  renderer.renderAtIndex(Math.floor(playIndex), {
    ledBrightness: effectiveBrightness,
    ledEnabled,
    showArm,
    showPath,
  });

  requestAnimationFrame(tickAnimation);
}

async function bootstrap(): Promise<void> {
  initCreatorControls();
  wireEvents();
  applyTranslations();
  loadBuiltin('lotus_petals', false);

  window.__zensandDebug = {
    getPointCount: () => activePoints.length,
    getPlaylistLength: () => playlist.items.length,
  };

  const status = await api.getStatus();
  if (status) {
    $('device-badge').textContent = 'ESP32-C3 API Connected';
  } else {
    $('device-badge').textContent = 'Standalone Simulator';
  }

  requestAnimationFrame(tickAnimation);
}

void bootstrap();
