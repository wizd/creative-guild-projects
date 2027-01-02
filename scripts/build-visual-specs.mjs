#!/usr/bin/env node
/**
 * Creative Guild Projects — Idempotent Visual Engineering Spec Builder
 *
 * Scans all 104 projects and losslessly builds/merges `projects/<slug>/engineering_spec.json`:
 *  - Preserves curated flagship fields (#65, #66, #81, #84, #91, smart-companion-hardware)
 *  - Merges Wave 1 Cycles 3D PCB renders (27 projects / 31 boards / 62 PNGs)
 *    with strict fab_ready gate (ONLY smart-companion-hardware === true -> lceda_pcb === 1)
 *  - Archives #91 HaloThermostat 6+3 assembly & Cycles scene plates + PIN_CHECK + QC_RECORD
 *  - Mines deduplicated model_gallery, assembly_gallery, software_ui, and non-Wave-1 2D/schematic PCB previews
 *  - Generates visual coverage & gap report
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const PROJECTS_DIR = path.join(REPO_ROOT, 'projects');
const WAVE1_INDEX_PATH = path.join(REPO_ROOT, 'scripts', 'data', 'wave1_pcb3d_index.json');
const WAVE2_INDEX_PATH = path.join(REPO_ROOT, 'scripts', 'data', 'wave2_pcb3d_index.json');

const sha256File = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');

function parseCsvLine(line) {
  const out = [];
  let cur = '';
  let inQ = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQ) {
      if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
      else if (ch === '"') inQ = false;
      else cur += ch;
    } else if (ch === '"') inQ = true;
    else if (ch === ',') { out.push(cur.trim()); cur = ''; }
    else cur += ch;
  }
  out.push(cur.trim());
  return out;
}

function parseCsvRecords(filePath) {
  const raw = fs.readFileSync(filePath, 'utf8').replace(/^\uFEFF/, '');
  const lines = raw.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return [];
  const headers = parseCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const cols = parseCsvLine(line);
    const rec = {};
    headers.forEach((h, i) => { rec[h] = cols[i] ?? ''; });
    return rec;
  });
}

function walkFiles(dir, maxDepth = 4, depth = 0, out = []) {
  if (!fs.existsSync(dir) || depth > maxDepth) return out;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      if (['node_modules', '.git', '__pycache__', '.next', 'build'].includes(ent.name)) continue;
      walkFiles(full, maxDepth, depth + 1, out);
    } else {
      out.push(full);
    }
  }
  return out;
}

function isSafeSvg(filePath) {
  const text = fs.readFileSync(filePath, 'utf8').replace(/^\uFEFF/, '').trimStart();
  if (!/^(?:<\?xml[\s\S]*?\?>\s*)?(?:<!--[\s\S]*?-->\s*)*<svg[\s>]/i.test(text)) return false;
  if (/<script\b|<foreignObject\b|\bon[a-z]+\s*=|javascript:|data:text\/html/i.test(text)) return false;
  return true;
}

function isValidImageAsset(filePath) {
  if (!fs.existsSync(filePath)) return false;
  const stat = fs.statSync(filePath);
  if (stat.size === 0 || stat.size > 14.5 * 1024 * 1024) return false;
  const ext = path.extname(filePath).toLowerCase();
  if (ext === '.svg') return isSafeSvg(filePath);
  return ['.png', '.jpg', '.jpeg', '.webp'].includes(ext);
}

function humanizeStem(filename) {
  const stem = path.basename(filename, path.extname(filename))
    .replace(/^phase2[-_]/i, '')
    .replace(/^\d+[-_]/, '')
    .replace(/[-_]+/g, ' ')
    .trim();
  return stem.replace(/\b[a-z]/g, (c) => c.toUpperCase());
}

// Classify a docs/images/<file> into: 'ui' | 'pcb' | 'assembly' | 'model'
function classifyDocImage(filename) {
  const lower = filename.toLowerCase();
  const base = path.basename(lower, path.extname(lower));

  // 1. PCB / schematic images inside docs/images/
  if (
    /^(?:0?\d+-)?pcb[-_]|^board[-_](?:top|bottom)|^schematic|^software-pcb-overview|pcb[-_](?:layout|alignment|assembly|preview|top|bottom)/.test(base)
  ) {
    return 'pcb';
  }

  // 2. Software UI / Web Console / Mobile App / OLED / Device Screen screenshots
  if (
    /(?:desktop|mobile|hud|dashboard|studio|configurator|oled|device-tasks|portal|panel|console|mixer|companion|cry-alert|fault-drill|alarm|autoeq|print-labels|dtc-encyclopedia|automation|lasertape-sketch|spindrive-cal|airgauge-app|screens$|web$|^web[-_]|weather_(?:zh|en)|preview_400x300)/.test(
      base,
    )
  ) {
    return 'ui';
  }

  // 3. Assembly / Exploded / Contact sheet / QA sheet / Sewing / Wiring / Plan / Mechanism
  if (
    /(?:exploded|assembly|sewing|qa_sheet|sheet|contact|mechanism|guide|plan$|wiring|enclosure_fit|fit_overlay|fit-test|insert_guide|seams|laser_cut_key|placement_|print_types|phase_guide|core_pressure|section|earth_gores|mould|variants_)/.test(
      base,
    )
  ) {
    return 'assembly';
  }

  // 4. Model / Product / Detail / Interior / Hero / Multi-angle renders
  return 'model';
}

function detectUiViewport(filename) {
  const lower = filename.toLowerCase();
  if (/mobile|390x844|phone/.test(lower)) return 'mobile';
  if (/oled|screens\.png/.test(lower)) return 'oled';
  if (/device-tasks|weather_(?:zh|en)|preview_400x300/.test(lower)) return 'hardware';
  return 'desktop';
}

function buildUiTitles(filename, viewport) {
  const lower = filename.toLowerCase();
  const nice = humanizeStem(filename);
  if (/alarm|alert|fault/.test(lower)) {
    return {
      title_zh: `告警与异常状态界面（${nice}）`,
      title_en: `Alert & Fault State UI (${nice})`,
    };
  }
  if (viewport === 'mobile') {
    return {
      title_zh: `移动端界面预览（${nice}）`,
      title_en: `Mobile Web UI (${nice})`,
    };
  }
  if (viewport === 'oled') {
    return {
      title_zh: `OLED 机身屏显界面（${nice}）`,
      title_en: `On-Device OLED Interface (${nice})`,
    };
  }
  if (viewport === 'hardware') {
    return {
      title_zh: `硬件屏显界面实测（${nice}）`,
      title_en: `Hardware Display UI (${nice})`,
    };
  }
  if (/dark/.test(lower)) {
    return {
      title_zh: `桌面端深色界面（${nice}）`,
      title_en: `Desktop Dark Console (${nice})`,
    };
  }
  if (/light/.test(lower)) {
    return {
      title_zh: `桌面端浅色界面（${nice}）`,
      title_en: `Desktop Light Console (${nice})`,
    };
  }
  return {
    title_zh: `软件与控制台界面（${nice}）`,
    title_en: `Software & Console UI (${nice})`,
  };
}

function buildAssemblyTitles(filename, idx) {
  const lower = filename.toLowerCase();
  const nice = humanizeStem(filename);
  if (/exploded/.test(lower)) {
    return { step: 0, title_zh: '总装爆炸结构图', title_en: 'Exploded Assembly View' };
  }
  if (/sewing_steps/.test(lower)) {
    return { step: idx + 1, title_zh: '分步缝制工艺图', title_en: 'Step-by-Step Sewing Guide' };
  }
  if (/assembly_guide|assembly[-_]?|phase_guide|insert_guide|guide/.test(lower)) {
    return { step: idx + 1, title_zh: `装配指引图（${nice}）`, title_en: `Assembly Guide (${nice})` };
  }
  if (/qa_sheet|contact/.test(lower)) {
    return { step: idx + 1, title_zh: `工程质检与多视图总览（${nice}）`, title_en: `Engineering QA Sheet (${nice})` };
  }
  if (/wiring/.test(lower)) {
    return { step: idx + 1, title_zh: '电气接线与布线图', title_en: 'Wiring & Harness Diagram' };
  }
  if (/mechanism|section|plan|joint|enclosure_fit|fit_overlay|fit-test|seams/.test(lower)) {
    return { step: idx + 1, title_zh: `内部机构与装配配合图（${nice}）`, title_en: `Mechanism & Fit Study (${nice})` };
  }
  if (/laser_cut|placement|pattern|print_types|variants|mould|earth_gores/.test(lower)) {
    return { step: idx + 1, title_zh: `零件排布与下料工艺图（${nice}）`, title_en: `Parts Layout & Pattern Sheet (${nice})` };
  }
  return { step: idx + 1, title_zh: `多视角与结构工程表（${nice}）`, title_en: `Multi-View Engineering Sheet (${nice})` };
}

function buildModelTitles(filename) {
  const lower = filename.toLowerCase();
  const nice = humanizeStem(filename);
  if (/^hero\./.test(lower)) return { title_zh: '整机外观主视觉渲染', title_en: 'Hero 3D Product Render', tag: '主视图' };
  if (/^thumb\./.test(lower)) return { title_zh: '3D 成品概览预览', title_en: '3D Product Overview', tag: '外观预览' };
  if (/front/.test(lower)) return { title_zh: '正面外观视图', title_en: 'Front View', tag: '正面' };
  if (/rear|back/.test(lower)) return { title_zh: '背面与接口视图', title_en: 'Rear & Port View', tag: '背面' };
  if (/inside|interior|open/.test(lower)) return { title_zh: '内部结构透视与开盖视图', title_en: 'Interior & Open Housing View', tag: '内部结构' };
  if (/folded|stowed/.test(lower)) return { title_zh: '折叠收纳形态', title_en: 'Folded / Stowed Form', tag: '收纳态' };
  if (/deployed|extended|in_use|wearing|tryon|installed|listening/.test(lower)) {
    return { title_zh: `展开与使用形态（${nice}）`, title_en: `Deployed / In-Use View (${nice})`, tag: '使用态' };
  }
  if (/detail|macro|clamp|ratchet|controls|dial|crown|base|drive|service/.test(lower)) {
    return { title_zh: `局部细节与结构特写（${nice}）`, title_en: `Detail & Close-Up (${nice})`, tag: '细节特写' };
  }
  return { title_zh: `3D 模型与成品视图（${nice}）`, title_en: `3D Model & Product View (${nice})`, tag: '3D 渲染' };
}

function detectPcbSideFromPath(relPath) {
  const lower = relPath.toLowerCase();
  if (/schem/.test(lower)) return 'schematic';
  if (/bottom/.test(lower)) return 'bottom';
  if (/top/.test(lower)) return 'top';
  return 'top';
}

function buildHalo91Spec(p91Dir, wave1BoardsFor91) {
  const pinCsvPath = path.join(p91Dir, 'docs', 'assembly', 'PIN_CHECK.csv');
  const pinRows = parseCsvRecords(pinCsvPath);
  const pinCheck = pinRows.slice(0, 400).map((r) => ({
    group: `${r.board}:${r.ref}`.slice(0, 80),
    endpoint: `${r.ref} (${r.value})`.slice(0, 120),
    pin: String(r.pad || '-').slice(0, 60),
    signal: String(r.net || 'NC').slice(0, 120),
    note_zh: [r.firmware_intent ? `固件:${r.firmware_intent}` : '', r.status || '', r.review || '']
      .filter(Boolean)
      .join(' · ')
      .slice(0, 500),
    note_en: [r.firmware_intent ? `FW:${r.firmware_intent}` : '', r.status || '', r.symbol_vs_net || '']
      .filter(Boolean)
      .join(' · ')
      .slice(0, 500),
  }));

  const qcGates = [
    {
      gate: 'H0',
      title_zh: '文件签核（HOLD · 禁止投板/上电）',
      title_en: 'Pre-Fab Design Sign-off (HOLD — Do Not Fabricate/Power)',
      criteria_zh: '修复前板 5 对 + 背板 2 对同层异网走线交叉；核实 J2 18P/9P 焊盘与背板 J_HVAC/墙装孔净空；重建完整器件封装并通过官方 KiCad ERC/DRC 与安全隔离签核。',
      criteria_en: 'Fix 5 front + 2 backplate same-layer cross-net intersections; resolve J2 18P/9P pad mismatch & backplate J_HVAC/mounting conflict; pass native KiCad ERC/DRC & safety isolation sign-off.',
      status: 'bench_pending',
    },
    {
      gate: 'H1',
      title_zh: '结构合缝与旋钮阻尼',
      title_en: 'Mechanical Fit & Rotary Dial Feel',
      criteria_zh: '断电核对轴向 0.10 mm、径向 0.30/0.45 mm 间隙、36 道通风槽畅通、连续旋转阻尼扭矩与磁吸拉脱力。',
      criteria_en: 'Unpowered dry-fit check of 0.10 mm axial & 0.30/0.45 mm radial clearances, 36 ventilation slots, smooth rotary torque, and magnetic retention.',
      status: 'bench_pending',
    },
    {
      gate: 'H2',
      title_zh: '限流上电与背光电源轨',
      title_en: 'Current-Limited Power-Up & Backlight Rail',
      criteria_zh: 'H0/H1 放行后限流台架核验 +5V_SELV/+3V3 电源轨、静态电流、背光 PWM 与反向/USB 防回灌保护。',
      criteria_en: 'After H0/H1 sign-off, verify +5V_SELV/+3V3 rails under current limit, quiescent draw, backlight PWM, and reverse/USB backfeed protection.',
      status: 'bench_pending',
    },
    {
      gate: 'H3',
      title_zh: '2.1" 圆屏与双霍尔编码器',
      title_en: '2.1" Round IPS & Dual-Hall Rotary Encoder',
      criteria_zh: '核验 480×480 显示、96 极磁环双向旋转与回差、A/B 相序、192 计数/圈与 0.5°C 设定步进。',
      criteria_en: 'Verify 480×480 IPS output, 96-pole magnetic ring quadrature A/B phase, 192 counts/rev, and 0.5°C UI setpoint steps.',
      status: 'bench_pending',
    },
    {
      gate: 'H4',
      title_zh: '温湿度热隔离校准',
      title_en: 'Thermal Isolation & Temp/RH Calibration',
      criteria_zh: '探头与基准温湿度计并置，测量背光与 Wi-Fi 稳态负载下热漂与校准偏差。',
      criteria_en: 'Co-locate with calibrated reference sensor and measure thermal drift under steady backlight and Wi-Fi load.',
      status: 'bench_pending',
    },
    {
      gate: 'H5',
      title_zh: 'Wi-Fi / MQTT / Home Assistant 联调',
      title_en: 'Wi-Fi / MQTT / Home Assistant Integration',
      criteria_zh: '核验断网自动重连、MQTT Discovery 自动发现、状态回读与双向控温指令闭环。',
      criteria_en: 'Verify Wi-Fi auto-reconnect, MQTT Discovery entity creation, state feedback, and bidirectional climate commands.',
      status: 'bench_pending',
    },
    {
      gate: 'H6',
      title_zh: 'HVAC 负载互锁与温升测试',
      title_en: 'HVAC Interlock, Failsafe & Thermal Soak',
      criteria_zh: '经隔离模拟负载验证四路继电器输出、W/Y 互锁、300 s 防短循环压缩机保护与 3 s 失联自动关断。',
      criteria_en: 'Verify 4-channel relay outputs on isolated dummy load, W/Y interlock, 300 s anti-short-cycle guard, and 3 s loss-of-comm failsafe.',
      status: 'bench_pending',
    },
  ];

  const pcbImages = [];
  for (const b of wave1BoardsFor91) {
    const isFront = b.board_id.includes('front');
    const boardLabelZh = isFront ? '前板 Front (Ø72mm · 4层)' : '背板 Backplate (Ø70mm · 2层)';
    const boardLabelEn = isFront ? 'Front Board (Ø72mm · 4L)' : 'Backplate Board (Ø70mm · 2L)';
    pcbImages.push(
      {
        url: b.renders.top,
        side: '3d_top',
        title_zh: `${boardLabelZh} 3D PCBA 正面预览（HOLD 原型）`,
        title_en: `${boardLabelEn} 3D PCBA Top Preview (HOLD Prototype)`,
        caption_zh: `Blender Cycles 1920×1200 3D 渲染（${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm，${b.layers} 层，正面 ${b.components_top} 件 / 背面 ${b.components_bottom} 件）。硬件 H0 处于 HOLD（存在同层异网交叉），仅作外观与布局评审，严禁直接投板。`,
        caption_en: `Blender Cycles 1920×1200 3D render (${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm, ${b.layers}L, ${b.components_top} top / ${b.components_bottom} bottom parts). Hardware H0 is on HOLD (same-layer net crossings) — visual review only, DO NOT fabricate.`,
      },
      {
        url: b.renders.bottom,
        side: '3d_bottom',
        title_zh: `${boardLabelZh} 3D PCBA 背面预览（HOLD 原型）`,
        title_en: `${boardLabelEn} 3D PCBA Bottom Preview (HOLD Prototype)`,
        caption_zh: `Cycles 3D 背面视图（${b.board_id}），展示焊盘、安装孔与背面元件；投板前必须修复同层走线交叉、J2 屏座焊盘与背板墙装净空并完成原生 ERC/DRC。`,
        caption_en: `Cycles 3D bottom view (${b.board_id}) showing pads, vias, and underside placement. Fix cross-net tracks, J2 display header footprint, and backplate clearance before fabrication.`,
      },
    );
  }

  return {
    slug: 'open-smart-dial-thermostat-hub',
    scene_previews: [
      {
        url: 'docs/scenes/scene_01_modern_living_wall.png',
        title_zh: '现代客厅墙面实装场景（Cycles 日间写实渲染）',
        title_en: 'Modern Living Room Wall Scene (Cycles Daylight Render)',
        caption_zh: '香槟金阳极氧化 144 齿直纹旋钮与 2.1" 圆形 IPS 屏安装于暖灰客厅墙面，展现侧窗自然光下的金属拉丝质感与磁吸挂墙贴合效果（数字外观预览，硬件 H0 维持 HOLD）。',
        caption_en: 'Champagne-anodized 144-flute rotary bezel and 2.1" round IPS mounted on a warm living-room wall in natural daylight (digital visual preview; hardware H0 remains on HOLD).',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_02_closeup_dial_ui.png',
        title_zh: '35° 旋钮与圆屏界面微距特写',
        title_en: '35° Fluted Bezel & Round Dial UI Close-Up',
        caption_zh: '微距展现 CNC 144 道直纹滚花、倒角高光、黑曜石面板与暖色供暖 UI 光学贴合层次（界面为示例设计图）。',
        caption_en: 'Macro close-up highlighting 144-flute knurling, diamond-cut chamfers, obsidian fascia, and warm heating UI optical bonding (illustrative UI preview).',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_03_smart_home_workbench.png',
        title_zh: '开源智能家居工作台与双板对照场景',
        title_en: 'Open-Source Smart Home Workbench & PCB Reference Scene',
        caption_zh: '整机、一期磁吸壁挂底座、二期 Ø72mm 前板示意与 Home Assistant 温控卡片同框展示（未上电状态，仅供工程对照与外观评审）。',
        caption_en: 'Assembled thermostat, magnetic wall dock, Ø72mm front PCB reference, and Home Assistant climate card on an unpowered workbench for engineering review.',
        resolution: '2400×1350',
      },
    ],
    pcb: {
      eda_tool: 'KiCad 8 · P2 Rev B (H0 HOLD · 禁止投板/上电)',
      fab_ready: false,
      revision: 'P2 Rev B (H0 HOLD)',
      board_size_mm: '前板 Ø72 mm (4L) + 背板 Ø70 mm (2L)',
      layers: 4,
      thickness_mm: '1.6 mm',
      copper_oz: '1 oz',
      surface_finish: 'ENIG（待修版后签核）',
      summary_zh: '【硬件 H0 HOLD · 严禁直接制板、上电或接入暖通负载】本页包含前板（Ø72 mm 4 层）与背板（Ø70 mm 2 层）双板 3D PCBA 渲染图与 218 焊盘逐针核查表，仅供外观评审、无源结构试配与工程对照。静态审计检出硬阻断项：① 同层异网走线严格交叉共 7 对（前板 F.Cu 5 对：`+5V_SELV`/`I2C_SCL`、`+5V_SELV`/`I2C_SDA`、`BUS_A`/`BUS_B` 及两处 `I2C_SDA`/`I2C_SCL`；背板 F.Cu 2 对：`HVAC_R_FUSED`/`HVAC_W`、`BUS_A`/`BUS_B`）；② 屏座 J2 标称 18P 0.5mm 实际仅 9 焊盘（1.0mm 间距），U1/U3 为精简焊盘封装；③ 背板 J_HVAC 端子（y −28.6 至 −19.4）与一期中心开窗错位且未开墙装孔；④ 24VAC Class 2 隔离与防反灌尚未签核。须完成改板并通过官方 KiCad ERC/DRC 与安全复检后方可投产。',
      summary_en: '[HARD HOLD (H0) — DO NOT FABRICATE, POWER ON, OR WIRE TO HVAC LOAD] Includes dual-board 3D PCBA renders (Ø72 mm 4L front + Ø70 mm 2L backplate) and a 218-pad pin check table for unpowered dry-fit and review only. Static audit flagged: (1) 7 strict same-layer cross-net copper intersections (5 on front F.Cu, 2 on backplate F.Cu); (2) J2 display connector nominal 18P 0.5mm vs 9 actual pads (1.0mm pitch) and simplified U1/U3 footprints; (3) backplate J_HVAC offset vs dock window and missing wall-mount holes; (4) Class 2 24VAC isolation & reverse protection unverified. Full layout revision and native KiCad ERC/DRC sign-off required before fabrication.',
      metrics: [
        { label_zh: '同层异网走线严格交叉', label_en: 'Same-Layer Cross-Net Intersections', value: '前板 5 对 + 背板 2 对 (共 7 对)', target: '0 对（原生 DRC 签核）', status: 'hold' },
        { label_zh: '屏座 J2 与主控封装完整性', label_en: 'J2 Display & MCU Footprint Audit', value: 'J2 仅 9 盘 · U1 20 盘 / U3 9 盘', target: '补全原厂完整封装与网表', status: 'hold' },
        { label_zh: '背板 J_HVAC 与底座开窗对齐', label_en: 'Backplate J_HVAC vs Dock Window', value: 'y −28.6..-19.4 与中心窗错位', target: '联合改板并开墙装孔', status: 'hold' },
        { label_zh: '24VAC 隔离与防反灌安全签核', label_en: '24VAC Isolation & Backfeed Safety', value: '待隔离与爬电复核', target: 'Class 2 安全签核', status: 'hold' },
        { label_zh: '符号引脚与物理焊盘网络一致性', label_en: 'Symbol Pin vs Pad Net Consistency', value: '218 / 218 一致', target: '218 / 218', status: 'pass' },
        { label_zh: '一期 50 件 STL 网格几何质检', label_en: 'Phase-1 50-Part STL Geometry QA', value: '143,568 面 · 0 悬空 / 0 开放边', target: '0 几何错误', status: 'pass' },
      ],
      images: pcbImages,
    },
    assembly_gallery: [
      {
        step: 0,
        url: 'docs/assembly/assembly_00_exploded_master.png',
        title_zh: '00 总装爆炸图与八层结构分解（HOLD 设计评审）',
        title_en: '00 Master Exploded View & 8-Layer Breakdown (HOLD)',
        caption_zh: '整机 86×86×28 mm 八层轴向分解与九处关键机械接口索引，标注一期香槟金 144 齿旋钮与二期 31 项基础 BOM 估算 ¥866.40（不含改板/工装/运费）。',
        caption_en: '8-layer axial exploded breakdown of the 86×86×28 mm assembly with 9 key interface callouts and Phase-2 baseline BOM reference (¥866.40 excl. PCB spin/tooling).',
        resolution: '2400×1350',
      },
      {
        step: 1,
        url: 'docs/assembly/assembly_step_01_bezel_dial_display.png',
        title_zh: '01 前框、144 齿旋钮、止推片与 2.1" 圆屏装入',
        title_en: '01 Fascia, 144-Flute Bezel, Thrust Washers & 2.1" Round IPS',
        caption_zh: '展示光学盖板、红外滤光窗口、前后低摩擦止推片与 360° 连续滑动轴套结构，核对圆屏排线出线方向与轴向 0.10 mm 止挡间隙。',
        caption_en: 'Shows cover glass, IR pass window, front/rear low-friction thrust washers, 360° continuous sliding journal, and display FPC orientation.',
        resolution: '2400×1350',
      },
      {
        step: 2,
        url: 'docs/assembly/assembly_step_02_pcb_encoder_sensor.png',
        title_zh: '02 主控前板、96 极磁环双霍尔与热隔离传感仓',
        title_en: '02 Front PCB, 96-Pole Dual-Hall Encoder & Thermal Fence Sensor Island',
        caption_zh: '对照一期载盘、双霍尔读头（0.50 mm 面隙）、热隔离围栏 B06 与温湿度探头孤岛 B07，标出二期 U6 与 B07 坐标偏差待修项。',
        caption_en: 'Compares carrier tray, dual-Hall encoder (0.50 mm air gap), thermal fence B06, and RH/Temp sensor island B07, flagging Phase-2 U6 offset for revision.',
        resolution: '2400×1350',
      },
      {
        step: 3,
        url: 'docs/assembly/assembly_step_03_backplate_wiring.png',
        title_zh: '03 背板四针磁吸接口、六位 HVAC 端子与供电警示（HOLD）',
        title_en: '03 Backplate 4-Pin Pogo Interface, 6-Way HVAC Terminal & Safety Warning (HOLD)',
        caption_zh: '标注四针弹簧针（GND / +5V_SELV / BUS_A / BUS_B）与暖通端子分区，给出背板错位正投影对照及严禁市电/24VAC 直入四针警示。',
        caption_en: 'Details 4-pin dock pogo assignment (GND/+5V_SELV/BUS_A/BUS_B), 6-way HVAC terminal layout, orthographic offset audit, and high-voltage safety warnings.',
        resolution: '2400×1350',
      },
      {
        step: 4,
        url: 'docs/assembly/assembly_step_04_snap_closure_mount.png',
        title_zh: '04 合壳紧固、非对称导销防呆与磁吸上墙',
        title_en: '04 Enclosure Closure, Asymmetric Index Pins & Magnetic Wall Mount',
        caption_zh: '演示两孔交替收紧、非对称防呆导销 A20/A21、四枚 N52 磁铁吸附上墙与 86 盒/美标面板选件安装关系。',
        caption_en: 'Illustrates alternating 2-screw closure, asymmetric indexing pins A20/A21, quad N52 magnetic wall docking, and 86-box/US trim plate options.',
        resolution: '2400×1350',
      },
      {
        step: 5,
        url: 'docs/assembly/assembly_step_05_qc_sheet.png',
        title_zh: '05 三视图外形尺寸核对与 H0–H6 质检停检门禁表',
        title_en: '05 Orthographic Dimensions & H0–H6 QC Hold-Point Sheet',
        caption_zh: '汇总正视/俯视/右视包络尺寸（86×86×28 mm）及 H0（HOLD）至 H6 完整台架与暖通负载放行条件。',
        caption_en: 'Summarizes front/top/right orthographic envelope (86×86×28 mm) and complete H0 (HOLD) through H6 bench and HVAC release criteria.',
        resolution: '2400×1350',
      },
    ],
    pin_check: pinCheck,
    qc_gates: qcGates,
    phase_files: [
      { phase: 'manufacturing', name: 'HaloThermostat_Assembly_Plates.pdf (6页无损分步装配图册)', url: 'docs/assembly/Assembly_Plates.pdf' },
      { phase: 'manufacturing', name: 'HaloThermostat_BOM_P2.csv (二期33行复核BOM)', url: 'docs/assembly/BOM_P2.csv' },
      { phase: 'manufacturing', name: 'HaloThermostat_PIN_CHECK.csv (双板218焊盘逐针核对表)', url: 'docs/assembly/PIN_CHECK.csv' },
      { phase: 'product', name: 'HaloThermostat_QC_RECORD.csv (H0-H6停检与实测记录表)', url: 'docs/assembly/QC_RECORD.csv' },
    ],
  };
}

function buildAeroCool95Spec(p95Dir) {
  const bomCsvPath = path.join(p95Dir, 'docs', 'assembly', 'BOM_P2.csv');
  const bomRows = parseCsvRecords(bomCsvPath);
  const EN_NAMES = {
    P01: 'Main Frame Yoke',
    P02: 'Left Ratchet Rack',
    P03: 'Right Ratchet Rack',
    P04: 'Left Support Stay',
    P05: 'Right Support Stay',
    P06: 'Left Front Stop Lip',
    P07: 'Right Front Stop Lip',
    P08: 'Front-Left Magnet Key',
    P09: 'Front-Right Magnet Key',
    P10: 'Rear-Left Magnet Key',
    P11: 'Rear-Right Magnet Key',
    P12: 'Fan Plenum Grille',
    P13: 'Front Filter Guide Rail',
    P14: 'Rear Filter Guide Rail',
    P15: 'Swing Phone Wing',
    P16: 'Magnetic Phone Leaf',
    P17: 'Phone Leaf Prop',
    B01: 'Dry PETG Filament 1.75mm',
    B02: '6061-T6 Aluminum Flat Bar 3x12x135mm',
    B03: 'M5x45 Socket Button Pivot Bolts',
    B04: 'M5 Nylon Lock Nuts',
    B05: 'Front Pivot Friction Washers 5.2x10x0.5mm',
    B06: 'Rear Pivot Spacers 5.3x8x13mm',
    B07: 'Hardened Steel Dowel Pins 3x20mm',
    B08: 'M4x18 Countersunk Wing Pivot Screw',
    B09: 'M4 Nylon Lock Nut',
    B10: 'Nylon Wing Pivot Washer 4.4x10x0.6mm',
    B11: '8015 5V DC Quiet Brushless Fans <=0.18A',
    B12: 'Low-Profile Self-Tapping Fan Screws 4.5x10',
    B13: 'Silicone Fan Vibration Washers 8x4.4x0.7mm',
    B14: 'N42+ Neodymium Magnets 8x2mm Axial',
    B15: 'Washable Nylon Dust Filter Mesh 177x87.4x1mm',
    B16: 'Silicone Anti-Slip Pad Kit (2.5/1.5/1.0mm)',
    B17: 'Thin Magnetic Phone Ring Kit OD50 ID40',
    B18: 'Flexible Polyester Fabric Hinge Tape 0.2mm',
    B19: 'Two-Part Structural Adhesive (PETG/Metal)',
    B20: 'USB-A 5V Switched Parallel Splitter Cable',
    B21: '5V USB 0.75A Electronic Current Limiter',
    B22: 'Heat-Shrink, Cable Clips, Cloth Tape & Strap',
    B23: 'Isolated Regulated 5V 1A USB-A Power Adapter',
  };
  const unitMap = { '件': 'pcs', '根': 'pcs', '枚': 'pcs', '片': 'pcs', '个': 'pcs', '只': 'pcs', '组': 'set', '套': 'set', '份': 'pack', 'kg': 'kg' };
  const bom = [];
  for (const r of bomRows) {
    const id = (r.id || '').trim();
    if (!/^[PB]\d+$/i.test(id)) continue;
    const isPrinted = /^P/i.test(id);
    const qty = Number(r.qty) || 1;
    const unitPrice = isPrinted ? 0 : (Number(r.unit_price_cny) || 0);
    const itemZh = (r.item || '').trim();
    const specText = (r.spec || '').trim();
    const cadNode = (r.cad_node || '').trim();
    const plate = (r.plate || '').trim();
    const solidG = (r.solid_g_ref || '').trim();
    const enBase = EN_NAMES[id] || itemZh;
    const nameZh = isPrinted
      ? `${id} ${itemZh} [打印·盘${plate}·约${solidG}g实心参考，耗材计入B01]`.slice(0, 118)
      : `${id} ${itemZh}${specText ? ` (${specText.slice(0, 56)})` : ''}`.slice(0, 118);
    const nameEn = isPrinted
      ? `${id} ${enBase} [${cadNode}, Plate ${plate}, PETG ~${solidG}g solid ref, filament in B01]`.slice(0, 118)
      : `${id} ${enBase}`.slice(0, 118);
    bom.push({
      name_zh: nameZh,
      name_en: nameEn,
      qty,
      unit: (unitMap[(r.unit || '').trim()] || (r.unit || 'pcs')).slice(0, 20),
      unit_price: Number(unitPrice.toFixed(2)),
    });
  }

  const qcGates = [
    {
      gate: 'H0',
      title_zh: '打印与试配（HOLD · 待实物试制）',
      title_en: 'Print & Dry-Fit Verification (HOLD — Bench Pending)',
      criteria_zh: '【HOLD / 待测】核对 17 个打印件、M5 孔 Ø5.6、M4 孔 Ø4.6、首层与翘曲；六档两销同步落槽到底、无跳齿或白化，记录尺寸偏差、干涉与左右落销位置。',
      criteria_en: '[HOLD / BENCH PENDING] Verify all 17 printed parts, M5 Ø5.6 / M4 Ø4.6 bores, first-layer adhesion, and warpage; confirm both steel pins seat simultaneously across all 6 ratchet stops with zero skipping.',
      status: 'bench_pending',
    },
    {
      gate: 'H1',
      title_zh: '收纳与锁止（折厚 ≤26 mm · HOLD）',
      title_en: 'Stowed Thickness <=26 mm & Latch Retention (HOLD)',
      criteria_zh: '【HOLD / 待测】断电去线，含指定贴垫和五金实测折叠厚度 ≤26 mm（名义 25.5 mm，距上限仅余 0.5 mm）；空载开合循环检验挡爪和手机侧翼不自行转动、无松动翘脚或夹线。',
      criteria_en: '[HOLD / BENCH PENDING] Unpowered with specified pads and hardware, verify stowed thickness <=26 mm (nominal 25.5 mm, 0.5 mm margin); confirm stops and phone wing stay locked with zero cable pinching.',
      status: 'bench_pending',
    },
    {
      gate: 'H2',
      title_zh: '分级静载（5 kg 为待验证目标 · HOLD）',
      title_en: 'Stepped Static Load (5 kg Pending Target — HOLD)',
      criteria_zh: '【HOLD / 待测】5 kg 为待验证目标，严禁直接放真机试载！在限位台与替代载荷下优先测 15° 与 35°，逐档 1 / 3 / 5 kg 各 10 min，5 kg 续测 1 h 与 24 h；新增下沉建议 ≤0.5 mm 且无滑脱、爬齿或残余变形。',
      criteria_en: '[HOLD / BENCH PENDING] 5 kg is an unverified test target — never test with real laptops. Test 15 deg and 35 deg on a guarded jig with dummy weights at 1 / 3 / 5 kg (10 min each) plus 1 h and 24 h at 5 kg; target creep <=0.5 mm with zero slip.',
      status: 'bench_pending',
    },
    {
      gate: 'H3',
      title_zh: '磁吸与防脱（风盒 4 对磁座 + 55° 手机背板 · HOLD）',
      title_en: 'Magnetic Retention & Drop-Safety (HOLD)',
      criteria_zh: '【HOLD / 待测】胶固后核验 4 对 Ø8×2 磁铁极性与互吸，风盒断电倒置轻晃不脱落；手机背板带轻量替身检查磁吸保持、位移及笔记本合盖霍尔传感器是否误触。',
      criteria_en: '[HOLD / BENCH PENDING] Verify polarity and retention of all 4 Ø8x2 magnet pairs (cassette stays seated inverted when shaken gently); verify phone leaf retention with dummy phone and check laptop lid Hall-sensor clearance.',
      status: 'bench_pending',
    },
    {
      gate: 'H4',
      title_zh: '低压电气安全（5V/1A 隔离 + 0.75A 限流 · HOLD）',
      title_en: 'Low-Voltage Electrical Safety (5V/1A + 0.75A Limit — HOLD)',
      criteria_zh: '【HOLD / 待测】仅使用合规隔离 5V / 1A 电源，验证极性、启动峰值、0.75 A 电子限流与短路保护及风扇堵转自保护；每扇额定 ≤0.18 A（合计 ≤0.36 A / ~1.8 W），严禁接 12 V 或快充升压，异常立即断电。',
      criteria_en: '[HOLD / BENCH PENDING] Use an isolated 5V/1A USB supply only; verify polarity, startup surge, 0.75 A electronic current limiting/short protection, and fan stall protection (<=0.18 A per fan). Never connect 12V or fast-charge boost.',
      status: 'bench_pending',
    },
    {
      gate: 'H5',
      title_zh: '散热与噪声对照（25° 工况 · HOLD）',
      title_en: 'Thermal Delta & Acoustic Test (25 deg — HOLD)',
      criteria_zh: '【HOLD / 待测】在 25° 第三档固定同一负载、室温与测距，开关双扇各持续 20 min；排除机底排风逆流、共振与堵转，记录进风温、CPU 稳态温差、功率与背景/运行 dBA。',
      criteria_en: '[HOLD / BENCH PENDING] At 25 deg (slot 3) under identical load, ambient temp, and mic distance, log 20 min fans-off vs 20 min fans-on; rule out reverse exhaust conflict, resonance, or stall and record CPU delta and dBA.',
      status: 'bench_pending',
    },
  ];

  return {
    slug: 'active-fan-laptop-cooling-riser',
    scene_previews: [
      {
        url: 'docs/scenes/scene_01_creator_desk_setup.png',
        title_zh: '创作者桌面 25° 展开实景（双风扇散热架 + 55° 磁吸手机侧翼）',
        title_en: 'Creator Desk 25-Deg Deployed Scene (Dual-Fan Stand + 55-Deg Phone Wing)',
        caption_zh: 'AeroCool Stand 第三档 25° 展开配 14 英寸笔记本与横向 55° 磁吸手机侧翼的 Cycles 写实数字渲染；H0–H5 全线维持 HOLD（未实物打样/5 kg 为待验证目标）。',
        caption_en: 'Cycles studio render of AeroCool Stand deployed at 25 deg (slot 3) with a 14-inch laptop and 55-deg magnetic phone wing. Digital render only; H0–H5 remain HOLD (5 kg pending target).',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_02_macro_hinge_airflow.png',
        title_zh: '进风侧微距特写（双 8015 风扇、外置锯齿座与橙色挡爪）',
        title_en: 'Intake-Side Macro View (Dual 8015 Fans, Ratchet Rack & Front Stop)',
        caption_zh: '微距呈现格栅风盒双 8015 向上进风通道、6061-T6 铝条补强槽、锯齿六档铰链与双孔前挡爪细节（所有使用画面均为数字渲染）。',
        caption_en: 'Macro close-up detailing the dual 8015 upward-intake fan plenum, aluminum reinforcement rails, 6-step ratchet hinge, and dual-height front lip stop.',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_03_maker_bench_flatlay.png',
        title_zh: '创客工作台 17 打印件散件与 0° 折叠收纳对照俯拍',
        title_en: 'Maker Workbench Flat-Lay (17 Printed Parts vs 0-Deg Stowed Form)',
        caption_zh: '工作台并列展示 P01–P17 全部 17 个 PETG 打印件、双 8015 风扇、6061-T6 铝扁条、五金件、0° 收纳整机与卡尺对照（采购量以单台 BOM_P2.csv 为准）。',
        caption_en: 'Overhead bench flat-lay comparing all 17 PETG printed parts (P01–P17), dual 8015 fans, aluminum bars, fasteners, and the 0-deg folded unit (single-unit quantities per BOM_P2.csv).',
        resolution: '2400×1350',
      },
    ],
    assembly_gallery: [
      {
        step: 0,
        url: 'docs/assembly/assembly_00_exploded_master.png',
        title_zh: '00 总成分解与物料索引（17 打印件 + 23 采购件 ¥148.40 · HOLD）',
        title_en: '00 Master Exploded View & BOM Index (17 Printed + 23 Hardware, ¥148.40)',
        caption_zh: '呈现 P01–P17 全部 17 个 PETG 打印件（四盘 3MF）与 B01–B23 共 23 项外购件估算 ¥148.40（含双 8015 风扇、PETG 耗材与 5V/1A 隔离电源），H0–H5 全线 HOLD。',
        caption_en: 'Master exploded view indexing all 17 PETG printed parts (P01–P17, 4-plate 3MF) and 23 purchased items (B01–B23, est. ¥148.40 incl. dual 8015 fans, PETG, and 5V/1A isolated supply).',
        resolution: '2400×1350',
      },
      {
        step: 1,
        url: 'docs/assembly/assembly_step_01_frame_hinges.png',
        title_zh: '01 主框铝条补强、前后 M5 转轴、双孔挡爪与 Ø3×20 落销',
        title_en: '01 Frame Aluminum Reinforcement, M5 Pivots, Dual-Height Stops & Pins',
        caption_zh: '详解两根 6061-T6 3×12×135 mm 铝条立放胶固、前轴（M5×45 + 挡爪 + 双 0.5 mm 摩擦垫 + 主臂 + 齿座 + 锁母）与后轴 Ø3×20 钢销 9.5 mm 咬入齿槽次序。',
        caption_en: 'Details vertical bonding of two 6061-T6 3x12x135 mm aluminum bars, front M5 pivot stack with dual-height stops and friction washers, and rear Ø3x20 steel pin 9.5 mm tooth engagement.',
        resolution: '2400×1350',
      },
      {
        step: 2,
        url: 'docs/assembly/assembly_step_02_dual_fans_filters.png',
        title_zh: '02 双 8015 风扇减振安装、四角磁座与前后抽洗滤轨',
        title_en: '02 Dual 8015 Fan Mounting, Quad Magnet Keys & Washable Slide Filter',
        caption_zh: '说明 P08–P11 四角磁座与 8 枚 Ø8×2 N42+ 磁铁对吸装配、双 8015 风扇加 0.7 mm 硅胶垫圈向上送风及 177×87.4×1 mm 可洗滤片侧向抽装（螺钉头至托面余 0.65 mm）。',
        caption_en: 'Covers P08–P11 magnet keys with 8x Ø8x2 N42+ magnets, upward-blowing dual 8015 fans on 0.7 mm silicone washers, and lateral slide-out 177x87.4x1 mm dust filter.',
        resolution: '2400×1350',
      },
      {
        step: 3,
        url: 'docs/assembly/assembly_step_03_cable_routing_power.png',
        title_zh: '03 底部走线、硅胶脚垫与 5V/1A 隔离限流供电拓扑',
        title_en: '03 Underside Cable Routing, Silicone Pads & 5V/1A Protected Power',
        caption_zh: '展示双扇出线经 4.2 mm 中央槽与 7.0 mm 前滤轨缺口走线、前后脚垫及侧翼 Ø52 贴垫位置，以及 5V/1A 隔离电源 → 开关 → 0.75 A 电子限流 → 双扇并联（禁接 12V/快充）。',
        caption_en: 'Maps dual fan lead routing through the 4.2 mm channel and 7.0 mm front notch, anti-slip pad placement, and isolated 5V/1A -> switch -> 0.75 A current-limited parallel power topology.',
        resolution: '2400×1350',
      },
      {
        step: 4,
        url: 'docs/assembly/assembly_step_04_folding_ergonomics.png',
        title_zh: '04 0° 折叠收纳、15°–35° 六档展开与 55° 磁吸手机侧翼',
        title_en: '04 0-Deg Folding Sequence, 15–35 Deg 6-Angle Ergonomics & Phone Wing',
        caption_zh: '对照 0° 收纳（274×231×25.5 mm，断电禁开扇）与第三档 25° 展开（448.49×218.12×103.07 mm），给出六档落销 Y 坐标、空载调档顺序与 55° 手机侧翼布铰装配。',
        caption_en: 'Compares 0-deg stowed form (274x231x25.5 mm, power off) and 25-deg slot-3 deployed form (448.49x218.12x103.07 mm) with 6-angle pin Y positions and 55-deg cloth-hinged phone wing.',
        resolution: '2400×1350',
      },
      {
        step: 5,
        url: 'docs/assembly/assembly_step_05_dimensions_qc_sheet.png',
        title_zh: '05 外包络三视图与 H0–H5 试制停检门禁（5 kg 待验证目标）',
        title_en: '05 Orthographic Envelope & H0–H5 Trial QC Gates (5 kg Pending Target)',
        caption_zh: '汇总 25° 展翼（448.49×218.12×103.07 mm）与 0° 收纳（274×231×25.5 mm，距 26 mm 上限余 0.5 mm）三视图及 H0–H5 六项试制记录门禁（全部 HOLD，5 kg 为待验证目标）。',
        caption_en: 'Summarizes 25-deg deployed (448.49x218.12x103.07 mm) and 0-deg stowed (274x231x25.5 mm, 0.5 mm margin) orthographic views plus all 6 H0–H5 QC hold points (all HOLD; 5 kg target).',
        resolution: '2400×1350',
      },
    ],
    qc_gates: qcGates,
    bom,
    phase_files: [
      { phase: 'design', name: 'AeroCool_95_Overview.jpg (九图总览 3000×1884)', url: 'docs/assembly/Overview.jpg' },
      { phase: 'prototype', name: 'AeroCool_95_BOM_P2.csv (17打印件+23采购件 · ¥148.40)', url: 'docs/assembly/BOM_P2.csv' },
      { phase: 'manufacturing', name: 'AeroCool_95_Assembly_Plates.pdf (6页300ppi无损装配图册)', url: 'docs/assembly/Assembly_Plates.pdf' },
      { phase: 'manufacturing', name: 'AeroCool_95_QC_RECORD.csv (H0-H5六项停检记录表)', url: 'docs/assembly/QC_RECORD.csv' },
      { phase: 'product', name: 'AeroCool_95_ASSEMBLY_GUIDE.md (中文试制与装配指南)', url: 'docs/assembly/ASSEMBLY_GUIDE.md' },
      { phase: 'product', name: 'FONT_LICENSES.txt (Noto Sans CJK / Liberation 字体许可 · GitHub)', url: 'https://github.com/wizd/creative-guild-projects/blob/main/projects/active-fan-laptop-cooling-riser/docs/assembly/FONT_LICENSES.txt' },
    ],
  };
}

function buildFollowFocus107Spec(p107Dir) {
  const bomCsvPath = path.join(p107Dir, 'docs', 'assembly', 'BOM_P2.csv');
  const bomRows = parseCsvRecords(bomCsvPath);
  const bom = [];
  for (const r of bomRows) {
    const lineId = (r.line_id || '').trim();
    if (!/^B\d+$/i.test(lineId)) continue;
    const qty = Number(r.qty) || 1;
    const unitPrice = Number(r.unit_price_cny) || 0;
    const itemName = (r.item || '').trim();
    const specText = (r.spec || '').trim();
    const partTarget = (r['对应部位或文件'] || '').trim();
    const nameZh = `${lineId} ${itemName}${specText ? ` (${specText.slice(0, 52)})` : ''}`.slice(0, 118);
    const nameEn = `${lineId} ${itemName}${partTarget ? ` [${partTarget}]` : ''}${specText ? ` (${specText.slice(0, 42)})` : ''}`.slice(0, 118);
    bom.push({
      name_zh: nameZh,
      name_en: nameEn,
      qty,
      unit: (r.unit || 'pcs').slice(0, 20),
      unit_price: Number(unitPrice.toFixed(2)),
    });
  }

  const qcGates = [
    {
      gate: 'H0',
      title_zh: '几何与切片复核（HOLD · 待实物试制）',
      title_en: 'Geometry & Slicer Pre-Check (HOLD — Bench Pending)',
      criteria_zh: '【HOLD / 待测】核对 22 个打印件、6 盘 3MF 布局和金属 D 轴加工图，逐层检查齿尖、孔壁、沉孔及桥接；记录切片软件版本、喷嘴、层高、关键层截图及修正量。',
      criteria_en: '[HOLD / BENCH PENDING] Verify all 22 printed parts, 6-plate 3MF layout, and machined metal D-shaft drawing; inspect gear tips, bores, counterbores, and bridges layer-by-layer.',
      status: 'bench_pending',
    },
    {
      gate: 'H1-A',
      title_zh: '行星齿轮试配（0.068 mm 理想最小齿隙）',
      title_en: 'Planetary Gearbox Dry-Fit (0.068 mm Ideal Backlash Floor)',
      criteria_zh: '【HOLD / 待测】先试打并试装 20T 太阳轮、一颗 20T 行星轮与 60T 内齿圈，再组四行星（理想连续齿隙下界约 0.068 mm、行星销名义径向余量 0.065 mm）。记录全周卡点、销径/孔径、偏摆与输出盘端隙，严禁大力磨合。',
      criteria_en: '[HOLD / BENCH PENDING] Test-print and fit 20T sun, single 20T planet, and 60T internal ring before assembling all 4 planets (0.068 mm ideal mesh floor, 0.065 mm pin radial margin). Record binding spots, bores, runout, and axial play.',
      status: 'bench_pending',
    },
    {
      gate: 'H1-B',
      title_zh: '双 608 轴承与不锈钢 D 轴同心度',
      title_en: 'Dual 608 Bearings & Stainless D-Shaft Concentricity',
      criteria_zh: '【HOLD / 待测】核验两只 608-2RS（8×22×7 mm，座孔 Ø22.14，端面各内缩 1 mm）与定制 Ø8 h6×37 mm D 轴（输出轴承位须保留完整圆柱段）；记录轴径、扁平位置、座孔径、同心与轴向窜动。',
      criteria_en: '[HOLD / BENCH PENDING] Inspect dual 608-2RS bearings (8×22×7 mm, Ø22.14 seats, 1 mm inset) and custom Ø8 h6×37 mm D-shaft (full cylinder at output bearing). Log shaft/seat diameters, concentricity, and endplay.',
      status: 'bench_pending',
    },
    {
      gate: 'H2',
      title_zh: '手轮阻尼与 A/B 机械双限位',
      title_en: 'Handwheel Felt Damping & A/B Hard Stops',
      criteria_zh: '【HOLD / 待测】轻转 Ø70 波纹手轮并校验薄毡阻尼；分别松开、滑动、拧紧橙色 A 与青色 B 滚花限位螺钉（先攻滑靴 M3 螺纹），默认净行程 ±94°（共 188°，输出盘转 47°），替代筒上往返 20 次核查反向空程与挡块滑移。',
      criteria_en: '[HOLD / BENCH PENDING] Check Ø70 fluted handwheel felt damping and independent orange A / cyan B thumbscrew stops (tap M3 threads in shoes first). Default 188° input sweep (47° carrier); run 20 reversal cycles on dummy barrel.',
      status: 'bench_pending',
    },
    {
      gate: 'H3',
      title_zh: '单 Ø15 导管夹持与摆臂微调锁紧',
      title_en: 'Single Ø15 Rod Clamp & Swing-Arm Lock',
      criteria_zh: '【HOLD / 待测】开缝管夹从独立 Ø15 导管端部套入验证夹持力，核验青色调节轮齿面找正与橙色锁紧钮压紧弧槽的抗位移能力。',
      criteria_en: '[HOLD / BENCH PENDING] Slide split clamp over end of standalone Ø15 rod; verify clamp grip, cyan trim-wheel backlash alignment, and orange lock-knob retention under load.',
      status: 'bench_pending',
    },
    {
      gate: 'H4-67',
      title_zh: 'Ø67 对焦筒镜圈啮合与回差（92T）',
      title_en: 'Ø67 Lens Ring Engagement & Backlash (92T)',
      criteria_zh: '【HOLD / 待测】TPU 95A 92T 镜圈（自由内径 66.82 mm，名义中心距 76.90 mm，输入 188° 对应理论镜圈行程 51.09°）；在替代筒上检查全周齿宽重合、行程、回差与滑移。',
      criteria_en: '[HOLD / BENCH PENDING] TPU 95A 92T ring (66.82 mm free ID, 76.90 mm nominal center distance, 51.09° theoretical sweep for 188° input). Inspect full-sweep tooth contact, backlash, and slip on dummy barrel.',
      status: 'bench_pending',
    },
    {
      gate: 'H4-72',
      title_zh: 'Ø72 默认对焦筒镜圈啮合与回差（98T）',
      title_en: 'Ø72 Default Lens Ring Engagement & Backlash (98T)',
      criteria_zh: '【HOLD / 待测】默认 TPU 95A 98T 镜圈（自由内径 71.82 mm，名义中心距 79.30 mm，输入 188° 对应理论镜圈行程 47.96°）；在替代筒上检查全周齿宽重合、行程、回差与卡点。',
      criteria_en: '[HOLD / BENCH PENDING] Default TPU 95A 98T ring (71.82 mm free ID, 79.30 mm nominal center distance, 47.96° theoretical sweep for 188° input). Verify mesh overlap, backlash, and binding on dummy barrel.',
      status: 'bench_pending',
    },
    {
      gate: 'H4-77',
      title_zh: 'Ø77 对焦筒镜圈啮合与回差（104T）',
      title_en: 'Ø77 Lens Ring Engagement & Backlash (104T)',
      criteria_zh: '【HOLD / 待测】TPU 95A 104T 镜圈（自由内径 76.82 mm，名义中心距 81.70 mm，输入 188° 对应理论镜圈行程 45.19°）；在替代筒上检查全周齿宽重合、行程、回差与滑移。',
      criteria_en: '[HOLD / BENCH PENDING] TPU 95A 104T ring (76.82 mm free ID, 81.70 mm nominal center distance, 45.19° theoretical sweep for 188° input). Verify mesh overlap, backlash, and slip on dummy barrel.',
      status: 'bench_pending',
    },
    {
      gate: 'H5',
      title_zh: '实拍负载、限位早停与耐久验证',
      title_en: 'Real-Lens Load, Hard-Stop Safety & Endurance',
      criteria_zh: '【HOLD / 待测】前序 H0–H4 全部放行后，独立支承相机并按镜头真实对焦行程验证，确保机械 A/B 止挡严格早于镜头内止挡生效，记录载荷、循环次数、温升、焦点漂移与齿面磨损。',
      criteria_en: '[HOLD / BENCH PENDING] Only after H0–H4 pass: test on independently supported camera/lens, ensuring mechanical A/B stops engage strictly before internal lens end-stops; log load, cycles, drift, and wear.',
      status: 'bench_pending',
    },
  ];

  return {
    slug: 'cinema-camera-lens-geared-follow-focus',
    scene_previews: [
      {
        url: 'docs/scenes/scene_01_cinema_rig_studio.png',
        title_zh: '影棚双导轨电影机套件实装场景（Cycles 写实渲染）',
        title_en: 'Cinema Dual-Rod Studio Rig Scene (Cycles Render)',
        caption_zh: 'FollowFocus Gear 与默认 Ø72 mm（98T）TPU 镜圈安装于 15mm 影棚双导轨套件，镜轴至夹持导管横移 30 mm、高差 85 mm；数字几何复核通过，H0–H5 全线维持 HOLD（未实物打样/未上镜头实测）。',
        caption_en: 'FollowFocus Gear with default Ø72 mm (98T) TPU lens ring mounted on a 15 mm dual-rod cinema rig (30 mm horizontal offset, 85 mm height). Digital geometry QA passed; H0–H5 remain on HOLD pending physical prototype.',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_02_macro_planetary_gears.png',
        title_zh: '4:1 四行星齿轮箱与手轮 D 孔微距拆展场景',
        title_en: '4:1 Four-Planet Gearbox & Handwheel D-Bore Macro Scene',
        caption_zh: '拆展展示 Ø70 波纹手轮 D 孔、20T 太阳轮、四颗 20T 行星轮、60T 固定内齿圈、100T 输出盘与 A/B 滚花限位螺钉原始啮合相位（理想连续齿隙下界 0.068 mm，建议先试打单组验证公差）。',
        caption_en: 'Macro breakdown showing Ø70 fluted handwheel D-bore, 20T sun, four 20T planets, 60T fixed ring, 100T carrier, and A/B knurled thumbscrews in true mesh phase (0.068 mm ideal mesh floor).',
        resolution: '2400×1350',
      },
      {
        url: 'docs/scenes/scene_03_maker_bench_kit.png',
        title_zh: '创客工作台全套试制套件（含三只镜圈与量具）',
        title_en: 'Maker Workbench Kit Scene (3 Lens Rings & Metrology Tools)',
        caption_zh: '工作台全景展示跟焦器本体、Ø67/Ø72/Ø77 三只 TPU 镜圈、608-2RS 轴承、紧固件与游标卡尺（配景卡尺 instrument_caliper_a01 源自 NVIDIA SimReady Assets / codepawl/simready-glb，按 CC BY 4.0 许可使用并保留署名；物料以 BOM_P2.csv 为准）。',
        caption_en: 'Workbench overview with follow focus body, Ø67/Ø72/Ø77 TPU lens rings, 608-2RS bearings, hardware, and caliper (caliper prop instrument_caliper_a01 from NVIDIA SimReady Assets via codepawl/simready-glb, CC BY 4.0; quantities per BOM_P2.csv).',
        resolution: '2400×1350',
      },
    ],
    assembly_gallery: [
      {
        step: 0,
        url: 'docs/assembly/assembly_00_exploded_master.png',
        title_zh: '00 轴向爆炸总图与 12 组机构索引（H0–H5 HOLD）',
        title_en: '00 Master Axial Exploded View & 12-Group Index (H0–H5 HOLD)',
        caption_zh: '呈现 12 组核心子装配层次、22 件打印件（19 件 PETG + 3 件 TPU 95A，六盘 3MF）与 19 项散买 BOM 估算 ¥116.65（含定制不锈钢 D 轴估算 ¥45）。',
        caption_en: 'Axial exploded overview indexing 12 sub-assembly groups, 22 printed parts (19 PETG + 3 TPU 95A across 6 plates), and 19-line reference BOM (¥116.65 incl. est. ¥45 machined D-shaft).',
        resolution: '2400×1350',
      },
      {
        step: 1,
        url: 'docs/assembly/assembly_step_01_planetary_gearbox.png',
        title_zh: '01 四行星 4:1 齿轮箱、双 608 轴承与 100T 输出盘',
        title_en: '01 4:1 Four-Planet Gearbox, Dual 608 Bearings & 100T Carrier',
        caption_zh: '详解四根 Ø4 h6×18 淬硬行星销、双 608-2RS 轴承、20T 太阳轮/四行星轮、60T 内齿圈与 100T 输出盘装配顺序，强调先打试配组验证 0.068 mm 齿隙下界。',
        caption_en: 'Details four Ø4 h6×18 dowel pins, dual 608-2RS bearings, 20T sun/planets, 60T ring gear, and 100T carrier assembly, highlighting dry-fit verification of the 0.068 mm backlash floor.',
        resolution: '2400×1350',
      },
      {
        step: 2,
        url: 'docs/assembly/assembly_step_02_handwheel_dshaft_stops.png',
        title_zh: '02 Ø70 波纹手轮、不锈钢 D 轴、薄毡阻尼与 A/B 双限位',
        title_en: '02 Ø70 Fluted Handwheel, D-Shaft, Felt Damping & A/B Hard Stops',
        caption_zh: '展示不锈钢 D 轴截面、阻尼薄毡、白板干擦标尺环与橙色 A / 青色 B 滚花限位滑靴装入要点（滑靴 Ø2.56 底孔须先攻 M3 螺纹再装入）。',
        caption_en: 'Illustrates machined stainless D-shaft profile, felt damping ring, dry-erase marking disc, and orange A / cyan B thumbscrew stop shoes (tap Ø2.56 pilot holes to M3 before assembly).',
        resolution: '2400×1350',
      },
      {
        step: 3,
        url: 'docs/assembly/assembly_step_03_rod_clamp_swing_arm.png',
        title_zh: '03 单 Ø15 导管开缝管夹、摆臂与微调锁紧机构',
        title_en: '03 Single Ø15 Split Rod Clamp, Swing Arm & Trim/Lock Mechanism',
        caption_zh: '说明单 Ø15 导管端部套入方式、摆臂轴颈阻尼垫、青色调节轮找正齿面与橙色弧槽锁紧旋钮的装配与预压调节。',
        caption_en: 'Explains end-slide installation on a single Ø15 rod, arm journal damping washer, cyan gear-mesh trim wheel, and orange arc-slot lock knob.',
        resolution: '2400×1350',
      },
      {
        step: 4,
        url: 'docs/assembly/assembly_step_04_lens_ring_engagement.png',
        title_zh: '04 模数 0.8 镜圈啮合、三尺寸选型与行程换算',
        title_en: '04 0.8-Mod Lens Ring Mesh, 3 Size Options & Sweep Calibration',
        caption_zh: '对照 Ø67（92T / 51.09°）、默认 Ø72（98T / 47.96°）、Ø77（104T / 45.19°）三只闭合 TPU 镜圈中心距与齿面放大，手轮 ±94° 对应镜圈精确机械止挡。',
        caption_en: 'Compares Ø67 (92T / 51.09°), default Ø72 (98T / 47.96°), and Ø77 (104T / 45.19°) closed TPU rings with tooth-mesh close-ups and ±94° hard-stop sweep conversion.',
        resolution: '2400×1350',
      },
      {
        step: 5,
        url: 'docs/assembly/assembly_step_05_dimensions_qc_sheet.png',
        title_zh: '05 三视图包络尺寸（160.1×155.9×54.5 mm）与 H0–H5 停检表',
        title_en: '05 Orthographic Envelope (160.1×155.9×54.5 mm) & H0–H5 QC Sheet',
        caption_zh: '汇总含默认 Ø72 镜圈的正/俯/右三视图包络尺寸与 H0–H5 全部 9 项停检记录门禁（当前均处于 HOLD / 待实物台架验证）。',
        caption_en: 'Summarizes front/top/right orthographic dimensions with default Ø72 ring and all 9 H0–H5 QC hold-point checks (all currently HOLD / bench pending).',
        resolution: '2400×1350',
      },
    ],
    qc_gates: qcGates,
    bom,
    phase_files: [
      { phase: 'design', name: 'FollowFocus_107_Overview.jpg (九图总览 3024×1896)', url: 'docs/assembly/Overview.jpg' },
      { phase: 'prototype', name: 'FollowFocus_107_BOM_P2.csv (19项复核BOM · ¥116.65)', url: 'docs/assembly/BOM_P2.csv' },
      { phase: 'manufacturing', name: 'FollowFocus_107_Assembly_Plates.pdf (6页300ppi无损装配图册)', url: 'docs/assembly/Assembly_Plates.pdf' },
      { phase: 'manufacturing', name: 'FollowFocus_107_QC_RECORD.csv (H0-H5九项停检记录表)', url: 'docs/assembly/QC_RECORD.csv' },
      { phase: 'product', name: 'FollowFocus_107_ASSEMBLY_GUIDE.md (中文试制与装配指南)', url: 'docs/assembly/ASSEMBLY_GUIDE.md' },
      { phase: 'product', name: 'FONT_LICENSE.txt (Liberation Sans 字体与第三方许可 · GitHub)', url: 'https://github.com/wizd/creative-guild-projects/blob/main/projects/cinema-camera-lens-geared-follow-focus/docs/assembly/FONT_LICENSE.txt' },
    ],
  };
}

function main() {
  const wave1Data = JSON.parse(fs.readFileSync(WAVE1_INDEX_PATH, 'utf8'));
  const wave2Data = fs.existsSync(WAVE2_INDEX_PATH)
    ? JSON.parse(fs.readFileSync(WAVE2_INDEX_PATH, 'utf8'))
    : { wave: 2, boards: [] };

  const pcb3dBySlug = new Map();
  for (const b of [...wave1Data.boards, ...wave2Data.boards]) {
    if (!pcb3dBySlug.has(b.slug)) pcb3dBySlug.set(b.slug, []);
    pcb3dBySlug.get(b.slug).push(b);
  }
  const wave2SlugSet = new Set(wave2Data.boards.map((b) => b.slug));

  const slugs = fs
    .readdirSync(PROJECTS_DIR)
    .filter((d) => fs.statSync(path.join(PROJECTS_DIR, d)).isDirectory())
    .sort();

  const stats = {
    totalProjects: slugs.length,
    withModelGallery: 0,
    withPcb3d: 0,
    withPcbAny: 0,
    withLcedaFabReady: 0,
    withAssemblyGallery: 0,
    withScenePreviews: 0,
    withSoftwareUi: 0,
    totalImagesReferenced: 0,
    wave1ProjectsUpdated: 0,
    wave2ProjectsUpdated: 0,
    nonWavePcbAdded: [],
    missingModelGallery: [],
    missingAssemblyGallery: [],
    softwareDirWithoutUi: [],
    pcbDirWithout3d: [],
  };

  for (const slug of slugs) {
    const pdir = path.join(PROJECTS_DIR, slug);
    const specPath = path.join(pdir, 'engineering_spec.json');
    let spec = fs.existsSync(specPath) ? JSON.parse(fs.readFileSync(specPath, 'utf8')) : { slug };
    spec.slug = slug;

    const boards3d = pcb3dBySlug.get(slug) || [];

    // 1. Flagship #91 HaloThermostat & #107 FollowFocus Gear + Wave 1/2 3D PCB merge
    if (slug === 'active-fan-laptop-cooling-riser') {
      const base95 = buildAeroCool95Spec(pdir);
      spec = { ...spec, ...base95 };
    } else if (slug === 'cinema-camera-lens-geared-follow-focus') {
      const base107 = buildFollowFocus107Spec(pdir);
      spec = { ...spec, ...base107 };
    } else if (slug === 'open-smart-dial-thermostat-hub') {
      const base91 = buildHalo91Spec(pdir, boards3d);
      spec = { ...spec, ...base91 };
      stats.wave1ProjectsUpdated++;
    } else if (slug === 'smart-companion-hardware') {
      // Preserve fab_ready: true, existing 10 images + 5 fab_files, prepend PCB1 3D top & bottom
      const pcb1 = boards3d[0];
      if (!pcb1) throw new Error('Missing Wave 1 PCB1_RevD for smart-companion-hardware');
      spec.pcb = spec.pcb || {};
      spec.pcb.fab_ready = true;
      spec.pcb.erc_errors = 0;
      spec.pcb.drc_errors = 0;
      const pcb1Top = {
        url: pcb1.renders.top,
        side: '3d_top',
        title_zh: 'PCB1 四层主板 3D PCBA 正面渲染（Rev D · 96×64mm · 0-DRC）',
        title_en: 'PCB1 4-Layer Mainboard 3D PCBA Top Render (Rev D · 96×64mm · 0-DRC)',
        caption_zh: `Blender Cycles 1920×1200 写实 3D 渲染（基于嘉立创 Rev D 原生 Gerber + Placement + PAD_CHECK 对齐，96×64×1.6 mm 四层板，正面 121 件 / 背面 5 件，共 126 个装配器件与 294 钻孔）。与 PCB2/PCB3 原生 3D 视图共同构成完整三板 3D 展示。`,
        caption_en: `Blender Cycles 1920×1200 photorealistic 3D render aligned with native Rev D Gerber + Placement + PAD_CHECK (96×64×1.6 mm 4-layer mainboard, 121 top / 5 bottom components, 294 drills). Completes full 3-board 3D coverage alongside native PCB2/PCB3 3D renders.`,
      };
      const pcb1Bot = {
        url: pcb1.renders.bottom,
        side: '3d_bottom',
        title_zh: 'PCB1 四层主板 3D PCBA 背面渲染（Rev D · 底面 5 件 · U6 锁定）',
        title_en: 'PCB1 4-Layer Mainboard 3D PCBA Bottom Render (Rev D · 5 Bottom Parts)',
        caption_zh: 'Cycles 1920×1200 背面 3D 渲染，完整呈现底面 5 件（含光学中心锁定的 U6 BH1750）、阻焊开窗、白油丝印与 282 枚标准过孔。',
        caption_en: 'Cycles 1920×1200 bottom 3D render showing the 5 bottom-side parts (incl. optically locked U6 BH1750), solder-mask openings, silkscreen, and 282 stitched vias.',
      };
      const existingImgs = (spec.pcb.images || []).filter(
        (img) => img.url !== pcb1Top.url && img.url !== pcb1Bot.url,
      );
      spec.pcb.images = [pcb1Top, pcb1Bot, ...existingImgs];
      if (typeof spec.pcb.summary_zh === 'string') {
        spec.pcb.summary_zh = spec.pcb.summary_zh.replace(
          '当前已上线 PCB2/PCB3 原生 3D 视图及三板全套正反面实图与可打板制造包；PCB1 主板 3D 渲染正由 Blender Wave 1 生成并将随后补入。',
          '现已齐备 PCB1（Blender Cycles 3D PCBA 正反面）与 PCB2/PCB3 原生 3D 视图、三板全套 2D 铜层正反实图（共 12 张 PCB 图）及 5 份嘉立创可打板制造包。',
        );
      }
      if (typeof spec.pcb.summary_en === 'string') {
        spec.pcb.summary_en = spec.pcb.summary_en.replace(
          'Native 3D renders for PCB2/PCB3 plus all 2D copper views and fab packages are live now; PCB1 3D render is being generated in Blender Wave 1 and will follow shortly.',
          'All three boards now include full 3D renders (Blender Cycles 3D PCBA for PCB1 plus native EasyEDA 3D for PCB2/PCB3), complete 2D top/bottom artwork (12 PCB images total), and 5 JLCPCB fabrication packages.',
        );
      }
      stats.wave1ProjectsUpdated++;
    } else if (slug === 'open-ble-item-tracker-tag') {
      // #65: preserve everything, keep fab_ready: false, prepend findtag-ble 3D renders with honest note
      const b = boards3d[0];
      if (!b) throw new Error('Missing Wave 1 board for open-ble-item-tracker-tag');
      spec.pcb = spec.pcb || {};
      spec.pcb.fab_ready = false;
      const top3d = {
        url: b.renders.top,
        side: '3d_top',
        title_zh: `KiCad 原型板 3D PCBA 正面预览（${b.board_id} · 嘉立创正式布线待完成）`,
        title_en: `KiCad Prototype 3D PCBA Top Preview (${b.board_id} · EasyEDA Routing Pending)`,
        caption_zh: `KiCad 原型板 3D PCBA 视觉预览（${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm，${b.layers} 层，正面 ${b.components_top} 件 / 背面 ${b.components_bottom} 件），嘉立创正式布线待完成（fab_ready: false，严禁用旧原型 Gerber 投产）。`,
        caption_en: `KiCad prototype 3D PCBA visual preview (${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm, ${b.layers}L, ${b.components_top} top / ${b.components_bottom} bottom parts). Official EasyEDA Pro PCB routing is still pending (fab_ready: false; DO NOT fabricate legacy Gerber).`,
      };
      const bot3d = {
        url: b.renders.bottom,
        side: '3d_bottom',
        title_zh: `KiCad 原型板 3D PCBA 背面预览（${b.board_id} · 嘉立创正式布线待完成）`,
        title_en: `KiCad Prototype 3D PCBA Bottom Preview (${b.board_id} · EasyEDA Routing Pending)`,
        caption_zh: 'KiCad 原型板背面 3D PCBA 视觉预览，仅用于结构与器件排布直观展示；当前嘉立创云端工程已完成 0-ERC 原理图，正式 PCB 布线与 DRC 签核待完成。',
        caption_en: 'KiCad prototype bottom 3D PCBA visual preview for layout visualization only. Cloud EasyEDA Pro project passed 0-ERC schematic; final PCB routing and DRC sign-off remain pending.',
      };
      const existingImgs = (spec.pcb.images || []).filter(
        (img) => img.url !== top3d.url && img.url !== bot3d.url && /^eda_lceda_revA\//.test(img.url || ''),
      );
      spec.pcb.images = [top3d, bot3d, ...existingImgs];
      stats.wave1ProjectsUpdated++;
    } else if (boards3d.length > 0) {
      // Remaining Wave 1 (24) & Wave 2 (25) projects: strictly fab_ready: false, preserve existing pcb metadata if any
      const existingPcb = spec.pcb || {};
      const multi = boards3d.length > 1;
      const primary = boards3d[0];
      const maxLayers = Math.max(...boards3d.map((b) => b.layers || 2));
      const sizeSummary = boards3d
        .map((b) => `${multi ? `${b.board_id}: ` : ''}${b.width_mm}×${b.height_mm} mm (${b.layers}L)`)
        .join(' + ');

      const new3dImages = [];
      for (const b of boards3d) {
        const tag = multi ? `${b.board_id} · ` : '';
        new3dImages.push(
          {
            url: b.renders.top,
            side: '3d_top',
            title_zh: `PCB 3D PCBA 正面渲染（${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}层）`,
            title_en: `PCB 3D PCBA Top Render (${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}L)`,
            caption_zh: `Blender Cycles 1920×1200 写实 3D PCBA 渲染（板厚 ${b.thickness_mm} mm，正面 ${b.components_top} 件 / 背面 ${b.components_bottom} 件，共 ${b.component_count} 件）。基于开源 KiCad 原型板文件可视化重建（fab_ready: false），未原生嘉立创 DRC 签核，投板前请完成原生 KiCad ERC/DRC 与打板签核。`,
            caption_en: `Blender Cycles 1920×1200 3D PCBA render (${b.thickness_mm} mm thick, ${b.components_top} top / ${b.components_bottom} bottom, ${b.component_count} parts total). Visual preview built from open-source KiCad prototype (fab_ready: false, no native JLCPCB DRC sign-off); run native ERC/DRC before fabrication.`,
          },
          {
            url: b.renders.bottom,
            side: '3d_bottom',
            title_zh: `PCB 3D PCBA 背面渲染（${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}层）`,
            title_en: `PCB 3D PCBA Bottom Render (${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}L)`,
            caption_zh: `Cycles 1920×1200 背面 3D PCBA 视图（${b.board_id}，${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm，${b.layers} 层，背面 ${b.components_bottom} 件），呈现底层走线、过孔金环、丝印与背面元器件布局；原型板仅供工程预览（fab_ready: false）。`,
            caption_en: `Cycles 1920×1200 bottom 3D PCBA render (${b.board_id}, ${b.width_mm}×${b.height_mm}×${b.thickness_mm} mm, ${b.layers}L, ${b.components_bottom} bottom parts) showing underside copper, via rings, silkscreen, and components. Prototype visual preview only (fab_ready: false).`,
          },
        );
      }

      const addedUrls = new Set(new3dImages.map((i) => i.url));
      const keptOtherImgs = (existingPcb.images || []).filter((i) => !addedUrls.has(i.url));
      const isPlaceholderSummaryZh =
        typeof existingPcb.summary_zh === 'string' && existingPcb.summary_zh.includes('将于 Wave 2 补齐');
      const isPlaceholderSummaryEn =
        typeof existingPcb.summary_en === 'string' && existingPcb.summary_en.includes('queued for Wave 2');

      spec.pcb = {
        eda_tool: 'KiCad 8（开源原型板 · 3D PCBA 视觉预览）',
        ...existingPcb,
        eda_tool:
          existingPcb.eda_tool && !existingPcb.eda_tool.includes('电路原理图 / 2D 布局预览')
            ? existingPcb.eda_tool
            : 'KiCad 8（开源原型板 · 3D PCBA 视觉预览）',
        fab_ready: false,
        board_size_mm: existingPcb.board_size_mm || sizeSummary,
        layers: existingPcb.layers ?? maxLayers,
        thickness_mm: existingPcb.thickness_mm || `${primary.thickness_mm} mm`,
        summary_zh:
          existingPcb.summary_zh && !isPlaceholderSummaryZh
            ? existingPcb.summary_zh
            : `开源 KiCad 原型板 3D PCBA 立体渲染预览（共 ${boards3d.length} 块板：${sizeSummary}）。当前标注为原型预览态（fab_ready: false），尚未完成嘉立创 EDA Pro 原生 0-ERC / 0-DRC 量产打板签核；投板前请在 KiCad 中复核封装、电气规则、间距与真实物料库存。`,
        summary_en:
          existingPcb.summary_en && !isPlaceholderSummaryEn
            ? existingPcb.summary_en
            : `Open-source KiCad prototype 3D PCBA visualization (${boards3d.length} board(s): ${sizeSummary}). Marked as prototype preview (fab_ready: false) pending full native ERC/DRC and fabrication sign-off. Verify footprints, rules, clearances, and BOM availability before ordering PCBs.`,
        images: [...new3dImages, ...keptOtherImgs],
      };
      if (wave2SlugSet.has(slug)) stats.wave2ProjectsUpdated++;
      else stats.wave1ProjectsUpdated++;
    }

    // 2. Scan docs/images/ for all 104 projects (deduplicated by file content SHA-256)
    const docsImgDir = path.join(pdir, 'docs', 'images');
    const rawDocImgs = fs.existsSync(docsImgDir)
      ? fs
          .readdirSync(docsImgDir)
          .filter((f) => isValidImageAsset(path.join(docsImgDir, f)))
          .sort()
      : [];

    // Deduplicate identical byte contents within docs/images (prefer non-thumb name)
    const seenHash = new Map();
    const docImgs = [];
    const sortedForDedup = [...rawDocImgs].sort((a, b) => {
      if (a.toLowerCase() === 'thumb.jpg') return 1;
      if (b.toLowerCase() === 'thumb.jpg') return -1;
      return a.localeCompare(b);
    });
    for (const f of sortedForDedup) {
      const full = path.join(docsImgDir, f);
      const h = sha256File(full);
      if (seenHash.has(h)) continue;
      seenHash.set(h, f);
      docImgs.push(f);
    }

    const uiImgs = [];
    const asmImgs = [];
    const modelImgs = [];
    const docPcbImgs = [];
    let hasThumb = false;

    for (const f of docImgs) {
      if (f.toLowerCase() === 'thumb.jpg') {
        hasThumb = true;
        continue;
      }
      const cls = classifyDocImage(f);
      if (cls === 'ui') uiImgs.push(f);
      else if (cls === 'pcb') docPcbImgs.push(f);
      else if (cls === 'assembly') asmImgs.push(f);
      else modelImgs.push(f);
    }

    // 2a. software_ui (build from uiImgs + software-pcb-overview + curated software simulator/display assets)
    const extraUiRefs = [];
    for (const f of docPcbImgs) {
      if (/software-pcb-overview/i.test(f)) extraUiRefs.push({ url: `docs/images/${f}`, viewport: 'desktop', title_zh: '软件界面与硬件总览（Software + PCB Overview）', title_en: 'Software UI & Hardware Overview' });
    }
    if (slug === 'smart-doorbell-enclosure') {
      const simImgs = [
        ['software/simulator/assets/porch_visitor.jpg', '门铃软件模拟器：访客画面（Visitor Feed）', 'Doorbell Simulator: Visitor Feed'],
        ['software/simulator/assets/porch_pir.jpg', '门铃软件模拟器：PIR 移动侦测触发', 'Doorbell Simulator: PIR Motion Trigger'],
      ];
      for (const [rel, zh, en] of simImgs) {
        if (isValidImageAsset(path.join(pdir, rel))) {
          extraUiRefs.push({ url: rel, viewport: 'desktop', title_zh: zh, title_en: en });
        }
      }
    }
    if (slug === 'open-esp32-retro-handheld-console') {
      const scr = 'hardware/3d-models/src/LastLight.png';
      if (isValidImageAsset(path.join(pdir, scr))) {
        extraUiRefs.push({ url: scr, viewport: 'hardware', title_zh: '2.8" IPS 掌机像素画面预览（LastLight）', title_en: '2.8" IPS Handheld Game Screen Preview (LastLight)' });
      }
    }
    if (uiImgs.length > 0 || extraUiRefs.length > 0) {
      const existingUi = Array.isArray(spec.software_ui) ? spec.software_ui : [];
      const existingUrls = new Set(existingUi.map((x) => x.url));
      const minedUi = [];
      for (const f of uiImgs) {
        const rel = `docs/images/${f}`;
        if (existingUrls.has(rel)) continue;
        const viewport = detectUiViewport(f);
        const { title_zh, title_en } = buildUiTitles(f, viewport);
        minedUi.push({
          url: rel,
          viewport,
          title_zh,
          title_en,
        });
      }
      for (const ex of extraUiRefs) {
        if (!existingUrls.has(ex.url)) {
          existingUrls.add(ex.url);
          minedUi.push(ex);
        }
      }
      spec.software_ui = [...existingUi, ...minedUi].slice(0, 30);
    }

    // 2b. assembly_gallery (DO NOT overwrite flagship curated assembly_gallery of #65/#66/#81/#84/#91!)
    const isCuratedAssembly =
      Array.isArray(spec.assembly_gallery) &&
      spec.assembly_gallery.some((item) => /docs\/assembly\//.test(item.url || ''));

    if (!isCuratedAssembly) {
      const asmCandidates = asmImgs.map((f) => `docs/images/${f}`);
      // Also check plush patterns proof PNG / SVG if assembly list is still empty
      if (asmCandidates.length === 0) {
        const patternDir = path.join(pdir, 'hardware', '3d-models', 'patterns');
        const patternFiles = walkFiles(patternDir, 3)
          .filter((p) => /(?:proof\.png|patterns\.svg)$/i.test(p) && isValidImageAsset(p))
          .slice(0, 3);
        for (const pf of patternFiles) {
          asmCandidates.push(path.relative(pdir, pf).replace(/\\/g, '/'));
        }
      }
      if (asmCandidates.length > 0) {
        // Put exploded view first
        asmCandidates.sort((a, b) => {
          const ae = /exploded/i.test(a) ? 0 : /assembly_guide|sewing_steps/i.test(a) ? 1 : 2;
          const be = /exploded/i.test(b) ? 0 : /assembly_guide|sewing_steps/i.test(b) ? 1 : 2;
          return ae - be || a.localeCompare(b);
        });
        const builtAsm = [];
        let stepCounter = 1;
        for (const rel of asmCandidates.slice(0, 12)) {
          const baseName = path.basename(rel);
          const meta = buildAssemblyTitles(baseName, stepCounter - 1);
          const step = meta.step === 0 ? 0 : stepCounter++;
          builtAsm.push({
            step,
            url: rel,
            title_zh: meta.title_zh,
            title_en: meta.title_en,
          });
        }
        spec.assembly_gallery = builtAsm;
      }
    }

    // 2c. model_gallery (target ~104/104: dedicated 3D/hero/detail/interior images; fall back to high-res sheet or thumb.jpg)
    const modelCandidates = [...modelImgs];
    modelCandidates.sort((a, b) => {
      const score = (n) => {
        const l = n.toLowerCase();
        if (/^hero\./.test(l)) return 0;
        if (/enclosure-3d|overview|product|front|exterior/.test(l)) return 1;
        if (/rear|back|inside|interior|open|folded|deployed/.test(l)) return 2;
        return 3;
      };
      return score(a) - score(b) || a.localeCompare(b);
    });

    const builtModelGallery = [];
    const usedModelUrls = new Set();
    for (const f of modelCandidates.slice(0, 10)) {
      const rel = `docs/images/${f}`;
      if (usedModelUrls.has(rel)) continue;
      usedModelUrls.add(rel);
      const { title_zh, title_en, tag } = buildModelTitles(f);
      builtModelGallery.push({ url: rel, title_zh, title_en, tag });
    }
    // If no standalone model render existed in docs/images, pick best non-UI visual or thumb.jpg so every project has instant visual preview!
    if (builtModelGallery.length === 0) {
      if (hasThumb && fs.existsSync(path.join(docsImgDir, 'thumb.jpg'))) {
        builtModelGallery.push({
          url: 'docs/images/thumb.jpg',
          title_zh: '3D 成品外观主预览图',
          title_en: '3D Product Hero Preview',
          tag: '外观主图',
        });
      } else if (asmImgs.length > 0) {
        const rel = `docs/images/${asmImgs[0]}`;
        builtModelGallery.push({
          url: rel,
          title_zh: '多视角结构总览图',
          title_en: 'Multi-View Structure Overview',
          tag: '多视图',
        });
      }
    }
    if (builtModelGallery.length > 0) {
      spec.model_gallery = builtModelGallery;
    }

    // 2d. PCB 2D / schematic previews (skip curated EasyEDA projects smart-companion-hardware & #65 whose 2D/schematics are already hand-curated)
    const skipAuto2dPcb = slug === 'smart-companion-hardware' || slug === 'open-ble-item-tracker-tag';
    const hwPcbFiles = skipAuto2dPcb ? [] : walkFiles(path.join(pdir, 'hardware', 'pcb'), 4)
      .filter((p) => {
        const rel = path.relative(pdir, p).replace(/\\/g, '/');
        if (/renders_3d\/|revD_lceda\//.test(rel)) return false;
        return /\.(png|jpe?g|webp|svg)$/i.test(p) && isValidImageAsset(p);
      })
      .map((p) => path.relative(pdir, p).replace(/\\/g, '/'));

    const extraPcbCandidates = skipAuto2dPcb ? [] : [...docPcbImgs.map((f) => `docs/images/${f}`), ...hwPcbFiles];
    if (extraPcbCandidates.length > 0) {
      // Deduplicate by content hash and avoid adding duplicate PNG+SVG of same board if huge
      const existingPcb = spec.pcb || {};
      const existingUrls = new Set((existingPcb.images || []).map((i) => i.url));
      const existingHashes = new Set(
        (existingPcb.images || [])
          .map((i) => path.join(pdir, i.url))
          .filter((p) => fs.existsSync(p))
          .map((p) => sha256File(p)),
      );

      const added2d = [];
      for (const rel of extraPcbCandidates) {
        if (existingUrls.has(rel)) continue;
        const abs = path.join(pdir, rel);
        const h = sha256File(abs);
        if (existingHashes.has(h)) continue;
        existingHashes.add(h);
        existingUrls.add(rel);
        const side = detectPcbSideFromPath(rel);
        const nice = humanizeStem(rel);
        const sideZh = side === 'schematic' ? '电路原理图' : side === 'bottom' ? 'PCB 2D 背面图' : 'PCB 2D 正面 / 布局图';
        const sideEn = side === 'schematic' ? 'Circuit Schematic' : side === 'bottom' ? 'PCB 2D Bottom View' : 'PCB 2D Top / Layout Preview';
        added2d.push({
          url: rel,
          side,
          title_zh: `${sideZh}（${nice}）`,
          title_en: `${sideEn} (${nice})`,
          caption_zh: '开源电路原理图 / 2D PCB 布局预览（原型阶段，fab_ready: false），投板前请完成原生 ERC/DRC 审查。',
          caption_en: 'Open-source schematic / 2D PCB layout preview (prototype stage, fab_ready: false). Run native ERC/DRC before fabrication.',
        });
      }

      if (added2d.length > 0) {
        if (!spec.pcb) {
          spec.pcb = {
            eda_tool: 'KiCad（纯原理图 / 接线图预览）',
            fab_ready: false,
            summary_zh: '已归档开源电路原理图 / 2D 接线预览（原型阶段，fab_ready: false）；本项目为开发板/模组接线原理图方案（无独立 .kicad_pcb 物理板框），如需自制 PCB 请在 KiCad 中完成封装布局与原生 ERC/DRC 核验。',
            summary_en: 'Archived open-source circuit schematic / 2D wiring preview (prototype stage, fab_ready: false). Schematic-only dev-board wiring architecture (no standalone .kicad_pcb layout); complete PCB layout and native ERC/DRC before fabricating a custom board.',
            images: added2d.slice(0, 12),
          };
          stats.nonWavePcbAdded.push(slug);
        } else {
          // Append 2D/schematic previews behind any 3D PCB images, keeping max 24 images
          spec.pcb.images = [...(spec.pcb.images || []), ...added2d].slice(0, 24);
          if (slug !== 'smart-companion-hardware') {
            spec.pcb.fab_ready = false;
          }
        }
      }
    }

    // Enforce strict fab_ready gate across ALL 104 projects
    if (spec.pcb) {
      spec.pcb.fab_ready = slug === 'smart-companion-hardware' ? true : false;
      if (typeof spec.pcb.summary_zh === 'string' && spec.pcb.summary_zh.includes('将于 Wave 2 补齐')) {
        spec.pcb.summary_zh = '已归档开源电路原理图 / 2D 接线预览（原型阶段，fab_ready: false）；本项目为开发板/模组接线原理图方案（无独立 .kicad_pcb 物理板框），如需自制 PCB 请在 KiCad 中完成封装布局与原生 ERC/DRC 核验。';
      }
      if (typeof spec.pcb.summary_en === 'string' && spec.pcb.summary_en.includes('queued for Wave 2')) {
        spec.pcb.summary_en = 'Archived open-source circuit schematic / 2D wiring preview (prototype stage, fab_ready: false). Schematic-only dev-board wiring architecture (no standalone .kicad_pcb layout); complete PCB layout and native ERC/DRC before fabricating a custom board.';
      }
      // Clean empty images array if any
      if (Array.isArray(spec.pcb.images) && spec.pcb.images.length === 0) {
        delete spec.pcb.images;
      }
    }

    // Write engineering_spec.json cleanly
    fs.writeFileSync(specPath, JSON.stringify(spec, null, 2) + '\n', 'utf8');

    // Collect stats & gap tracking
    const hasModel = Boolean(spec.model_gallery?.length);
    const hasPcb3d = Boolean(spec.pcb?.images?.some((i) => i.side === '3d_top' || i.side === '3d_bottom'));
    const hasPcbAny = Boolean(spec.pcb?.images?.length);
    const hasFab = Boolean(spec.pcb?.fab_ready === true);
    const hasAsm = Boolean(spec.assembly_gallery?.length);
    const hasScene = Boolean(spec.scene_previews?.length);
    const hasUi = Boolean(spec.software_ui?.length);

    if (hasModel) stats.withModelGallery++;
    else stats.missingModelGallery.push(slug);
    if (hasPcb3d) stats.withPcb3d++;
    if (hasPcbAny) stats.withPcbAny++;
    if (hasFab) stats.withLcedaFabReady++;
    if (hasAsm) stats.withAssemblyGallery++;
    else stats.missingAssemblyGallery.push(slug);
    if (hasScene) stats.withScenePreviews++;
    if (hasUi) stats.withSoftwareUi++;

    stats.totalImagesReferenced +=
      (spec.model_gallery?.length || 0) +
      (spec.scene_previews?.length || 0) +
      (spec.pcb?.images?.length || 0) +
      (spec.assembly_gallery?.length || 0) +
      (spec.software_ui?.length || 0);

    const hasSoftDir = ['software', 'web', 'app', 'frontend', 'web-ui', 'ui'].some((d) => fs.existsSync(path.join(pdir, d)));
    if (hasSoftDir && !hasUi) stats.softwareDirWithoutUi.push(slug);

    const hasPcbFiles = walkFiles(path.join(pdir, 'hardware'), 4).some((f) => /\.(kicad_pcb|kicad_sch|epro|gbr)$/i.test(f));
    if (hasPcbFiles && !hasPcb3d) stats.pcbDirWithout3d.push({ slug, has2dPreview: hasPcbAny });
  }

  console.log(JSON.stringify(stats, null, 2));
}

main();
