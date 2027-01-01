import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ConsoleShell } from './components/ConsoleShell';
import { HardwareInspector } from './components/HardwareInspector';
import { PixelStudio } from './components/PixelStudio';
import { RetroAudio } from './core/audio';
import {
  buildInteractiveChip8SpriteRom,
  type CartMode,
  type PocketBitCartridge,
} from './core/cartridge';
import { Chip8VM, type Chip8Snapshot } from './core/chip8';
import { CryptOf8BitGame } from './core/games/cryptOf8Bit';
import { NeonPulseGame } from './core/games/neonPulse';
import { StarlineBarrageGame } from './core/games/starlineBarrage';
import type { ButtonName, RetroGame } from './core/games/types';
import { PALETTE_SWATCHES, SPRITE_PRESETS } from './core/sprites';

type AppMode = 'starline' | 'crypt' | 'neon' | 'chip8';
type StudioTab = 'games' | 'studio' | 'hardware';

const KEY_TO_BTN: Record<string, ButtonName> = {
  ArrowUp: 'UP',
  KeyW: 'UP',
  ArrowDown: 'DOWN',
  KeyS: 'DOWN',
  ArrowLeft: 'LEFT',
  KeyA: 'LEFT',
  ArrowRight: 'RIGHT',
  KeyD: 'RIGHT',
  KeyZ: 'A',
  KeyJ: 'A',
  Space: 'A',
  KeyX: 'B',
  KeyK: 'B',
  KeyQ: 'X',
  KeyU: 'X',
  KeyE: 'Y',
  KeyI: 'Y',
  Enter: 'START',
  ShiftRight: 'SELECT',
  ShiftLeft: 'SELECT',
  KeyM: 'MENU',
};

