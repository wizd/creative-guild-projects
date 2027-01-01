// Lightweight 5-field Cron parser & matcher (minute hour day-of-month month day-of-week).
// Supports "*", "*/step", single values, comma lists, and inclusive ranges "a-b" / "a-b/step".

interface CronSpec {
  minutes: Set<number>;
  hours: Set<number>;
  doms: Set<number>;
  months: Set<number>;
  dows: Set<number>;
}

function parseField(field: string, min: number, max: number): Set<number> {
  const out = new Set<number>();
  const parts = field.trim().split(",");
  for (const raw of parts) {
    if (!raw) throw new Error(`Empty cron segment in "${field}"`);
    const [rangePart, stepStr] = raw.split("/");
    const step = stepStr !== undefined ? Number(stepStr) : 1;
    if (!Number.isInteger(step) || step <= 0) {
      throw new Error(`Invalid cron step "${stepStr}" in "${field}"`);
    }

    let start = min;
    let end = max;
    if (rangePart === "*") {
      start = min;
      end = max;
    } else if (rangePart.includes("-")) {
      const [aStr, bStr] = rangePart.split("-");
      start = Number(aStr);
      end = Number(bStr);
    } else {
      start = Number(rangePart);
      end = stepStr !== undefined ? max : start;
    }

    if (
      !Number.isInteger(start) ||
      !Number.isInteger(end) ||
      start < min ||
      end > max ||
      start > end
    ) {
      throw new Error(`Invalid cron range "${raw}" (allowed ${min}-${max})`);
    }

    for (let v = start; v <= end; v += step) {
      out.add(v);
    }
  }
  return out;
}

export function parseCronExpression(expr: string): CronSpec {
  const tokens = expr.trim().split(/\s+/);
  if (tokens.length !== 5) {
    throw new Error(`Cron expression must have 5 fields, got ${tokens.length}: "${expr}"`);
  }
  const dowsRaw = parseField(tokens[4], 0, 7);
  const dows = new Set<number>();
  for (const d of dowsRaw) {
    dows.add(d === 7 ? 0 : d);
  }
  return {
    minutes: parseField(tokens[0], 0, 59),
    hours: parseField(tokens[1], 0, 23),
    doms: parseField(tokens[2], 1, 31),
    months: parseField(tokens[3], 1, 12),
    dows,
  };
}

export function validateCronExpression(expr: string): { valid: boolean; error?: string } {
  try {
    parseCronExpression(expr);
    return { valid: true };
  } catch (err) {
    return { valid: false, error: err instanceof Error ? err.message : String(err) };
  }
}

export function cronMatchesDate(expr: string, date: Date): boolean {
  const spec = parseCronExpression(expr);
  return (
    spec.minutes.has(date.getMinutes()) &&
    spec.hours.has(date.getHours()) &&
    spec.doms.has(date.getDate()) &&
    spec.months.has(date.getMonth() + 1) &&
    spec.dows.has(date.getDay())
  );
}
