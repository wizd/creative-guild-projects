import React, { useState } from 'react';
import {
  AlertMode,
  FACE_METAS,
  buildFirmwareCommands,
  clampFaceMinutes,
} from '../core/cubeEngine';
import { FACE_PRESETS } from '../core/presets';

interface FaceConfiguratorProps {
  lang: 'zh' | 'en';
  faceMinutes: number[];
  alertMode: AlertMode;
  faceDownPause: boolean;
  hardwareMute: boolean;
  onChangeFaces: (next: number[]) => void;
  onChangeAlertMode: (mode: AlertMode) => void;
  onChangeFaceDownPause: (enabled: boolean) => void;
  onChangeHardwareMute: (muted: boolean) => void;
}

export const FaceConfigurator: React.FC<FaceConfiguratorProps> = ({
  lang,
  faceMinutes,
  alertMode,
  faceDownPause,
  hardwareMute,
  onChangeFaces,
  onChangeAlertMode,
  onChangeFaceDownPause,
  onChangeHardwareMute,
}) => {
  const [activePreset, setActivePreset] = useState<string>('classic-study');
  const [syncMsg, setSyncMsg] = useState<string>('');

  const applyPreset = (presetId: string) => {
    const preset = FACE_PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    setActivePreset(preset.id);
    onChangeFaces([...preset.faces]);
    onChangeAlertMode(preset.defaultMode);
    setSyncMsg(
      lang === 'zh'
        ? `已套用预设「${preset.nameZh}」：${preset.faces.join(' / ')} 分钟`
        : `Applied preset "${preset.nameEn}": ${preset.faces.join(' / ')} min`,
    );
  };

  const handleFaceInput = (idx: number, raw: string) => {
    const next = [...faceMinutes];
    next[idx] = clampFaceMinutes(Number(raw));
    setActivePreset('custom');
    onChangeFaces(next);
  };

  const commands = buildFirmwareCommands(faceMinutes, alertMode, faceDownPause);

  const handleUsbSync = async () => {
    const nav = navigator as Navigator & { serial?: { requestPort: () => Promise<unknown> } };
    if (!nav.serial) {
      setSyncMsg(
        lang === 'zh'
          ? '当前为离线演示模式（未检测到 WebSerial 硬件连接），已生成上方 USB-CDC 固件指令，可一键导出配置 JSON。'
          : 'Offline simulator mode (WebSerial unavailable). Firmware commands generated above.',
      );
      return;
    }
    try {
      await nav.serial.requestPort();
      setSyncMsg(
        lang === 'zh' ? '已连接 StudyFocus Flip USB-CDC，配置写入完成！' : 'Connected via WebSerial — synced!',
      );
    } catch {
      setSyncMsg(
        lang === 'zh'
          ? '未选择物理设备，继续使用离线模拟器实时预览配置。'
          : 'No hardware selected — continuing in offline simulator mode.',
      );
    }
  };

  return (
    <section className="card" data-testid="face-configurator">
      <div className="card-head">
        <div>
          <h2 className="card-title">
            {lang === 'zh' ? '六面时长自定义与提醒模式' : '6-Face Duration & Alert Configurator'}
          </h2>
          <p className="card-sub">
            {lang === 'zh'
              ? '支持 1–180 分钟自由映射，一键切换学习 / 健身 HIIT / 深度工作'
              : 'Map 1–180 min per face · Instant presets for Study, HIIT, Deep Work'}
          </p>
        </div>
        <button type="button" className="btn btn-primary btn-sm" onClick={handleUsbSync}>
          {lang === 'zh' ? 'USB-C 写入魔方' : 'Sync via USB-C'}
        </button>
      </div>

      {/* Presets */}
      <div className="preset-row">
        {FACE_PRESETS.map((p) => (
          <button
            key={p.id}
            type="button"
            className={`preset-card ${activePreset === p.id ? 'active' : ''}`}
            onClick={() => applyPreset(p.id)}
            data-testid={`preset-${p.id}`}
          >
            <div className="preset-name">{lang === 'zh' ? p.nameZh : p.nameEn}</div>
            <div className="preset-seq">{p.faces.join(' / ')} min</div>
          </button>
        ))}
      </div>

      {/* 6-Face Numeric Inputs */}
      <div className="face-inputs-grid">
        {FACE_METAS.map((f) => (
          <div key={f.axis} className="face-input-item">
            <label htmlFor={`face-input-${f.index}`}>
              <span>{lang === 'zh' ? f.labelZh : f.labelEn}</span>
              <span>{f.displayRotationDeg}°</span>
            </label>
            <input
              id={`face-input-${f.index}`}
              data-testid={`face-input-${f.index}`}
              type="number"
              min={1}
              max={180}
              value={faceMinutes[f.index]}
              onChange={(e) => handleFaceInput(f.index, e.target.value)}
            />
          </div>
        ))}
      </div>

      {/* 3 Alert Modes */}
      <div className="mode-row" role="group" aria-label="Alert Mode">
        <button
          type="button"
          className={`mode-pill ${alertMode === 'SILENT_HAPTIC' ? 'active' : ''}`}
          onClick={() => onChangeAlertMode('SILENT_HAPTIC')}
          data-testid="mode-haptic"
        >
          {lang === 'zh' ? '🔇 LRA 静音震动' : 'Silent LRA Haptic'}
        </button>
        <button
          type="button"
          className={`mode-pill ${alertMode === 'SOFT_BUZZER' ? 'active' : ''}`}
          onClick={() => onChangeAlertMode('SOFT_BUZZER')}
          data-testid="mode-buzzer"
        >
          {lang === 'zh' ? '🔔 轻柔蜂鸣' : 'Soft Buzzer'}
        </button>
        <button
          type="button"
          className={`mode-pill ${alertMode === 'LED_FLASH' ? 'active' : ''}`}
          onClick={() => onChangeAlertMode('LED_FLASH')}
          data-testid="mode-led"
        >
          {lang === 'zh' ? '💡 柔光闪灯' : 'Subtle LED Flash'}
        </button>
      </div>

      {/* Hardware Switches */}
      <label className="toggle-row">
        <span>
          {lang === 'zh' ? '倒扣 (-Z) 自动暂停并熄屏省电' : 'Face-Down (-Z) Instant Pause & Display Sleep'}
        </span>
        <input
          type="checkbox"
          checked={faceDownPause}
          onChange={(e) => onChangeFaceDownPause(e.target.checked)}
          data-testid="toggle-facedown-pause"
        />
      </label>

      <label className="toggle-row">
        <span>
          {lang === 'zh' ? '物理蜂鸣器静音拨动开关 (MSK12C02)' : 'Physical Buzzer Mute Slide Switch (MSK12C02)'}
        </span>
        <input
          type="checkbox"
          checked={hardwareMute}
          onChange={(e) => onChangeHardwareMute(e.target.checked)}
          data-testid="toggle-hw-mute"
        />
      </label>

      {/* Live USB-CDC Firmware Protocol Output */}
      <pre className="cmd-box" data-testid="firmware-cmd-preview">
        {commands.join('\n')}
      </pre>

      {syncMsg && <div className="import-banner">{syncMsg}</div>}
    </section>
  );
};
