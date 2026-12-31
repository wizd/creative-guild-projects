import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

import type {
  Bean,
  BrewRecord,
  FlavorScores,
  Recipe,
  RecipeStage,
  TelemetryPoint,
} from '../shared/types.js';
import { BUILTIN_SIM_RECIPES, computeCurveStats, generateFullCurve, round1 } from './simulator.js';

export class BrewFlowDb {
  readonly db: DatabaseSync;

  constructor(dbPath: string) {
    if (dbPath !== ':memory:') {
      mkdirSync(dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec('PRAGMA journal_mode = WAL;');
    this.db.exec('PRAGMA foreign_keys = ON;');
    this.migrate();
    this.seedIfEmpty();
  }

  close(): void {
    this.db.close();
  }

  private migrate(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS beans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        roaster TEXT NOT NULL,
        origin TEXT NOT NULL,
        process TEXT NOT NULL,
        roast_level TEXT NOT NULL,
        roast_date TEXT NOT NULL,
        initial_weight_g REAL NOT NULL,
        remaining_weight_g REAL NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
      );

      CREATE TABLE IF NOT EXISTS recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        author TEXT NOT NULL,
        method TEXT NOT NULL,
        dose_g REAL NOT NULL,
        target_water_g REAL NOT NULL,
        water_temp_c REAL NOT NULL,
        grind_setting TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        stages_json TEXT NOT NULL,
        is_builtin INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
      );

      CREATE TABLE IF NOT EXISTS brews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        bean_id INTEGER REFERENCES beans(id) ON DELETE SET NULL,
        recipe_id INTEGER REFERENCES recipes(id) ON DELETE SET NULL,
        dose_g REAL NOT NULL,
        final_weight_g REAL NOT NULL,
        duration_ms INTEGER NOT NULL,
        water_temp_c REAL NOT NULL,
        grind_setting TEXT NOT NULL DEFAULT '',
        avg_flow_gps REAL NOT NULL DEFAULT 0,
        peak_flow_gps REAL NOT NULL DEFAULT 0,
        ratio REAL NOT NULL DEFAULT 0,
        acidity REAL NOT NULL DEFAULT 7,
        sweetness REAL NOT NULL DEFAULT 7,
        body REAL NOT NULL DEFAULT 7,
        clarity REAL NOT NULL DEFAULT 7,
        aftertaste REAL NOT NULL DEFAULT 7,
        balance REAL NOT NULL DEFAULT 7,
        overall_score REAL NOT NULL DEFAULT 84,
        tasting_notes TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT 'simulator',
        curve_json TEXT NOT NULL DEFAULT '[]',
        brewed_at TEXT NOT NULL DEFAULT (datetime('now'))
      );
    `);
  }

  private seedIfEmpty(): void {
    const beanCount = (this.db.prepare('SELECT COUNT(*) AS c FROM beans').get() as { c: number }).c;
    if (beanCount === 0) {
      const insertBean = this.db.prepare(`
        INSERT INTO beans (name, roaster, origin, process, roast_level, roast_date, initial_weight_g, remaining_weight_g, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      `);
      insertBean.run(
        'Yirgacheffe Worka Sakaro',
        'Guild Micro-Roastery',
        'Ethiopia · Gedeb 2100m',
        'Washed',
        'Light',
        '2026-12-22',
        250,
        192,
        'White peach, jasmine blossom, bergamot tea finish',
      );
      insertBean.run(
        'Huila El Paraiso Pink Bourbon',
        'CloudLine Coffee Lab',
        'Colombia · Huila 1920m',
        'Anaerobic Washed',
        'Light-Medium',
        '2026-12-25',
        200,
        165,
        'Blood orange, candied grapefruit, silky panela sweetness',
      );
      insertBean.run(
        'Boquete Jaramillo Geisha',
        'Highland Dial-In',
        'Panama · Boquete 1750m',
        'Natural',
        'Light',
        '2026-12-27',
        150,
        132,
        'Honeysuckle, mango nectar, crisp oolong aftertaste',
      );
    }

    const recipeCount = (this.db.prepare('SELECT COUNT(*) AS c FROM recipes').get() as { c: number }).c;
    if (recipeCount === 0) {
      const insertRecipe = this.db.prepare(`
        INSERT INTO recipes (slug, name, author, method, dose_g, target_water_g, water_temp_c, grind_setting, description, stages_json, is_builtin)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
      `);
      insertRecipe.run(
        'kasuya-46',
        BUILTIN_SIM_RECIPES['kasuya-46'].name,
        'Tetsu Kasuya (2016 WBrC)',
        'V60 02',
        20,
        300,
        92,
        'Medium-Coarse (26 clicks C40)',
        'First 40% (120g) shapes acidity vs sweetness; final 60% (180g) controls body & strength across 3 equal pours.',
        JSON.stringify(BUILTIN_SIM_RECIPES['kasuya-46'].stages),
      );
      insertRecipe.run(
        'hoffmann-v60',
        BUILTIN_SIM_RECIPES['hoffmann-v60'].name,
        'James Hoffmann',
        'V60 01/02',
        15,
        250,
        96,
        'Medium-Fine (21 clicks C40)',
        'High-extraction two-pour V60 technique with gentle bloom swirl and thermal-mass retention.',
        JSON.stringify(BUILTIN_SIM_RECIPES['hoffmann-v60'].stages),
      );
      insertRecipe.run(
        'osmotic-flow',
        BUILTIN_SIM_RECIPES['osmotic-flow'].name,
        'Traditional Japanese Kono',
        'Kono / V60',
        18,
        270,
        88,
        'Medium (24 clicks C40)',
        'Low-agitation center pour maintaining a buoyant coffee dome for syrupy body and low bitterness.',
        JSON.stringify(BUILTIN_SIM_RECIPES['osmotic-flow'].stages),
      );
    }

    const brewCount = (this.db.prepare('SELECT COUNT(*) AS c FROM brews').get() as { c: number }).c;
    if (brewCount === 0) {
      const curve46 = generateFullCurve(BUILTIN_SIM_RECIPES['kasuya-46'].stages, 2, 0.1);
      const stats46 = computeCurveStats(curve46);
      this.createBrew({
        title: 'Worka Sakaro · Classic 4:6 Baseline',
        beanId: 1,
        recipeId: 1,
        doseG: 20,
        finalWeightG: stats46.finalWeightG,
        durationMs: stats46.durationMs,
        waterTempC: 92,
        grindSetting: '26 clicks C40',
        scores: { acidity: 8.8, sweetness: 8.6, body: 7.4, clarity: 9.1, aftertaste: 8.7, balance: 8.8 },
        tastingNotes: 'Crisp jasmine aroma, sweet white peach mid-palate, clean tea-like finish.',
        source: 'hardware',
        curve: curve46,
        deductBean: false,
      });

      const curveHoff = generateFullCurve(BUILTIN_SIM_RECIPES['hoffmann-v60'].stages, 2, 1.3);
      const statsHoff = computeCurveStats(curveHoff);
      this.createBrew({
        title: 'Pink Bourbon · High-Temp V60 Dial-In',
        beanId: 2,
        recipeId: 2,
        doseG: 15,
        finalWeightG: statsHoff.finalWeightG,
        durationMs: statsHoff.durationMs,
        waterTempC: 96,
        grindSetting: '21 clicks C40',
        scores: { acidity: 9.0, sweetness: 8.9, body: 7.9, clarity: 8.5, aftertaste: 8.6, balance: 8.7 },
        tastingNotes: 'Juicy blood orange sparkle with vibrant brown-sugar finish.',
        source: 'hardware',
        curve: curveHoff,
        deductBean: false,
      });

      const curveOsm = generateFullCurve(BUILTIN_SIM_RECIPES['osmotic-flow'].stages, 2, 2.2);
      const statsOsm = computeCurveStats(curveOsm);
      this.createBrew({
        title: 'Jaramillo Geisha · Slow Osmotic Pour',
        beanId: 3,
        recipeId: 3,
        doseG: 18,
        finalWeightG: statsOsm.finalWeightG,
        durationMs: statsOsm.durationMs,
        waterTempC: 88,
        grindSetting: '24 clicks C40',
        scores: { acidity: 7.8, sweetness: 9.2, body: 8.6, clarity: 8.4, aftertaste: 9.0, balance: 8.9 },
        tastingNotes: 'Lush honey-mango sweetness with round velvety mouthfeel and zero astringency.',
        source: 'simulator',
        curve: curveOsm,
        deductBean: false,
      });
    }
  }

  // --- Beans ---
  listBeans(): Bean[] {
    const rows = this.db.prepare('SELECT * FROM beans ORDER BY id DESC').all() as Record<string, unknown>[];
    return rows.map(mapBean);
  }

  createBean(input: Omit<Bean, 'id' | 'createdAt'>): Bean {
    const stmt = this.db.prepare(`
      INSERT INTO beans (name, roaster, origin, process, roast_level, roast_date, initial_weight_g, remaining_weight_g, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);
    const res = stmt.run(
      input.name.trim(),
      input.roaster.trim(),
      input.origin.trim(),
      input.process.trim(),
      input.roastLevel.trim(),
      input.roastDate.trim(),
      Number(input.initialWeightG),
      Number(input.remainingWeightG),
      (input.notes ?? '').trim(),
    );
    return this.getBean(Number(res.lastInsertRowid))!;
  }

