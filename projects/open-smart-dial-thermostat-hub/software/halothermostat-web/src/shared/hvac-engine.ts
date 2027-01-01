import type {
  EnergySummary,
  HvacAction,
  RelayState,
  RoomProbe,
  ScheduleBlock,
  TelemetryPoint,
  ThermostatState,
} from './types.js';

export function clamp(val: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, val));
}

export function round1(val: number): number {
  return Math.round(val * 10) / 10;
}

export function round2(val: number): number {
  return Math.round(val * 100) / 100;
}

/**
 * Mirrors firmware/halothermostat-fw SensorFusion::compute:
 * - Compensates onboard SHT41 for IPS backlight & Wi-Fi self-heating
 * - Weighted multi-room fusion with 1.5x occupancy boost
 */
export function computeRoomFusion(
  probes: RoomProbe[],
  backlightDuty: number,
  radioLoad = 0.25,
): {
  localRawTemp: number;
  localCompTemp: number;
  fusedTemp: number;
  fusedHumidity: number;
  activeCount: number;
} {
  const localProbe = probes.find((p) => p.is_local) ?? probes[0];
  const localRaw = localProbe ? localProbe.temp_c : 21.5;
  const selfHeatBias = 0.65 * clamp(backlightDuty, 0, 1) + 0.35 * clamp(radioLoad, 0, 1);
  const localComp = round2(localRaw - selfHeatBias);

  let wSum = 0;
  let tAcc = 0;
  let hAcc = 0;
  let activeCount = 0;

  for (const probe of probes) {
    if (!probe.enabled || probe.weight <= 0) continue;
    const baseTemp = probe.is_local ? localComp : probe.temp_c;
    const effWeight = probe.weight * (probe.occupied ? 1.5 : 1.0);
    tAcc += baseTemp * effWeight;
    hAcc += clamp(probe.humidity_rh, 0, 100) * effWeight;
    wSum += effWeight;
    activeCount += 1;
  }

  if (wSum <= 0) {
    return {
      localRawTemp: round2(localRaw),
      localCompTemp: localComp,
      fusedTemp: localComp,
      fusedHumidity: round1(localProbe ? localProbe.humidity_rh : 46.0),
      activeCount: 1,
    };
  }

  return {
    localRawTemp: round2(localRaw),
    localCompTemp: localComp,
    fusedTemp: round2(tAcc / wSum),
    fusedHumidity: round1(hAcc / wSum),
    activeCount,
  };
}

/**
 * Mirrors firmware/halothermostat-fw HvacController::update:
 * - Hysteresis deadband
 * - Strict 5-minute (300s) compressor short-cycle off-lock protection
 * - Hardware mutual exclusion interlock between W (heat) and Y (cool)
 */
