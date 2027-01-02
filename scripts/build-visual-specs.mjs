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

function main() {
  const wave1Data = JSON.parse(fs.readFileSync(WAVE1_INDEX_PATH, 'utf8'));
  const wave1BySlug = new Map();
  for (const b of wave1Data.boards) {
    if (!wave1BySlug.has(b.slug)) wave1BySlug.set(b.slug, []);
    wave1BySlug.get(b.slug).push(b);
  }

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
    nonWave1PcbAdded: [],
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

    const w1Boards = wave1BySlug.get(slug) || [];

    // 1. #91 HaloThermostat flagship merge (preserve model_gallery/software_ui/pcb updates cleanly)
    if (slug === 'open-smart-dial-thermostat-hub') {
      const base91 = buildHalo91Spec(pdir, w1Boards);
      spec = { ...spec, ...base91 };
      stats.wave1ProjectsUpdated++;
    } else if (slug === 'smart-companion-hardware') {
      // Preserve fab_ready: true, existing 10 images + 5 fab_files, prepend PCB1 3D top & bottom
      const pcb1 = w1Boards[0];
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
      const b = w1Boards[0];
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
    } else if (w1Boards.length > 0) {
      // Remaining 24 Wave 1 projects: strictly fab_ready: false, preserve existing pcb metadata if any
      const existingPcb = spec.pcb || {};
      const multi = w1Boards.length > 1;
      const primary = w1Boards[0];
      const maxLayers = Math.max(...w1Boards.map((b) => b.layers || 2));
      const sizeSummary = w1Boards
        .map((b) => `${multi ? `${b.board_id}: ` : ''}${b.width_mm}×${b.height_mm} mm (${b.layers}L)`)
        .join(' + ');

      const new3dImages = [];
      for (const b of w1Boards) {
        const tag = multi ? `${b.board_id} · ` : '';
        new3dImages.push(
          {
            url: b.renders.top,
            side: '3d_top',
            title_zh: `PCB 3D PCBA 正面渲染（${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}层）`,
            title_en: `PCB 3D PCBA Top Render (${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}L)`,
            caption_zh: `Blender Cycles 1920×1200 写实 3D PCBA 渲染（板厚 ${b.thickness_mm} mm，正面 ${b.components_top} 件 / 背面 ${b.components_bottom} 件，共 ${b.component_count} 件）。基于开源 KiCad 原型板文件可视化重建（fab_ready: false），投板前请完成原生 KiCad ERC/DRC 与打板签核。`,
            caption_en: `Blender Cycles 1920×1200 3D PCBA render (${b.thickness_mm} mm thick, ${b.components_top} top / ${b.components_bottom} bottom, ${b.component_count} parts total). Visual preview built from open-source KiCad prototype (fab_ready: false); run native ERC/DRC before fabrication.`,
          },
          {
            url: b.renders.bottom,
            side: '3d_bottom',
            title_zh: `PCB 3D PCBA 背面渲染（${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}层）`,
            title_en: `PCB 3D PCBA Bottom Render (${tag}${b.width_mm}×${b.height_mm}mm · ${b.layers}L)`,
            caption_zh: `Cycles 1920×1200 背面 3D PCBA 视图（${b.board_id}），呈现底层走线、过孔金环、丝印与背面元器件布局；原型板仅供工程预览（fab_ready: false）。`,
            caption_en: `Cycles 1920×1200 bottom 3D PCBA render (${b.board_id}) showing underside copper, via rings, silkscreen, and components. Prototype visual preview only (fab_ready: false).`,
          },
        );
      }

      const addedUrls = new Set(new3dImages.map((i) => i.url));
      const keptOtherImgs = (existingPcb.images || []).filter((i) => !addedUrls.has(i.url));

      spec.pcb = {
        eda_tool: existingPcb.eda_tool || 'KiCad 8（开源原型板 · 3D PCBA 视觉预览）',
        ...existingPcb,
        fab_ready: false,
        board_size_mm: existingPcb.board_size_mm || sizeSummary,
        layers: existingPcb.layers ?? maxLayers,
        thickness_mm: existingPcb.thickness_mm || `${primary.thickness_mm} mm`,
        summary_zh:
          existingPcb.summary_zh ||
          `开源 KiCad 原型板 3D PCBA 立体渲染预览（共 ${w1Boards.length} 块板：${sizeSummary}）。当前标注为原型预览态（fab_ready: false），尚未完成嘉立创 EDA Pro 原生 0-ERC / 0-DRC 量产打板签核；投板前请在 KiCad 中复核封装、电气规则、间距与真实物料库存。`,
        summary_en:
          existingPcb.summary_en ||
          `Open-source KiCad prototype 3D PCBA visualization (${w1Boards.length} board(s): ${sizeSummary}). Marked as prototype preview (fab_ready: false) pending full native ERC/DRC and fabrication sign-off. Verify footprints, rules, clearances, and BOM availability before ordering PCBs.`,
        images: [...new3dImages, ...keptOtherImgs],
      };
      stats.wave1ProjectsUpdated++;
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
            eda_tool: 'KiCad 8（电路原理图 / 2D 布局预览）',
            fab_ready: false,
            summary_zh: '已归档开源电路原理图 / 2D PCB 布局预览（原型阶段，fab_ready: false）；3D PCBA 立体渲染将于 Wave 2 补齐，打板前请在 KiCad 中执行原生 ERC/DRC 核验。',
            summary_en: 'Archived open-source schematic and 2D PCB layout preview (prototype stage, fab_ready: false). 3D PCBA renders are queued for Wave 2; run native KiCad ERC/DRC before fabrication.',
            images: added2d.slice(0, 12),
          };
          stats.nonWave1PcbAdded.push(slug);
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
