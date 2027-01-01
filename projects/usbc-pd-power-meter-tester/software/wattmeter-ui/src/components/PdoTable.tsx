import React from 'react';
import type { DecodedPdo } from '../protocol/pdDecoder';

interface PdoTableProps {
  chargerLabel: string;
  pdos: readonly DecodedPdo[];
  activePdoIndex: number;
}

export const PdoTable: React.FC<PdoTableProps> = ({ chargerLabel, pdos, activePdoIndex }) => {
  return (
    <section className="panel" aria-label="USB-PD Source Capabilities Table">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Charger PD 3.0 / 3.1 PDO Capabilities</h2>
          <p className="panel-subtitle">{chargerLabel}</p>
        </div>
        <span className="status-pill neutral">Active PDO #{activePdoIndex}</span>
      </div>

      <div className="table-scroll">
        <table className="data-table" data-testid="pdo-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Type</th>
              <th>Voltage</th>
              <th>Max I</th>
              <th>Max P</th>
              <th>Raw Hex</th>
            </tr>
          </thead>
          <tbody>
            {pdos.map((pdo) => {
              const isActive = pdo.index === activePdoIndex;
              const voltStr =
                pdo.minVoltageV === pdo.maxVoltageV
                  ? `${pdo.maxVoltageV.toFixed(1)} V`
                  : `${pdo.minVoltageV.toFixed(1)}–${pdo.maxVoltageV.toFixed(1)} V`;
              return (
                <tr key={pdo.index} className={isActive ? 'row-active' : undefined}>
                  <td>
                    {pdo.index}
                    {isActive ? ' ★' : ''}
                  </td>
                  <td>
                    {pdo.kind}
                    {pdo.epr ? ' · EPR' : ''}
                  </td>
                  <td>{voltStr}</td>
                  <td>{pdo.maxCurrentA.toFixed(2)} A</td>
                  <td>{pdo.maxPowerW.toFixed(0)} W</td>
                  <td className="mono">{pdo.rawHex}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
};
