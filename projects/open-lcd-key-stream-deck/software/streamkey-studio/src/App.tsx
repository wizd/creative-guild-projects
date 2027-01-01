import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { KeyTile } from './components/KeyTile';
import { BUILTIN_ICONS, createDefaultProfile, createKey, EMOJI_SWATCHES, PRESET_ACTIONS } from './data/presets';
import { encodeKeyIconPacket } from './protocol/iconRenderer';
import {
  bytesToHex,
  Command,
  encodeFrame,
  hotkeyToHidReport,
  MEDIA_USAGE_MAP,
} from './protocol/streamkeyProtocol';
import type {
  ActionType,
  ConsoleLogEntry,
  DeckPage,
  KeyConfig,
  MediaCommand,
  ObsCommand,
  StreamKeyProfile,
} from './types';

type Lang = 'zh' | 'en';

const COPY = {
  zh: {
    subtitle: '开源彩屏图标直播快捷键控台 · 6 键 IPS + 无限翻页',
    simulateOn: '模拟按下中 (点击触发)',
    simulateOff: '一键实时模拟',
    syncDevice: '同步图标至设备',
    connectUsb: '连接 WebSerial',
    exportJson: '导出配置 JSON',
    importJson: '导入配置',
    addPage: '+ 新建页面',
    presetsTitle: '预设动作库 (可拖入键位)',
    hwSpecTitle: '硬件对齐参数 (Phase 1+2)',
    deckHint: '编辑模式：拖拽互换键位 / 双击试按 · 模拟模式：点击或按键盘 1–6 / [ ] 实时触发',
    consoleTitle: '实时二进制协议与 HID 监控台',
    clearLog: '清空',
    inspectorTitle: '按键图标与动作配置',
    iconSource: '图标类型',
    uploadImg: '上传自定义图片 (自动转 72×72 RGB565)',
    labelText: '键帽文字',
    actionType: '绑定动作类型',
    testPress: '立即测试触发',
    brightness: '屏幕背光亮度',
    virtualReady: '离线虚拟硬件就绪',
    serialConnected: 'WebSerial 已连接',
  },
  en: {
    subtitle: 'Open-Source 6-Key IPS Icon Macro Stream Deck Configurator',
    simulateOn: 'Simulating (Click to Fire)',
    simulateOff: 'Live Simulate Mode',
    syncDevice: 'Flash Icons (RLE565)',
    connectUsb: 'Connect WebSerial',
    exportJson: 'Export JSON',
    importJson: 'Import JSON',
    addPage: '+ New Page',
    presetsTitle: 'Preset Actions (Drag to Key)',
    hwSpecTitle: 'Hardware Spec (Phase 1+2)',
    deckHint: 'Edit mode: drag to swap keys / double-click to fire · Simulate mode: click or press 1–6 / [ ]',
    consoleTitle: 'Live Binary Protocol & HID Monitor',
    clearLog: 'Clear',
    inspectorTitle: 'Key Icon & Action Inspector',
    iconSource: 'Icon Source',
    uploadImg: 'Upload Custom Image (auto 72×72 RGB565)',
    labelText: 'Key Label',
    actionType: 'Action Binding',
    testPress: 'Test Trigger Now',
    brightness: 'IPS Backlight Brightness',
    virtualReady: 'Offline Virtual Deck Ready',
    serialConnected: 'WebSerial Connected',
  },
} as const;

const HOTKEY_KEYS = [
  'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
  'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
  '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',
  'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12', 'F13', 'F14', 'F15', 'F16',
  'Space', 'Enter', 'Tab', 'Esc',
];

function nowTime(): string {
  return new Date().toTimeString().slice(0, 8);
}

