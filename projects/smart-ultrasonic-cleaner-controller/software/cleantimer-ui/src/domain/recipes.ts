export type DegasMode = 'none' | 'pulse' | 'two_stage';

export interface CleaningRecipe {
  id: string;
  slug: string;
  name: string;
  nameEn: string;
  category: 'optics' | 'electronics' | 'metal' | 'resin' | 'jewelry' | 'custom';
  builtIn: boolean;
  durationSec: number;
  degasMode: DegasMode;
  degasOnSec: number;
  degasOffSec: number;
  stage1DurationSec?: number;
  stage2OnSec?: number;
  stage2OffSec?: number;
  heaterEnabled: boolean;
  targetTempC: number;
  maxAllowedTempC: number;
  recommendedFluid: string;
  notes: string;
}

export const HARD_OVER_TEMP_C = 60.0;
export const RECOVERY_TEMP_C = 55.0;
export const MAX_SAFE_SETPOINT_C = 58.0;

export const BUILTIN_RECIPES: CleaningRecipe[] = [
  {
    id: 'builtin-0',
    slug: 'glasses-gentle',
    name: '眼镜 / 光学镜片温和洗',
    nameEn: 'Glasses & Optical Lenses',
    category: 'optics',
    builtIn: true,
    durationSec: 180,
    degasMode: 'none',
    degasOnSec: 0,
    degasOffSec: 0,
    heaterEnabled: false,
    targetTempC: 25,
    maxAllowedTempC: 35,
    recommendedFluid: '去离子水 + 2 滴中性洗洁精',
    notes: '3 分钟温和连续超声，默认关闭加热以保护增透镀膜与板材镜架。',
  },
  {
    id: 'builtin-1',
    slug: 'pcb-flux-degas',
    name: 'PCB 助焊剂脉冲除气',
    nameEn: 'PCB Flux Removal (Degas 3s/1s)',
    category: 'electronics',
    builtIn: true,
    durationSec: 300,
    degasMode: 'pulse',
    degasOnSec: 3,
    degasOffSec: 1,
    heaterEnabled: true,
    targetTempC: 40,
    maxAllowedTempC: 50,
    recommendedFluid: '专用水基 PCB 洗板水（非易燃）',
    notes: '5 分钟 3s 通 / 1s 停脉冲除气（75% 占空比），消除驻波空化盲区，彻底清除 BGA/QFN 底部残留助焊剂。',
  },
  {
    id: 'builtin-2',
    slug: 'metal-nozzle-45c',
    name: '金属表带 / 黄铜喷嘴温控洗',
    nameEn: 'Metal Watchband & 3D Nozzle (45°C)',
    category: 'metal',
    builtIn: true,
    durationSec: 480,
    degasMode: 'pulse',
    degasOnSec: 4,
    degasOffSec: 1,
    heaterEnabled: true,
    targetTempC: 45,
    maxAllowedTempC: 55,
    recommendedFluid: '温水 + 弱碱性除油超声清洗剂',
    notes: '8 分钟 45°C PID 恒温 + 4s/1s 扫频脉冲，高效瓦解表带缝隙皮脂与 3D 打印喷嘴积碳。',
  },
  {
    id: 'builtin-3',
    slug: 'sla-resin-wash',
    name: 'SLA 光固化树脂后处理',
    nameEn: 'SLA Resin Post-Wash (IPA Safe)',
    category: 'resin',
    builtIn: true,
    durationSec: 360,
    degasMode: 'pulse',
    degasOnSec: 5,
    degasOffSec: 2,
    heaterEnabled: false,
    targetTempC: 25,
    maxAllowedTempC: 40,
    recommendedFluid: '密封双槽水浴间接清洗（内杯 95% IPA 或水洗树脂专用液）',
    notes: '6 分钟 5s/2s 柔和脉冲防薄壁支撑断裂；遵循 IPA 防燃安全规范默认锁定关闭加热（水洗树脂最高限温 40°C）。',
  },
  {
    id: 'builtin-4',
    slug: 'jewelry-deep-clean',
    name: '首饰 / 精密五金两段深洗',
    nameEn: 'Jewelry & Precision Hardware Deep Clean',
    category: 'jewelry',
    builtIn: true,
    durationSec: 600,
    degasMode: 'two_stage',
    degasOnSec: 3,
    degasOffSec: 1,
    stage1DurationSec: 120,
    stage2OnSec: 5,
    stage2OffSec: 1,
    heaterEnabled: true,
    targetTempC: 50,
    maxAllowedTempC: 58,
    recommendedFluid: '纯净水 + 首饰中性超声清洗液',
    notes: '10 分钟两段工艺：前 2 分钟 3s/1s 深度除气排气泡，后 8 分钟 5s/1s 高能恒温 50°C 清洗。',
  },
];

