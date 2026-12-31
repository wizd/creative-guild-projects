import type {
  Bean,
  BrewRecord,
  FlavorScores,
  Recipe,
  RecipeStage,
  SimulatorStatus,
  TelemetryPoint,
} from '../shared/types';

async function jsonReq<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error((err as { error?: string }).error || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () =>
    jsonReq<{
      ok: boolean;
      counts: { beans: number; recipes: number; brews: number };
      wsClients: number;
      connectedDevices: string[];
      simulator: SimulatorStatus;
    }>('/api/health'),

  listBeans: () => jsonReq<{ beans: Bean[] }>('/api/beans').then((r) => r.beans),
  createBean: (body: Omit<Bean, 'id' | 'createdAt'>) =>
    jsonReq<{ bean: Bean }>('/api/beans', { method: 'POST', body: JSON.stringify(body) }).then((r) => r.bean),
  updateBean: (id: number, body: Partial<Omit<Bean, 'id' | 'createdAt'>>) =>
    jsonReq<{ bean: Bean }>(`/api/beans/${id}`, { method: 'PATCH', body: JSON.stringify(body) }).then((r) => r.bean),
  deleteBean: (id: number) => jsonReq<{ deleted: boolean }>(`/api/beans/${id}`, { method: 'DELETE' }),

  listRecipes: () => jsonReq<{ recipes: Recipe[] }>('/api/recipes').then((r) => r.recipes),
  createRecipe: (body: {
    name: string;
    author: string;
    method: string;
    doseG: number;
    targetWaterG: number;
    waterTempC: number;
    grindSetting: string;
    description: string;
    stages: RecipeStage[];
  }) =>
    jsonReq<{ recipe: Recipe }>('/api/recipes', { method: 'POST', body: JSON.stringify(body) }).then((r) => r.recipe),
  deleteRecipe: (id: number) => jsonReq<{ deleted: boolean }>(`/api/recipes/${id}`, { method: 'DELETE' }),

  listBrews: () => jsonReq<{ brews: BrewRecord[] }>('/api/brews').then((r) => r.brews),
  createBrew: (body: {
    title: string;
    beanId: number | null;
    recipeId: number | null;
    doseG: number;
    finalWeightG: number;
    durationMs: number;
    waterTempC: number;
    grindSetting: string;
    scores: FlavorScores;
    tastingNotes: string;
    source: 'hardware' | 'simulator' | 'manual';
    curve: TelemetryPoint[];
  }) =>
    jsonReq<{ brew: BrewRecord }>('/api/brews', { method: 'POST', body: JSON.stringify(body) }).then((r) => r.brew),
  updateBrew: (id: number, body: { scores: FlavorScores; tastingNotes?: string; title?: string }) =>
    jsonReq<{ brew: BrewRecord }>(`/api/brews/${id}`, { method: 'PATCH', body: JSON.stringify(body) }).then((r) => r.brew),
  deleteBrew: (id: number) => jsonReq<{ deleted: boolean }>(`/api/brews/${id}`, { method: 'DELETE' }),

  simStart: (recipeSlug: string, speed: number) =>
    jsonReq<{ status: SimulatorStatus }>('/api/simulator/start', {
      method: 'POST',
      body: JSON.stringify({ recipeSlug, speed }),
    }),
  simPause: () => jsonReq<{ status: SimulatorStatus }>('/api/simulator/pause', { method: 'POST' }),
  simSpeed: (speed: number) =>
    jsonReq<{ status: SimulatorStatus }>('/api/simulator/speed', {
      method: 'POST',
      body: JSON.stringify({ speed }),
    }),
  simReset: (recipeSlug: string) =>
    jsonReq<{ status: SimulatorStatus }>('/api/simulator/reset', {
      method: 'POST',
      body: JSON.stringify({ recipeSlug }),
    }),
  simComplete: (recipeSlug: string) =>
    jsonReq<{ status: SimulatorStatus; curve: TelemetryPoint[] }>('/api/simulator/complete', {
      method: 'POST',
      body: JSON.stringify({ recipeSlug }),
    }),
};
