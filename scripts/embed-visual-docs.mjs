#!/usr/bin/env node
/**
 * Creative Guild Projects — Idempotent Visual Documentation Embedder & Link Auditor
 *
 * Updates all 104 project README.md files, docs/assembly-guide.md, docs/firmware-pcb-guide.md,
 * and the root README.md catalog table with visual coverage badges, then verifies 100% of
 * relative Markdown/HTML image links across the entire repository (0 broken links).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const PROJECTS_DIR = path.join(REPO_ROOT, 'projects');

function toPosix(p) {
  return p.replace(/\\/g, '/');
}

function relFrom(fromFile, projectDir, specRelUrl) {
  const absTarget = path.resolve(projectDir, specRelUrl);
  return toPosix(path.relative(path.dirname(fromFile), absTarget));
}

function escapeAlt(text) {
  return String(text || '').replace(/[\[\]\|\r\n]+/g, ' ').replace(/"/g, '&quot;').trim();
}

function renderImageGrid(items, { cols = 2, maxItems = 12 } = {}) {
  const list = items.slice(0, maxItems);
  if (list.length === 0) return '';
  if (list.length === 1) {
    const it = list[0];
    return `![${escapeAlt(it.title)}](${it.rel})\n\n*${escapeAlt(it.title)}*\n`;
  }
  const actualCols = Math.min(cols, list.length);
  const header = '|' + Array.from({ length: actualCols }, () => ' ').join('|') + '|';
  const sep = '|' + Array.from({ length: actualCols }, () => ':---:').join('|') + '|';
  const rows = [header, sep];
  for (let i = 0; i < list.length; i += actualCols) {
    const chunk = list.slice(i, i + actualCols);
    while (chunk.length < actualCols) chunk.push(null);
    const cells = chunk.map((it) => {
      if (!it) return ' ';
      const badge = it.badge ? `<code>${escapeAlt(it.badge)}</code> ` : '';
      return `<img src="${it.rel}" alt="${escapeAlt(it.title)}" width="420" /><br/>${badge}<sub>${escapeAlt(it.title)}</sub>`;
    });
    rows.push('| ' + cells.join(' | ') + ' |');
  }
  return rows.join('\n') + '\n';
}

function upsertMarkedBlock(markdown, startMarker, endMarker, blockBody) {
  const fullBlock = `${startMarker}\n${blockBody.trim()}\n${endMarker}`;
  const startIdx = markdown.indexOf(startMarker);
  const endIdx = markdown.indexOf(endMarker);
  if (startIdx >= 0 && endIdx > startIdx) {
    return markdown.slice(0, startIdx) + fullBlock + markdown.slice(endIdx + endMarker.length);
  }
  // Insert right after the first H1 heading and optional badges/intro paragraph, before the first H2 (`## `)
  const h2Match = markdown.match(/\r?\n##\s+/);
  if (h2Match && h2Match.index !== undefined) {
    const pos = h2Match.index;
    return markdown.slice(0, pos).trimEnd() + '\n\n' + fullBlock + '\n' + markdown.slice(pos);
  }
  // Fallback: after first line (H1)
  const nl = markdown.indexOf('\n');
  if (nl >= 0) {
    return markdown.slice(0, nl + 1) + '\n' + fullBlock + '\n\n' + markdown.slice(nl + 1).replace(/^\r?\n+/, '');
  }
  return markdown + '\n\n' + fullBlock + '\n';
}

function sortPcbImages(images) {
  const tier = { '3d_top': 0, '3d_bottom': 0, top: 1, bottom: 1, schematic: 2 };
  return [...images].sort((a, b) => (tier[a.side] ?? 3) - (tier[b.side] ?? 3));
}

function buildReadmeVisualBlock(pdir, readmePath, spec) {
  const sections = ['## 工程视觉总览 / Engineering Visual Gallery'];

  // 1. 3D 模型与成品预览 (model_gallery + scene_previews)
  const modelItems = [];
  const seen = new Set();
  for (const s of spec.scene_previews || []) {
    if (!seen.has(s.url)) {
      seen.add(s.url);
      modelItems.push({ rel: relFrom(readmePath, pdir, s.url), title: s.title_zh || s.title_en, badge: '场景预览' });
    }
  }
  for (const m of spec.model_gallery || []) {
    if (!seen.has(m.url)) {
      seen.add(m.url);
      modelItems.push({ rel: relFrom(readmePath, pdir, m.url), title: m.title_zh || m.title_en, badge: m.tag || '3D 渲染' });
    }
  }
  if (modelItems.length > 0) {
    sections.push('### 3D 模型与成品预览\n\n' + renderImageGrid(modelItems, { cols: 2, maxItems: 6 }));
  }

  // 2. PCB 3D / 电路预览
  if (spec.pcb && Array.isArray(spec.pcb.images) && spec.pcb.images.length > 0) {
    const sorted = sortPcbImages(spec.pcb.images);
    const statusNote = spec.pcb.fab_ready === true
      ? '> ✅ **嘉立创 EDA Pro 原生 0-ERC / 0-DRC 可打板工程（`fab_ready: true`）**'
      : '> ⚠️ **原型预览态（`fab_ready: false`）**：展示 3D PCBA 渲染或电路原理/布局图，投板打样前须完成原生 ERC/DRC 核验。';
    const sideLabel = { '3d_top': '3D 正面', '3d_bottom': '3D 背面', top: '2D 正面', bottom: '2D 背面', schematic: '原理图' };
    const pcbItems = sorted.map((img) => ({
      rel: relFrom(readmePath, pdir, img.url),
      title: img.title_zh || img.title_en,
      badge: sideLabel[img.side] || 'PCB',
    }));
    sections.push(`### PCB 3D / 电路预览\n\n${statusNote}\n\n` + renderImageGrid(pcbItems, { cols: 2, maxItems: 12 }));
  }

  // 3. 组装与结构图解
  if (Array.isArray(spec.assembly_gallery) && spec.assembly_gallery.length > 0) {
    const asmItems = spec.assembly_gallery.map((a, idx) => ({
      rel: relFrom(readmePath, pdir, a.url),
      title: a.title_zh || a.title_en,
      badge: a.step === 0 ? '爆炸图' : a.step !== undefined ? `Step ${String(a.step).padStart(2, '0')}` : `#${idx + 1}`,
    }));
    sections.push('### 组装与结构图解\n\n' + renderImageGrid(asmItems, { cols: 2, maxItems: 8 }));
  }

  // 4. 软件与控制台界面
  if (Array.isArray(spec.software_ui) && spec.software_ui.length > 0) {
    const vpLabel = { desktop: 'Desktop', mobile: 'Mobile', oled: 'OLED', hardware: 'Hardware' };
    const uiItems = spec.software_ui.map((u) => ({
      rel: relFrom(readmePath, pdir, u.url),
      title: u.title_zh || u.title_en,
      badge: vpLabel[u.viewport] || 'UI',
    }));
    sections.push('### 软件与控制台界面\n\n' + renderImageGrid(uiItems, { cols: 2, maxItems: 6 }));
  }

  return sections.join('\n\n');
}

function buildAssemblyDocBlock(pdir, docPath, spec) {
  if (!Array.isArray(spec.assembly_gallery) || spec.assembly_gallery.length === 0) return null;
  const items = spec.assembly_gallery.map((a, idx) => ({
    rel: relFrom(docPath, pdir, a.url),
    title: a.title_zh || a.title_en,
    badge: a.step === 0 ? '爆炸图' : a.step !== undefined ? `Step ${String(a.step).padStart(2, '0')}` : `#${idx + 1}`,
  }));
  return `## 组装与结构实图参考 / Assembly Visual Plates\n\n` + renderImageGrid(items, { cols: 2, maxItems: 8 });
}

function buildFirmwarePcbDocBlock(pdir, docPath, spec) {
  const parts = [];
  if (spec.pcb && Array.isArray(spec.pcb.images) && spec.pcb.images.length > 0) {
    const sideLabel = { '3d_top': '3D 正面', '3d_bottom': '3D 背面', top: '2D 正面', bottom: '2D 背面', schematic: '原理图' };
    const items = sortPcbImages(spec.pcb.images).map((img) => ({
      rel: relFrom(docPath, pdir, img.url),
      title: img.title_zh || img.title_en,
      badge: sideLabel[img.side] || 'PCB',
    }));
    const note = spec.pcb.fab_ready === true
      ? '> ✅ **可打板工程（`fab_ready: true`）**'
      : '> ⚠️ **原型预览（`fab_ready: false`）**：投板前请执行原生 ERC/DRC 审查。';
    parts.push(`## PCB 3D 与电路实图预览 / PCB & Schematic Previews\n\n${note}\n\n` + renderImageGrid(items, { cols: 2, maxItems: 12 }));
  }
  if (Array.isArray(spec.software_ui) && spec.software_ui.length > 0) {
    const vpLabel = { desktop: 'Desktop', mobile: 'Mobile', oled: 'OLED', hardware: 'Hardware' };
    const items = spec.software_ui.map((u) => ({
      rel: relFrom(docPath, pdir, u.url),
      title: u.title_zh || u.title_en,
      badge: vpLabel[u.viewport] || 'UI',
    }));
    parts.push(`## 软件与界面截图 / Software & UI Screenshots\n\n` + renderImageGrid(items, { cols: 2, maxItems: 6 }));
  }
  return parts.length ? parts.join('\n\n') : null;
}

function visualBadgeCell(spec) {
  const tags = [];
  if (spec.model_gallery?.length) tags.push('3D');
  if (spec.scene_previews?.length) tags.push('场景');
  if (spec.pcb?.fab_ready === true) tags.push('**嘉立创真板+3D PCB**');
  else if (spec.pcb?.images?.some((i) => i.side === '3d_top' || i.side === '3d_bottom')) tags.push('3D PCB');
  else if (spec.pcb?.images?.length) tags.push('2D PCB');
  if (spec.assembly_gallery?.length) tags.push('组装');
  if (spec.software_ui?.length) tags.push('UI');
  return tags.join(' · ') || '—';
}

function walkAllMarkdown(dir, out = []) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      if (['node_modules', '.git', '__pycache__'].includes(ent.name)) continue;
      walkAllMarkdown(full, out);
    } else if (/\.md$/i.test(ent.name)) {
      out.push(full);
    }
  }
  return out;
}

function validateAllMarkdownImages() {
  const mdFiles = walkAllMarkdown(REPO_ROOT);
  let totalImgRefs = 0;
  const broken = [];

  for (const mdPath of mdFiles) {
    const text = fs.readFileSync(mdPath, 'utf8');
    // Match ![alt](target) and <img ... src="target">
    const refs = [];
    for (const m of text.matchAll(/!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g)) refs.push(m[1]);
    for (const m of text.matchAll(/<img\b[^>]*\bsrc=["']([^"']+)["']/gi)) refs.push(m[1]);

    for (const rawRef of refs) {
      const ref = rawRef.replace(/^<|>$/g, '').split('#')[0].split('?')[0];
      if (!ref || /^https?:\/\//i.test(ref) || /^data:/i.test(ref)) continue;
      totalImgRefs++;
      const decoded = decodeURIComponent(ref);
      const resolved = path.resolve(path.dirname(mdPath), decoded);
      if (!fs.existsSync(resolved)) {
        broken.push({ md: toPosix(path.relative(REPO_ROOT, mdPath)), ref });
      }
    }
  }
  return { mdFilesChecked: mdFiles.length, totalImgRefs, brokenCount: broken.length, broken };
}

function main() {
  const slugs = fs
    .readdirSync(PROJECTS_DIR)
    .filter((d) => fs.statSync(path.join(PROJECTS_DIR, d)).isDirectory())
    .sort();

  const specsBySlug = new Map();
  let updatedReadmes = 0;
  let updatedAssemblyGuides = 0;
  let updatedFirmwarePcbGuides = 0;

  for (const slug of slugs) {
    const pdir = path.join(PROJECTS_DIR, slug);
    const specPath = path.join(pdir, 'engineering_spec.json');
    if (!fs.existsSync(specPath)) throw new Error(`Missing engineering_spec.json for ${slug}`);
    const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
    specsBySlug.set(slug, spec);

    // 1. Update projects/<slug>/README.md
    const readmePath = path.join(pdir, 'README.md');
    if (fs.existsSync(readmePath)) {
      const raw = fs.readFileSync(readmePath, 'utf8');
      const hasCrlf = raw.includes('\r\n');
      const block = buildReadmeVisualBlock(pdir, readmePath, spec);
      const next = upsertMarkedBlock(raw.replace(/\r\n/g, '\n'), '<!-- VISUAL_GALLERY_START -->', '<!-- VISUAL_GALLERY_END -->', block);
      fs.writeFileSync(readmePath, hasCrlf ? next.replace(/\n/g, '\r\n') : next, 'utf8');
      updatedReadmes++;
    }

    // 2. Update projects/<slug>/docs/assembly-guide.md
    const asmDoc = path.join(pdir, 'docs', 'assembly-guide.md');
    if (fs.existsSync(asmDoc)) {
      const block = buildAssemblyDocBlock(pdir, asmDoc, spec);
      if (block) {
        const raw = fs.readFileSync(asmDoc, 'utf8');
        const hasCrlf = raw.includes('\r\n');
        const next = upsertMarkedBlock(raw.replace(/\r\n/g, '\n'), '<!-- ASSEMBLY_VISUALS_START -->', '<!-- ASSEMBLY_VISUALS_END -->', block);
        fs.writeFileSync(asmDoc, hasCrlf ? next.replace(/\n/g, '\r\n') : next, 'utf8');
        updatedAssemblyGuides++;
      }
    }

    // 3. Update projects/<slug>/docs/firmware-pcb-guide.md
    const fwDoc = path.join(pdir, 'docs', 'firmware-pcb-guide.md');
    if (fs.existsSync(fwDoc)) {
      const block = buildFirmwarePcbDocBlock(pdir, fwDoc, spec);
      if (block) {
        const raw = fs.readFileSync(fwDoc, 'utf8');
        const hasCrlf = raw.includes('\r\n');
        const next = upsertMarkedBlock(raw.replace(/\r\n/g, '\n'), '<!-- PCB_UI_VISUALS_START -->', '<!-- PCB_UI_VISUALS_END -->', block);
        fs.writeFileSync(fwDoc, hasCrlf ? next.replace(/\n/g, '\r\n') : next, 'utf8');
        updatedFirmwarePcbGuides++;
      }
    }
  }

  // 4. Update root README.md catalog table with Visual Coverage column (idempotent)
  const rootReadmePath = path.join(REPO_ROOT, 'README.md');
  const rootRaw = fs.readFileSync(rootReadmePath, 'utf8');
  const rootHasCrlf = rootRaw.includes('\r\n');
  const lines = rootRaw.replace(/\r\n/g, '\n').split('\n');
  let rootRowsUpdated = 0;

  const outLines = lines.map((line) => {
    if (line.startsWith('| # | 缩略图 / Preview | 项目名称 / Project |')) {
      if (line.includes('视觉展示（3D / PCB / 组装 / UI）')) return line;
      return '| # | 缩略图 / Preview | 项目名称 / Project | 类别 / Category | 难度 / Difficulty | 估算成本 / Est. Cost | 视觉展示（3D / PCB / 组装 / UI） | 项目链接 / Links |';
    }
    if (line === '|---:|:---:|---|---|:---:|---|---|') {
      return '|---:|:---:|---|---|:---:|---|---|---|';
    }
    const rowMatch = line.match(/^\|\s*#(\d+)\s*\|\s*(<img [^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|(.+)\|$/);
    if (rowMatch) {
      const slugMatch = line.match(/projects\/([a-z0-9-]+)\//);
      if (slugMatch && specsBySlug.has(slugMatch[1])) {
        const spec = specsBySlug.get(slugMatch[1]);
        const badgeCol = visualBadgeCell(spec);
        // Split existing cells cleanly
        const cells = line.split('|').slice(1, -1).map((c) => c.trim());
        if (cells.length === 7) {
          // Insert before last column (Links)
          cells.splice(6, 0, badgeCol);
          rootRowsUpdated++;
          return '| ' + cells.join(' | ') + ' |';
        } else if (cells.length === 8) {
          // Idempotent update of existing Visual Coverage column
          cells[6] = badgeCol;
          rootRowsUpdated++;
          return '| ' + cells.join(' | ') + ' |';
        }
      }
    }
    return line;
  });

  fs.writeFileSync(rootReadmePath, (rootHasCrlf ? outLines.join('\r\n') : outLines.join('\n')), 'utf8');

  // 5. Full repository Markdown image link audit
  const linkAudit = validateAllMarkdownImages();
  console.log(JSON.stringify({
    updatedReadmes,
    updatedAssemblyGuides,
    updatedFirmwarePcbGuides,
    rootRowsUpdated,
    linkAudit: {
      mdFilesChecked: linkAudit.mdFilesChecked,
      totalImgRefs: linkAudit.totalImgRefs,
      brokenCount: linkAudit.brokenCount,
      brokenSample: linkAudit.broken.slice(0, 20),
    },
  }, null, 2));

  if (linkAudit.brokenCount > 0) {
    process.exitCode = 1;
  }
}

main();