export function computeDegasDutyPct(recipe: CleaningRecipe, elapsedSec = 0): number {
  if (recipe.degasMode === 'none') return 100;
  let onSec = recipe.degasOnSec;
  let offSec = recipe.degasOffSec;
  if (
    recipe.degasMode === 'two_stage' &&
    recipe.stage1DurationSec !== undefined &&
    elapsedSec >= recipe.stage1DurationSec &&
    recipe.stage2OnSec &&
    recipe.stage2OffSec
  ) {
    onSec = recipe.stage2OnSec;
    offSec = recipe.stage2OffSec;
  }
  const period = onSec + offSec;
  if (period <= 0) return 100;
  return Math.round((onSec / period) * 1000) / 10;
}

export function validateRecipe(recipe: CleaningRecipe): string[] {
  const errors: string[] = [];
  if (!recipe.name.trim()) errors.push('配方名称不能为空');
  if (recipe.durationSec < 30 || recipe.durationSec > 1800) {
    errors.push('清洗时长必须在 30s – 1800s (30 分钟) 之间');
  }
  if (recipe.targetTempC < 15 || recipe.targetTempC > MAX_SAFE_SETPOINT_C) {
    errors.push(`目标水温必须在 15°C – ${MAX_SAFE_SETPOINT_C}°C 之间（60°C 硬件强制断电保护）`);
  }
  if (recipe.maxAllowedTempC > MAX_SAFE_SETPOINT_C) {
    errors.push(`允许温度上限不可超过 ${MAX_SAFE_SETPOINT_C}°C`);
  }
  if (recipe.targetTempC > recipe.maxAllowedTempC) {
    errors.push('目标水温不可高于该配方安全上限');
  }
  if (recipe.degasMode !== 'none') {
    if (recipe.degasOnSec < 1 || recipe.degasOffSec < 1) {
      errors.push('脉冲除气开启与暂停时间均须 >= 1 秒');
    }
  }
  return errors;
}

export function exportFirmwareRecipePayload(recipes: CleaningRecipe[]): string {
  return JSON.stringify(
    {
      schema: 'cleantimer-ultra/recipes/v1',
      hard_over_temp_c: HARD_OVER_TEMP_C,
      exported_at: new Date().toISOString(),
      recipes: recipes.map((r, idx) => ({
        id: idx,
        slug: r.slug,
        name: r.nameEn || r.name,
        duration_s: r.durationSec,
        degas_mode: r.degasMode,
        degas_on_ms: r.degasOnSec * 1000,
        degas_off_ms: r.degasOffSec * 1000,
        stage1_duration_s: r.stage1DurationSec ?? 0,
        stage2_on_ms: (r.stage2OnSec ?? 0) * 1000,
        stage2_off_ms: (r.stage2OffSec ?? 0) * 1000,
        heater_enabled: r.heaterEnabled,
        target_temp_c: r.targetTempC,
        max_allowed_temp_c: r.maxAllowedTempC,
      })),
    },
    null,
    2,
  );
}
