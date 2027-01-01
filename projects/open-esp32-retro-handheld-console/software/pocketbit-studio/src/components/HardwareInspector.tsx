import React from 'react';
import type { Chip8Snapshot } from '../core/chip8';
import type { ButtonName } from '../core/games/types';

interface HardwareInspectorProps {
  fps: number;
  activeAppLabel: string;
  activeButtons: Set<ButtonName>;
  chip8State: Chip8Snapshot;
}

const PINOUT_ROWS = [
  ['MCU', 'ESP32-S3-WROOM-1-N16R8', '16MB Flash + 8MB Octal PSRAM (240 MHz)'],
  ['Display SPI2', 'GPIO10–14, 21 (80 MHz DMA)', '2.8" 320×240 IPS ILI9341/ST7789 (18P FPC)'],
  ['Audio I2S0', 'GPIO4–7 (HP_DET Auto-Mute)', 'MAX98357A Speaker + PCM5100A 3.5mm HP'],
  ['MicroSD SPI3', 'GPIO38–41 + SD_CD', 'Push-Push TF-01A slot (-Y edge X=+16.8)'],
  ['Controls I2C', 'GPIO47/48 + INT GPIO18', 'TCA9555PWR 16-bit (15 tactile switches)'],
  ['Volume / PWR', 'GPIO1/2 (PCNT) · GPIO8/9', '36-tooth D-shaft wheel · IP5306 + SY8089'],
  ['USB-C Native', 'GPIO19/20 + USBLC6 ESD', '2A PTC fuse + 5.1kΩ CC1/CC2 + JTAG flash'],
];

export const HardwareInspector: React.FC<HardwareInspectorProps> = ({
  fps,
  activeAppLabel,
  activeButtons,
  chip8State,
}) => {
  return (
    <div className="studio-section" data-testid="hardware-inspector">
      <div className="telemetry-grid">
        <div className="stat-card">
          <span className="stat-k">RENDER RATE</span>
          <strong className="stat-v">{fps} FPS</strong>
        </div>
        <div className="stat-card">
          <span className="stat-k">ACTIVE CORE</span>
          <strong className="stat-v">{activeAppLabel}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-k">PCB ENVELOPE</span>
          <strong className="stat-v">66 × 98 × 1.2 mm</strong>
        </div>
        <div className="stat-card">
          <span className="stat-k">HELD KEYS</span>
          <strong className="stat-v">
            {activeButtons.size > 0 ? Array.from(activeButtons).join('+') : 'IDLE'}
          </strong>
        </div>
      </div>

      <div className="section-label" style={{ marginTop: 14 }}>
        CHIP-8 / SUPER-CHIP VM REGISTERS
      </div>
      <div className="reg-bar">
        <span>PC: 0x{chip8State.pc.toString(16).padStart(3, '0').toUpperCase()}</span>
        <span>I: 0x{chip8State.i.toString(16).padStart(3, '0').toUpperCase()}</span>
        <span>SP: {chip8State.sp}</span>
        <span>DT: {chip8State.dt}</span>
        <span>ST: {chip8State.st}</span>
        <span>MODE: {chip8State.highRes ? 'SCHIP 128×64' : 'CHIP-8 64×32'}</span>
      </div>
      <div className="vreg-grid">
        {chip8State.v.map((val, idx) => (
          <div key={idx} className="vreg-cell">
            <span>V{idx.toString(16).toUpperCase()}</span>
            <b>{val.toString(16).padStart(2, '0').toUpperCase()}</b>
          </div>
        ))}
      </div>

      <div className="section-label" style={{ marginTop: 14 }}>
        ESP32-S3 MAINBOARD PINOUT CONTRACT (PHASE 2 · 4-LAYER)
      </div>
      <table className="pinout-table">
        <thead>
          <tr>
            <th>Subsystem</th>
            <th>Pins / Interface</th>
            <th>Hardware Detail</th>
          </tr>
        </thead>
        <tbody>
          {PINOUT_ROWS.map(([sub, pins, desc]) => (
            <tr key={sub}>
              <td>{sub}</td>
              <td><code>{pins}</code></td>
              <td>{desc}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