export const App: React.FC = () => {
  const [lang, setLang] = useState<Lang>('zh');
  const [profile, setProfile] = useState<StreamKeyProfile>(() => createDefaultProfile());
  const [folderStack, setFolderStack] = useState<Array<{ folderId: string; pageIdx: number }>>([
    { folderId: 'home', pageIdx: 0 },
  ]);
  const [selectedKeyIdx, setSelectedKeyIdx] = useState<number>(0);
  const [simulateMode, setSimulateMode] = useState<boolean>(false);
  const [pressedIdx, setPressedIdx] = useState<number | null>(null);
  const [serialConnected, setSerialConnected] = useState<boolean>(false);
  const [seq, setSeq] = useState<number>(1);
  const [logs, setLogs] = useState<ConsoleLogEntry[]>([
    {
      id: 'init-1',
      timestamp: nowTime(),
      kind: 'device',
      title: 'StreamKey LCD Virtual Deck Online',
      detail: 'ESP32-S3-N16R8 (8MB PSRAM) • 3.5" 480×320 IPS • Protocol v1 CRC16-CCITT',
    },
  ]);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const importInputRef = useRef<HTMLInputElement>(null);
  const serialWriterRef = useRef<WritableStreamDefaultWriter<Uint8Array> | null>(null);

  const t = COPY[lang];
  const currentFrame = folderStack[folderStack.length - 1];
  const activeFolder = useMemo(
    () => profile.folders.find((f) => f.id === currentFrame.folderId) ?? profile.folders[0],
    [profile.folders, currentFrame.folderId],
  );
  const activePage = activeFolder.pages[currentFrame.pageIdx] ?? activeFolder.pages[0];
  const selectedKey = activePage.keys[selectedKeyIdx] ?? activePage.keys[0];

  const appendLog = useCallback((entry: Omit<ConsoleLogEntry, 'id' | 'timestamp'>) => {
    setLogs((prev) => [
      { ...entry, id: `${Date.now()}-${Math.random().toString(16).slice(2, 6)}`, timestamp: nowTime() },
      ...prev.slice(0, 39),
    ]);
  }, []);

  const sendWireFrame = useCallback(async (bytes: Uint8Array) => {
    if (serialWriterRef.current) {
      try {
        await serialWriterRef.current.write(bytes);
      } catch {
        setSerialConnected(false);
        serialWriterRef.current = null;
      }
    }
  }, []);

  const updateKeyAt = useCallback(
    (keyIndex: number, updater: (prev: KeyConfig) => KeyConfig) => {
      setProfile((prev) => ({
        ...prev,
        folders: prev.folders.map((folder) => {
          if (folder.id !== activeFolder.id) return folder;
          return {
            ...folder,
            pages: folder.pages.map((page, pIdx) => {
              if (pIdx !== currentFrame.pageIdx) return page;
              const nextKeys = [...page.keys] as DeckPage['keys'];
              nextKeys[keyIndex] = updater(nextKeys[keyIndex]);
              return { ...page, keys: nextKeys };
            }),
          };
        }),
      }));
    },
    [activeFolder.id, currentFrame.pageIdx],
  );

  const goPage = useCallback(
    (delta: number) => {
      const count = activeFolder.pages.length;
      const nextIdx = (currentFrame.pageIdx + delta + count) % count;
      setFolderStack((prev) => {
        const copy = [...prev];
        copy[copy.length - 1] = { ...copy[copy.length - 1], pageIdx: nextIdx };
        return copy;
      });
      const nextSeq = (seq + 1) & 0xff;
      setSeq(nextSeq);
      const wire = encodeFrame(Command.SetPage, nextSeq, new Uint8Array([nextIdx]));
      void sendWireFrame(wire);
      appendLog({
        kind: 'nav',
        title: `Page ${nextIdx + 1}/${count} (${activeFolder.pages[nextIdx].name})`,
        detail: `Folder "${activeFolder.name}" • CMD=SET_PAGE`,
        hexPreview: bytesToHex(wire),
      });
    },
    [activeFolder, currentFrame.pageIdx, seq, sendWireFrame, appendLog],
  );

  const triggerKey = useCallback(
    (keyIdx: number) => {
      const key = activePage.keys[keyIdx];
      setPressedIdx(keyIdx);
      window.setTimeout(() => setPressedIdx((cur) => (cur === keyIdx ? null : cur)), 160);

      const nextSeq = (seq + 1) & 0xff;
      setSeq(nextSeq);
      const keyEventWire = encodeFrame(
        Command.KeyEvent,
        nextSeq,
        new Uint8Array([currentFrame.pageIdx, keyIdx, 1]),
      );

      switch (key.actionType) {
        case 'hotkey': {
          const rep = hotkeyToHidReport(key.hotkey);
          appendLog({
            kind: 'hid',
            title: `HID Keyboard: ${rep.label}`,
            detail: `Key #${keyIdx + 1} (${key.title}) • UsagePage=0x07 Mod=0x${rep.modifiers.toString(16).padStart(2, '0')} Key=0x${rep.usage.toString(16).padStart(2, '0')}`,
            hexPreview: bytesToHex(keyEventWire),
          });
          break;
        }
        case 'media': {
          const m = MEDIA_USAGE_MAP[key.mediaCommand];
          appendLog({
            kind: 'hid',
            title: `HID Consumer Media: ${m.label}`,
            detail: `Key #${keyIdx + 1} (${key.title}) • UsagePage=0x0C Usage=0x${m.usage.toString(16).padStart(4, '0').toUpperCase()}`,
            hexPreview: bytesToHex(keyEventWire),
          });
          break;
        }
        case 'obs': {
          const obsReq = JSON.stringify({
            op: 6,
            d: {
              requestType: key.obs.command,
              requestData:
                key.obs.command === 'SetCurrentProgramScene'
                  ? { sceneName: key.obs.target }
                  : { inputName: key.obs.target },
            },
          });
          appendLog({
            kind: 'obs',
            title: `OBS WebSocket v5: ${key.obs.command}`,
            detail: `${profile.obsWsUrl} → ${obsReq}`,
          });
          break;
        }
        case 'webhook': {
          appendLog({
            kind: 'webhook',
            title: `Webhook Preview (${key.webhook.method})`,
            detail: `${key.webhook.url} • Body=${key.webhook.body || '{}'} (offline dry-run; no external credentials sent)`,
          });
          break;
        }
        case 'macro': {
          const chain = key.macroSteps.map((s) => `${s.hotkey} (${s.delayMs}ms)`).join(' → ');
          appendLog({
            kind: 'hid',
            title: `Macro Sequence (${key.macroSteps.length} steps)`,
            detail: `${key.title}: ${chain}`,
          });
          break;
        }
        case 'folder': {
          const target = profile.folders.find((f) => f.id === key.targetFolderId);
          if (target) {
            setFolderStack((prev) => [...prev, { folderId: target.id, pageIdx: 0 }]);
            setSelectedKeyIdx(0);
            appendLog({
              kind: 'nav',
              title: `Enter Folder → ${target.name}`,
              detail: `Depth=${folderStack.length + 1} • ${target.pages.length} page(s)`,
            });
          }
          break;
        }
        case 'back': {
          if (folderStack.length > 1) {
            setFolderStack((prev) => prev.slice(0, -1));
            setSelectedKeyIdx(0);
            appendLog({
              kind: 'nav',
              title: 'Folder Back ← Parent',
              detail: `Returned to depth ${folderStack.length - 1}`,
            });
          }
          break;
        }
        default:
          appendLog({ kind: 'device', title: `Key #${keyIdx + 1} Pressed`, detail: 'No action bound' });
      }
    },
    [activePage.keys, currentFrame.pageIdx, folderStack.length, profile.folders, profile.obsWsUrl, seq, appendLog],
  );

  // Keyboard shortcuts when simulating: 1..6 trigger keys, [ / ] flip pages
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (!simulateMode) return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.key >= '1' && e.key <= '6') {
        e.preventDefault();
        triggerKey(Number(e.key) - 1);
      } else if (e.key === '[') {
        e.preventDefault();
        goPage(-1);
      } else if (e.key === ']') {
        e.preventDefault();
        goPage(1);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [simulateMode, triggerKey, goPage]);

  const handleSyncAllIcons = async () => {
    let curSeq = seq;
    let totalRaw = 0;
    let totalComp = 0;
    let firstHex = '';
    for (let i = 0; i < 6; i++) {
      curSeq = (curSeq + 1) & 0xff;
      const pkt = await encodeKeyIconPacket(currentFrame.pageIdx, i, activePage.keys[i], curSeq);
      totalRaw += pkt.rawBytes;
      totalComp += pkt.compressedBytes;
      if (i === 0) firstHex = bytesToHex(pkt.frame, 20);
      await sendWireFrame(pkt.frame);
    }
    curSeq = (curSeq + 1) & 0xff;
    const brightWire = encodeFrame(Command.SetBrightness, curSeq, new Uint8Array([profile.brightness]));
    await sendWireFrame(brightWire);
    setSeq(curSeq);

    const savings = ((1 - totalComp / totalRaw) * 100).toFixed(1);
    appendLog({
      kind: 'protocol',
      title: `Flashed 6× 72×72 RGB565 Icons (${serialConnected ? 'WebSerial' : 'Virtual Deck'})`,
      detail: `Raw ${(totalRaw / 1024).toFixed(1)} KB → RLE565 ${(totalComp / 1024).toFixed(1)} KB (${savings}% saved) + Brightness ${profile.brightness}%`,
      hexPreview: firstHex,
    });
  };

  const handleConnectWebSerial = async () => {
    const navSerial = (navigator as Navigator & { serial?: { requestPort: () => Promise<{ open: (o: { baudRate: number }) => Promise<void>; writable: WritableStream<Uint8Array> | null }> } }).serial;
    if (!navSerial) {
      appendLog({
        kind: 'device',
        title: 'WebSerial Not Available in This Browser',
        detail: 'Use Chrome/Edge over HTTPS or localhost for hardware flashing. Offline simulator remains 100% active.',
      });
      return;
    }
    try {
      const port = await navSerial.requestPort();
      await port.open({ baudRate: 921600 });
      if (port.writable) {
        serialWriterRef.current = port.writable.getWriter();
        setSerialConnected(true);
        const ping = encodeFrame(Command.Ping, (seq + 1) & 0xff, new Uint8Array());
        await serialWriterRef.current.write(ping);
        appendLog({
          kind: 'device',
          title: 'WebSerial Hardware Connected (921600 baud)',
          detail: 'Sent PING frame to ESP32-S3-WROOM-1',
          hexPreview: bytesToHex(ping),
        });
      }
    } catch {
      appendLog({
        kind: 'device',
        title: 'WebSerial Port Selection Cancelled',
        detail: 'Continuing in offline virtual hardware mode.',
      });
    }
  };

  const handleExportProfile = () => {
    const json = JSON.stringify(profile, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'streamkey-lcd-profile.json';
    a.click();
    URL.revokeObjectURL(url);
    appendLog({
      kind: 'device',
      title: 'Exported streamkey-lcd-profile.json',
      detail: `${profile.folders.length} folders • ${json.length} bytes`,
    });
  };

  const handleImportProfile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result)) as StreamKeyProfile;
        if (parsed.project !== 'open-lcd-key-stream-deck' || !Array.isArray(parsed.folders) || parsed.folders.length === 0) {
          throw new Error('Invalid StreamKey profile schema');
        }
        setProfile(parsed);
        setFolderStack([{ folderId: parsed.folders[0].id, pageIdx: 0 }]);
        setSelectedKeyIdx(0);
        appendLog({
          kind: 'device',
          title: `Imported Profile: ${parsed.name}`,
          detail: `${parsed.folders.length} folders loaded`,
        });
      } catch (err) {
        appendLog({
          kind: 'device',
          title: 'Import Failed',
          detail: err instanceof Error ? err.message : 'Malformed JSON',
        });
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const handleAddPage = () => {
    const newPageNum = activeFolder.pages.length + 1;
    const blankKeys = Array.from({ length: 6 }, (_, i) =>
      createKey({
        id: `p${newPageNum}-k${i}-${Date.now()}`,
        title: `Key ${i + 1}`,
        visual: {
          iconType: 'svg',
          iconValue: 'bolt',
          label: `KEY ${i + 1}`,
          bgStart: '#161e2e',
          bgEnd: '#0e131e',
          accentColor: '#38bdf8',
          showLabel: true,
        },
      }),
    ) as DeckPage['keys'];
    const newPage: DeckPage = {
      id: `${activeFolder.id}-p${newPageNum}-${Date.now()}`,
      name: `Page ${newPageNum}`,
      keys: blankKeys,
    };
    setProfile((prev) => ({
      ...prev,
      folders: prev.folders.map((f) => (f.id === activeFolder.id ? { ...f, pages: [...f.pages, newPage] } : f)),
    }));
    setFolderStack((prev) => {
      const copy = [...prev];
      copy[copy.length - 1] = { ...copy[copy.length - 1], pageIdx: newPageNum - 1 };
      return copy;
    });
    appendLog({ kind: 'nav', title: `Created Page ${newPageNum}`, detail: `Folder "${activeFolder.name}"` });
  };

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result);
      updateKeyAt(selectedKeyIdx, (k) => ({
        ...k,
        visual: { ...k.visual, iconType: 'image', iconValue: dataUrl },
      }));
      appendLog({
        kind: 'device',
        title: `Loaded Custom Icon on Key #${selectedKeyIdx + 1}`,
        detail: `${file.name} (${Math.round(file.size / 1024)} KB) ready for 72×72 RGB565 RLE encoding`,
      });
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  const handleDropOnKey = (targetIdx: number, e: React.DragEvent) => {
    e.preventDefault();
    const raw = e.dataTransfer.getData('application/x-streamkey');
    if (!raw) return;
    try {
      const payload = JSON.parse(raw) as
        | { kind: 'swap'; fromIdx: number }
        | { kind: 'preset'; presetId: string };
      if (payload.kind === 'swap' && payload.fromIdx !== targetIdx) {
        setProfile((prev) => ({
          ...prev,
          folders: prev.folders.map((folder) => {
            if (folder.id !== activeFolder.id) return folder;
            return {
              ...folder,
              pages: folder.pages.map((page, pIdx) => {
                if (pIdx !== currentFrame.pageIdx) return page;
                const nextKeys = [...page.keys] as DeckPage['keys'];
                const tmp = nextKeys[targetIdx];
                nextKeys[targetIdx] = nextKeys[payload.fromIdx];
                nextKeys[payload.fromIdx] = tmp;
                return { ...page, keys: nextKeys };
              }),
            };
          }),
        }));
        setSelectedKeyIdx(targetIdx);
        appendLog({
          kind: 'device',
          title: `Swapped Key #${payload.fromIdx + 1} ↔ Key #${targetIdx + 1}`,
          detail: `Page "${activePage.name}"`,
        });
      } else if (payload.kind === 'preset') {
        const preset = PRESET_ACTIONS.find((p) => p.id === payload.presetId);
        if (preset) {
          updateKeyAt(targetIdx, () => ({
            ...preset.config,
            id: `key-${Date.now()}-${targetIdx}`,
          }));
          setSelectedKeyIdx(targetIdx);
          appendLog({
            kind: 'device',
            title: `Dropped Preset "${preset.nameEn}" onto Key #${targetIdx + 1}`,
            detail: `Action=${preset.config.actionType}`,
          });
        }
      }
    } catch {
      // Ignore unrecognized drops
    }
  };

  return (
    <div className="sk-app">
      <header className="sk-topbar">
        <div className="sk-brand">
          <div className="sk-brand-mark">SK</div>
          <div>
            <h1>StreamKey Studio</h1>
            <div className="sk-brand-sub">{t.subtitle}</div>
          </div>
        </div>

        <div className="sk-toolbar-actions">
          <span className="sk-status-pill" data-testid="device-status">
            <span className="sk-status-dot" />
            {serialConnected ? t.serialConnected : t.virtualReady}
          </span>

          <button
            type="button"
            data-testid="btn-simulate-toggle"
            className={`sk-btn sk-btn-sim ${simulateMode ? 'is-active' : ''}`}
            onClick={() => setSimulateMode((v) => !v)}
          >
            {simulateMode ? t.simulateOn : t.simulateOff}
          </button>

          <button type="button" data-testid="btn-sync-icons" className="sk-btn sk-btn-primary" onClick={handleSyncAllIcons}>
            {t.syncDevice}
          </button>

          <button type="button" data-testid="btn-connect-usb" className="sk-btn" onClick={handleConnectWebSerial}>
            {t.connectUsb}
          </button>

          <button type="button" data-testid="btn-export-json" className="sk-btn" onClick={handleExportProfile}>
            {t.exportJson}
          </button>

          <button type="button" className="sk-btn" onClick={() => importInputRef.current?.click()}>
            {t.importJson}
          </button>
          <input ref={importInputRef} type="file" accept=".json,application/json" hidden onChange={handleImportProfile} />

          <button
            type="button"
            data-testid="btn-lang-toggle"
            className="sk-btn"
            onClick={() => setLang((l) => (l === 'zh' ? 'en' : 'zh'))}
          >
            {lang === 'zh' ? 'EN' : '中文'}
          </button>
        </div>
      </header>

      <main className="sk-workspace">
        {/* Left Column: Draggable Preset Action Library + Hardware Spec */}
        <aside className="sk-card">
          <h2 className="sk-section-title">{t.presetsTitle}</h2>
          <div className="sk-preset-list">
            {PRESET_ACTIONS.map((preset) => {
              const svg = BUILTIN_ICONS.find((ic) => ic.id === preset.config.visual.iconValue) ?? BUILTIN_ICONS[0];
              return (
                <div
                  key={preset.id}
                  data-testid={`preset-${preset.id}`}
                  className="sk-preset-item"
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData(
                      'application/x-streamkey',
                      JSON.stringify({ kind: 'preset', presetId: preset.id }),
                    );
                  }}
                  onClick={() => {
                    updateKeyAt(selectedKeyIdx, () => ({
                      ...preset.config,
                      id: `key-${Date.now()}-${selectedKeyIdx}`,
                    }));
                    appendLog({
                      kind: 'device',
                      title: `Applied Preset "${preset.nameEn}" → Key #${selectedKeyIdx + 1}`,
                      detail: `Action=${preset.config.actionType}`,
                    });
                  }}
                >
                  <div className="sk-preset-dot" style={{ background: preset.config.visual.bgStart }}>
                    <svg viewBox="0 0 72 72" width="18" height="18" aria-hidden="true">
                      <path d={svg.svgPath} fill={preset.config.visual.accentColor} />
                    </svg>
                  </div>
                  <div className="sk-preset-meta">
                    <div className="sk-preset-name">{lang === 'zh' ? preset.nameZh : preset.nameEn}</div>
                    <div className="sk-preset-sub">{preset.config.actionType.toUpperCase()}</div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="sk-hw-spec">
            <h3 className="sk-section-title" style={{ marginBottom: 4 }}>{t.hwSpecTitle}</h3>
            <div className="sk-hw-spec-row"><span>MCU</span><strong>ESP32-S3-N16R8</strong></div>
            <div className="sk-hw-spec-row"><span>PSRAM</span><strong>8 MB Octal</strong></div>
            <div className="sk-hw-spec-row"><span>PCB</span><strong>114×74×1.2 mm</strong></div>
            <div className="sk-hw-spec-row"><span>Display</span><strong>3.5" 480×320 IPS</strong></div>
            <div className="sk-hw-spec-row"><span>Icon Frame</span><strong>72×72 RLE-RGB565</strong></div>
            <div className="sk-hw-spec-row"><span>Safety</span><strong>5V USB SELV + ESD</strong></div>
          </div>
        </aside>

        {/* Center Column: Physical Deck Visualizer + Live Protocol Console */}
        <section className="sk-center-col">
          <div className="sk-card">
            <div className="sk-deck-header">
              <div className="sk-breadcrumb" data-testid="folder-breadcrumb">
                {folderStack.map((frame, i) => {
                  const f = profile.folders.find((item) => item.id === frame.folderId);
                  return (
                    <React.Fragment key={`${frame.folderId}-${i}`}>
                      {i > 0 && <span style={{ color: 'var(--text-muted)' }}>/</span>}
                      <button
                        type="button"
                        className={`sk-crumb-btn ${i === folderStack.length - 1 ? 'is-current' : ''}`}
                        onClick={() => setFolderStack((prev) => prev.slice(0, i + 1))}
                      >
                        {f?.name ?? frame.folderId} · P{frame.pageIdx + 1}
                      </button>
                    </React.Fragment>
                  );
                })}
              </div>

              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <label style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: 6 }}>
                  {t.brightness}
                  <input
                    type="range"
                    min={10}
                    max={100}
                    value={profile.brightness}
                    onChange={(e) => setProfile((p) => ({ ...p, brightness: Number(e.target.value) }))}
                    style={{ width: 80 }}
                  />
                  <span>{profile.brightness}%</span>
                </label>
                <button type="button" data-testid="btn-add-page" className="sk-btn" onClick={handleAddPage}>
                  {t.addPage}
                </button>
              </div>
            </div>

            <div className="sk-hardware-shell">
              <div className="sk-vent-row" aria-hidden="true">
                {Array.from({ length: 15 }, (_, idx) => (
                  <span key={idx} className="sk-vent-slot" />
                ))}
              </div>

              <div className="sk-bezel">
                <div className="sk-grid">
                  {activePage.keys.map((keyCfg, idx) => (
                    <KeyTile
                      key={`${activePage.id}-${idx}`}
                      index={idx}
                      config={keyCfg}
                      selected={idx === selectedKeyIdx}
                      pressed={idx === pressedIdx}
                      simulateMode={simulateMode}
                      onSelect={() => setSelectedKeyIdx(idx)}
                      onSimulatePress={() => triggerKey(idx)}
                      onDragStart={(e) => {
                        e.dataTransfer.setData(
                          'application/x-streamkey',
                          JSON.stringify({ kind: 'swap', fromIdx: idx }),
                        );
                      }}
                      onDragOver={(e) => e.preventDefault()}
                      onDrop={(e) => handleDropOnKey(idx, e)}
                    />
                  ))}
                </div>
              </div>

              <div className="sk-page-ledge">
                <button
                  type="button"
                  data-testid="btn-page-prev"
                  className="sk-page-pad"
                  aria-label="Previous Page"
                  onClick={() => goPage(-1)}
                >
                  ‹
                </button>
                <div className="sk-page-dots" data-testid="page-dots">
                  {activeFolder.pages.map((pg, pIdx) => (
                    <button
                      key={pg.id}
                      type="button"
                      className={`sk-dot ${pIdx === currentFrame.pageIdx ? 'is-active' : ''}`}
                      aria-label={`Go to ${pg.name}`}
                      onClick={() =>
                        setFolderStack((prev) => {
                          const copy = [...prev];
                          copy[copy.length - 1] = { ...copy[copy.length - 1], pageIdx: pIdx };
                          return copy;
                        })
                      }
                    />
                  ))}
                </div>
                <button
                  type="button"
                  data-testid="btn-page-next"
                  className="sk-page-pad"
                  aria-label="Next Page"
                  onClick={() => goPage(1)}
                >
                  ›
                </button>
              </div>

              <div className="sk-deck-footer-hint">{t.deckHint}</div>
            </div>
          </div>

          {/* Live Binary Protocol & HID Monitor */}
          <div className="sk-card">
            <div className="sk-section-title">
              <span>{t.consoleTitle}</span>
              <button type="button" className="sk-btn" style={{ padding: '3px 8px', fontSize: 11 }} onClick={() => setLogs([])}>
                {t.clearLog}
              </button>
            </div>
            <div className="sk-console-list" data-testid="protocol-console">
              {logs.map((entry) => (
                <div key={entry.id} className="sk-log-row">
                  <div className="sk-log-top">
                    <span style={{ color: 'var(--text-muted)' }}>{entry.timestamp}</span>
                    <span className={`sk-log-tag kind-${entry.kind}`}>{entry.kind}</span>
                    <strong>{entry.title}</strong>
                  </div>
                  <div style={{ color: 'var(--text-secondary)' }}>{entry.detail}</div>
                  {entry.hexPreview && <div className="sk-log-hex">FRAME: {entry.hexPreview}</div>}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Right Column: Selected Key Visual & Action Inspector */}
        <aside className="sk-card">
          <div className="sk-section-title">
            <span>{t.inspectorTitle} · #{selectedKeyIdx + 1}</span>
            <button
              type="button"
              data-testid="btn-test-trigger"
              className="sk-btn"
              style={{ padding: '4px 9px', fontSize: 11 }}
              onClick={() => triggerKey(selectedKeyIdx)}
            >
              {t.testPress}
            </button>
          </div>

          <div className="sk-inspector-form">
            <div className="sk-row-2">
              <div className="sk-field">
                <label htmlFor="inp-title">Title</label>
                <input
                  id="inp-title"
                  data-testid="input-key-title"
                  className="sk-input"
                  value={selectedKey.title}
                  onChange={(e) => updateKeyAt(selectedKeyIdx, (k) => ({ ...k, title: e.target.value }))}
                />
              </div>
              <div className="sk-field">
                <label htmlFor="inp-label">{t.labelText}</label>
                <input
                  id="inp-label"
                  data-testid="input-key-label"
                  className="sk-input"
                  maxLength={10}
                  value={selectedKey.visual.label}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      visual: { ...k.visual, label: e.target.value },
                    }))
                  }
                />
              </div>
            </div>

            <div className="sk-field">
              <label>{t.iconSource}</label>
              <div className="sk-swatch-grid">
                {BUILTIN_ICONS.map((ic) => (
                  <button
                    key={ic.id}
                    type="button"
                    className={`sk-icon-btn ${selectedKey.visual.iconType === 'svg' && selectedKey.visual.iconValue === ic.id ? 'is-active' : ''}`}
                    title={ic.label}
                    onClick={() =>
                      updateKeyAt(selectedKeyIdx, (k) => ({
                        ...k,
                        visual: { ...k.visual, iconType: 'svg', iconValue: ic.id },
                      }))
                    }
                  >
                    <svg viewBox="0 0 72 72" width="22" height="22" aria-hidden="true">
                      <path d={ic.svgPath} fill={selectedKey.visual.accentColor} />
                    </svg>
                  </button>
                ))}
              </div>
              <div className="sk-swatch-grid" style={{ marginTop: 6 }}>
                {EMOJI_SWATCHES.slice(0, 10).map((em) => (
                  <button
                    key={em}
                    type="button"
                    data-testid={`emoji-${em}`}
                    className={`sk-icon-btn ${selectedKey.visual.iconType === 'emoji' && selectedKey.visual.iconValue === em ? 'is-active' : ''}`}
                    onClick={() =>
                      updateKeyAt(selectedKeyIdx, (k) => ({
                        ...k,
                        visual: { ...k.visual, iconType: 'emoji', iconValue: em },
                      }))
                    }
                  >
                    {em}
                  </button>
                ))}
              </div>

              <button
                type="button"
                className="sk-btn"
                style={{ marginTop: 8, justifyContent: 'center' }}
                onClick={() => fileInputRef.current?.click()}
              >
                {t.uploadImg}
              </button>
              <input ref={fileInputRef} type="file" accept="image/*" hidden onChange={handleImageUpload} />
            </div>

            <div className="sk-color-row">
              <div className="sk-field">
                <label htmlFor="clr-accent">Accent</label>
                <input
                  id="clr-accent"
                  type="color"
                  className="sk-color-input"
                  value={selectedKey.visual.accentColor}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      visual: { ...k.visual, accentColor: e.target.value },
                    }))
                  }
                />
              </div>
              <div className="sk-field">
                <label htmlFor="clr-bg1">BG Top</label>
                <input
                  id="clr-bg1"
                  type="color"
                  className="sk-color-input"
                  value={selectedKey.visual.bgStart}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      visual: { ...k.visual, bgStart: e.target.value },
                    }))
                  }
                />
              </div>
              <div className="sk-field">
                <label htmlFor="clr-bg2">BG Bottom</label>
                <input
                  id="clr-bg2"
                  type="color"
                  className="sk-color-input"
                  value={selectedKey.visual.bgEnd}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      visual: { ...k.visual, bgEnd: e.target.value },
                    }))
                  }
                />
              </div>
            </div>

            <div className="sk-field">
              <label htmlFor="sel-action">{t.actionType}</label>
              <select
                id="sel-action"
                data-testid="select-action-type"
                className="sk-select"
                value={selectedKey.actionType}
                onChange={(e) =>
                  updateKeyAt(selectedKeyIdx, (k) => ({ ...k, actionType: e.target.value as ActionType }))
                }
              >
                <option value="hotkey">USB-HID Keyboard Hotkey</option>
                <option value="media">USB-HID Media Control</option>
                <option value="obs">OBS Studio WebSocket v5</option>
                <option value="webhook">HTTP Webhook Trigger</option>
                <option value="folder">Enter Nested Folder</option>
                <option value="back">Return to Parent Folder</option>
                <option value="macro">Multi-Step Macro Sequence</option>
                <option value="none">Disabled</option>
              </select>
            </div>

            {selectedKey.actionType === 'hotkey' && (
              <div className="sk-field">
                <label>Modifiers + Primary Key</label>
                <div className="sk-mod-row">
                  {(['ctrl', 'shift', 'alt', 'meta'] as const).map((mod) => (
                    <button
                      key={mod}
                      type="button"
                      className={`sk-mod-chip ${selectedKey.hotkey[mod] ? 'is-on' : ''}`}
                      onClick={() =>
                        updateKeyAt(selectedKeyIdx, (k) => ({
                          ...k,
                          hotkey: { ...k.hotkey, [mod]: !k.hotkey[mod] },
                        }))
                      }
                    >
                      {mod.toUpperCase()}
                    </button>
                  ))}
                </div>
                <select
                  className="sk-select"
                  value={selectedKey.hotkey.key}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      hotkey: { ...k.hotkey, key: e.target.value },
                    }))
                  }
                >
                  {HOTKEY_KEYS.map((hk) => (
                    <option key={hk} value={hk}>{hk}</option>
                  ))}
                </select>
              </div>
            )}

            {selectedKey.actionType === 'media' && (
              <div className="sk-field">
                <label htmlFor="sel-media">HID Consumer Usage</label>
                <select
                  id="sel-media"
                  className="sk-select"
                  value={selectedKey.mediaCommand}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({
                      ...k,
                      mediaCommand: e.target.value as MediaCommand,
                    }))
                  }
                >
                  {Object.entries(MEDIA_USAGE_MAP).map(([cmd, info]) => (
                    <option key={cmd} value={cmd}>{info.label}</option>
                  ))}
                </select>
              </div>
            )}

            {selectedKey.actionType === 'obs' && (
              <>
                <div className="sk-field">
                  <label htmlFor="sel-obs-cmd">OBS Request</label>
                  <select
                    id="sel-obs-cmd"
                    className="sk-select"
                    value={selectedKey.obs.command}
                    onChange={(e) =>
                      updateKeyAt(selectedKeyIdx, (k) => ({
                        ...k,
                        obs: { ...k.obs, command: e.target.value as ObsCommand },
                      }))
                    }
                  >
                    <option value="SetCurrentProgramScene">SetCurrentProgramScene</option>
                    <option value="ToggleRecord">ToggleRecord</option>
                    <option value="ToggleStream">ToggleStream</option>
                    <option value="ToggleInputMute">ToggleInputMute</option>
                    <option value="SetStudioModeEnabled">SetStudioModeEnabled</option>
                  </select>
                </div>
                <div className="sk-field">
                  <label htmlFor="inp-obs-target">Scene / Input Name</label>
                  <input
                    id="inp-obs-target"
                    data-testid="input-obs-target"
                    className="sk-input"
                    value={selectedKey.obs.target}
                    onChange={(e) =>
                      updateKeyAt(selectedKeyIdx, (k) => ({
                        ...k,
                        obs: { ...k.obs, target: e.target.value },
                      }))
                    }
                  />
                </div>
              </>
            )}

            {selectedKey.actionType === 'webhook' && (
              <>
                <div className="sk-row-2">
                  <div className="sk-field">
                    <label htmlFor="sel-wh-method">Method</label>
                    <select
                      id="sel-wh-method"
                      className="sk-select"
                      value={selectedKey.webhook.method}
                      onChange={(e) =>
                        updateKeyAt(selectedKeyIdx, (k) => ({
                          ...k,
                          webhook: { ...k.webhook, method: e.target.value as 'GET' | 'POST' },
                        }))
                      }
                    >
                      <option value="POST">POST</option>
                      <option value="GET">GET</option>
                    </select>
                  </div>
                  <div className="sk-field">
                    <label htmlFor="inp-wh-url">Endpoint URL</label>
                    <input
                      id="inp-wh-url"
                      className="sk-input"
                      value={selectedKey.webhook.url}
                      onChange={(e) =>
                        updateKeyAt(selectedKeyIdx, (k) => ({
                          ...k,
                          webhook: { ...k.webhook, url: e.target.value },
                        }))
                      }
                    />
                  </div>
                </div>
                <div className="sk-field">
                  <label htmlFor="inp-wh-body">JSON Payload</label>
                  <textarea
                    id="inp-wh-body"
                    className="sk-textarea"
                    rows={2}
                    value={selectedKey.webhook.body}
                    onChange={(e) =>
                      updateKeyAt(selectedKeyIdx, (k) => ({
                        ...k,
                        webhook: { ...k.webhook, body: e.target.value },
                      }))
                    }
                  />
                </div>
                <div className="sk-security-note">
                  Zero-Trust Guard: Never embed API keys or bearer tokens in exported public profiles.
                </div>
              </>
            )}

            {selectedKey.actionType === 'folder' && (
              <div className="sk-field">
                <label htmlFor="sel-folder">Target Folder</label>
                <select
                  id="sel-folder"
                  className="sk-select"
                  value={selectedKey.targetFolderId}
                  onChange={(e) =>
                    updateKeyAt(selectedKeyIdx, (k) => ({ ...k, targetFolderId: e.target.value }))
                  }
                >
                  {profile.folders.map((f) => (
                    <option key={f.id} value={f.id}>{f.name} ({f.pages.length}p)</option>
                  ))}
                </select>
              </div>
            )}
          </div>
        </aside>
      </main>
    </div>
  );
};
