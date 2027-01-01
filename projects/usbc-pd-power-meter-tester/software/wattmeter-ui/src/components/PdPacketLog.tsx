import React from 'react';
import type { PdPacketLogEntry } from '../demo/profiles';

interface PdPacketLogProps {
  entries: readonly PdPacketLogEntry[];
}

export const PdPacketLog: React.FC<PdPacketLogProps> = ({ entries }) => {
  return (
    <section className="panel" aria-label="USB-PD CC1/CC2 Protocol Sniffer Log">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">FUSB302B CC1/CC2 PD Protocol Sniffer Log</h2>
          <p className="panel-subtitle">
            Passive BMC 300 kbps decode — SOP negotiation &amp; SOP&apos; E-Marker discovery
          </p>
        </div>
        <span className="status-pill neutral">{entries.length} packets</span>
      </div>

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>SOP</th>
              <th>Dir</th>
              <th>Message</th>
              <th>Decoded Summary</th>
              <th>Payload Hex</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => (
              <tr key={entry.id}>
                <td>{entry.timeSec.toFixed(2)} s</td>
                <td className="mono">{entry.sop}</td>
                <td className="mono">{entry.direction}</td>
                <td style={{ fontWeight: 600 }}>{entry.message}</td>
                <td>{entry.summary}</td>
                <td className="mono">{entry.rawHex}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
};
