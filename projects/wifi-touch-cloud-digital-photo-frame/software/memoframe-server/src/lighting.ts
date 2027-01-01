import type { DeviceState, FrameConfig } from "./types.js";

/**
 * Parse "HH:MM" into minutes since midnight [0, 1439].
 */
export function parseClockMinutes(hhmm: string): number {
  const m = /^(\d{1,2}):(\d{2})$/.exec(hhmm.trim());
  if (!m) return 0;
  const h = Math.min(23, Math.max(0, Number(m[1])));
  const min = Math.min(59, Math.max(0, Number(m[2])));
  return h * 60 + min;
}

/**
 * Determine whether the current wall-clock time falls inside a night sleep window.
 * Supports wrap-around overnight ranges (e.g. 22:30 -> 07:00) and same-day windows.
 */
export function isWithinNightSchedule(
  now: Date,
  nightStart: string,
  nightEnd: string,
): boolean {
  const cur = now.getHours() * 60 + now.getMinutes();
  const start = parseClockMinutes(nightStart);
  const end = parseClockMinutes(nightEnd);
  if (start === end) return false;
  if (start > end) {
    // Overnight window: e.g. 22:30..23:59 or 00:00..06:59
    return cur >= start || cur < end;
  }
  return cur >= start && cur < end;
}

/**
 * Logarithmic BH1750 ambient lux -> PWM backlight duty cycle (%) with hysteresis.
 * Matches hardware/README.md AO3400A 25kHz PWM dimming curve and RPi hardware bridge.
 */
export function computePwmFromLux(
  lux: number,
  sleepThresholdLux: number,
  wasDarkSleeping: boolean,
): { pwmDutyPercent: number; isDarkSleep: boolean } {
  const clampedLux = Math.max(0, Number.isFinite(lux) ? lux : 0);
  const wakeThreshold = Math.max(sleepThresholdLux + 2.0, sleepThresholdLux * 1.8);

  const isDarkSleep = wasDarkSleeping
    ? clampedLux < wakeThreshold
    : clampedLux <= sleepThresholdLux;

  if (isDarkSleep) {
    return { pwmDutyPercent: 0, isDarkSleep: true };
  }

  // Smooth Weber-Fechner logarithmic curve: ~18% at 5 lux -> 100% at >= 300 lux
  const normalized = Math.log10(1 + clampedLux) / Math.log10(1 + 300);
  const duty = Math.round(15 + Math.min(1, Math.max(0, normalized)) * 85);
  return { pwmDutyPercent: Math.min(100, Math.max(15, duty)), isDarkSleep: false };
}

export function evaluateDeviceState(
  lux: number,
  config: FrameConfig,
  wasDarkSleeping: boolean,
  now: Date = new Date(),
): DeviceState {
  const scheduled = config.nightSleepEnabled
    ? isWithinNightSchedule(now, config.nightStart, config.nightEnd)
    : false;

  const { pwmDutyPercent, isDarkSleep } = config.autoBrightnessEnabled
    ? computePwmFromLux(lux, config.luxSleepThreshold, wasDarkSleeping)
    : { pwmDutyPercent: 85, isDarkSleep: false };

  const isSleeping = scheduled || isDarkSleep;
  const sleepReason: DeviceState["sleepReason"] = scheduled
    ? "night_schedule"
    : isDarkSleep
      ? "ambient_dark"
      : "none";

  const effectivePwm = isSleeping ? 0 : pwmDutyPercent;
  const screenBrightness = isSleeping
    ? 0.08
    : Number((0.35 + (effectivePwm / 100) * 0.65).toFixed(2));

  return {
    lux: Number(Math.max(0, lux).toFixed(1)),
    pwmDutyPercent: effectivePwm,
    screenBrightness,
    isDarkSleep,
    isScheduledNightSleep: scheduled,
    isSleeping,
    sleepReason,
    updatedAt: now.toISOString(),
  };
}