export const App: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const audioRef = useRef<RetroAudio>(new RetroAudio());
  const starlineRef = useRef<StarlineBarrageGame>(new StarlineBarrageGame());
  const cryptRef = useRef<CryptOf8BitGame>(new CryptOf8BitGame());
  const neonRef = useRef<NeonPulseGame>(new NeonPulseGame());
  const chip8Ref = useRef<Chip8VM>(new Chip8VM());

  const heldRef = useRef<Set<ButtonName>>(new Set());
  const justPressedRef = useRef<Set<ButtonName>>(new Set());

  const [mode, setMode] = useState<AppMode>('starline');
  const [tab, setTab] = useState<StudioTab>('games');
  const [activeButtons, setActiveButtons] = useState<Set<ButtonName>>(new Set());
  const [volume, setVolume] = useState(40);
  const [muted, setMuted] = useState(false);
  const [crtGrid, setCrtGrid] = useState(true);
  const [fps, setFps] = useState(60);
  const [hudSummary, setHudSummary] = useState('');
  const [chip8Title, setChip8Title] = useState('POCKETBIT DEMO');
  const [chip8Snap, setChip8Snap] = useState<Chip8Snapshot>(() => chip8Ref.current.snapshot());

  // Pixel Sprite Studio shared state
  const [spriteRows, setSpriteRows] = useState<number[]>([...SPRITE_PRESETS[0].rows]);
  const [spriteColor, setSpriteColor] = useState<string>(SPRITE_PRESETS[0].color);
  const [spriteTarget, setSpriteTarget] = useState<CartMode>(1);

  const modeRef = useRef<AppMode>(mode);
  modeRef.current = mode;

  // Boot default original MIT CHIP-8 showcase ROM
  useEffect(() => {
    const demoRom = buildInteractiveChip8SpriteRom(SPRITE_PRESETS[4].rows);
    chip8Ref.current.loadRom(demoRom);
  }, []);

  // Inject edited 8x8 sprite live into target game
  useEffect(() => {
    if (spriteTarget === 1) starlineRef.current.setCustomSprite(spriteRows, spriteColor);
    else if (spriteTarget === 2) cryptRef.current.setCustomSprite(spriteRows, spriteColor);
    else if (spriteTarget === 3) neonRef.current.setCustomSprite(spriteRows, spriteColor);
  }, [spriteRows, spriteColor, spriteTarget]);

  const cycleGame = useCallback(() => {
    const order: AppMode[] = ['starline', 'crypt', 'neon', 'chip8'];
    setMode((prev) => order[(order.indexOf(prev) + 1) % order.length]);
  }, []);

  const handleButtonDown = useCallback(
    (btn: ButtonName) => {
      if (!heldRef.current.has(btn)) {
        heldRef.current.add(btn);
        justPressedRef.current.add(btn);
        setActiveButtons(new Set(heldRef.current));
        if (btn === 'MENU') cycleGame();
      }
    },
    [cycleGame],
  );

  const handleButtonUp = useCallback((btn: ButtonName) => {
    if (heldRef.current.has(btn)) {
      heldRef.current.delete(btn);
      setActiveButtons(new Set(heldRef.current));
    }
  }, []);

  // Keyboard listeners (ignored while typing inside input/select)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      const btn = KEY_TO_BTN[e.code];
      if (btn) {
        e.preventDefault();
        handleButtonDown(btn);
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      const btn = KEY_TO_BTN[e.code];
      if (btn) handleButtonUp(btn);
    };
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
    };
  }, [handleButtonDown, handleButtonUp]);

  // 60 fps Master Simulation & Render Loop
  useEffect(() => {
    let rafId = 0;
    let lastTs = performance.now();
    let fpsFrames = 0;
    let fpsAccum = 0;
    let uiSyncTick = 0;

    const getGame = (m: AppMode): RetroGame | null => {
      if (m === 'starline') return starlineRef.current;
      if (m === 'crypt') return cryptRef.current;
      if (m === 'neon') return neonRef.current;
      return null;
    };

    const tick = (now: number) => {
      const dtMs = Math.min(34, Math.max(8, now - lastTs));
      lastTs = now;
      fpsFrames++;
      fpsAccum += dtMs;
      if (fpsAccum >= 500) {
        setFps(Math.round((fpsFrames * 1000) / fpsAccum));
        fpsFrames = 0;
        fpsAccum = 0;
      }

      const canvas = canvasRef.current;
      const ctx = canvas?.getContext('2d');
      const curMode = modeRef.current;
      const frameIn = {
        held: new Set(heldRef.current),
        justPressed: new Set(justPressedRef.current),
      };
      justPressedRef.current.clear();

      if (ctx) {
        const game = getGame(curMode);
        if (game) {
          game.update(frameIn, dtMs, audioRef.current);
          game.render(ctx);
          if (uiSyncTick % 10 === 0) setHudSummary(game.getHudSummary());
        } else {
          // CHIP-8 / Super-CHIP VM execution
          const vm = chip8Ref.current;
          let kmask = 0;
          if (frameIn.held.has('UP')) kmask |= 1 << 2;
          if (frameIn.held.has('LEFT')) kmask |= 1 << 4;
          if (frameIn.held.has('A')) kmask |= 1 << 5;
          if (frameIn.held.has('RIGHT')) kmask |= 1 << 6;
          if (frameIn.held.has('DOWN')) kmask |= 1 << 8;
          vm.setKeyMask(kmask);
          for (let c = 0; c < 10; c++) vm.step();
          vm.tickTimers();
          if (vm.st > 0) audioRef.current.playTone(440, 25, 'square');

          // Present CHIP-8 buffer integer-scaled onto 320x240 IPS canvas
          ctx.fillStyle = '#0f142a';
          ctx.fillRect(0, 0, 320, 240);
          const w = vm.width;
          const h = vm.height;
          const scale = Math.min(Math.floor(320 / w), Math.floor(240 / h));
          const ox = Math.floor((320 - w * scale) / 2);
          const oy = Math.floor((240 - h * scale) / 2);
          ctx.strokeStyle = '#312e81';
          ctx.strokeRect(ox - 2, oy - 2, w * scale + 4, h * scale + 4);
          ctx.fillStyle = '#5ce8ba';
          for (let y = 0; y < h; y++) {
            for (let x = 0; x < w; x++) {
              if (vm.getPixel(x, y)) {
                ctx.fillRect(ox + x * scale, oy + y * scale, scale, scale);
              }
            }
          }
          ctx.fillStyle = '#eeeade';
          ctx.font = 'bold 10px monospace';
          ctx.fillText(`CHIP-8 VM · ${chip8Title}`, 8, 16);
          ctx.fillStyle = '#a29be0';
          ctx.fillText(`${w}×${h} · PC:0x${vm.pc.toString(16).toUpperCase()}`, 8, 232);
          if (uiSyncTick % 10 === 0) {
            setHudSummary(`CHIP-8 ${w}×${h} · PC 0x${vm.pc.toString(16).toUpperCase()}`);
            setChip8Snap(vm.snapshot());
          }
        }
      }

      uiSyncTick++;
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [chip8Title]);

  const handleVolumeChange = (v: number) => {
    setVolume(v);
    setMuted(v === 0);
    audioRef.current.volume = v / 100;
    audioRef.current.muted = v === 0;
  };

  const handleToggleMute = () => {
    setMuted((m) => {
      audioRef.current.muted = !m;
      return !m;
    });
  };

  const handlePowerReset = () => {
    if (mode === 'starline') starlineRef.current.reset();
    else if (mode === 'crypt') cryptRef.current.reset();
    else if (mode === 'neon') neonRef.current.reset();
    else {
      const rom = buildInteractiveChip8SpriteRom(spriteRows);
      chip8Ref.current.loadRom(rom);
    }
  };

  const handleRunCustomChip8 = (rom: Uint8Array, title: string) => {
    chip8Ref.current.loadRom(rom);
    setChip8Title(title);
    setMode('chip8');
  };

  const handleImportCartridge = (cart: PocketBitCartridge) => {
    if (cart.sprites.length > 0) {
      setSpriteRows([...cart.sprites[0].rows]);
      const swatch = PALETTE_SWATCHES[cart.sprites[0].paletteIdx];
      if (swatch) setSpriteColor(swatch.hex);
    }
    setSpriteTarget(cart.mode);
    if (cart.mode === 0 && cart.bytecode.length > 0) {
      handleRunCustomChip8(cart.bytecode, cart.title);
    } else if (cart.mode === 1) {
      setMode('starline');
    } else if (cart.mode === 2) {
      setMode('crypt');
    } else if (cart.mode === 3) {
      setMode('neon');
    }
  };

  const modeLabels: Record<AppMode, string> = {
    starline: 'Starline Barrage (星际弹幕)',
    crypt: 'Crypt of 8-Bit (像素地牢)',
    neon: 'Neon Pulse (霓虹脉冲节奏)',
    chip8: `CHIP-8 VM (${chip8Title})`,
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-left">
          <span className="brand-stripes" aria-hidden="true">
            <i className="st-indigo" />
            <i className="st-lavender" />
            <i className="st-persimmon" />
          </span>
          <div>
            <h1>PocketBit Retro Studio</h1>
            <p className="subtitle">
              ESP32-S3 Open Vertical Handheld Simulator · CHIP-8/Super-CHIP VM · 8×8 Cartridge Lab (MIT)
            </p>
          </div>
        </div>
        <div className="topbar-right">
          <span className="badge-pill" data-testid="hud-summary">
            {hudSummary || 'Ready · 60 FPS'}
          </span>
          <button
            type="button"
            className={`chip-btn ${crtGrid ? 'active' : ''}`}
            onClick={() => setCrtGrid((g) => !g)}
          >
            IPS Grid: {crtGrid ? 'ON' : 'OFF'}
          </button>
        </div>
      </header>

      <main className="workspace-grid">
        <ConsoleShell
          canvasRef={canvasRef}
          activeButtons={activeButtons}
          volume={volume}
          muted={muted}
          crtGrid={crtGrid}
          onButtonDown={handleButtonDown}
          onButtonUp={handleButtonUp}
          onVolumeChange={handleVolumeChange}
          onToggleMute={handleToggleMute}
          onPowerReset={handlePowerReset}
        />

        <section className="studio-panel">
          <nav className="studio-tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'games'}
              data-testid="tab-games"
              className={`tab-btn ${tab === 'games' ? 'active' : ''}`}
              onClick={() => setTab('games')}
            >
              🎮 Built-In MIT Games
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'studio'}
              data-testid="tab-studio"
              className={`tab-btn ${tab === 'studio' ? 'active' : ''}`}
              onClick={() => setTab('studio')}
            >
              🎨 8×8 Sprite &amp; Cartridge Studio
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'hardware'}
              data-testid="tab-hardware"
              className={`tab-btn ${tab === 'hardware' ? 'active' : ''}`}
              onClick={() => setTab('hardware')}
            >
              ⚡ ESP32-S3 &amp; VM Inspector
            </button>
          </nav>

          {tab === 'games' && (
            <div className="studio-section" data-testid="games-deck">
              <div className="section-label">SELECT ORIGINAL MIT CARTRIDGE (100% ROYALTY-FREE)</div>
              <div className="game-cards">
                {[
                  {
                    id: 'starline' as AppMode,
                    title: 'Starline Barrage',
                    cn: '星际弹幕',
                    desc: 'Vertical space bullet-hell shooter with multi-wave formations, boss barrage, graze combo, and B-button dash shield.',
                    controls: 'D-Pad Move · A Fire · B Dash',
                    accent: '#38bdf8',
                  },
                  {
                    id: 'crypt' as AppMode,
                    title: 'Crypt of 8-Bit',
                    cn: '像素地牢迷宫',
                    desc: 'Deterministic roguelite maze with torchlight fog-of-war, patrolling slimes & skeletons, gold key, locked door, and stairs.',
                    controls: 'D-Pad Walk · A Sword Slash',
                    accent: '#f26138',
                  },
                  {
                    id: 'neon' as AppMode,
                    title: 'Neon Pulse',
                    cn: '霓虹脉冲节奏',
                    desc: '4-lane 128 BPM synthwave rhythm game with Web Audio chiptune notes, PERFECT/GREAT/GOOD judgement, and 2× Fever mode.',
                    controls: '◄/Y · ▼/B · ▲/X · ►/A',
                    accent: '#5ce8ba',
                  },
                  {
                    id: 'chip8' as AppMode,
                    title: 'CHIP-8 / Super-CHIP VM',
                    cn: '开源虚拟机卡带',
                    desc: 'Full 64×32 & 128×64 Super-CHIP interpreter running original bouncing sprite ROMs or your exported .pbcart / .ch8 cartridges.',
                    controls: 'Edit & boot custom sprites in Studio',
                    accent: '#a29be0',
                  },
                ].map((g) => (
                  <button
                    key={g.id}
                    type="button"
                    data-testid={`select-game-${g.id}`}
                    className={`game-card ${mode === g.id ? 'selected' : ''}`}
                    style={{ '--card-accent': g.accent } as React.CSSProperties}
                    onClick={() => setMode(g.id)}
                  >
                    <div className="game-card-head">
                      <strong>{g.title}</strong>
                      <span className="cn-pill">{g.cn}</span>
                    </div>
                    <p>{g.desc}</p>
                    <div className="game-card-foot">
                      <span>{g.controls}</span>
                      {mode === g.id && <span className="playing-badge">● RUNNING</span>}
                    </div>
                  </button>
                ))}
              </div>
              <div className="quick-cta-bar">
                <button type="button" className="secondary-btn" onClick={handlePowerReset}>
                  ↻ Restart Active Game
                </button>
                <button type="button" className="accent-btn" onClick={() => setTab('studio')}>
                  🎨 Customize 8×8 Sprites &amp; Export Cartridge →
                </button>
              </div>
            </div>
          )}

          {tab === 'studio' && (
            <PixelStudio
              spriteRows={spriteRows}
              spriteColor={spriteColor}
              targetMode={spriteTarget}
              onSpriteChange={setSpriteRows}
              onColorChange={setSpriteColor}
              onTargetModeChange={setSpriteTarget}
              onRunCustomChip8={handleRunCustomChip8}
              onImportCartridge={handleImportCartridge}
            />
          )}

          {tab === 'hardware' && (
            <HardwareInspector
              fps={fps}
              activeAppLabel={modeLabels[mode]}
              activeButtons={activeButtons}
              chip8State={chip8Snap}
            />
          )}
        </section>
      </main>
    </div>
  );
};