  getBean(id: number): Bean | null {
    const row = this.db.prepare('SELECT * FROM beans WHERE id = ?').get(id) as Record<string, unknown> | undefined;
    return row ? mapBean(row) : null;
  }

  updateBean(id: number, patch: Partial<Omit<Bean, 'id' | 'createdAt'>>): Bean | null {
    const existing = this.getBean(id);
    if (!existing) return null;
    const next = {
      name: patch.name ?? existing.name,
      roaster: patch.roaster ?? existing.roaster,
      origin: patch.origin ?? existing.origin,
      process: patch.process ?? existing.process,
      roastLevel: patch.roastLevel ?? existing.roastLevel,
      roastDate: patch.roastDate ?? existing.roastDate,
      initialWeightG: patch.initialWeightG ?? existing.initialWeightG,
      remainingWeightG: Math.max(0, round1(patch.remainingWeightG ?? existing.remainingWeightG)),
      notes: patch.notes ?? existing.notes,
    };
    this.db.prepare(`
      UPDATE beans
      SET name=?, roaster=?, origin=?, process=?, roast_level=?, roast_date=?, initial_weight_g=?, remaining_weight_g=?, notes=?
      WHERE id=?
    `).run(
      next.name, next.roaster, next.origin, next.process, next.roastLevel,
      next.roastDate, next.initialWeightG, next.remainingWeightG, next.notes, id,
    );
    return this.getBean(id);
  }

