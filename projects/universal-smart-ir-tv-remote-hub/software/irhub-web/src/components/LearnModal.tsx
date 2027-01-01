import React, { useState } from 'react';
import {
  encodeProtocolPulses,
  formatIrHex,
  type IrCommandSpec,
} from '../core/irEngine';
import { SIMULATED_PHYSICAL_REMOTES } from '../core/templates';
import { WaveformView } from './WaveformView';

interface LearnModalProps {
  targetLabel: string;
  onClose: () => void;
  onApply: (ir: IrCommandSpec, capturedName: string) => void;
}

export const LearnModal: React.FC<LearnModalProps> = ({
  targetLabel,
  onClose,
  onApply,
}) => {
  const [captured, setCaptured] = useState<{ name: string; ir: IrCommandSpec } | null>(null);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" data-testid="learn-modal">
      <div className="modal-panel">
        <div className="modal-header">
          <div>
            <span className="eyebrow">VS1838B / TSOP4838 · 38KHZ RECEIVER</span>
            <h3>一键录码学习 — 绑定到「{targetLabel}」</h3>
          </div>
          <button type="button" className="btn-ghost" onClick={onClose}>
            ✕ 关闭
          </button>
        </div>

        <p className="modal-hint">
          离线模拟模式已启用：点击下方任意虚拟原装遥控器按键，模拟将实体遥控器对准中枢顶部的 38kHz 接收头完成解码捕获。连接真实 ESP32-C3 硬件时将自动调用 <code>POST /api/v1/ir/learn/start</code>。
        </p>

        <div className="sim-remote-list">
          {SIMULATED_PHYSICAL_REMOTES.map((sample) => (
            <button
              key={sample.name}
              type="button"
              className={`sim-remote-btn ${captured?.name === sample.name ? 'active' : ''}`}
              onClick={() => setCaptured({ name: sample.name, ir: sample.ir })}
              data-testid={`sim-capture-${sample.ir.protocol.toLowerCase()}`}
            >
              <strong>{sample.name}</strong>
              <span>{sample.brand}</span>
            </button>
          ))}
        </div>

        {captured ? (
          <div className="captured-preview" data-testid="captured-preview">
            <WaveformView
              pulses={encodeProtocolPulses(captured.ir)}
              carrierHz={captured.ir.carrierHz}
              label={`已捕获：${captured.name}`}
              hexSummary={formatIrHex(captured.ir)}
            />
            <div className="modal-actions">
              <button
                type="button"
                className="btn-primary"
                data-testid="apply-learned-btn"
                onClick={() => onApply(captured.ir, captured.name)}
              >
                ✓ 确认写入按键「{targetLabel}」
              </button>
            </div>
          </div>
        ) : (
          <div className="learn-waiting">
            <span className="pulse-dot" /> 正在监听 38kHz 载波脉冲信号... 请点击上方模拟遥控按键
          </div>
        )}
      </div>
    </div>
  );
};