export function evaluateHvacControl(state: ThermostatState): ThermostatState {
  const next: ThermostatState = {
    ...state,
    relays: { ...state.relays },
  };

  if (!next.dock_connected || next.mode === 'off') {
    if (next.relays.y_cool) next.last_cool_off_epoch_s = next.sim_epoch_s;
    if (next.relays.w_heat) next.last_heat_off_epoch_s = next.sim_epoch_s;
    next.relays = { w_heat: false, y_cool: false, g_fan: false, ob_reversing: false };
    next.action = 'idle';
    next.lockout_remaining_s = 0;
    return next;
  }

  if (next.mode === 'fan_only') {
    if (next.relays.y_cool) next.last_cool_off_epoch_s = next.sim_epoch_s;
    if (next.relays.w_heat) next.last_heat_off_epoch_s = next.sim_epoch_s;
    next.relays = { w_heat: false, y_cool: false, g_fan: true, ob_reversing: false };
    next.action = 'fan';
    next.lockout_remaining_s = 0;
    return next;
  }

  const heatGoal = next.preset === 'eco_away' ? next.eco_heat_c : next.heat_target_c;
  const coolGoal = next.preset === 'eco_away' ? next.eco_cool_c : next.cool_target_c;
  const allowHeat = next.mode === 'heat' || next.mode === 'auto';
  const allowCool = next.mode === 'cool' || next.mode === 'auto';
  const hyst = next.hysteresis_c;

  let relays: RelayState = { ...next.relays };
  let lockoutRemaining = 0;

  // Heating W stage
  if (relays.w_heat) {
    if (!allowHeat || next.fused_temp_c >= heatGoal + hyst) {
      relays.w_heat = false;
      next.last_heat_off_epoch_s = next.sim_epoch_s;
    }
  } else if (allowHeat && !relays.y_cool && next.fused_temp_c <= heatGoal - hyst) {
    relays.w_heat = true;
  }

  // Cooling Y compressor stage with 300s short-cycle guard
  if (relays.y_cool) {
    if (!allowCool || next.fused_temp_c <= coolGoal - hyst) {
      relays.y_cool = false;
      next.last_cool_off_epoch_s = next.sim_epoch_s;
    }
  } else if (allowCool && !relays.w_heat && next.fused_temp_c >= coolGoal + hyst) {
    const elapsedSinceOff =
      next.last_cool_off_epoch_s > 0 ? next.sim_epoch_s - next.last_cool_off_epoch_s : next.min_compressor_off_s + 1;
    if (elapsedSinceOff >= 0 && elapsedSinceOff < next.min_compressor_off_s) {
      lockoutRemaining = next.min_compressor_off_s - elapsedSinceOff;
    } else {
      relays.y_cool = true;
    }
  }

  // Hard electrical interlock: never allow W and Y on simultaneously
  if (relays.w_heat && relays.y_cool) {
    relays.w_heat = false;
    relays.y_cool = false;
  }

  relays.g_fan = relays.w_heat || relays.y_cool;
  relays.ob_reversing = relays.y_cool;

  let action: HvacAction = 'idle';
  if (relays.w_heat) action = 'heating';
  else if (relays.y_cool) action = 'cooling';
  else if (lockoutRemaining > 0) action = 'locked_out';
  else if (relays.g_fan) action = 'fan';

  next.relays = relays;
  next.action = action;
  next.lockout_remaining_s = lockoutRemaining;
  next.target_temp_c = next.mode === 'cool' ? coolGoal : heatGoal;
  return next;
}

export function resolveScheduleBlock(
  schedule: ScheduleBlock[],
  dayOfWeek: number,
  minuteOfDay: number,
): ScheduleBlock | null {
  const today = schedule
    .filter((b) => b.day_of_week === dayOfWeek)
    .sort((a, b) => a.start_minute - b.start_minute);
  let chosen: ScheduleBlock | null = null;
  for (const b of today) {
    if (b.start_minute <= minuteOfDay) chosen = b;
  }
  if (!chosen) {
    const prevDay = (dayOfWeek + 6) % 7;
    const prevBlocks = schedule
      .filter((b) => b.day_of_week === prevDay)
      .sort((a, b) => a.start_minute - b.start_minute);
    if (prevBlocks.length > 0) chosen = prevBlocks[prevBlocks.length - 1];
  }
  return chosen;
}

export function computeEnergySummary(telemetry: TelemetryPoint[], probes: RoomProbe[]): EnergySummary {
  let totalHeat = 0;
  let totalCool = 0;
  let totalFan = 0;
  for (const pt of telemetry) {
    totalHeat += pt.heat_minutes;
    totalCool += pt.cool_minutes;
    totalFan += pt.fan_minutes;
  }
  const totalHvacHours = round2((totalHeat + totalCool) / 60);
  // Typical heat-pump / HVAC power estimate: 2.1 kW heating/cooling stage, 0.25 kW blower fan
  const estimatedKwh = round2((totalHeat / 60) * 2.1 + (totalCool / 60) * 2.3 + (totalFan / 60) * 0.25);
  const estimatedCostCny = round2(estimatedKwh * 0.56);
  // Compare against a flat 22C non-scheduled baseline (~7.5h equivalent)
  const baselineKwh = 15.8;
  const ecoSavingsPct = round1(clamp(((baselineKwh - estimatedKwh) / baselineKwh) * 100, 0, 65));
  const activeProbes = probes.filter((p) => p.enabled).length;

  return {
    total_heat_min: totalHeat,
    total_cool_min: totalCool,
    total_fan_min: totalFan,
    total_hvac_hours: totalHvacHours,
    estimated_kwh: estimatedKwh,
    estimated_cost_cny: estimatedCostCny,
    eco_savings_pct: ecoSavingsPct,
    active_probe_count: activeProbes,
    total_probe_count: probes.length,
  };
}