  deleteBean(id: number): boolean {
    const res = this.db.prepare('DELETE FROM beans WHERE id = ?').run(id);
    return Number(res.changes) > 0;
  }

  // --- Recipes ---
  listRecipes(): Recipe[] {
    const rows = this.db.prepare('SELECT * FROM recipes ORDER BY is_builtin DESC, id ASC').all() as Record<string, unknown>[];
    return rows.map(mapRecipe);
  }

  getRecipeById(id: number): Recipe | null {
    const row = this.db.prepare('SELECT * FROM recipes WHERE id = ?').get(id) as Record<string, unknown> | undefined;
    return row ? mapRecipe(row) : null;
  }

  getRecipeBySlug(slug: string): Recipe | null {
    const row = this.db.prepare('SELECT * FROM recipes WHERE slug = ?').get(slug) as Record<string, unknown> | undefined;
    return row ? mapRecipe(row) : null;
  }

  createRecipe(input: {
    name: string;
    author: string;
    method: string;
    doseG: number;
    targetWaterG: number;
    waterTempC: number;
    grindSetting: string;
    description: string;
    stages: RecipeStage[];
  }): Recipe {
    const baseSlug = input.name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '') || 'custom-recipe';
    const slug = `${baseSlug}-${Date.now().toString(36)}`;
    const res = this.db.prepare(`
      INSERT INTO recipes (slug, name, author, method, dose_g, target_water_g, water_temp_c, grind_setting, description, stages_json, is_builtin)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
    `).run(
      slug,
      input.name.trim(),
      (input.author || 'Home Barista').trim(),
      (input.method || 'V60 02').trim(),
      Number(input.doseG),
      Number(input.targetWaterG),
      Number(input.waterTempC),
      (input.grindSetting || 'Medium').trim(),
      (input.description || '').trim(),
      JSON.stringify(input.stages),
    );
    return this.getRecipeById(Number(res.lastInsertRowid))!;
  }

  deleteRecipe(id: number): boolean {
    const res = this.db.prepare('DELETE FROM recipes WHERE id = ? AND is_builtin = 0').run(id);
    return Number(res.changes) > 0;
  }

  // --- Brews ---
  listBrews(): BrewRecord[] {
    const rows = this.db.prepare(`
      SELECT br.*, b.name AS bean_name, r.name AS recipe_name
      FROM brews br
      LEFT JOIN beans b ON b.id = br.bean_id
      LEFT JOIN recipes r ON r.id = br.recipe_id
      ORDER BY br.id DESC
    `).all() as Record<string, unknown>[];
    return rows.map(mapBrew);
  }

  getBrew(id: number): BrewRecord | null {
    const row = this.db.prepare(`
      SELECT br.*, b.name AS bean_name, r.name AS recipe_name
      FROM brews br
      LEFT JOIN beans b ON b.id = br.bean_id
      LEFT JOIN recipes r ON r.id = br.recipe_id
      WHERE br.id = ?
    `).get(id) as Record<string, unknown> | undefined;
    return row ? mapBrew(row) : null;
  }

  createBrew(input: {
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
    deductBean?: boolean;
  }): BrewRecord {
    const stats = computeCurveStats(input.curve);
    const finalWeight = input.finalWeightG > 0 ? round1(input.finalWeightG) : stats.finalWeightG;
    const duration = input.durationMs > 0 ? Math.round(input.durationMs) : stats.durationMs;
    const dose = Math.max(1, Number(input.doseG));
    const ratio = round1(finalWeight / dose);
    const s = clampScores(input.scores);
    const overall = computeOverallScore(s);

    const res = this.db.prepare(`
      INSERT INTO brews (
        title, bean_id, recipe_id, dose_g, final_weight_g, duration_ms, water_temp_c,
        grind_setting, avg_flow_gps, peak_flow_gps, ratio,
        acidity, sweetness, body, clarity, aftertaste, balance, overall_score,
        tasting_notes, source, curve_json
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).run(
      input.title.trim(),
      input.beanId ?? null,
      input.recipeId ?? null,
      dose,
      finalWeight,
      duration,
      Number(input.waterTempC || 92),
      (input.grindSetting || '').trim(),
      stats.avgFlowGps,
      stats.peakFlowGps,
      ratio,
      s.acidity, s.sweetness, s.body, s.clarity, s.aftertaste, s.balance,
      overall,
      (input.tastingNotes || '').trim(),
      input.source || 'simulator',
      JSON.stringify(input.curve || []),
    );

    if (input.deductBean !== false && input.beanId) {
      const bean = this.getBean(input.beanId);
      if (bean) {
        this.updateBean(bean.id, { remainingWeightG: Math.max(0, round1(bean.remainingWeightG - dose)) });
      }
    }
    return this.getBrew(Number(res.lastInsertRowid))!;
  }

  updateBrewScores(id: number, scores: FlavorScores, tastingNotes?: string, title?: string): BrewRecord | null {
    const existing = this.getBrew(id);
    if (!existing) return null;
    const s = clampScores(scores);
    const overall = computeOverallScore(s);
    this.db.prepare(`
      UPDATE brews
      SET acidity=?, sweetness=?, body=?, clarity=?, aftertaste=?, balance=?, overall_score=?, tasting_notes=?, title=?
      WHERE id=?
    `).run(
      s.acidity, s.sweetness, s.body, s.clarity, s.aftertaste, s.balance,
      overall,
      tastingNotes !== undefined ? tastingNotes.trim() : existing.tastingNotes,
      title !== undefined && title.trim() ? title.trim() : existing.title,
      id,
    );
    return this.getBrew(id);
  }

  deleteBrew(id: number): boolean {
    const res = this.db.prepare('DELETE FROM brews WHERE id = ?').run(id);
    return Number(res.changes) > 0;
  }

  stats(): { beans: number; recipes: number; brews: number } {
    const beans = (this.db.prepare('SELECT COUNT(*) AS c FROM beans').get() as { c: number }).c;
    const recipes = (this.db.prepare('SELECT COUNT(*) AS c FROM recipes').get() as { c: number }).c;
    const brews = (this.db.prepare('SELECT COUNT(*) AS c FROM brews').get() as { c: number }).c;
    return { beans, recipes, brews };
  }
}

export function clampScores(s: Partial<FlavorScores>): FlavorScores {
  const c = (v: unknown) => Math.max(1, Math.min(10, round1(Number(v) || 7)));
  return {
    acidity: c(s.acidity),
    sweetness: c(s.sweetness),
    body: c(s.body),
    clarity: c(s.clarity),
    aftertaste: c(s.aftertaste),
    balance: c(s.balance),
  };
}

export function computeOverallScore(s: FlavorScores): number {
  const avg = (s.acidity + s.sweetness + s.body + s.clarity + s.aftertaste + s.balance) / 6;
  // Map 1..10 sensory average onto SCA-style 60..100 specialty scale
  return round1(40 + avg * 6);
}

function mapBean(r: Record<string, unknown>): Bean {
  return {
    id: Number(r.id),
    name: String(r.name),
    roaster: String(r.roaster),
    origin: String(r.origin),
    process: String(r.process),
    roastLevel: String(r.roast_level),
    roastDate: String(r.roast_date),
    initialWeightG: Number(r.initial_weight_g),
    remainingWeightG: Number(r.remaining_weight_g),
    notes: String(r.notes ?? ''),
    createdAt: String(r.created_at),
  };
}

function mapRecipe(r: Record<string, unknown>): Recipe {
  return {
    id: Number(r.id),
    slug: String(r.slug),
    name: String(r.name),
    author: String(r.author),
    method: String(r.method),
    doseG: Number(r.dose_g),
    targetWaterG: Number(r.target_water_g),
    waterTempC: Number(r.water_temp_c),
    grindSetting: String(r.grind_setting),
    description: String(r.description ?? ''),
    stages: JSON.parse(String(r.stages_json || '[]')) as RecipeStage[],
    isBuiltin: Number(r.is_builtin) === 1,
    createdAt: String(r.created_at),
  };
}

function mapBrew(r: Record<string, unknown>): BrewRecord {
  return {
    id: Number(r.id),
    title: String(r.title),
    beanId: r.bean_id === null || r.bean_id === undefined ? null : Number(r.bean_id),
    beanName: r.bean_name ? String(r.bean_name) : null,
    recipeId: r.recipe_id === null || r.recipe_id === undefined ? null : Number(r.recipe_id),
    recipeName: r.recipe_name ? String(r.recipe_name) : null,
    doseG: Number(r.dose_g),
    finalWeightG: Number(r.final_weight_g),
    durationMs: Number(r.duration_ms),
    waterTempC: Number(r.water_temp_c),
    grindSetting: String(r.grind_setting ?? ''),
    avgFlowGps: Number(r.avg_flow_gps),
    peakFlowGps: Number(r.peak_flow_gps),
    ratio: Number(r.ratio),
    scores: {
      acidity: Number(r.acidity),
      sweetness: Number(r.sweetness),
      body: Number(r.body),
      clarity: Number(r.clarity),
      aftertaste: Number(r.aftertaste),
      balance: Number(r.balance),
    },
    overallScore: Number(r.overall_score),
    tastingNotes: String(r.tasting_notes ?? ''),
    source: (String(r.source || 'simulator') as BrewRecord['source']),
    curve: JSON.parse(String(r.curve_json || '[]')) as TelemetryPoint[],
    brewedAt: String(r.brewed_at),
  };
}
