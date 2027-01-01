export type OperatingMode =
  | 'screen_off_listen'
  | 'noaa_watch_sleep'
  | 'speaker_active_3w'
  | 'spotlight_1w'
  | 'sos_beacon'
  | 'reverse_5v_phone';

export interface ModePowerSpec {
  id: OperatingMode;
  label: string;
  labelZh: string;
  currentMa: number;
  note: string;
}

export const OPERATING_MODES: Record<OperatingMode, ModePowerSpec> = {
  noaa_watch_sleep: {
    id: 'noaa_watch_sleep',
    label: 'NOAA Alert Watch (OLED Off, Duty-Cycle)',
    labelZh: '气象守望低功耗休眠 (关屏监听1050Hz)',
    currentMa: 14,
    note: 'ESP32-C3 light-sleep + Si4707 periodic 7-ch watch; auto-wakes PAM8403 on 1050Hz',
  },
  screen_off_listen: {
    id: 'screen_off_listen',
    label: 'Screen-Off FM/AM/NOAA Listening (Headphones / Quiet)',
    labelZh: '超省电关屏收听模式 (耳机/轻音)',
    currentMa: 42,
    note: 'OLED disabled via I2C 0xAE; Si4735/Si4707 active at 3.3V',
  },
  speaker_active_3w: {
    id: 'speaker_active_3w',
    label: '3W Voice Speaker Active (60% Volume)',
    labelZh: '3W 功放清晰人声外放 (60%音量)',
    currentMa: 195,
    note: 'PAM8403 Class-D driving 4Ohm waterproof cavity speaker',
  },
  spotlight_1w: {
    id: 'spotlight_1w',
    label: '1W Cool-White Spotlight Flashlight (High)',
    labelZh: '1W 聚光手电筒全亮模式',
    currentMa: 310,
    note: '3535 1W LED driven at ~300mA via AO3400 MOSFET PWM',
  },
  sos_beacon: {
    id: 'sos_beacon',
    label: 'SOS Morse Audio + Red/White Strobe Beacon',
    labelZh: 'SOS 莫尔斯声光红白警示信标',
    currentMa: 245,
    note: '38% ITU Morse duty cycle driving red/white LEDs + PAM8403 siren',
  },
  reverse_5v_phone: {
    id: 'reverse_5v_phone',
    label: '5V Reverse Emergency Phone Charging (IP5306)',
    labelZh: '反向 5V 应急充电宝输出 (3.35V留电保护)',
    currentMa: 920,
    note: 'Auto-cuts off at 3.35V (15% reserve) to guarantee emergency radio power',
  },
};

export interface PowerBudgetInput {
  batteryMah: number;
  solarWatt: number;
  sunHoursPerDay: number;
  weatherFactor: number; // 0.25 overcast .. 1.0 clear sun
  mode: OperatingMode;
}

export interface PowerBudgetResult {
  usableWh: number;
  usableMah: number;
  runtimeHours: number;
  runtimeDays: number;
  dailySolarHarvestWh: number;
  dailySolarHarvestMah: number;
  dailyConsumptionMah: number;
  solarRecoveryPct: number;
  selfSustaining: boolean;
  reserveProtectedMah: number;
}

export function estimatePowerBudget(input: PowerBudgetInput): PowerBudgetResult {
  const nominalV = 3.7;
  const mpptEfficiency = 0.84; // CN3791 6V MPPT buck efficiency
  const spec = OPERATING_MODES[input.mode];

  // Reverse 5V charging reserves 15% battery for radio/SOS safety
  const usableFraction = input.mode === 'reverse_5v_phone' ? 0.85 : 0.95;
  const usableMah = Math.round(input.batteryMah * usableFraction);
  const reserveProtectedMah = Math.round(input.batteryMah * (1 - usableFraction));
  const usableWh = Number(((usableMah * nominalV) / 1000).toFixed(2));

  const runtimeHours = Number((usableMah / spec.currentMa).toFixed(1));
  const runtimeDays = Number((runtimeHours / 24).toFixed(2));

  const dailySolarHarvestWh = Number(
    (input.solarWatt * input.sunHoursPerDay * input.weatherFactor * mpptEfficiency).toFixed(2),
  );
  const dailySolarHarvestMah = Math.round((dailySolarHarvestWh * 1000) / nominalV);
  const dailyConsumptionMah = spec.currentMa * 24;
  const solarRecoveryPct = Math.min(999, Math.round((dailySolarHarvestMah / dailyConsumptionMah) * 100));

  return {
    usableWh,
    usableMah,
    runtimeHours,
    runtimeDays,
    dailySolarHarvestWh,
    dailySolarHarvestMah,
    dailyConsumptionMah,
    solarRecoveryPct,
    selfSustaining: dailySolarHarvestMah >= dailyConsumptionMah,
    reserveProtectedMah,
  };
}
