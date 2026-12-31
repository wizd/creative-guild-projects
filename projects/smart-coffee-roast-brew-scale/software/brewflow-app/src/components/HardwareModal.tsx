import React from 'react';

interface HardwareModalProps {
  open: boolean;
  onClose: () => void;
  wsConnected: boolean;
  connectedDevices: string[];
}

export const HardwareModal: React.FC<HardwareModalProps> = ({
  open,
  onClose,
  wsConnected,
  connectedDevices,
}) => {
  if (!open) return null;
  const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="BrewFlow Hardware Telemetry Specs">
      <div className="modal-card">
        <div className="card-header">
          <div>
            <h2 className="card-title">BrewFlow ESP32-C3 Hardware Link</h2>
            <p className="card-subtitle">Dual-transport WiFi WebSocket + Open-Source Coffee Scale BLE GATT</p>
          </div>
          <button type="button" className="btn btn-sm" onClick={onClose}>
            Close
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, fontSize: 13 }}>
          <div style={{ padding: 12, borderRadius: 8, background: 'var(--surface-2)' }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>WiFi WebSocket Endpoint</div>
            <code style={{ fontSize: 12 }}>{wsUrl}</code>
            <div style={{ marginTop: 6, color: 'var(--text-secondary)', fontSize: 12 }}>
              Hub Status: <strong>{wsConnected ? 'Connected' : 'Disconnected'}</strong> · Connected Hardware Scales:{' '}
              <strong>{connectedDevices.length > 0 ? connectedDevices.join(', ') : 'None (Simulator Ready)'}</strong>
            </div>
          </div>

          <div style={{ padding: 12, borderRadius: 8, background: 'var(--surface-2)' }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>BLE GATT Open-Scale Protocol (ESP32-C3 NimBLE)</div>
            <ul style={{ margin: '4px 0 0 18px', padding: 0, lineHeight: 1.7 }}>
              <li>Device Name: <code>BrewFlow-Scale</code></li>
              <li>Primary Service UUID: <code>0xFFF0</code></li>
              <li>Weight & Flow Notify (20-byte XOR): <code>0xFFF4</code></li>
              <li>Tare / Timer Write Command: <code>0xFFF5</code></li>
            </ul>
          </div>

          <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            PCB Rev 1.0: 70×45mm ESP32-C3-MINI-1 + HX711 (80Hz JP1=HIGH, RT9013-33GB analog LDO + AGND star tie) +
            0.96&quot; SSD1306 OLED + 2× TTP223 touch keys + TP4056 power-path LiPo charger.
          </div>
        </div>
      </div>
    </div>
  );
};
