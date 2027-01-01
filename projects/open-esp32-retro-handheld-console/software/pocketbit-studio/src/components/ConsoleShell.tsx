import React from 'react';
import type { ButtonName } from '../core/games/types';

interface ConsoleShellProps {
  canvasRef: React.RefObject<HTMLCanvasElement | null>;
  activeButtons: Set<ButtonName>;
  volume: number;
  muted: boolean;
  crtGrid: boolean;
  onButtonDown: (btn: ButtonName) => void;
  onButtonUp: (btn: ButtonName) => void;
  onVolumeChange: (v: number) => void;
  onToggleMute: () => void;
  onPowerReset: () => void;
}

export const ConsoleShell: React.FC<ConsoleShellProps> = ({
  canvasRef,
  activeButtons,
  volume,
  muted,
  crtGrid,
  onButtonDown,
  onButtonUp,
  onVolumeChange,
  onToggleMute,
  onPowerReset,
}) => {
  const bindBtn = (btn: ButtonName) => ({
    onPointerDown: (e: React.PointerEvent) => {
      e.preventDefault();
      onButtonDown(btn);
    },
    onPointerUp: (e: React.PointerEvent) => {
      e.preventDefault();
      onButtonUp(btn);
    },
    onPointerLeave: () => onButtonUp(btn),
    onPointerCancel: () => onButtonUp(btn),
  });

  const isPressed = (btn: ButtonName) => activeButtons.has(btn);

  return (
    <div className="console-stage" data-testid="console-shell">
      {/* Top Edge Controls: Volume Wheel + Rear L1/L2/R2/R1 Shoulders + Power */}
      <div className="top-edge-bar">
        <div className="edge-vol">
          <button
            type="button"
            className="edge-mini-btn"
            onClick={onToggleMute}
            title="Toggle Audio Mute"
            data-testid="btn-mute"
          >
            {muted ? '🔇' : '🔊'}
          </button>
          <input
            type="range"
            min={0}
            max={100}
            value={muted ? 0 : volume}
            onChange={(e) => onVolumeChange(Number(e.target.value))}
            aria-label="Volume Wheel"
            className="vol-wheel-slider"
          />
          <span className="edge-label">VOL</span>
        </div>

        <div className="shoulder-row" aria-label="Rear Shoulder Triggers">
          {(['L1', 'L2', 'R2', 'R1'] as ButtonName[]).map((sh) => (
            <button
              key={sh}
              type="button"
              className={`shoulder-cap ${sh === 'L2' || sh === 'R2' ? 'shoulder-mid' : 'shoulder-outer'} ${isPressed(sh) ? 'pressed' : ''}`}
              data-testid={`btn-${sh}`}
              {...bindBtn(sh)}
            >
              {sh}
            </button>
          ))}
        </div>

        <button
          type="button"
          className="power-plunger"
          onClick={onPowerReset}
          title="Reset Active Cartridge"
          data-testid="btn-power-reset"
        >
          PWR
        </button>
      </div>

      {/* 1:1 Vertical Handheld Body (74 x 108 mm aspect ratio, warm grey + indigo back rim) */}
      <div className="handheld-chassis">
        {/* Dark Ink Display Bezel (66 x 53 mm ratio) */}
        <div className="display-bezel">
          <div className="bezel-header">
            <div className="brand-lockup">
              <span className="brand-stripes" aria-hidden="true">
                <i className="st-indigo" />
                <i className="st-lavender" />
                <i className="st-persimmon" />
              </span>
              <span className="brand-word">PocketBit</span>
            </div>
            <div className="bezel-right">
              <span className="retro-tag">RETRO</span>
              <span className="power-led" title="ESP32-S3 Active" />
            </div>
          </div>

          <div className={`lcd-aperture ${crtGrid ? 'lcd-grid' : ''}`}>
            <canvas
              ref={canvasRef}
              width={320}
              height={240}
              className="lcd-canvas"
              data-testid="console-canvas"
            />
          </div>
        </div>

        {/* Front Control Deck */}
        <div className="control-deck">
          {/* Left: Dark Navy Cross D-Pad */}
          <div className="dpad-well">
            <div className="dpad-cross">
              <button
                type="button"
                aria-label="D-Pad Up"
                data-testid="btn-UP"
                className={`dpad-arm dpad-up ${isPressed('UP') ? 'pressed' : ''}`}
                {...bindBtn('UP')}
              >
                ▲
              </button>
              <button
                type="button"
                aria-label="D-Pad Down"
                data-testid="btn-DOWN"
                className={`dpad-arm dpad-down ${isPressed('DOWN') ? 'pressed' : ''}`}
                {...bindBtn('DOWN')}
              >
                ▼
              </button>
              <button
                type="button"
                aria-label="D-Pad Left"
                data-testid="btn-LEFT"
                className={`dpad-arm dpad-left ${isPressed('LEFT') ? 'pressed' : ''}`}
                {...bindBtn('LEFT')}
              >
                ◄
              </button>
              <button
                type="button"
                aria-label="D-Pad Right"
                data-testid="btn-RIGHT"
                className={`dpad-arm dpad-right ${isPressed('RIGHT') ? 'pressed' : ''}`}
                {...bindBtn('RIGHT')}
              >
                ►
              </button>
              <div className="dpad-pivot" />
            </div>
          </div>

          {/* Right: 12° Angled ABXY Diamond */}
          <div className="abxy-cluster">
            <button
              type="button"
              data-testid="btn-X"
              className={`face-btn btn-x ${isPressed('X') ? 'pressed' : ''}`}
              {...bindBtn('X')}
            >
              X
            </button>
            <button
              type="button"
              data-testid="btn-Y"
              className={`face-btn btn-y ${isPressed('Y') ? 'pressed' : ''}`}
              {...bindBtn('Y')}
            >
              Y
            </button>
            <button
              type="button"
              data-testid="btn-A"
              className={`face-btn btn-a ${isPressed('A') ? 'pressed' : ''}`}
              {...bindBtn('A')}
            >
              A
            </button>
            <button
              type="button"
              data-testid="btn-B"
              className={`face-btn btn-b ${isPressed('B') ? 'pressed' : ''}`}
              {...bindBtn('B')}
            >
              B
            </button>
          </div>
        </div>

        {/* Lower Deck: 14° Tilted SELECT / MENU / START + 7-Slot 28° Speaker Grille */}
        <div className="lower-deck">
          <div className="pills-group">
            <div className="pill-row">
              {(['SELECT', 'MENU', 'START'] as ButtonName[]).map((pill) => (
                <div className="pill-item" key={pill}>
                  <button
                    type="button"
                    data-testid={`btn-${pill}`}
                    className={`pill-btn ${pill === 'MENU' ? 'pill-orange' : 'pill-grey'} ${isPressed(pill) ? 'pressed' : ''}`}
                    {...bindBtn(pill)}
                  />
                  <span className="pill-label">{pill}</span>
                </div>
              ))}
            </div>
            <div className="pb-mark">
              <span className="brand-stripes small" aria-hidden="true">
                <i className="st-navy" />
                <i className="st-indigo" />
                <i className="st-lavender" />
                <i className="st-persimmon" />
              </span>
              <span>PB / 84</span>
            </div>
          </div>

          <div className="speaker-grille" aria-label="7-slot 8-ohm 1W speaker grille">
            {[20, 28, 36, 42, 36, 28, 20].map((h, idx) => (
              <span key={idx} className="speaker-slot" style={{ height: `${h}px` }} />
            ))}
          </div>
        </div>

        {/* Bottom Port Silkscreen Strip (3.5mm Audio · USB-C · microSD) */}
        <div className="bottom-ports-strip">
          <span>● 3.5mm AUDIO</span>
          <span>▭ USB-C 5V</span>
          <span>▬ microSD</span>
        </div>
      </div>

      <p className="kbd-hint">
        Keyboard: <b>WASD / Arrows</b> Move · <b>Z / Space</b> A · <b>X</b> B · <b>Q</b> X · <b>E</b> Y · <b>Enter</b> Start · <b>M</b> Next Game
      </p>
    </div>
  );
};
