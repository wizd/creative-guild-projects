export type BrewStateName = 'idle' | 'armed' | 'pouring' | 'paused' | 'finished';

export interface TelemetryPoint {
  tsMs: number;
  weightG: number;
  flowRateGps: number;
  stageIndex?: number;
}

export interface TelemetryFrame {
  type: 'telemetry';
  deviceId: string;
  tsMs: number;
  weightG: number;
  rawWeightG: number;
  flowRateGps: number;
  timerMs: number;
  state: BrewStateName;
  batteryPct: number;
  batteryMv: number;
  charging: boolean;
  stable: boolean;
  overload: boolean;
  source?: 'hardware' | 'simulator';
}

export interface Bean {
  id: number;
  name: string;
  roaster: string;
  origin: string;
  process: string;
  roastLevel: string;
  roastDate: string;
  initialWeightG: number;
  remainingWeightG: number;
  notes: string;
  createdAt: string;
}

export interface RecipeStage {
  label: string;
  startSec: number;
  endSec: number;
  targetWeightG: number;
  targetFlowGps: number;
  kind: 'bloom' | 'pour' | 'drawdown';
}

export interface Recipe {
  id: number;
  slug: string;
  name: string;
  author: string;
  method: string;
  doseG: number;
  targetWaterG: number;
  waterTempC: number;
  grindSetting: string;
  description: string;
  stages: RecipeStage[];
  isBuiltin: boolean;
  createdAt: string;
}

export interface FlavorScores {
  acidity: number;
  sweetness: number;
  body: number;
  clarity: number;
  aftertaste: number;
  balance: number;
}

export interface BrewRecord {
  id: number;
  title: string;
  beanId: number | null;
  beanName: string | null;
  recipeId: number | null;
  recipeName: string | null;
  doseG: number;
  finalWeightG: number;
  durationMs: number;
  waterTempC: number;
  grindSetting: string;
  avgFlowGps: number;
  peakFlowGps: number;
  ratio: number;
  scores: FlavorScores;
  overallScore: number;
  tastingNotes: string;
  source: 'hardware' | 'simulator' | 'manual';
  curve: TelemetryPoint[];
  brewedAt: string;
}

export interface SimulatorStatus {
  running: boolean;
  paused: boolean;
  recipeSlug: string;
  speed: number;
  elapsedMs: number;
  totalDurationMs: number;
  currentWeightG: number;
  currentFlowGps: number;
  currentStageLabel: string;
  completed: boolean;
}
