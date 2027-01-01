import { allocatePortBudgets, evaluateThermalStage } from './powerEngine.js';
import type {
  ChargePhase,
  PdProtocol,
  PortId,
  PortPolicy,
  PortTelemetry,
  SimPreset,
  SystemConfig,
  TelemetrySnapshot,
  ThermalStage,
} from './types.js';

interface SimDeviceState {
  portId: PortId;
  connected: boolean;
  socPct: number;
  capacityWh: number;
  ratedW: number;
  nominalV: number;
  protocol: PdProtocol;
  peakW: number;
  phase: ChargePhase;
  trickleSeconds: number;
  fullNotified: boolean;
  cutoff: boolean;
  lastPowerW: number;
}

export interface SimulatorEvent {
  level: 'info' | 'warn' | 'critical';
  portId: PortId | null;
  eventType: 'TRICKLE_FULL' | 'BATTERY_CUTOFF' | 'THERMAL_DERATE' | 'THERMAL_CRITICAL';
  title: string;
  message: string;
}

const PORT_IDS: PortId[] = ['C1', 'C2', 'C3', 'C4'];

export class ChargingSimulator {
  private devices: SimDeviceState[] = [];
  private tempAbC = 38.0;
  private tempCdC = 35.5;
  private thermalStage: ThermalStage = 'NORMAL';
  private ambientC = 25.0;
  private tickCount = 0;

  constructor(preset: SimPreset = 'office_4dev') {
    this.loadPreset(preset);
  }

  loadPreset(preset: SimPreset): void {
    this.tickCount = 0;
    this.thermalStage = 'NORMAL';
    this.ambientC = preset === 'thermal_stress' ? 38.0 : 25.0;

    if (preset === 'office_4dev') {
      this.tempAbC = 44.5;
      this.tempCdC = 41.2;
      this.devices = [
        this.makeDev('C1', 52, 99.6, 65, 20.0, 'PD 3.0'),
        this.makeDev('C2', 46, 17.5, 27, 9.0, 'PPS'),
        this.makeDev('C3', 64, 28.9, 12, 9.0, 'PD 3.0'),
        this.makeDev('C4', 78, 2.2, 4, 5.0, 'USB_5V'),
      ];
    } else if (preset === 'peak_140w') {
      this.tempAbC = 54.0;
      this.tempCdC = 51.0;
      this.devices = [
        this.makeDev('C1', 28, 99.6, 100, 20.0, 'PD 3.0'),
        this.makeDev('C2', 22, 17.5, 30, 9.0, 'PPS'),
        this.makeDev('C3', 35, 28.9, 25, 12.0, 'QC4+'),
        this.makeDev('C4', 40, 5.0, 10, 5.0, 'USB_5V'),
      ];
    } else if (preset === 'almost_full') {
      this.tempAbC = 40.0;
      this.tempCdC = 37.5;
      this.devices = [
        this.makeDev('C1', 98.4, 99.6, 65, 20.0, 'PD 3.0', 65),
        this.makeDev('C2', 99.2, 17.5, 27, 9.0, 'PPS', 27),
        this.makeDev('C3', 72.0, 28.9, 20, 9.0, 'PD 3.0', 20),
        this.makeDev('C4', 86.0, 2.2, 5, 5.0, 'USB_5V', 5),
      ];
    } else {
      // thermal_stress
      this.tempAbC = 67.0;
      this.tempCdC = 64.5;
      this.devices = [
        this.makeDev('C1', 18, 99.6, 100, 20.0, 'PD 3.0'),
        this.makeDev('C2', 20, 17.5, 30, 9.0, 'PPS'),
        this.makeDev('C3', 25, 28.9, 25, 9.0, 'PD 3.0'),
        this.makeDev('C4', 30, 5.0, 10, 5.0, 'QC4+'),
      ];
    }
  }

  private makeDev(
    portId: PortId,
    socPct: number,
    capacityWh: number,
    ratedW: number,
    nominalV: number,
    protocol: PdProtocol,
    peakW = 0,
  ): SimDeviceState {
    return {
      portId,
      connected: true,
      socPct,
      capacityWh,
      ratedW,
      nominalV,
      protocol,
      peakW,
      phase: peakW >= 10 ? 'TAPER' : 'FAST_CHARGE',
      trickleSeconds: 0,
      fullNotified: false,
      cutoff: false,
      lastPowerW: ratedW,
    };
  }

