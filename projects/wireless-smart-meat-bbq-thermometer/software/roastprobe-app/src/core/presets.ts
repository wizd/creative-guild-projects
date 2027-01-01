export type PresetKey =
  | 'steak_rare'
  | 'steak_medium_rare'
  | 'steak_medium'
  | 'steak_well'
  | 'pork_shoulder_bbq'
  | 'roast_chicken'
  | 'sous_vide_steak'
  | 'salmon_fillet'
  | 'custom';

export interface DonenessPreset {
  id: number;
  key: PresetKey;
  nameEn: string;
  nameZh: string;
  category: string;
  targetTempC: number;
  carryoverMarginC: number;
  recommendedAmbientMinC: number;
  recommendedAmbientMaxC: number;
  usdaMinimumMet: boolean;
  safetyNoteZh: string;
  safetyNoteEn: string;
}

export const USDA_PRESETS: readonly DonenessPreset[] = [
  {
    id: 0,
    key: 'steak_rare',
    nameEn: 'Steak · Rare',
    nameZh: '牛排 · 三分熟',
    category: 'Beef',
    targetTempC: 52.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 190,
    recommendedAmbientMaxC: 250,
    usdaMinimumMet: false,
    safetyNoteZh: '嫩红汁水风味；USDA 建议整块牛肉 62.8°C + 静置 3 分钟以确保食品安全。',
    safetyNoteEn: 'Culinary rare (52°C). USDA safe whole-muscle minimum is 62.8°C (145°F) + 3 min rest.',
  },
  {
    id: 1,
    key: 'steak_medium_rare',
    nameEn: 'Steak · Medium-Rare',
    nameZh: '牛排 · 五分熟',
    category: 'Beef',
    targetTempC: 57.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 185,
    recommendedAmbientMaxC: 240,
    usdaMinimumMet: false,
    safetyNoteZh: '提前 3°C（54°C）出炉静置，余温回升至 57°C 粉红多汁。',
    safetyNoteEn: 'Pull at 54°C for +3°C carryover to 57°C juicy pink center.',
  },
  {
    id: 2,
    key: 'steak_medium',
    nameEn: 'Steak · Medium (USDA)',
    nameZh: '牛排 · 七分熟 (USDA)',
    category: 'Beef',
    targetTempC: 63.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 175,
    recommendedAmbientMaxC: 230,
    usdaMinimumMet: true,
    safetyNoteZh: '符合 USDA 整块牛/猪/羊肉 62.8°C (145°F) + 静置 3 分钟安全标准。',
    safetyNoteEn: 'Meets USDA 62.8°C (145°F) whole-muscle beef/pork/lamb safe minimum + 3 min rest.',
  },
  {
    id: 3,
    key: 'steak_well',
    nameEn: 'Beef / Ground · Well Done',
    nameZh: '全熟牛排 / 肉饼 (USDA)',
    category: 'Beef',
    targetTempC: 71.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 175,
    recommendedAmbientMaxC: 220,
    usdaMinimumMet: true,
    safetyNoteZh: '符合 USDA 牛肉/猪肉馅 71.1°C (160°F) 安全熟度标准。',
    safetyNoteEn: 'Meets USDA 71.1°C (160°F) safe minimum for ground beef and pork.',
  },
  {
    id: 4,
    key: 'pork_shoulder_bbq',
    nameEn: 'Slow-Smoked Pork Shoulder',
    nameZh: '慢烤猪肩 / 手撕猪肉',
    category: 'BBQ',
    targetTempC: 93.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 110,
    recommendedAmbientMaxC: 135,
    usdaMinimumMet: true,
    safetyNoteZh: '低温慢烤胶原蛋白软化点（93°C / 200°F），90°C 出炉包锡纸静置。',
    safetyNoteEn: 'Low & slow collagen breakdown target (93°C / 200°F); pull at 90°C and wrap-rest.',
  },
  {
    id: 5,
    key: 'roast_chicken',
    nameEn: 'Roast Chicken (USDA 74°C)',
    nameZh: '烤鸡 / 禽类 (USDA 74°C)',
    category: 'Poultry',
    targetTempC: 74.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 175,
    recommendedAmbientMaxC: 205,
    usdaMinimumMet: true,
    safetyNoteZh: 'USDA 禽类强制安全中心温度 73.9°C (165°F)，探针插入鸡胸/腿最厚处。',
    safetyNoteEn: 'Mandatory USDA poultry safe internal minimum: 73.9°C (165°F) in thickest cut.',
  },
  {
    id: 6,
    key: 'sous_vide_steak',
    nameEn: 'Sous-Vide Precision Bath',
    nameZh: '低温慢煮 · 水浴',
    category: 'Sous-Vide',
    targetTempC: 55.0,
    carryoverMarginC: 0.5,
    recommendedAmbientMinC: 54.5,
    recommendedAmbientMaxC: 56.5,
    usdaMinimumMet: false,
    safetyNoteZh: '恒温水浴几乎无余温回升（提前 0.5°C 提醒），请按厚度保证巴氏杀菌时长。',
    safetyNoteEn: 'Water bath has minimal carryover (0.5°C margin). Follow time-at-temp pasteurization.',
  },
  {
    id: 7,
    key: 'salmon_fillet',
    nameEn: 'Roast Salmon / Fish (USDA)',
    nameZh: '烤三文鱼 / 鱼类 (USDA)',
    category: 'Seafood',
    targetTempC: 63.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 175,
    recommendedAmbientMaxC: 200,
    usdaMinimumMet: true,
    safetyNoteZh: '符合 USDA 鱼类 62.8°C (145°F) 安全标准，60°C 提前出炉保嫩。',
    safetyNoteEn: 'Meets USDA 62.8°C (145°F) finfish safe minimum; pull at 60°C for tender flake.',
  },
];

export function getPresetByKey(key: PresetKey): DonenessPreset {
  const found = USDA_PRESETS.find((p) => p.key === key);
  if (found) return found;
  return {
    id: 255,
    key: 'custom',
    nameEn: 'Custom Target',
    nameZh: '自定义目标温度',
    category: 'Custom',
    targetTempC: 63.0,
    carryoverMarginC: 3.0,
    recommendedAmbientMinC: 120,
    recommendedAmbientMaxC: 240,
    usdaMinimumMet: true,
    safetyNoteZh: '自定义目标温度与余温回升提前告警阈值。',
    safetyNoteEn: 'Custom target temperature and carryover cooking early alert threshold.',
  };
}

export function cToF(tempC: number): number {
  return (tempC * 9) / 5 + 32;
}

export function formatTemp(tempC: number, unit: 'C' | 'F', decimals = 1): string {
  const v = unit === 'F' ? cToF(tempC) : tempC;
  return `${v.toFixed(decimals)}°${unit}`;
}

export function formatDelta(deltaC: number, unit: 'C' | 'F', decimals = 1): string {
  const v = unit === 'F' ? (deltaC * 9) / 5 : deltaC;
  return `${v.toFixed(decimals)}°${unit}`;
}

export function formatEta(seconds: number): string {
  if (seconds < 0) return '--:--';
  if (seconds === 0) return '00:00';
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  if (hrs > 0) {
    return `${hrs}h ${String(mins).padStart(2, '0')}m`;
  }
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}