  private desiredPowerForSoc(dev: SimDeviceState): number {
    if (!dev.connected) return 0;
    if (dev.socPct >= 99.6) return Math.min(2.1, dev.ratedW);
    if (dev.socPct >= 95.0) {
      const frac = 1 - (dev.socPct - 95.0) / 4.6;
      return Math.max(2.2, dev.ratedW * (0.08 + 0.35 * frac));
    }
    if (dev.socPct >= 80.0) {
      const frac = 1 - (dev.socPct - 80.0) / 15.0;
      return Math.max(3.5, dev.ratedW * (0.43 + 0.57 * frac));
    }
    return dev.ratedW;
  }

  step(cfg: SystemConfig, policies: PortPolicy[], dtSec = 1): { snapshot: TelemetrySnapshot; events: SimulatorEvent[] } {
    this.tickCount += 1;
    const events: SimulatorEvent[] = [];
    const effDt = Math.max(0.5, dtSec * Math.max(1, cfg.simSpeed));
    const priorityIdx = Math.max(0, PORT_IDS.indexOf(cfg.priorityPort));

    const prevStage = this.thermalStage;
    const thermal = evaluateThermalStage(this.thermalStage, this.tempAbC, this.tempCdC, cfg);
    this.thermalStage = thermal.stage;

    if (prevStage !== thermal.stage) {
      if (thermal.stage === 'DERATE_STAGE1' || thermal.stage === 'DERATE_STAGE2') {
        events.push({
          level: 'warn',
          portId: null,
          eventType: 'THERMAL_DERATE',
          title: `过温阶梯降额 · ${thermal.stage}`,
          message: `功率区最高温 ${thermal.maxTempC.toFixed(1)}°C，总功率预算已自动限制至 ${thermal.thermalBudgetW}W（4010 风扇 ${thermal.fanPwmPct}%）`,
        });
      } else if (thermal.stage === 'CRITICAL_SHUTDOWN') {
        events.push({
          level: 'critical',
          portId: null,
          eventType: 'THERMAL_CRITICAL',
          title: '高温紧急保护切断',
          message: `双 NTC 测温达到 ${thermal.maxTempC.toFixed(1)}°C，已切断全部 4 路 VBUS 输出并保持 4010 风扇 100% 散热`,
        });
      }
    }

    const demands = this.devices.map((dev) => ({
      connected: dev.connected,
      requestedW: this.desiredPowerForSoc(dev),
      measuredW: dev.lastPowerW,
      cutoff: dev.cutoff,
    }));

    const alloc = allocatePortBudgets(cfg.mode, priorityIdx, thermal.thermalBudgetW, policies, demands);
    const ports: PortTelemetry[] = [];
    let totalW = 0;

    for (let i = 0; i < 4; i++) {
      const dev = this.devices[i];
      const pol = policies[i];
      if (!pol.batteryProtectCutoff && dev.cutoff) {
        dev.cutoff = false;
        dev.phase = 'TRICKLE_FULL';
      }

      const active = pol.enabled && !dev.cutoff && !thermal.emergencyCutoff && dev.connected;
      const limitW = alloc.limitsW[i];
      const rawDesired = this.desiredPowerForSoc(dev);
      const ripple = 1 + Math.sin(this.tickCount * 0.45 + i * 1.3) * 0.015;
      const actualW = active ? Number(Math.max(0, Math.min(limitW, rawDesired * ripple)).toFixed(1)) : 0;

      // Advance simulated battery SoC (accelerated slightly so live UI shows clear progression)
      if (active && actualW > 0.2) {
        const addedWh = (actualW * effDt * 18) / 3600;
        dev.socPct = Math.min(100, dev.socPct + (addedWh / dev.capacityWh) * 100);
      }

      const voltageV = !active ? 0 : actualW > 45 ? 20.0 : actualW > 18 ? dev.nominalV : actualW > 8 ? 9.0 : 5.0;
      const currentA = voltageV > 0 ? Number((actualW / voltageV).toFixed(2)) : 0;
      dev.lastPowerW = actualW;
      totalW += actualW;

      if (actualW > dev.peakW) dev.peakW = actualW;

      // Trickle & full-charge state transitions (fast confirmation in demo mode: 12s simulated dwell)
      const trickleThresholdSec = cfg.simPreset === 'almost_full' ? 6 : 20;
      if (!active) {
        dev.phase = dev.cutoff ? 'PROTECT_CUTOFF' : 'IDLE';
      } else if (dev.peakW >= 10 && actualW <= 3.5) {
        dev.trickleSeconds += Math.round(effDt);
        if (dev.trickleSeconds >= trickleThresholdSec) {
          if (!dev.fullNotified) {
            dev.fullNotified = true;
            events.push({
              level: 'info',
              portId: dev.portId,
              eventType: 'TRICKLE_FULL',
              title: `${dev.portId} (${pol.label}) 已充满进入涓流`,
              message: `${dev.portId} 当前功率降至 ${actualW.toFixed(1)}W（SoC ${dev.socPct.toFixed(0)}%），建议拔线或开启自动断电护电池`,
            });
          }
          if (pol.batteryProtectCutoff) {
            dev.cutoff = true;
            dev.phase = 'PROTECT_CUTOFF';
            events.push({
              level: 'info',
              portId: dev.portId,
              eventType: 'BATTERY_CUTOFF',
              title: `${dev.portId} 电池保护已自动断电`,
              message: `${pol.label} 已触发充满自动断电保护，VBUS 已安全关断`,
            });
          } else {
            dev.phase = 'TRICKLE_FULL';
          }
        } else {
          dev.phase = 'TAPER';
        }
      } else if (dev.peakW >= 10 && actualW <= dev.peakW * 0.45) {
        dev.phase = 'TAPER';
        dev.trickleSeconds = 0;
      } else {
        dev.phase = actualW >= 10 ? 'FAST_CHARGE' : 'NEGOTIATING';
        dev.trickleSeconds = 0;
      }

      ports.push({
        portId: dev.portId,
        label: pol.label,
        connected: dev.connected,
        enabled: pol.enabled,
        voltageV,
        currentA,
        powerW: actualW,
        allocatedLimitW: limitW,
        userMaxW: pol.maxPowerW,
        requestedMaxW: Number(rawDesired.toFixed(1)),
        protocol: active ? dev.protocol : 'NONE',
        phase: dev.phase,
        socPct: Number(dev.socPct.toFixed(1)),
        batteryProtectCutoff: pol.batteryProtectCutoff,
        trickleSeconds: dev.trickleSeconds,
      });
    }

    // Update dual-NTC thermal physics (C1/C2 load drives NTC_AB; C3/C4 load drives NTC_CD)
    const lossAbW = (ports[0].powerW + ports[1].powerW) * 0.085;
    const lossCdW = (ports[2].powerW + ports[3].powerW) * 0.085;
    const coolingFactor = 0.045 + (thermal.fanPwmPct / 100) * 0.095;
    const stressBoost = cfg.simPreset === 'thermal_stress' ? 2.4 : 1.0;

    this.tempAbC += (lossAbW * 0.36 * stressBoost - (this.tempAbC - this.ambientC) * coolingFactor) * Math.min(effDt, 3) * 0.35;
    this.tempCdC += (lossCdW * 0.36 * stressBoost - (this.tempCdC - this.ambientC) * coolingFactor) * Math.min(effDt, 3) * 0.35;
    this.tempAbC = Math.max(this.ambientC, Math.min(92, this.tempAbC));
    this.tempCdC = Math.max(this.ambientC, Math.min(90, this.tempCdC));

    const fanRpm = thermal.fanPwmPct <= 0 ? 0 : Math.round(900 + thermal.fanPwmPct * 42);
    const inputVoltageV = Number((26.2 - totalW * 0.0045).toFixed(2));

    const snapshot: TelemetrySnapshot = {
      ts: Date.now(),
      source: 'simulator',
      inputVoltageV,
      inputVoltageOk: inputVoltageV >= 21.5 && inputVoltageV <= 30.0,
      totalPowerW: Number(totalW.toFixed(1)),
      effectiveBudgetW: alloc.effectiveBudgetW,
      mode: cfg.mode,
      priorityPort: cfg.priorityPort,
      tempAbC: Number(this.tempAbC.toFixed(1)),
      tempCdC: Number(this.tempCdC.toFixed(1)),
      maxTempC: Number(Math.max(this.tempAbC, this.tempCdC).toFixed(1)),
      fanPwmPct: thermal.fanPwmPct,
      fanRpm,
      thermalStage: this.thermalStage,
      ntcFault: false,
      fanStallFault: false,
      ports,
    };

    return { snapshot, events };
  }
}
