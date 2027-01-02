#!/usr/bin/env node
/**
 * Creative Guild — Idempotent MCP & Asset Ingestion CLI
 *
 * Publishes all 104 open-source MIT maker projects (#01-#104) from this repository to
 * https://guild.vcorp.ai strictly through:
 *   - POST /mcp        (whoami, upload_asset, upsert_project, list_projects, delete_project)
 *   - POST /api/assets (multipart/form-data for 3D models and deliverable files <= 50 MB)
 *
 * Credentials are read ONLY from environment variables (never hardcoded or printed):
 *   GUILD_API_URL   (default: https://guild.vcorp.ai)
 *   GUILD_API_TOKEN (required for live ingestion or --cleanup-samples)
 *
 * Usage:
 *   node scripts/mcp-ingest.mjs --dry-run [--batch 3]
 *   GUILD_API_TOKEN=... node scripts/mcp-ingest.mjs [--batch 1|2|3] [--only slug1,slug2] [--report ingest.json]
 *   GUILD_API_TOKEN=... node scripts/mcp-ingest.mjs --sync-engineering <slug_or_manifest> [--dry-run] [--report out.json]
 *   GUILD_API_TOKEN=<admin> node scripts/mcp-ingest.mjs --cleanup-samples
 *   node scripts/mcp-ingest.mjs --verify
 */

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const PROJECTS_DIR = path.join(REPO_ROOT, 'projects');

const API_URL = (process.env.GUILD_API_URL || 'https://guild.vcorp.ai').replace(/\/+$/, '');
const API_TOKEN = (process.env.GUILD_API_TOKEN || '').trim();
const GITHUB_REPO = 'https://github.com/wizd/creative-guild-projects';

const LEGACY_SAMPLE_SLUGS = [
  'esp32-co2-monitor',
  'sensor-dashboard-service',
  'automatic-plant-waterer',
  'hand-crank-gear-demo',
  'esp32-desk-climate-monitor',
  'low-poly-paper-lamp',
  'round-bear-plush',
  'one-piece-phone-stand',
];

const ALLOWED_FILE_EXTS = new Set([
  '.jpg', '.jpeg', '.png', '.webp', '.svg', '.stl', '.glb', '.gltf', '.3mf', '.step',
  '.pdf', '.zip', '.dxf', '.csv', '.md',
]);
const ALLOWED_IMAGE_EXTS = new Set(['.jpg', '.jpeg', '.png', '.webp', '.svg']);
const MAX_IMAGE_BYTES = 15 * 1024 * 1024;
const ALLOWED_CATEGORIES = new Set([
  '3d-print',
  'plush',
  'electronics',
  'mechanical',
  'hybrid',
  'online-service',
]);

function assertAllowedCategory(category, context) {
  if (!ALLOWED_CATEGORIES.has(category)) {
    throw new Error(`Unsupported category "${category}" (${context}). Allowed: ${[...ALLOWED_CATEGORIES].join(', ')}`);
  }
}

// Canonical 104-project metadata aligned 1:1 with Batch 1 (#01-#28) + Batch 2 (#29-#56) + Batch 3 (#57-#104) manifests
const CATALOG = [
  // Batch 1 (#01-#28)
  { number: 1, batch: 1, slug: 'desktop-weather-station-case', title_zh: '参数化桌面气象站外壳', title_en: 'Parametric Desktop Weather Station Enclosure', category: '3d-print', difficulty: 2, cost_estimate: 45 },
  { number: 2, batch: 1, slug: 'modular-screw-organizer', title_zh: '模块化螺丝收纳盒', title_en: 'Modular Screw Organizer Box', category: '3d-print', difficulty: 1, cost_estimate: 3 },
  { number: 3, batch: 1, slug: 'mechanical-gear-clock', title_zh: '齿轮时钟机构', title_en: 'Mechanical Gear Clock Mechanism', category: '3d-print', difficulty: 4, cost_estimate: 10 },
  { number: 4, batch: 1, slug: 'mini-4axis-robot-arm', title_zh: '迷你机械臂', title_en: '4-Axis Mini Robotic Arm', category: '3d-print', difficulty: 3, cost_estimate: 29 },
  { number: 5, batch: 1, slug: 'honeycomb-wall-organizer', title_zh: '蜂巢储物墙挂', title_en: 'Parametric Honeycomb Storage Wall', category: '3d-print', difficulty: 1, cost_estimate: 7 },
  { number: 6, batch: 1, slug: 'hand-crank-generator', title_zh: '手摇发电机教学模型', title_en: 'Hand-Crank Generator Educational Model', category: '3d-print', difficulty: 3, cost_estimate: 18 },
  { number: 7, batch: 1, slug: 'pixel-cat-plush', title_zh: '像素猫毛绒玩具', title_en: 'Pixel Cat Plush Toy', category: 'plush', difficulty: 2, cost_estimate: 18 },
  { number: 8, batch: 1, slug: 'reversible-mood-octopus-plush', title_zh: '章鱼情绪翻转毛绒', title_en: 'Reversible Mood Octopus Plush', category: 'plush', difficulty: 3, cost_estimate: 15 },
  { number: 9, batch: 1, slug: 'mini-dino-doll-outfit', title_zh: '迷你恐龙娃衣套装', title_en: '20cm Mini Dino Doll Outfit Set', category: 'plush', difficulty: 2, cost_estimate: 12 },
  { number: 10, batch: 1, slug: 'pet-christmas-cape', title_zh: '宠物圣诞小披风', title_en: 'Pet Christmas Cape (Cat & Small Dog)', category: 'plush', difficulty: 2, cost_estimate: 15 },
  { number: 11, batch: 1, slug: 'esp32-pomodoro-timer', title_zh: 'ESP32 桌面番茄钟', title_en: 'ESP32 Desktop Pomodoro Timer', category: 'electronics', difficulty: 3, cost_estimate: 45 },
  { number: 12, batch: 1, slug: 'esp32-env-monitor', title_zh: 'ESP32 环境监测仪', title_en: 'ESP32 Environmental Monitor', category: 'electronics', difficulty: 3, cost_estimate: 85 },
  { number: 13, batch: 1, slug: 'led-matrix-badge', title_zh: 'LED 矩阵徽章', title_en: '8x8 WS2812B LED Matrix Badge', category: 'electronics', difficulty: 4, cost_estimate: 75 },
  { number: 14, batch: 1, slug: 'esp32-bluetooth-speaker', title_zh: 'ESP32 蓝牙音箱', title_en: 'ESP32 Bluetooth Stereo Speaker', category: 'electronics', difficulty: 4, cost_estimate: 91 },
  { number: 15, batch: 1, slug: 'smart-companion-hardware', title_zh: '执行力小达人 V1', title_en: 'Action Hero V1 Desktop Companion', category: 'hybrid', difficulty: 5, cost_estimate: 176 },
  { number: 16, batch: 1, slug: 'smart-plant-care-enclosure', title_zh: '智能植物养护器', title_en: 'Smart Plant Watering & Care Station', category: 'hybrid', difficulty: 3, cost_estimate: 50 },
  { number: 17, batch: 1, slug: 'desktop-air-quality-lamp-enclosure', title_zh: '桌面空气质量灯', title_en: 'Desktop Air Quality Ambient Lamp', category: 'hybrid', difficulty: 3, cost_estimate: 85 },
  { number: 18, batch: 1, slug: 'eink-weather-frame-enclosure', title_zh: '电子墨水天气屏', title_en: 'E-Ink Weather Display Frame', category: 'hybrid', difficulty: 3, cost_estimate: 95 },
  { number: 19, batch: 1, slug: 'wifi-pixel-clock-enclosure', title_zh: 'WiFi 像素时钟', title_en: 'WiFi 16x16 Pixel Clock', category: 'hybrid', difficulty: 3, cost_estimate: 115 },
  { number: 20, batch: 1, slug: 'mini-cyberpunk-mecha-armor', title_zh: '迷你赛博朋克机甲', title_en: 'Articulated Mini Cyberpunk Mech', category: 'hybrid', difficulty: 4, cost_estimate: 24 },
  { number: 21, batch: 1, slug: 'family-task-board', title_zh: '家庭任务看板', title_en: 'Family Task Board (Next.js + ESP32-S3)', category: 'online-service', difficulty: 4, cost_estimate: 78 },
  { number: 22, batch: 1, slug: 'pet-auto-feeder-enclosure', title_zh: '宠物自动喂食器', title_en: 'Smart Automatic Pet Feeder', category: 'online-service', difficulty: 3, cost_estimate: 80 },
  { number: 23, batch: 1, slug: 'smart-doorbell-enclosure', title_zh: '智能门铃', title_en: 'ESP32-CAM Smart Video Doorbell', category: 'online-service', difficulty: 3, cost_estimate: 90 },
  { number: 24, batch: 1, slug: 'garden-waterer-controller-box', title_zh: '远程花园浇水器', title_en: 'Remote 4-Zone Smart Garden Irrigator', category: 'online-service', difficulty: 3, cost_estimate: 120 },
  { number: 25, batch: 1, slug: 'wooden-marble-run-track', title_zh: '木质弹珠轨道', title_en: 'Laser-Cut Wooden Marble Run Track', category: 'mechanical', difficulty: 3, cost_estimate: 20 },
  { number: 26, batch: 1, slug: 'desktop-cam-automata', title_zh: '桌面机械凸轮自动机', title_en: 'TIDE Desktop Cam Automata (Whale & Waves)', category: 'mechanical', difficulty: 3, cost_estimate: 12 },
  { number: 27, batch: 1, slug: 'iot-aquarium-controller-ip65-case', title_zh: '物联网鱼缸控制器', title_en: 'IoT Smart Aquarium Controller', category: 'hybrid', difficulty: 4, cost_estimate: 110 },
  { number: 28, batch: 1, slug: 'modular-robot-chassis', title_zh: '模块化机器人底盘', title_en: 'Modular Dual-Layer Robot Chassis & Controller', category: 'hybrid', difficulty: 4, cost_estimate: 145 },
  // Batch 2 (#29-#56)
  { number: 29, batch: 2, slug: 'magnetic-grid-desk-dock', title_zh: '磁吸模块化桌面坞站系统（GridDock）', title_en: 'GridDock: Magnetic Modular Desk Rail & Accessory Dock', category: '3d-print', difficulty: 2, cost_estimate: 130 },
  { number: 30, batch: 2, slug: 'foldable-pour-over-coffee-dripper', title_zh: '便携折叠手冲咖啡滤杯支架（PocketBrew）', title_en: 'PocketBrew: Collapsible Travel Pour-Over Coffee Stand', category: '3d-print', difficulty: 2, cost_estimate: 84 },
  { number: 31, batch: 2, slug: 'mini-cyclone-workbench-dust-extractor', title_zh: '桌面迷你旋风吸尘与焊烟净化器（CycloneBench）', title_en: 'CycloneBench: Desktop Mini Cyclone Dust & Solder Fume Extractor', category: '3d-print', difficulty: 3, cost_estimate: 291 },
  { number: 32, batch: 2, slug: 'cyberpunk-ramen-alley-booknook', title_zh: '赛博拉面微缩书立 Diorama（NeoRamen Nook）', title_en: 'NeoRamen Nook: Cyberpunk Ramen Alley 3D-Printable Book Nook', category: '3d-print', difficulty: 3, cost_estimate: 177 },
  { number: 33, batch: 2, slug: 'telescopic-camping-lantern-shell', title_zh: '伸缩折叠户外露营灯与三脚架套件（CampMast）', title_en: 'CampMast: Telescopic Outdoor Camping Lantern & Tripod Kit', category: '3d-print', difficulty: 3, cost_estimate: 137 },
  { number: 34, batch: 2, slug: 'pocket-precision-camera-slider', title_zh: '口袋级齿轮微距摄影滑轨与手机云台（MacroRail）', title_en: 'MacroRail: Pocket Geared Macro Photography Slider & Phone Rig', category: '3d-print', difficulty: 3, cost_estimate: 47 },
  { number: 35, batch: 2, slug: 'weighted-calming-capybara-plush', title_zh: '重力安抚水豚毛绒抱枕（含可拆热敷内胆）', title_en: 'CalmCapy: Weighted Calming Capybara Comfort Plush with Removable Warm Pack', category: 'plush', difficulty: 2, cost_estimate: 93 },
  { number: 36, batch: 2, slug: 'sprout-plant-pal-plush-set', title_zh: '可脱盆微笑多肉盆栽毛绒玩偶（SproutPal）', title_en: 'SproutPal: Removable Potted Succulent & Sprout Plush Set', category: 'plush', difficulty: 2, cost_estimate: 40 },
  { number: 37, batch: 2, slug: 'convertible-travel-neck-pillow-shiba', title_zh: '柴犬拉链变形旅行护颈枕（ShibaFlip）', title_en: 'ShibaFlip: Convertible Zip-Up Shiba Inu Travel Neck Pillow Plush', category: 'plush', difficulty: 3, cost_estimate: 100 },
  { number: 38, batch: 2, slug: 'pet-utility-raincoat-harness', title_zh: '中小型犬机能反光雨衣背带套装（RainPaws S/M）', title_en: 'RainPaws: Technical Waterproof Pet Raincoat & Harness Vest (S/M Sizes)', category: 'plush', difficulty: 3, cost_estimate: 209 },
  { number: 39, batch: 2, slug: 'desk-planetarium-solar-orrery', title_zh: '手摇日地月三球仪精密行星齿轮模型（HelioOrrery）', title_en: 'HelioOrrery: Hand-Crank Sun-Earth-Moon Mechanical Orrery', category: 'mechanical', difficulty: 4, cost_estimate: 73 },
  { number: 40, batch: 2, slug: 'sequential-escape-puzzle-box', title_zh: '七步机关密室解谜魔盒（ArcanaBox）', title_en: 'ArcanaBox: 7-Step Sequential Discovery Mechanical Puzzle Box', category: 'mechanical', difficulty: 4, cost_estimate: 29 },
  { number: 41, batch: 2, slug: 'kinetic-helix-optical-illusion-spinner', title_zh: '桌面螺旋视错觉动能雕塑（HelixWave）', title_en: 'HelixWave: Kinetic Helix Optical Illusion Desktop Sculpture', category: 'mechanical', difficulty: 3, cost_estimate: 74 },
  { number: 42, batch: 2, slug: 'micro-mechanical-split-flap-counter', title_zh: '纯机械手拨翻页计数牌（SplitFlap Counter）', title_en: 'SplitFlap Counter: 3-Digit Mechanical Split-Flap Desk Counter', category: 'mechanical', difficulty: 4, cost_estimate: 39 },
  { number: 43, batch: 2, slug: 'rp2040-macro-pad-rotary-studio', title_zh: 'RP2040 12键热插拔双旋钮宏键盘（MacroDeck）', title_en: 'MacroDeck: RP2040 12-Key Hot-Swap Dual-Encoder Macro Pad', category: 'electronics', difficulty: 3, cost_estimate: 108 },
  { number: 44, batch: 2, slug: 'pocket-midi-groovebox-synth', title_zh: '口袋级开源复音电子合成器（PocketSynth）', title_en: 'PocketSynth: Open-Source 4-Track Pocket Groovebox & MIDI Synth', category: 'electronics', difficulty: 4, cost_estimate: 117 },
  { number: 45, batch: 2, slug: 'offline-usb-password-vault-key', title_zh: '离线硬件密码与双因素密钥管家（ZeroVault USB）', title_en: 'ZeroVault USB: Air-Gapped Hardware Password Vault & TOTP Key', category: 'electronics', difficulty: 3, cost_estimate: 50 },
  { number: 46, batch: 2, slug: 'pocket-usb-pd-bench-power-supply', title_zh: '口袋 USB-PD 数控可调实验电源（MiniPSU）', title_en: 'MiniPSU: Pocket USB-PD Programmable Lab Power Supply (1–20V / 3A)', category: 'electronics', difficulty: 4, cost_estimate: 118 },
  { number: 47, batch: 2, slug: 'lora-meshtastic-pocket-communicator', title_zh: '离网 LoRa 口袋加密对讲机（MeshDeck）', title_en: 'MeshDeck: Off-Grid LoRa Mesh Pocket Communicator (QWERTY + E-Ink)', category: 'hybrid', difficulty: 5, cost_estimate: 210 },
  { number: 48, batch: 2, slug: 'literary-quote-epaper-desk-clock', title_zh: '文学名句水墨屏桌面时钟（QuoteClock）', title_en: 'QuoteClock: Literary Quote E-Paper Desk Clock', category: 'hybrid', difficulty: 4, cost_estimate: 202 },
  { number: 49, batch: 2, slug: 'kinetic-morse-flipdot-notifier', title_zh: '翻片莫尔斯电码桌面提示器（MorseDot）', title_en: 'MorseDot: Kinetic Mechanical Flip-Dot & Morse Code Desk Notifier', category: 'hybrid', difficulty: 4, cost_estimate: 196 },
  { number: 50, batch: 2, slug: 'contactless-mmwave-sleep-lamp', title_zh: '毫米波无接触助眠呼吸台灯（SleepHalo）', title_en: 'SleepHalo: Contactless mmWave Sleep & Circadian Bedside Lamp', category: 'hybrid', difficulty: 4, cost_estimate: 197 },
  { number: 51, batch: 2, slug: 'wireless-midi-gesture-cube', title_zh: '无线姿态感应音乐魔方控制器（PipoCube）', title_en: 'PipoCube: Wireless IMU Gesture & Motion MIDI/OSC Controller', category: 'hybrid', difficulty: 4, cost_estimate: 103 },
  { number: 52, batch: 2, slug: 'desktop-2axis-kinetic-sand-table', title_zh: '桌面迷你双轴磁力沙画禅意茶几（ZenSand Mini）', title_en: 'ZenSand Mini: Desktop 2-Axis Polar Kinetic Sand Art Table', category: 'hybrid', difficulty: 5, cost_estimate: 293 },
  { number: 53, batch: 2, slug: 'ai-voice-canvas-epaper-frame', title_zh: '语音生成 6 色水墨艺术画框（VoiceCanvas）', title_en: 'VoiceCanvas: Voice-to-Art 6-Color E-Paper Smart Wall Canvas', category: 'online-service', difficulty: 4, cost_estimate: 547 },
  { number: 54, batch: 2, slug: 'pocket-wifi-jtag-logic-analyzer', title_zh: 'WiFi 无线调试器与浏览器逻辑分析仪（AirProbe）', title_en: 'AirProbe: Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer', category: 'online-service', difficulty: 4, cost_estimate: 40 },
  { number: 55, batch: 2, slug: 'smart-coffee-roast-brew-scale', title_zh: '联网手冲咖啡流速称与云端风味日志（BrewFlow）', title_en: 'BrewFlow: Connected Pour-Over Coffee Flow Scale & Brew Journal', category: 'online-service', difficulty: 4, cost_estimate: 283 },
  { number: 56, batch: 2, slug: 'selfhosted-smart-mailbox-package-guard', title_zh: '自托管智能信箱与快递传感枢纽（MailGuard）', title_en: 'MailGuard: Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub', category: 'online-service', difficulty: 4, cost_estimate: 165 },
  // Batch 3 (#57-#104)
  { number: 57, batch: 3, slug: 'open-ble-item-tracker-tag', title_zh: "开源蓝牙防丢寻物标签（FindTag BLE）", title_en: "FindTag BLE: Open-Source Low-Power BLE Item Tracker & Proximity Beacon", category: 'electronics', difficulty: 3, cost_estimate: 37 },
  { number: 58, batch: 3, slug: 'usbc-pd-power-meter-tester', title_zh: "USB-C PD 3.1 140W 功率计与线缆检测仪（WattMeter PD）", title_en: "WattMeter PD: Inline USB-C PD 3.1 (28V/5A) Power Meter & E-Marker Tester", category: 'electronics', difficulty: 3, cost_estimate: 90 },
  { number: 59, batch: 3, slug: 'universal-battery-capacity-tester', title_zh: "四通道万能电池内阻与容量测试仪（CellCheck Pro）", title_en: "CellCheck Pro: 4-Channel Smart AA/AAA/18650 Battery Capacity & IR Analyzer", category: 'electronics', difficulty: 3, cost_estimate: 90 },
  { number: 60, batch: 3, slug: 'ble-wifi-obd2-car-scanner', title_zh: "开源蓝牙/Wi-Fi 汽车 OBD2 故障诊断仪（AutoScan OBD2）", title_en: "AutoScan OBD2: Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner", category: 'electronics', difficulty: 3, cost_estimate: 38 },
  { number: 61, batch: 3, slug: 'usbc-dual-host-kvm-switch', title_zh: "双主机桌面 USB-C/USB3 外设一键 KVM 切换器（KVM-Switch 2C）", title_en: "KVM-Switch 2C: Dual-Host 4-Port USB Peripheral Switch with Hotkey & OLED", category: 'electronics', difficulty: 4, cost_estimate: 85 },
  { number: 62, batch: 3, slug: 'digital-white-noise-sleep-machine', title_zh: "无循环数字白噪音与风扇助眠仪（SoundCalm Mini）", title_en: "SoundCalm Mini: Non-Looping Procedural White/Pink/Brown Noise Sleep Machine", category: 'electronics', difficulty: 3, cost_estimate: 65 },
  { number: 63, batch: 3, slug: 'usb-headphone-dac-amp', title_zh: "桌面 Hi-Fi USB-C 解码耳机放大器（HiFiDesk DAC）", title_en: "HiFiDesk DAC: 32-Bit/384kHz USB-C Audiophile Headphone DAC & Pre-Amp", category: 'electronics', difficulty: 4, cost_estimate: 268 },
  { number: 64, batch: 3, slug: 'smart-pocket-digital-multimeter', title_zh: "口袋智能自动量程低压数字万用表（PocketMeter DMM）", title_en: "PocketMeter DMM: Safe Low-Voltage Auto-Ranging Smart Pocket Multimeter", category: 'electronics', difficulty: 4, cost_estimate: 103 },
  { number: 65, batch: 3, slug: 'wifi-camera-streaming-tally-light', title_zh: "相机热靴与桌面 Wi-Fi 直播提示灯（AirTally OBS）", title_en: "AirTally OBS: Wireless Wi-Fi Camera Hot-Shoe & Desk OBS Tally Light", category: 'electronics', difficulty: 3, cost_estimate: 47 },
  { number: 66, batch: 3, slug: 'universal-smart-ir-tv-remote-hub', title_zh: "360° 全向智能红外万能遥控中枢（IR-Blaster Hub）", title_en: "IR-Blaster Hub: 360-Degree Wi-Fi Universal Smart TV & AC IR Remote Hub", category: 'electronics', difficulty: 3, cost_estimate: 46 },
  { number: 67, batch: 3, slug: 'smart-electric-precision-screwdriver-ctrl', title_zh: "智能定扭力电动精密螺丝刀驱动套件（SpinDrive Mini）", title_en: "SpinDrive Mini: Torque-Limiting Smart Electric Precision Screwdriver Controller", category: 'electronics', difficulty: 3, cost_estimate: 70 },
  { number: 68, batch: 3, slug: 'bluetooth-car-fm-aux-transmitter', title_zh: "老车无损蓝牙转 FM/AUX 车载音频桥接器（FM-Link Car）", title_en: "FM-Link Car: Open-Source Bluetooth A2DP to Stereo FM/AUX Car Adapter & Voltage Monitor", category: 'electronics', difficulty: 3, cost_estimate: 97 },
  { number: 69, batch: 3, slug: 'noaa-fm-emergency-weather-radio', title_zh: "太阳能应急气象波段收音机与信标（SolarAlert Radio）", title_en: "SolarAlert Radio: Open-Source FM/AM/NOAA Weather Band Emergency Solar Radio", category: 'electronics', difficulty: 4, cost_estimate: 138 },
  { number: 70, batch: 3, slug: 'tof-digital-laser-distance-meter', title_zh: "口袋激光测距仪与电子水平尺（LaserTape Mini）", title_en: "LaserTape Mini: Pocket Time-of-Flight Laser Distance Meter & Digital Level", category: 'electronics', difficulty: 3, cost_estimate: 93 },
  { number: 71, batch: 3, slug: 'smart-ultrasonic-cleaner-controller', title_zh: "智能除气定时超声波清洗机控制模组（CleanTimer Ultra）", title_en: "CleanTimer Ultra: Smart Degas/Sweep Digital Ultrasonic Cleaner Controller", category: 'electronics', difficulty: 4, cost_estimate: 123 },
  { number: 72, batch: 3, slug: 'gravity-flip-productivity-cube-timer', title_zh: "重力翻转六面体专注计时魔方（StudyFocus Flip）", title_en: "StudyFocus Flip: Gravity-Flip 6-Face Haptic Productivity Cube Timer", category: 'electronics', difficulty: 3, cost_estimate: 93 },
  { number: 73, batch: 3, slug: 'open-lcd-key-stream-deck', title_zh: "开源彩屏图标直播快捷键控台（StreamKey LCD）", title_en: "StreamKey LCD: 6-Key Color IPS Icon Macro Stream Deck", category: 'hybrid', difficulty: 4, cost_estimate: 145 },
  { number: 74, batch: 3, slug: 'ambient-rgbic-tv-monitor-backlight', title_zh: "屏幕色彩同步 RGBIC 氛围背光灯控系统（BiasSync TV）", title_en: "BiasSync TV: Screen-Synced RGBIC Monitor & TV Ambient Backlight Kit", category: 'hybrid', difficulty: 4, cost_estimate: 207 },
  { number: 75, batch: 3, slug: 'pan-tilt-ai-tracking-webcam-gimbal', title_zh: "AI 人脸追踪双轴桌面云台摄像头座（TrackCam AI）", title_en: "TrackCam AI: 2-Axis Pan-Tilt AI Auto-Tracking Desk Webcam Gimbal", category: 'hybrid', difficulty: 5, cost_estimate: 262 },
  { number: 76, batch: 3, slug: 'open-esp32-retro-handheld-console', title_zh: "复古竖版开源掌上游戏机（PocketBit Retro）", title_en: "PocketBit Retro: Open-Source Vertical Pocket Retro Handheld Console (ESP32-S3)", category: 'hybrid', difficulty: 5, cost_estimate: 178 },
  { number: 77, batch: 3, slug: 'wireless-smart-meat-bbq-thermometer', title_zh: "无线双探针智能烤肉烹饪温度计底座（RoastProbe BLE）", title_en: "RoastProbe BLE: Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub", category: 'hybrid', difficulty: 4, cost_estimate: 221 },
  { number: 78, batch: 3, slug: 'pocket-bluetooth-thermal-label-printer', title_zh: "口袋蓝牙无线热敏标签打印机（LabelSnap BT）", title_en: "LabelSnap BT: Pocket Wireless Bluetooth Thermal Label & QR Maker", category: 'hybrid', difficulty: 5, cost_estimate: 262 },
  { number: 79, batch: 3, slug: 'studio-usb-condenser-mic-shockmount', title_zh: "桌面 USB 广播级电容麦克风与防震架（QuadMic USB）", title_en: "QuadMic USB: Studio USB-C Condenser Streaming Microphone with Tap-to-Mute & Shockmount", category: 'hybrid', difficulty: 4, cost_estimate: 378 },
  { number: 80, batch: 3, slug: 'digital-portable-tire-pressure-inflator-gauge', title_zh: "无线数显定压停机胎压表与充气控制器（AirGauge Tire）", title_en: "AirGauge Tire: Digital Auto-Shutoff Portable Tire Pressure Gauge & Inflator Controller", category: 'hybrid', difficulty: 5, cost_estimate: 411 },
  { number: 81, batch: 3, slug: 'matter-wifi-energy-monitoring-plug', title_zh: "自托管多路 DC/USB-PD 电量计量智能排插（SmartPlug Meter）", title_en: "SmartPlug Meter: Self-Hosted Multi-Channel USB-PD/DC Energy Monitoring Smart Strip", category: 'online-service', difficulty: 4, cost_estimate: 194 },
  { number: 82, batch: 3, slug: 'wifi-water-leak-freeze-detector-hub', title_zh: "自托管厨卫漏水与低温防冻传感告警系统（AquaGuard Hub）", title_en: "AquaGuard Hub: Self-Hosted Wi-Fi Water Leak & Pipe Freeze Detector System", category: 'online-service', difficulty: 4, cost_estimate: 158 },
  { number: 83, batch: 3, slug: 'open-smart-dial-thermostat-hub', title_zh: "开源旋钮圆形屏智能温控器（HaloThermostat）", title_en: "HaloThermostat: Open-Source Rotary-Bezel Smart Wall Thermostat & Comfort Hub", category: 'online-service', difficulty: 5, cost_estimate: 866 },
  { number: 84, batch: 3, slug: 'wifi-touch-cloud-digital-photo-frame', title_zh: "零订阅家庭 Wi-Fi 云端电子相框（MemoFrame WiFi）", title_en: "MemoFrame WiFi: Zero-Subscription Self-Hosted Family Wi-Fi Digital Photo Frame", category: 'online-service', difficulty: 4, cost_estimate: 497 },
  { number: 85, batch: 3, slug: 'local-privacy-baby-pet-monitor', title_zh: "零云端局域网隐私母婴与宠物看护仪（NurseryGuard Local）", title_en: "NurseryGuard Local: Zero-Cloud LAN Privacy Baby & Pet Video/Cry Monitor", category: 'online-service', difficulty: 4, cost_estimate: 342 },
  { number: 86, batch: 3, slug: 'smart-desktop-gan-charging-hub-monitor', title_zh: "桌面 4 口智能 USB-C 功率分配与监控充电站（DockPower 140）", title_en: "DockPower 140: Smart 4-Port Desktop USB-C PD Charging Station & Telemetry Hub", category: 'online-service', difficulty: 5, cost_estimate: 417 },
  { number: 87, batch: 3, slug: 'active-fan-laptop-cooling-riser', title_zh: "折叠主动双风扇笔记本散热增高架（AeroCool Stand）", title_en: "AeroCool Stand: Foldable 6-Angle Laptop Riser with Dual 80mm Fan Plenum", category: '3d-print', difficulty: 3, cost_estimate: 122 },
  { number: 88, batch: 3, slug: 'magsafe-car-vent-dash-gimbal-mount', title_zh: "锁扣式 MagSafe 车载出风口与中控磁吸支架（MagVent Pro）", title_en: "MagVent Pro: Locking-Hook MagSafe Car Vent & Dashboard Ball-Joint Phone Mount", category: '3d-print', difficulty: 2, cost_estimate: 48 },
  { number: 89, batch: 3, slug: 'dual-game-controller-headset-dock', title_zh: "双游戏手柄与头戴耳机一体化充电展示座（DualCharge Rig）", title_en: "DualCharge Rig: Dual Gamepad & Gaming Headset Desktop Charging Tower", category: '3d-print', difficulty: 2, cost_estimate: 210 },
  { number: 90, batch: 3, slug: 'rugged-airtag-bike-collar-luggage-mounts', title_zh: "防丢器四合一隐蔽固定装甲套装（TagArmor Pack）", title_en: "TagArmor Pack: 4-in-1 Rugged Tracker Mount Kit (Bike, Pet Collar, Luggage, Magnetic)", category: '3d-print', difficulty: 2, cost_estimate: 35 },
  { number: 91, batch: 3, slug: 'modular-underdesk-power-strip-cable-tray', title_zh: "模块化免打孔桌下排插与电源砖理线笼（BrickTidy Dock）", title_en: "BrickTidy Dock: Modular No-Drill Under-Desk Power Strip & Brick Management System", category: '3d-print', difficulty: 2, cost_estimate: 101 },
  { number: 92, batch: 3, slug: 'wireless-earbuds-watch-travel-charging-valet', title_zh: "口袋折叠三合一差旅无线充电立架（EarPod Valet）", title_en: "EarPod Valet: Pocket Fold-Flat 3-in-1 Phone, Watch & Earbuds Travel Charging Stand", category: '3d-print', difficulty: 2, cost_estimate: 228 },
  { number: 93, batch: 3, slug: 'desktop-studio-monitor-speaker-stands', title_zh: "15° 声学避震桌面监听音箱支架对（AcoustiTilt Pair）", title_en: "AcoustiTilt Pair: 15-Degree Acoustic Isolation Desktop Studio Monitor Speaker Stands", category: '3d-print', difficulty: 2, cost_estimate: 57 },
  { number: 94, batch: 3, slug: 'sculpted-audiophile-headphone-amp-stand', title_zh: "雕塑感护头梁头戴耳机与耳放收纳支架（Headphone Arch）", title_en: "Headphone Arch: Contoured Headband-Saving Over-Ear Headphone & DAC Stand", category: '3d-print', difficulty: 2, cost_estimate: 40 },
  { number: 95, batch: 3, slug: 'vertical-laptop-usbc-hub-dock-tower', title_zh: "立式双槽笔记本与 USB-C 扩展坞集成塔（DeskHub Tower）", title_en: "DeskHub Tower: Weighted Vertical Dual-Laptop & USB-C Hub Integration Dock", category: '3d-print', difficulty: 2, cost_estimate: 198 },
  { number: 96, batch: 3, slug: 'modular-smartphone-vlog-cage-ringlight-mount', title_zh: "模块化手机电影摄影提笼与补光支架（CamRing Rig）", title_en: "CamRing Rig: Modular Dual-Handle Smartphone Cinema Vlog Cage & Accessory Mount", category: '3d-print', difficulty: 3, cost_estimate: 130 },
  { number: 97, batch: 3, slug: 'low-profile-articulated-mic-webcam-boom-arm', title_zh: "低矮隐藏走线广播麦克风与摄像头悬臂架（BoomArm Studio）", title_en: "BoomArm Studio: Low-Profile Articulated Mic & Webcam Desk Boom Arm", category: 'mechanical', difficulty: 4, cost_estimate: 415 },
  { number: 98, batch: 3, slug: 'mechanical-keyboard-switch-lubing-tester-station', title_zh: "机械键盘九轴试轴与 24 位润轴精密机械工作台（SwitchLab 9）", title_en: "SwitchLab 9: Mechanical Keyboard 9-Switch Tester, Dual Opener & 24-Slot Lubing Station", category: 'mechanical', difficulty: 3, cost_estimate: 59 },
  { number: 99, batch: 3, slug: 'cinema-camera-lens-geared-follow-focus', title_zh: "电影镜头 0.8 模数行星齿轮跟焦器（FollowFocus Gear）", title_en: "FollowFocus Gear: 0.8-Mod Cinema Camera Lens Geared Follow Focus with A/B Hard Stops", category: 'mechanical', difficulty: 4, cost_estimate: 117 },
  { number: 100, batch: 3, slug: 'counterbalanced-tablet-portable-monitor-stand', title_zh: "齿轮阻尼平板与便携显示器悬臂支架（VesaTilt Arm）", title_en: "VesaTilt Arm: Geared Friction-Clutch Cantilever Stand for Tablets & Portable Monitors", category: 'mechanical', difficulty: 4, cost_estimate: 490 },
  { number: 101, batch: 3, slug: 'manual-gear-vinyl-record-cleaner-stand', title_zh: "手摇行星齿轮黑胶唱片湿洗机与晾干架（VinylSpin Clean）", title_en: "VinylSpin Clean: Hand-Cranked Geared Vinyl Record Wet-Washer & Folding Drying Rack", category: 'mechanical', difficulty: 4, cost_estimate: 385 },
  { number: 102, batch: 3, slug: 'ergonomic-plush-tablet-ereader-pillow-stand', title_zh: "人体工学三视角平板与电子书靠枕支架（PillowTab Stand）", title_en: "PillowTab Stand: Ergonomic 3-Angle Plush Tablet, Kindle & Switch Lap Pillow Stand", category: 'plush', difficulty: 2, cost_estimate: 82 },
  { number: 103, batch: 3, slug: 'padded-handheld-console-travel-pouch', title_zh: "绗缝加厚掌机防撞便携保护软包（DeckCozy Sleeve）", title_en: "DeckCozy Sleeve: Quilted Padded Travel Plush Pouch for Switch & Retro Handhelds", category: 'plush', difficulty: 3, cost_estimate: 64 },
  { number: 104, batch: 3, slug: 'plush-tech-cable-charger-organizer-roll', title_zh: "蓬松云朵差旅数码充电与线材收纳卷（CableBuddy Roll）", title_en: "CableBuddy Roll: Padded Plush Tech Travel Cable, GaN Charger & Earbuds Organizer Roll", category: 'plush', difficulty: 2, cost_estimate: 70 },
];

// Supplemental real-cost BOM breakdowns for JLCPCB/LCSC part-only BOMs (sourced from each project's REPORT.md)
const REAL_BOM_OVERRIDES = {
  'esp32-pomodoro-timer': [
    { name_zh: 'ESP32-C3-MINI-1-N4 主控模组', name_en: 'ESP32-C3-MINI-1-N4 MCU Module', qty: 1, unit: 'pcs', unit_price: 15 },
    { name_zh: '0.96寸 I2C OLED 显示屏', name_en: '0.96" I2C OLED Display', qty: 1, unit: 'pcs', unit_price: 9 },
    { name_zh: '旋转编码器 + WS2812B LED + 蜂鸣器', name_en: 'Rotary Encoder + WS2812B LEDs + Buzzer', qty: 1, unit: 'set', unit_price: 7 },
    { name_zh: 'TP4056/DW01A 充放电保护及贴片阻容件', name_en: 'TP4056/DW01A Power Path & SMD Passives', qty: 1, unit: 'set', unit_price: 8 },
    { name_zh: '双层打样 PCB (嘉立创 Gerber)', name_en: '2-Layer PCB (JLCPCB Gerber)', qty: 1, unit: 'pcs', unit_price: 6 },
  ],
  'esp32-env-monitor': [
    { name_zh: 'ESP32-S3-MINI-1-N8 主控模组', name_en: 'ESP32-S3-MINI-1-N8 MCU Module', qty: 1, unit: 'pcs', unit_price: 22 },
    { name_zh: 'BME280 温湿度气压传感器', name_en: 'BME280 Temp/Humidity/Pressure Sensor', qty: 1, unit: 'pcs', unit_price: 12 },
    { name_zh: 'BH1750 光照传感器 + PMS5003 PM2.5 模组', name_en: 'BH1750 Light Sensor + PMS5003 PM2.5 Module', qty: 1, unit: 'set', unit_price: 32 },
    { name_zh: 'OLED 屏 + 60×45mm 双层 PCB 及贴片外围件', name_en: 'OLED + 60x45mm 2-Layer PCB & SMD Passives', qty: 1, unit: 'set', unit_price: 19 },
  ],
  'led-matrix-badge': [
    { name_zh: 'ESP32-C3-MINI-1-N4 主控模组', name_en: 'ESP32-C3-MINI-1-N4 MCU Module', qty: 1, unit: 'pcs', unit_price: 22 },
    { name_zh: 'WS2812B-2020 全彩 LED (8×8 矩阵)', name_en: 'WS2812B-2020 RGB LEDs (8x8 Matrix)', qty: 64, unit: 'pcs', unit_price: 0.65 },
    { name_zh: '三轴加速度计/IMU (MPU-6050 或 SC7A20)', name_en: 'IMU / 3-Axis Accelerometer (MPU-6050 / SC7A20)', qty: 1, unit: 'pcs', unit_price: 6 },
    { name_zh: 'USB-C 锂电充放电保护与 50×50mm PCB', name_en: 'USB-C LiPo Charger & 50x50mm PCB', qty: 1, unit: 'set', unit_price: 6 },
  ],
  'esp32-bluetooth-speaker': [
    { name_zh: 'ESP32-WROOM-32E 经典蓝牙主控模组', name_en: 'ESP32-WROOM-32E Classic BT MCU Module', qty: 1, unit: 'pcs', unit_price: 18 },
    { name_zh: '双路 MAX98357A I2S 功放 + PCM5102A DAC', name_en: 'Dual MAX98357A I2S Amps + PCM5102A DAC', qty: 1, unit: 'set', unit_price: 28 },
    { name_zh: '80×50mm 双层 PCB + 18650 充放电及贴片件', name_en: '80x50mm 2-Layer PCB + 18650 Charger & SMDs', qty: 1, unit: 'set', unit_price: 23 },
    { name_zh: '18650 锂电池 + 双扬声器单元', name_en: '18650 Li-ion Cell + Stereo Speakers', qty: 1, unit: 'set', unit_price: 22 },
  ],
  'wooden-marble-run-track': [
    { name_zh: '3 mm 椴木胶合板激光切割件 (19 件轨道结构)', name_en: '3mm Basswood Plywood Laser-Cut Parts (19 pcs)', qty: 1, unit: 'set', unit_price: 12 },
    { name_zh: 'PLA 3D 打印连接件与闸门 (14 件)', name_en: '3D-Printed PLA Brackets & Gates (14 pcs)', qty: 1, unit: 'set', unit_price: 4 },
    { name_zh: 'Ø12–16 mm 钢珠/玻璃弹珠 + 木工白乳胶', name_en: '12-16mm Steel/Glass Marbles + Wood Glue', qty: 1, unit: 'set', unit_price: 4 },
  ],
  'desktop-air-quality-lamp-enclosure': [
    { name_zh: 'PLA 底座/灯盘 + 半透明 PETG 柔光灯罩 (~88g)', name_en: 'PLA Base & Translucent PETG Diffuser (~88g)', qty: 1, unit: 'set', unit_price: 8 },
    { name_zh: 'ESP32-C3 SuperMini 主控板', name_en: 'ESP32-C3 SuperMini Board', qty: 1, unit: 'pcs', unit_price: 15 },
    { name_zh: 'PMS5003 激光 PM2.5 粉尘传感器', name_en: 'PMS5003 Laser PM2.5 Sensor', qty: 1, unit: 'pcs', unit_price: 52 },
    { name_zh: 'Ø50mm 12× WS2812B LED 灯环 + 线材紧固件', name_en: '50mm 12x WS2812B Ring + Hardware', qty: 1, unit: 'set', unit_price: 10 },
  ],
  'eink-weather-frame-enclosure': [
    { name_zh: 'PLA 3D 打印桌立相框壳体 (~47g)', name_en: '3D-Printed PLA Desk Frame (~47g)', qty: 1, unit: 'set', unit_price: 5 },
    { name_zh: '2.9 寸 296×128 黑白红三色电子墨水屏', name_en: '2.9" 296x128 Tri-Color E-Ink Display', qty: 1, unit: 'pcs', unit_price: 62 },
    { name_zh: 'ESP32-C3 主控板 + 锂电池与开关', name_en: 'ESP32-C3 MCU + LiPo Battery & Switch', qty: 1, unit: 'set', unit_price: 28 },
  ],
  'wifi-pixel-clock-enclosure': [
    { name_zh: 'PLA 3D 打印蜂巢防串光壳体 (~416g)', name_en: '3D-Printed PLA Honeycomb Louver Enclosure (~416g)', qty: 1, unit: 'set', unit_price: 20 },
    { name_zh: '16×16 WS2812B 柔性 LED 像素矩阵屏', name_en: '16x16 WS2812B Flexible LED Matrix', qty: 1, unit: 'pcs', unit_price: 55 },
    { name_zh: 'ESP32 主控板 + 5V 电源与电子外围件', name_en: 'ESP32 MCU + 5V PSU & Electronics', qty: 1, unit: 'set', unit_price: 40 },
  ],
  'pet-auto-feeder-enclosure': [
    { name_zh: 'PETG 3D 打印 500 mL 粮仓与闸门结构 (~376g)', name_en: '3D-Printed PETG 500mL Hopper & Gate (~376g)', qty: 1, unit: 'set', unit_price: 15 },
    { name_zh: 'ESP32 主控板 + MG996R/SG90 舵机', name_en: 'ESP32 MCU + Servo Motor', qty: 1, unit: 'set', unit_price: 35 },
    { name_zh: '红外对射落粮防堵传感器 + 电源与按键', name_en: 'IR Drop-Detection Sensor + PSU & Button', qty: 1, unit: 'set', unit_price: 30 },
  ],
  'smart-doorbell-enclosure': [
    { name_zh: 'PETG/ASA 防雨壁挂壳体三件套 (~73g)', name_en: 'PETG/ASA Weather-Resistant Enclosure (~73g)', qty: 1, unit: 'set', unit_price: 8 },
    { name_zh: 'ESP32-CAM 摄像头模组 + 麦克风/功放套件', name_en: 'ESP32-CAM Module + Mic/Speaker Audio Kit', qty: 1, unit: 'set', unit_price: 55 },
    { name_zh: 'MicroSD 存储卡 + 按键、防水垫与供电模块', name_en: 'MicroSD Card + Button, Seal & Power Module', qty: 1, unit: 'set', unit_price: 27 },
  ],
  'garden-waterer-controller-box': [
    { name_zh: 'PETG IP54 DIN 导轨控制盒与透明观察盖 (~174g)', name_en: 'PETG IP54 DIN-Rail Control Box (~174g)', qty: 1, unit: 'set', unit_price: 10 },
    { name_zh: 'ESP32 主控板 + 4 路电磁阀 MOSFET 驱动电路', name_en: 'ESP32 MCU + 4-Zone Valve Driver Circuit', qty: 1, unit: 'set', unit_price: 45 },
    { name_zh: '电容式土壤湿度传感器 + 12V 电磁阀与电源', name_en: 'Capacitive Soil Sensors + 12V Valves & PSU', qty: 1, unit: 'set', unit_price: 65 },
  ],
  'iot-aquarium-controller-ip65-case': [
    { name_zh: 'PETG IP65 防水底壳 + 透明盖 + O 型圈 (~192g)', name_en: 'PETG IP65 Enclosure + Clear Lid & O-Ring', qty: 1, unit: 'set', unit_price: 12 },
    { name_zh: '80×60mm 双层控制器 PCB 与 72 颗贴片件 (JLCPCB)', name_en: '80x60mm 2-Layer Controller PCB & SMDs (JLCPCB)', qty: 1, unit: 'set', unit_price: 55 },
    { name_zh: 'DS18B20 防水水温探头 + pH 探头与继电器', name_en: 'Waterproof DS18B20 Probe + pH Probe & Relays', qty: 1, unit: 'set', unit_price: 43 },
  ],
  'modular-robot-chassis': [
    { name_zh: 'PLA/PETG Ø150mm 双层底盘打印件', name_en: '3D-Printed 150mm Dual-Deck Chassis Parts', qty: 1, unit: 'set', unit_price: 20 },
    { name_zh: 'N20 编码器减速电机 + Ø65mm 轮组', name_en: 'N20 Encoder Gear Motors + 65mm Wheels', qty: 2, unit: 'pcs', unit_price: 22 },
    { name_zh: '88×68mm ESP32 电机驱动与传感器扩展板 (KiCad)', name_en: '88x68mm ESP32 Motor & Sensor PCB (KiCad)', qty: 1, unit: 'set', unit_price: 45 },
    { name_zh: 'HC-SR04 超声波 + 红外巡线 + 双节 18650 供电', name_en: 'HC-SR04 Ultrasonic + IR Line + 2x18650 Power', qty: 1, unit: 'set', unit_price: 36 },
  ],
};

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
    } else {
      if (ch === '"') inQ = true;
      else if (ch === ',') { out.push(cur.trim()); cur = ''; }
      else cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

function numVal(raw, fallback = 0) {
  if (raw === undefined || raw === null) return fallback;
  const m = String(raw).replace(/,/g, '').match(/-?\d+(?:\.\d+)?/);
  return m ? Number(m[0]) : fallback;
}

function parseBomFromCsv(slug, csvPath) {
  if (REAL_BOM_OVERRIDES[slug]) return REAL_BOM_OVERRIDES[slug];
  if (!fs.existsSync(csvPath)) return [];
  const raw = fs.readFileSync(csvPath, 'utf8').replace(/^﻿/, '');
  const lines = raw.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return [];
  const hdr = parseCsvLine(lines[0]).map((h) => h.toLowerCase());
  const rows = lines.slice(1).map(parseCsvLine);

  const items = [];
  for (const r of rows) {
    const joined = r.join(' ');
    if (/总计|合计|total|自备工具|可选工具|选用/i.test(r[0] + ' ' + (r[1] || ''))) continue;

    // Batch 2 & 3 standardized BOM: item,spec,qty,unit,unit_price_cny,subtotal_cny,source_note
    if (hdr[0] === 'item' && hdr[1] === 'spec') {
      const rawName = (r[0] || '').trim();
      const spec = (r[1] || '').trim();
      const note = (r[6] || '').trim();
      if (!rawName) continue;
      if (slug === 'padded-handheld-console-travel-pouch' && !/^M\s*\|/.test(rawName)) continue;
      const qtyRaw = numVal(r[2], 1);
      if (qtyRaw <= 0) continue; // skip optional mutually-exclusive qty=0 rows
      if (/方案\s*B|可选|二选一.*备选|optional\s*alt/i.test(`${rawName} ${spec} ${note}`)) continue;
      const unit = (r[3] || 'pcs').slice(0, 20);
      const up = Math.max(0, numVal(r[4], 0));
      const sub = Math.max(0, numVal(r[5], up * qtyRaw));
      const unit_price = up > 0 ? Number(up.toFixed(2)) : Number((sub / qtyRaw).toFixed(2));
      const parts = rawName.split(/\s*\/\s*/);
      const baseZh = parts[0];
      const baseEn = parts[1] || parts[0];
      const shortSpec = spec ? ` (${spec.slice(0, 55)})` : '';
      const name_zh = `${baseZh}${shortSpec}`.slice(0, 115);
      const name_en = `${baseEn}${shortSpec}`.slice(0, 115);
      items.push({ name_zh, name_en, qty: qtyRaw, unit, unit_price });
      continue;
    }

    // Standard Batch 1 item,qty,unit,est_cost_cny,notes
    if (hdr[0] === 'item') {
      const rawName = r[0] || '';
      const parts = rawName.split(/\s*\/\s*/);
      const name_zh = parts[0].slice(0, 115);
      const name_en = (parts[1] || parts[0]).slice(0, 115);
      const qty = Math.max(0.01, numVal(r[1], 1));
      const unit = (r[2] || 'pcs').slice(0, 20);
      const totalOrUnit = Math.max(0, numVal(r[3], 0));
      // Most simple BOMs list est_cost_cny as line subtotal
      const unit_price = qty > 0 ? Number((totalOrUnit / qty).toFixed(2)) : totalOrUnit;
      if (name_zh) items.push({ name_zh, name_en, qty, unit, unit_price });
      continue;
    }

    // #06: ID,部件,Item,规格 Specification,数量 Qty,单位 Unit,估计单价 CNY,估计小计 CNY,备注 Notes
    if (hdr[0] === 'id' && hdr[1] === '部件') {
      const qty = Math.max(0.01, numVal(r[4], 1));
      const unit = (r[5] || 'pcs').slice(0, 20);
      const up = Math.max(0, numVal(r[6], 0));
      items.push({ name_zh: (r[1] || r[2]).slice(0, 115), name_en: (r[2] || r[1]).slice(0, 115), qty, unit, unit_price: up });
      continue;
    }

    // #07: 采购项,颜色及规格,部位,实裁片数,采购参考,单只裁片净耗或建议起填,参考金额（元）
    if (hdr[0] === '采购项') {
      const cost = Math.max(0, numVal(r[6], 0));
      const name = `${r[0]} (${r[1]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty: 1, unit: 'set', unit_price: cost });
      continue;
    }

    // #08: 项,物料或工序,规格或部位,每只数量,单位,假设单价（元）,金额（元）
    if (hdr[0] === '项') {
      const qty = Math.max(0.01, numVal(r[3], 1));
      const unit = (r[4] || 'pcs').slice(0, 20);
      const up = Math.max(0, numVal(r[5], 0));
      const name = `${r[1]} (${r[2]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit, unit_price: up });
      continue;
    }

    // #09: 编号,名称,材料或规格,数量,单位,...,分摊估价CNY
    if (hdr[0] === '编号' && hdr[1] === '名称') {
      const qty = Math.max(0.01, numVal(r[3], 1));
      const unit = (r[4] || 'pcs').slice(0, 20);
      const sub = Math.max(0, numVal(r[9], 0));
      const name = `${r[1]} — ${r[2]}`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit, unit_price: Number((sub / qty).toFixed(2)) });
      continue;
    }

    // #10: 尺码,编号,部位,材料,...,分摊金额_元 (use M size as primary BOM)
    if (hdr[0] === '尺码') {
      if (r[0] !== 'M') continue;
      const qty = Math.max(0.01, numVal(r[7], 1));
      const unit = (r[8] || 'pcs').slice(0, 20);
      const sub = Math.max(0, numVal(r[14], 0));
      const name = `${r[2]} (${r[3]} ${r[4]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit, unit_price: Number((sub / qty).toFixed(2)) });
      continue;
    }


    // #19: category,designator,part_name,spec,...,qty,unit_price_cny_100,...
    if (hdr[0] === 'category' && hdr[2] === 'part_name') {
      const qty = Math.max(0.01, numVal(r[6], 1));
      const up = Math.max(0, numVal(r[7], 0));
      const name = `${r[2]} (${r[0]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit: 'pcs', unit_price: up });
      continue;
    }

    // #25: 位号,名称,规格,数量,估价(元),说明
    if (hdr[0] === '位号') {
      const qty = Math.max(0.01, numVal(r[3], 1));
      const sub = Math.max(0, numVal(r[4], 0));
      const name = `${r[1]} (${r[2]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit: 'pcs', unit_price: Number((sub / qty).toFixed(2)) });
      continue;
    }

    // #30: 编号,部件,数量,材料,主色建议,...,估算_元
    if (hdr[0] === '编号' && hdr[1] === '部件') {
      const qty = Math.max(0.01, numVal(r[2], 1));
      const sub = Math.max(0, numVal(r[15], 0));
      const name = `${r[0]} ${r[1]} (${r[3]}/${r[4]})`.slice(0, 115);
      items.push({ name_zh: name, name_en: name, qty, unit: 'pcs', unit_price: Number((sub / qty).toFixed(2)) });
      continue;
    }
  }
  return items.slice(0, 40);
}

function extractReadmeDescriptions(readmePath, fallbackZh, fallbackEn) {
  if (!fs.existsSync(readmePath)) return { desc_zh: fallbackZh, desc_en: fallbackEn };
  const txt = fs.readFileSync(readmePath, 'utf8');
  const mZh = txt.match(/- \*\*中文\*\*：(.+)/);
  const mEn = txt.match(/- \*\*English\*\*：(.+)/);
  const zh = (mZh ? mZh[1].trim() : fallbackZh) + '（MIT 协议开源，完整源文件与组装文档见 GitHub 仓库。）';
  const en = (mEn ? mEn[1].trim() : fallbackEn) + ' (MIT open-source license; full source files and build guides on GitHub.)';
  return { desc_zh: zh.slice(0, 4800), desc_en: en.slice(0, 4800) };
}

function walkFiles(dir) {
  const res = [];
  if (!fs.existsSync(dir)) return res;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) res.push(...walkFiles(full));
    else if (ent.isFile()) res.push(full);
  }
  return res;
}

function pickModels(projDir) {
  const modelsRoot = path.join(projDir, 'hardware', '3d-models');
  if (!fs.existsSync(modelsRoot)) return { glb: null, stl: null };

  // Prefer top-level GLBs first (all Batch 2 GLBs are <= 15 MB; Batch 1 #03 is 17 MB)
  const topFiles = fs.readdirSync(modelsRoot)
    .map((n) => path.join(modelsRoot, n))
    .filter((f) => fs.statSync(f).isFile() && fs.statSync(f).size <= 25_000_000);
  const topGlbs = topFiles.filter((f) => f.toLowerCase().endsWith('.glb'));
  const preferredGlbOrder = ['assembly.glb', 'model.glb', 'draped.glb', 'model_inflated.glb'];
  let glb = null;
  for (const pref of preferredGlbOrder) {
    const hit = topGlbs.find((f) => path.basename(f) === pref);
    if (hit) { glb = hit; break; }
  }
  if (!glb) {
    const asmHit = topGlbs.find((f) => /assembly/i.test(path.basename(f)));
    glb = asmHit || topGlbs[0] || null;
  }

  // Pick a clean representative printable STL (10 KB - 14.5 MB) for manufacturing preview
  const allStls = walkFiles(modelsRoot)
    .filter((f) => f.toLowerCase().endsWith('.stl'))
    .map((f) => ({ f, size: fs.statSync(f).size }))
    .filter((x) => x.size > 10 * 1024 && x.size <= 14_500_000)
    .sort((a, b) => {
      // Prefer main body/case/base/wheel/frame/keel over tiny fit tests
      const score = (p) => {
        const bn = path.basename(p).toLowerCase();
        if (/fit|test|pin|spacer|clip|lock/.test(bn)) return 10;
        if (/bottom|base|body|frame|keel|wheel|deck|lower|front|cell_1|humpback|assembly|chassis|rail|hood|case|cover|shell|plate|fascia/.test(bn)) return 1;
        return 5;
      };
      return score(a.f) - score(b.f) || b.size - a.size;
    });
  const stl = allStls.length ? allStls[0].f : null;
  return { glb, stl };
}

function pickDeliverableFiles(projDir, excludePaths) {
  const hwDir = path.join(projDir, 'hardware');
  const all = walkFiles(hwDir)
    .filter((f) => !excludePaths.has(f))
    .filter((f) => {
      const ext = path.extname(f).toLowerCase();
      const sz = fs.statSync(f).size;
      return ALLOWED_FILE_EXTS.has(ext) && sz > 0 && sz < 45 * 1024 * 1024;
    });

  const picked = [];
  const addFirst = (pred) => {
    const hit = all.find((f) => !picked.includes(f) && pred(f));
    if (hit) picked.push(hit);
  };

  // Always include BOM CSV
  const bom = path.join(hwDir, 'bom.csv');
  if (fs.existsSync(bom)) picked.push(bom);

  // Category-relevant key deliverables
  addFirst((f) => /gerber.*\.zip$/i.test(f));
  addFirst((f) => /schematic\.pdf$/i.test(f) || /family_board\.pdf$/i.test(f));
  addFirst((f) => /patterns_a4_1to1\.pdf$/i.test(f));
  addFirst((f) => /patterns_aama\.dxf$/i.test(f));
  addFirst((f) => /parts\.3mf$/i.test(f));
  addFirst((f) => /\.pdf$/i.test(f));
  addFirst((f) => /\.dxf$/i.test(f));

  return picked.slice(0, 4);
}

function buildPhases(entry, projDir, uploadedAssets) {
  const cat = entry.category;
  const ghBase = `${GITHUB_REPO}/tree/main/projects/${entry.slug}`;
  const hasFirmware = fs.existsSync(path.join(projDir, 'firmware'));
  const hasPcb = fs.existsSync(path.join(projDir, 'hardware', 'pcb'));
  const hasSoftware = fs.existsSync(path.join(projDir, 'software'));

  const designFiles = [];
  const protoFiles = [];
  const mfgFiles = [];
  const prodFiles = [
    { name: `GitHub: projects/${entry.slug}`, url: ghBase },
    { name: 'README.md (GitHub)', url: `${ghBase}/README.md` },
    { name: 'Assembly Guide (GitHub)', url: `${ghBase}/docs/assembly-guide.md` },
  ];

  if (uploadedAssets.glb) {
    designFiles.push({ name: uploadedAssets.glb.origName, url: uploadedAssets.glb.url });
  }
  if (uploadedAssets.stl) {
    mfgFiles.push({ name: uploadedAssets.stl.origName, url: uploadedAssets.stl.url });
  }
  for (const uf of uploadedAssets.files) {
    const ln = uf.origName.toLowerCase();
    if (ln.endsWith('.csv')) protoFiles.push({ name: uf.origName, url: uf.url });
    else if (ln.includes('schematic') || ln.endsWith('.step')) designFiles.push({ name: uf.origName, url: uf.url });
    else mfgFiles.push({ name: uf.origName, url: uf.url });
  }
  if (hasFirmware) protoFiles.push({ name: 'firmware/ (GitHub)', url: `${ghBase}/firmware` });
  if (hasPcb) mfgFiles.push({ name: 'hardware/pcb/ (GitHub)', url: `${ghBase}/hardware/pcb` });
  if (hasSoftware) prodFiles.push({ name: 'software/ (GitHub)', url: `${ghBase}/software` });

  const templates = {
    '3d-print': {
      design: ['完成参数化 3D 结构建模、公差间隙校核与水密网格验证（0 几何错误），附 GLB 装配模型与源码。', 'Completed parametric 3D structural modeling, clearance checks, and watertight mesh verification with assembly GLB and source files.'],
      prototype: ['提供公差试片或分件装配检查与完整 BOM 成本测算，便于首次打印快速校准。', 'Includes fit-test geometry, interference checks, and complete BOM cost breakdown for rapid first-print calibration.'],
      manufacturing: ['可直接导入 Bambu Studio / PrusaSlicer / Cura 使用 0.2 mm 层高、PLA/PETG 免支撑或预设分盘 3MF 切片打印。', 'Ready to slice in Bambu Studio / PrusaSlicer / Cura at 0.2 mm layer height in PLA/PETG using the included STLs and 3MF plates.'],
      product: ['完整 MIT 开源发布，包含全部 STL/STEP/3MF、参数源码、BOM 与图解组装手册。', 'Released under MIT with full STL/STEP/3MF packages, parametric source, BOM, and illustrated assembly guide.'],
      assembly: [
        { title_zh: '下载并核对切片参数', title_en: 'Slice & verify print settings', body_zh: '优先导入 hardware/3d-models/ 中的 3MF 分盘或独立 STL，建议 0.2 mm 层高、3 圈外壁、15–20% 填充。', body_en: 'Import the pre-arranged 3MF plates or individual STLs from hardware/3d-models/ at 0.2 mm layer height, 3 walls, and 15–20% infill.' },
        { title_zh: '首件公差试配与清理', title_en: 'Test-fit & deburr', body_zh: '先试配卡扣、螺孔或轴套间隙，轻修底面毛边后再组装主结构件。', body_en: 'Test-fit snaps, bores, and clearances first; lightly deburr first-layer edges before final assembly.' },
        { title_zh: '锁紧紧固件并功能验收', title_en: 'Fasten & verify function', body_zh: '对照 hardware/bom.csv 装入螺钉、电机或电子模块，参照 docs/assembly-guide.md 完成最终测试。', body_en: 'Install screws, motors, or modules per hardware/bom.csv and verify smooth operation using docs/assembly-guide.md.' },
      ],
    },
    'plush': {
      design: ['完成 3D 版型拓扑建模、分缝规划与充棉/试穿物理仿真，导出可旋转 3D GLB 预览。', 'Completed 3D garment/plush topology, seam placement, and cloth/stuffing simulation with interactive GLB preview.'],
      prototype: ['完成 1:1 SLIM 展平、对缝长度等长校验与裁片 BOM 分摊成本核算。', 'Verified 1:1 SLIM flattening, seam-length matching, and fabric BOM cost estimation.'],
      manufacturing: ['提供 1:1 A4 校准打印 PDF、工业 DXF-AAMA R12、切割机 HPGL PLT 与 SVG 矢量纸格。', 'Delivers production-ready 1:1 A4 calibrated PDF, industrial DXF-AAMA R12, HPGL PLT cutter plots, and SVG patterns.'],
      product: ['完整 MIT 开源纸格包，支持家用打印机手工裁剪或工厂自动裁床批量打样。', 'Full MIT pattern kit ready for home A4 printing or automated factory cutting tables.'],
      assembly: [
        { title_zh: '100% 实际大小打印并校验标尺', title_en: 'Print at 100% scale & check ruler', body_zh: '打印 A4 1:1 纸样（关闭缩放），实测页底 100 mm 校准尺误差 ≤ 0.5 mm 后再裁布。', body_en: 'Print the 1:1 A4 pattern at 100% scale (no fit-to-page) and verify the 100 mm calibration bar before cutting fabric.' },
        { title_zh: '按毛向排料裁剪与对位标记', title_en: 'Cut along nap direction & notch marks', body_zh: '严格沿纸格箭头标注的毛绒顺毛方向排版裁剪，保留 5–7 mm 缝份并标注对位刀口。', body_en: 'Align pattern grain/nap arrows on plush fleece before cutting, preserving seam allowances and alignment notches.' },
        { title_zh: '车缝拼合、翻面与定型', title_en: 'Sew, turn right-side out & finish', body_zh: '参照 docs/assembly-guide.md 与缝制步骤图依次车缝合片、留返口翻面、填充或缝合软魔术贴。', body_en: 'Follow docs/assembly-guide.md and the sewing step diagram to stitch panels, turn out, stuff or attach low-profile Velcro.' },
      ],
    },
    'electronics': {
      design: ['完成系统架构、引脚分配与 KiCad 原理图/双层 PCB 布局布线，通过 DRC/ERC 静态校验。', 'Completed system architecture, pinout assignment, and KiCad schematic/2-layer PCB layout passing DRC/ERC checks.'],
      prototype: ['完成 ESP-IDF/PlatformIO 嵌入式固件、内嵌 Web 界面及主机单元/仿真端到端测试。', 'Completed ESP-IDF/PlatformIO firmware, embedded web UI, and host unit / QEMU / browser E2E verification.'],
      manufacturing: ['导出嘉立创（JLCPCB）标准 RS-274X Gerber、SMT BOM、CPL 坐标与原理图 PDF（建议先小批打样实测）。', 'Generated JLCPCB-ready Gerber ZIP, SMT BOM, CPL placement file, and schematic PDF (prototype small batch before scaling).'],
      product: ['完整 MIT 开源硬件与固件仓库，支持一键克隆编译、打板贴片与二次开发。', 'Complete MIT open-source hardware + firmware repository ready for fabrication, flashing, and community forks.'],
      assembly: [
        { title_zh: '嘉立创下单打板与元器件核对', title_en: 'Order PCB/SMT & inspect components', body_zh: '将 hardware/pcb/ 下的 Gerber 压缩包、BOM 与 CPL 上传至嘉立创，核对贴片极性与旋转角后下单试产 2–5 片。', body_en: 'Upload the Gerber ZIP, BOM, and CPL from hardware/pcb/ to JLCPCB, verify part orientations, and order a 2–5 board prototype.' },
        { title_zh: '上电检查与手工焊件装配', title_en: 'Power-rail check & hand-solder headers', body_zh: '先测 5V/3.3V 电源轨无短路，再按 docs/assembly-guide.md 焊接排针、屏幕、电池座或传感器模块。', body_en: 'Check 5V/3.3V rails for shorts before hand-soldering headers, displays, batteries, or external sensors per docs/assembly-guide.md.' },
        { title_zh: '编译烧录固件与 Web 联调', title_en: 'Flash firmware & verify Web UI', body_zh: '进入 firmware/ 按说明编译并烧录 ESP32 固件，配网后打开设备内置 Web 页面完成传感器与功能自检。', body_en: 'Build and flash the ESP32 firmware from firmware/, connect Wi-Fi, and run self-tests via the embedded Web dashboard.' },
      ],
    },
    'mechanical': {
      design: ['完成纯机械运动机构建模（凸轮/齿轮/重力轨道）、运动干涉与相位校验，提供 3D GLB 预览。', 'Completed pure-mechanical kinematic modeling (cams/gears/gravity tracks), motion clearance checks, and 3D GLB preview.'],
      prototype: ['提供公差试件、完整分件表与材料成本估算，确保无电机无电池纯机械顺滑运行。', 'Includes tolerance fit-test gauges, full parts manifest, and cost estimate for smooth motor-free mechanical motion.'],
      manufacturing: ['提供全套水密分件 STL / 3MF 分盘或激光切割 DXF 排料图，支持 3D 打印与激光加工直接出件。', 'Ships watertight part STLs, 3MF build plates, and/or laser-cut DXF layouts ready for immediate fabrication.'],
      product: ['完整 MIT 开源机械教具与桌面摆件项目，附零件编号图与分步装配说明。', 'Complete MIT open-source kinetic desktop model with part callout map and step-by-step build instructions.'],
      assembly: [
        { title_zh: '加工全部结构件与传动件', title_en: 'Fabricate structural & drive parts', body_zh: '按 hardware/3d-models/ 中的 3MF/STL 或 DXF 加工全部零件，优先打印公差试片确认轴孔顺滑度。', body_en: 'Print the 3MF/STL plates or laser-cut DXF sheets in hardware/3d-models/, starting with the tolerance fit-test piece.' },
        { title_zh: '按相位顺序安装轴系与轨道', title_en: 'Assemble shafts, cams & tracks in phase', body_zh: '对照 docs/assembly-guide.md 与编号图依次安装主轴、隔套、偏心轮或坡道支撑，确保零卡滞。', body_en: 'Mount shafts, spacers, cams, or track supports in exact phase order per docs/assembly-guide.md for friction-free motion.' },
        { title_zh: '试转调校与锁定端帽', title_en: 'Spin-test & lock end caps', body_zh: '手动摇动或滚珠测试多圈确认动作连贯后，再对固定接头与端帽点胶锁固。', body_en: 'Crank or run marbles through multiple smooth cycles before bonding fixed joints and end caps.' },
      ],
    },
    'hybrid': {
      design: ['机电一体联合设计：参数化 3D 打印壳体/底盘与 ESP32 电子系统、KiCad 电路严格机械包络对齐。', 'Co-designed electro-mechanical architecture aligning parametric 3D-printed enclosures/chassis with ESP32 electronics and KiCad PCBs.'],
      prototype: ['完成壳体 3D 验证 + ESP32 固件交叉编译/单元测试 + 离线 Web 监控界面全链路验证。', 'Completed 3D mechanical verification plus ESP32 firmware unit tests, cross-compilation, and web dashboard validation.'],
      manufacturing: ['完整覆盖 3D 打印 STL/3MF/STEP、KiCad 原理图/PCB/Gerber 及结构+电子全量 BOM。', 'Delivers complete 3D-printable STL/3MF/STEP parts, KiCad schematics/PCBs/Gerbers, and unified mechanical + electronic BOMs.'],
      product: ['完整 MIT 开源跨界整机项目（不再区分 Phase 1/2），一站式下载结构、电路与固件复刻。', 'Complete MIT open-source hybrid system uniting mechanical CAD, electronics, firmware, and web UI in one repository.'],
      assembly: [
        { title_zh: '打印壳体结构并核对装配孔位', title_en: '3D-print enclosure & verify mounting bosses', body_zh: '使用 hardware/3d-models/ 中的 3MF/STL 打印壳体或底盘，核对主板安装柱、屏幕开孔与密封槽。', body_en: 'Print the enclosure or chassis parts from hardware/3d-models/ and verify PCB standoffs, cutouts, and gasket channels.' },
        { title_zh: '准备电路板/电子模块并烧录固件', title_en: 'Prepare PCB/modules & flash firmware', body_zh: '按 hardware/pcb/ 与 firmware/ 说明完成焊装与 ESP32 固件烧录，上电验证传感器与外设响应。', body_en: 'Assemble the PCB or modules from hardware/pcb/, flash the ESP32 firmware from firmware/, and verify sensor/actuator checks.' },
        { title_zh: '总装入壳、密封与联调验收', title_en: 'Final integration & end-to-end test', body_zh: '将电子模组固定入壳体并理顺线束，按 docs/assembly-guide.md 与 docs/firmware-pcb-guide.md 完成整机联调。', body_en: 'Mount electronics inside the enclosure, route wiring cleanly, and run final integration tests per the build guides.' },
      ],
    },
    'online-service': {
      design: ['端云协同系统设计：涵盖联网控制端/Web 服务架构、3D 结构壳体或接线原理图与实时通信协议。', 'Connected edge-to-cloud system design covering web/WS service architecture, hardware enclosure/schematics, and real-time protocols.'],
      prototype: ['完成 ESP32 联网固件、实时 Web/Next.js 控制台、本地硬件模拟器与 Playwright/QEMU 端到端测试。', 'Verified ESP32 networked firmware, real-time Web/Next.js console, hardware simulator, and Playwright/QEMU E2E tests.'],
      manufacturing: ['提供 3D 打印外壳 STL/3MF（如适用）、KiCad 8/9 原理图、完整 BOM 与一键部署脚本。', 'Includes 3D-printable STL/3MF enclosures (where applicable), KiCad 8/9 schematics, full BOMs, and deployment scripts.'],
      product: ['完整 MIT 开源联网软硬件方案，支持局域网离线部署与远程状态同步。', 'Complete MIT open-source connected solution supporting local LAN self-hosting and real-time remote control.'],
      assembly: [
        { title_zh: '打印外壳并完成硬件接线', title_en: 'Print enclosure & wire hardware', body_zh: '按 hardware/3d-models/ 与 hardware/pcb/ 完成壳体打印、ESP32 模组与传感器/执行器接线。', body_en: 'Print any enclosure parts in hardware/3d-models/ and wire the ESP32 controller and peripherals per hardware/pcb/.' },
        { title_zh: '烧录联网固件并配置 Wi-Fi', title_en: 'Flash firmware & provision Wi-Fi', body_zh: '编译烧录 firmware/ 中的 ESP-IDF 固件，通过 AP 配网门户接入局域网并核对 NTP/WS 连通性。', body_en: 'Build and flash the ESP-IDF firmware in firmware/, provision Wi-Fi via the captive portal, and confirm connectivity.' },
        { title_zh: '启动 Web 控制台完成远程联调', title_en: 'Launch Web console & verify sync', body_zh: '打开设备内置面板或启动 software/ 配套 Web 服务，实测实时状态推送、定时任务与控制闭环。', body_en: 'Open the embedded web UI or start the companion service in software/ to verify real-time sync, schedules, and control.' },
      ],
    },
  };

  const t = templates[cat] || templates['hybrid'];
  return [
    {
      key: 'design',
      status: 'done',
      summary_zh: t.design[0],
      summary_en: t.design[1],
      ...(uploadedAssets.glb ? { model_url: uploadedAssets.glb.url } : {}),
      files: designFiles,
      assembly: [],
    },
    {
      key: 'prototype',
      status: 'done',
      summary_zh: t.prototype[0],
      summary_en: t.prototype[1],
      files: protoFiles,
      assembly: [],
    },
    {
      key: 'manufacturing',
      status: 'done',
      summary_zh: t.manufacturing[0],
      summary_en: t.manufacturing[1],
      ...(uploadedAssets.stl ? { model_url: uploadedAssets.stl.url } : {}),
      files: mfgFiles,
      assembly: t.assembly,
    },
    {
      key: 'product',
      status: 'done',
      summary_zh: t.product[0],
      summary_en: t.product[1],
      files: prodFiles,
      assembly: [],
    },
  ];
}

let rpcSeq = 1;
async function mcpCall(method, params = {}, token = API_TOKEN) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_URL}/mcp`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ jsonrpc: '2.0', id: rpcSeq++, method, params }),
  });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch {
    throw new Error(`MCP ${method} HTTP ${res.status}: non-JSON response (${text.slice(0, 200)})`);
  }
  if (!res.ok || json.error) {
    throw new Error(`MCP ${method} failed (HTTP ${res.status}): ${JSON.stringify(json.error || json)}`);
  }
  return json.result;
}

async function uploadViaMcp(kind, filePath, safeName) {
  const buf = fs.readFileSync(filePath);
  const result = await mcpCall('upload_asset', {
    kind,
    filename: safeName,
    content_base64: buf.toString('base64'),
  });
  return result;
}

async function uploadViaMultipart(kind, filePath, safeName) {
  const buf = fs.readFileSync(filePath);
  const form = new FormData();
  form.set('kind', kind);
  form.set('file', new Blob([buf]), safeName);
  const res = await fetch(`${API_URL}/api/assets`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${API_TOKEN}` },
    body: form,
  });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch {
    throw new Error(`POST /api/assets (${safeName}) HTTP ${res.status}: ${text.slice(0, 200)}`);
  }
  if (!res.ok || !json.url) {
    throw new Error(`POST /api/assets (${safeName}) HTTP ${res.status}: ${JSON.stringify(json)}`);
  }
  return json;
}

function sanitizeAssetName(slug, origName) {
  const ext = path.extname(origName).toLowerCase();
  const stem = path.basename(origName, path.extname(origName))
    .replace(/[^a-zA-Z0-9._-]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 40) || 'asset';
  return `${slug}-${stem}${ext}`;
}

function parseCsvRecords(csvPath) {
  if (!csvPath || !fs.existsSync(csvPath)) return [];
  const raw = fs.readFileSync(csvPath, 'utf8').replace(/^﻿/, '');
  const lines = raw.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return [];
  const headers = parseCsvLine(lines[0]).map((h) => h.trim());
  return lines.slice(1).map((line) => {
    const cols = parseCsvLine(line);
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = (cols[idx] ?? '').trim();
      obj[h.toLowerCase()] = (cols[idx] ?? '').trim();
    });
    return obj;
  });
}

function pickCol(row, keys) {
  for (const k of keys) {
    if (row[k] !== undefined && row[k] !== '') return row[k];
    const low = k.toLowerCase();
    if (row[low] !== undefined && row[low] !== '') return row[low];
  }
  return '';
}

function isRemoteOrAssetUrl(value) {
  return typeof value === 'string' && (/^https:\/\//i.test(value) || value.startsWith('/assets/'));
}

function resolveLocalAssetPath(ref, baseDirs) {
  if (!ref || typeof ref !== 'string') return null;
  if (path.isAbsolute(ref) && fs.existsSync(ref)) return ref;
  for (const dir of baseDirs) {
    if (!dir) continue;
    const candidate = path.resolve(dir, ref);
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) return candidate;
  }
  return null;
}

function findFirstExisting(baseDirs, relativeCandidates) {
  for (const dir of baseDirs) {
    if (!dir || !fs.existsSync(dir)) continue;
    for (const rel of relativeCandidates) {
      const p = path.resolve(dir, rel);
      if (fs.existsSync(p) && fs.statSync(p).isFile()) return p;
    }
  }
  return null;
}

function parseBoardBomCsv(csvPath) {
  const rows = parseCsvRecords(csvPath);
  const out = [];
  for (const r of rows) {
    const designator = pickCol(r, ['designator', '位号', 'ref', 'refdes', 'references']).slice(0, 240);
    const role = pickCol(r, ['role', '用途', '功能']);
    const comment = pickCol(r, ['comment', 'value']);
    const mpn = pickCol(r, ['mpn', 'manufacturer part', 'manufacturer_part']);
    const storeStatus = pickCol(r, ['store_status', '库存状态']);
    const transitTagZh = /在途|缺货|停产/.test(storeStatus) ? `（${storeStatus}）` : '';
    const transitTagEn = /在途(\d+)?/.test(storeStatus)
      ? ` (In transit${storeStatus.match(/在途(\d+)/)?.[1] ? ' ' + storeStatus.match(/在途(\d+)/)[1] : ''})`
      : /缺货/.test(storeStatus) ? ' (Out of stock)' : '';

    let nameZh = pickCol(r, ['name_zh', '器件名称', '名称', '物料', 'part_name']);
    if (!nameZh && role) {
      const partLabel = comment && !role.includes(comment)
        ? `${role} · ${comment}`
        : (mpn && !role.includes(mpn) ? `${role} · ${mpn}` : role);
      nameZh = `${partLabel}${transitTagZh}`;
    }
    if (!nameZh) {
      nameZh = `${pickCol(r, ['comment', 'value', 'description', '型号', 'mpn'])}${transitTagZh}`;
    }
    nameZh = nameZh.slice(0, 120);

    let nameEn = pickCol(r, ['name_en', 'part_name_en']);
    if (!nameEn) {
      const baseEn = mpn && comment && !mpn.includes(comment) && comment.length <= 24
        ? `${comment} (${mpn})`
        : (mpn || comment || pickCol(r, ['description', '器件名称', '名称', '型号']));
      nameEn = `${baseEn}${transitTagEn}`;
    }
    nameEn = nameEn.slice(0, 120);

    if (!nameZh && !nameEn) continue;
    const qty = Math.max(0.01, numVal(pickCol(r, ['qty', 'quantity', '数量']), 1));
    const unit = (pickCol(r, ['unit', '单位']) || 'pcs').slice(0, 20);
    const unitPrice = Math.max(0, numVal(pickCol(r, ['unit_price', 'unit_price_cny', 'unit_cny', '单价', 'price']), 0));
    const footprint = pickCol(r, ['footprint', 'package', '封装']).slice(0, 120);
    const smtLib = pickCol(r, ['smt_lib', 'smt_class', 'library', 'smt库', '贴装库', '库类型']).slice(0, 60);
    const side = pickCol(r, ['side', 'planned_side', 'layer', '安装面', '贴装面']).slice(0, 40);
    const lcsc = pickCol(r, ['lcsc', 'lcsc_part', 'supplier_part', 'supplier part', '立创料号', '料号', '编号']).slice(0, 60);
    const lcscUrlRaw = pickCol(r, ['lcsc_url', 'item_url', 'purchase_url', '立创链接', '采购链接', 'url']);
    const lcscUrl = /^https:\/\//i.test(lcscUrlRaw) ? lcscUrlRaw.slice(0, 500) : '';
    const item = {
      name_zh: nameZh || nameEn,
      name_en: nameEn || nameZh,
      qty,
      unit,
      unit_price: Number(unitPrice.toFixed(4)),
      ...(designator ? { designator } : {}),
      ...(footprint ? { footprint } : {}),
      ...(smtLib ? { smt_lib: smtLib } : {}),
      ...(side ? { side } : {}),
      ...(lcsc ? { lcsc } : {}),
      ...(lcscUrl ? { lcsc_url: lcscUrl } : {}),
    };
    out.push(item);
  }
  return out.slice(0, 300);
}

function parsePinCheckCsv(csvPath) {
  const rows = parseCsvRecords(csvPath);
  const out = [];
  for (const r of rows) {
    const group = pickCol(r, ['group', '线组', 'harness', 'bus']).slice(0, 80);
    const endpoint = pickCol(r, ['endpoint', '端点', 'connector', 'ref', '接口']).slice(0, 120);
    const pin = pickCol(r, ['pin', '针号', 'pin_no', '脚位']).slice(0, 60);
    const signal = pickCol(r, ['signal', '信号', 'net', '信号名称']).slice(0, 120);
    if (!group || !endpoint || !pin || !signal) continue;
    const noteZh = pickCol(r, ['note_zh', '备注', '说明', 'note']).slice(0, 500);
    const noteEn = pickCol(r, ['note_en', 'note', 'remarks', '备注']).slice(0, 500);
    out.push({
      group,
      endpoint,
      pin,
      signal,
      ...(noteZh ? { note_zh: noteZh } : {}),
      ...(noteEn ? { note_en: noteEn } : {}),
    });
  }
  return out.slice(0, 400);
}

function parseWiringRoutesCsv(csvPath) {
  const rows = parseCsvRecords(csvPath);
  const out = [];
  for (const r of rows) {
    const group = pickCol(r, ['group', '线组', 'harness']).slice(0, 80);
    const from = pickCol(r, ['from', '起点', 'source', 'start']).slice(0, 160);
    const to = pickCol(r, ['to', '终点', 'target', 'end']).slice(0, 160);
    if (!group || !from || !to) continue;
    const lenRaw = pickCol(r, ['length_mm', 'length', '净长', '路径净长', '长度']);
    const lengthVal = lenRaw ? (Number.isFinite(Number(lenRaw)) ? Number(lenRaw) : lenRaw.slice(0, 40)) : undefined;
    const connector = pickCol(r, ['connector', '连接器', 'plug']).slice(0, 120);
    const noteZh = pickCol(r, ['note_zh', '备注', '说明', 'note']).slice(0, 500);
    const noteEn = pickCol(r, ['note_en', 'note', 'remarks', '备注']).slice(0, 500);
    out.push({
      group,
      from,
      to,
      ...(lengthVal !== undefined ? { length_mm: lengthVal } : {}),
      ...(connector ? { connector } : {}),
      ...(noteZh ? { note_zh: noteZh } : {}),
      ...(noteEn ? { note_en: noteEn } : {}),
    });
  }
  return out.slice(0, 200);
}

function normalizeQcStatus(raw) {
  const s = String(raw || '').trim().toLowerCase();
  if (!s) return undefined;
  if (['pass', 'passed', 'ok', '已放行', '通过'].includes(s)) return 'pass';
  if (['design_verified', 'design', '设计已核验', '模型已验证'].includes(s)) return 'design_verified';
  if (['bench_pending', 'pending', 'hold', '待实物', '待台架', '待实物台架验证', '未验证'].includes(s)) return 'bench_pending';
  return undefined;
}

function parseQcRecordCsv(csvPath) {
  const rows = parseCsvRecords(csvPath);
  const out = [];
  for (const r of rows) {
    const gate = pickCol(r, ['gate', '门禁', 'id', 'stage_id']).slice(0, 40);
    const titleZh = pickCol(r, ['title_zh', '阶段', '阶段名称', '名称', 'title', 'stage']).slice(0, 160);
    const titleEn = pickCol(r, ['title_en', 'title', 'stage', '阶段', '阶段名称']).slice(0, 160);
    const criteriaZh = pickCol(r, ['criteria_zh', '停检条件', '放行条件', '验收标准', 'criteria', 'check']).slice(0, 1000);
    const criteriaEn = pickCol(r, ['criteria_en', 'criteria', 'check', '停检条件', '验收标准']).slice(0, 1000);
    if (!gate || (!titleZh && !titleEn) || (!criteriaZh && !criteriaEn)) continue;
    const status = normalizeQcStatus(pickCol(r, ['status', '状态', '当前状态']));
    out.push({
      gate,
      title_zh: titleZh || titleEn,
      title_en: titleEn || titleZh,
      criteria_zh: criteriaZh || criteriaEn,
      criteria_en: criteriaEn || criteriaZh,
      ...(status ? { status } : {}),
    });
  }
  return out.slice(0, 40);
}

function mergeVerificationJson(pcb, verificationPath) {
  if (!verificationPath || !fs.existsSync(verificationPath)) return pcb;
  const raw = JSON.parse(fs.readFileSync(verificationPath, 'utf8'));
  const next = { ...(pcb || {}) };
  if (next.eda_tool === undefined && raw.eda_tool) next.eda_tool = String(raw.eda_tool).slice(0, 80);
  if (next.lceda_url === undefined && /^https:\/\//i.test(raw.lceda_url || '')) next.lceda_url = raw.lceda_url;
  if (next.fab_ready === undefined && typeof raw.fab_ready === 'boolean') next.fab_ready = raw.fab_ready;
  if (next.revision === undefined && raw.revision) next.revision = String(raw.revision).slice(0, 40);
  if (next.board_size_mm === undefined && raw.board_size_mm) {
    if (typeof raw.board_size_mm === 'string') {
      next.board_size_mm = raw.board_size_mm.slice(0, 80);
    } else if (typeof raw.board_size_mm === 'object') {
      const bs = raw.board_size_mm;
      const shapeStr = bs.diameter
        ? `Ø${bs.diameter} mm`
        : bs.width && bs.height
          ? `${bs.width}×${bs.height} mm`
          : '';
      const basisStr = bs.basis ? ` (${bs.basis})` : '';
      const formatted = `${shapeStr}${basisStr}`.trim();
      if (formatted) next.board_size_mm = formatted.slice(0, 80);
    }
  }
  if (next.layers === undefined && Number.isInteger(raw.layers)) next.layers = raw.layers;
  if (next.thickness_mm === undefined) {
    if (raw.thickness_mm) next.thickness_mm = String(raw.thickness_mm).slice(0, 40);
    else if (raw.board_size_mm && typeof raw.board_size_mm === 'object' && raw.board_size_mm.thickness) {
      next.thickness_mm = `${raw.board_size_mm.thickness} mm`.slice(0, 40);
    }
  }
  if (next.copper_oz === undefined && raw.copper_oz) next.copper_oz = String(raw.copper_oz).slice(0, 40);
  if (next.surface_finish === undefined && raw.surface_finish) next.surface_finish = String(raw.surface_finish).slice(0, 60);
  if (next.erc_errors === undefined && Number.isInteger(raw.erc_errors)) next.erc_errors = raw.erc_errors;
  if (next.drc_errors === undefined && Number.isInteger(raw.drc_errors)) next.drc_errors = raw.drc_errors;
  if (!next.metrics && Array.isArray(raw.metrics) && raw.metrics.length > 0) next.metrics = raw.metrics;
  return next;
}

async function syncEngineeringTarget(targetArg, { dryRun, reportPath, onlySet, offset = 0, limit = null }) {
  if (!dryRun && !API_TOKEN) {
    throw new Error('GUILD_API_TOKEN environment variable is required for --sync-engineering (or pass --dry-run)');
  }

  let items = [];
  const candidatePath = path.resolve(targetArg);
  if (targetArg.trim().toLowerCase() === 'all') {
    const slugs = fs
      .readdirSync(PROJECTS_DIR)
      .filter((d) => fs.statSync(path.join(PROJECTS_DIR, d)).isDirectory())
      .sort();
    for (const slug of slugs) {
      if (onlySet && !onlySet.has(slug)) continue;
      const projDir = path.join(PROJECTS_DIR, slug);
      const specFile = findFirstExisting([projDir], ['engineering_spec.json', 'docs/engineering_spec.json', 'hardware/engineering_spec.json']);
      if (!specFile) continue;
      const parsed = JSON.parse(fs.readFileSync(specFile, 'utf8'));
      items.push({ entry: { slug, ...parsed }, manifestDir: path.dirname(specFile), projDir });
    }
    if (offset > 0 || limit !== null) {
      items = items.slice(offset, limit !== null ? offset + limit : undefined);
    }
  } else if (fs.existsSync(candidatePath) && fs.statSync(candidatePath).isFile()) {
    const parsed = JSON.parse(fs.readFileSync(candidatePath, 'utf8'));
    const manifestDir = path.dirname(candidatePath);
    const list = Array.isArray(parsed) ? parsed : Array.isArray(parsed.projects) ? parsed.projects : [parsed];
    items = list.map((entry) => ({ entry, manifestDir }));
  } else {
    const slugList = targetArg.split(',').map((s) => s.trim()).filter(Boolean);
    for (const slug of slugList) {
      const projDir = path.join(PROJECTS_DIR, slug);
      if (!fs.existsSync(projDir)) {
        throw new Error(`--sync-engineering target not found as file or project slug directory: ${slug}`);
      }
      const specFile = findFirstExisting([projDir], ['engineering_spec.json', 'docs/engineering_spec.json', 'hardware/engineering_spec.json']);
      const parsed = specFile ? JSON.parse(fs.readFileSync(specFile, 'utf8')) : { slug };
      items.push({ entry: { slug, ...parsed }, manifestDir: specFile ? path.dirname(specFile) : projDir, projDir });
    }
  }

  let who = null;
  if (!dryRun) {
    who = await mcpCall('whoami', {});
    console.log('whoami:', JSON.stringify(who));
    if (!who.authenticated) throw new Error('Authentication failed in whoami');
  } else {
    console.log(`[DRY RUN] Validating ${items.length} engineering_spec sync target(s)...`);
  }

  const uploadCache = new Map();
  async function uploadEngineeringAsset(kind, localRef, slug, baseDirs) {
    if (isRemoteOrAssetUrl(localRef)) return { url: localRef, reused: true };
    const absPath = resolveLocalAssetPath(localRef, baseDirs);
    if (!absPath) {
      throw new Error(`[${slug}] Local ${kind} asset not found: ${localRef}`);
    }
    const ext = path.extname(absPath).toLowerCase();
    const size = fs.statSync(absPath).size;
    if (kind === 'image') {
      if (!ALLOWED_IMAGE_EXTS.has(ext)) {
        throw new Error(`[${slug}] Unsupported image extension "${ext}" for ${absPath}`);
      }
      if (size > MAX_IMAGE_BYTES) {
        throw new Error(`[${slug}] Image exceeds 15 MB limit (${size} bytes): ${absPath}`);
      }
    } else if (!ALLOWED_FILE_EXTS.has(ext)) {
      throw new Error(`[${slug}] Unsupported file extension "${ext}" for ${absPath}`);
    }

    const cacheKey = `${kind}:${absPath}`;
    if (uploadCache.has(cacheKey)) return { ...uploadCache.get(cacheKey), reused: true };

    const sha256 = crypto.createHash('sha256').update(fs.readFileSync(absPath)).digest('hex');
    const hashKey = `${kind}:sha256:${sha256}`;
    if (uploadCache.has(hashKey)) {
      const hit = uploadCache.get(hashKey);
      uploadCache.set(cacheKey, hit);
      return { ...hit, reused: true };
    }

    const safeName = sanitizeAssetName(slug, path.basename(absPath));
    let result;
    if (dryRun) {
      const dirKey = kind === 'image' ? 'images' : 'files';
      result = { url: `/assets/${dirKey}/dry-${sha256.slice(0, 8)}-${safeName}`, size_bytes: size, sha256, localPath: absPath };
    } else {
      const uploaded = await uploadViaMultipart(kind, absPath, safeName);
      result = { ...uploaded, sha256, localPath: absPath };
    }
    uploadCache.set(cacheKey, result);
    uploadCache.set(hashKey, result);
    return result;
  }

  const results = [];
  for (const { entry, manifestDir, projDir: explicitProjDir } of items) {
    const slug = entry.slug;
    if (!slug) throw new Error('Each engineering sync entry must specify "slug"');
    if (entry.category) assertAllowedCategory(entry.category, `--sync-engineering ${slug}`);
    const projDir = explicitProjDir || (fs.existsSync(path.join(PROJECTS_DIR, slug)) ? path.join(PROJECTS_DIR, slug) : manifestDir);
    const baseDirs = [manifestDir, projDir, path.join(projDir, 'hardware'), path.join(projDir, 'docs')];

    // Clone raw engineering_spec (either nested under entry.engineering_spec or top-level keys)
    const rawSpec = structuredClone(
      entry.engineering_spec ?? {
        ...(entry.model_gallery ? { model_gallery: entry.model_gallery } : {}),
        ...(entry.scene_previews ? { scene_previews: entry.scene_previews } : {}),
        ...(entry.pcb ? { pcb: entry.pcb } : {}),
        ...(entry.assembly_gallery ? { assembly_gallery: entry.assembly_gallery } : {}),
        ...(entry.software_ui ? { software_ui: entry.software_ui } : {}),
        ...(entry.wiring_routes ? { wiring_routes: entry.wiring_routes } : {}),
        ...(entry.pin_check ? { pin_check: entry.pin_check } : {}),
        ...(entry.qc_gates ? { qc_gates: entry.qc_gates } : {}),
      },
    );

    // Optional companion CSV / JSON files (explicit paths in entry.sources or auto-discovered in project dir)
    const sources = entry.sources || {};
    const verificationPath = sources.verification
      ? resolveLocalAssetPath(sources.verification, baseDirs)
      : findFirstExisting(baseDirs, ['VERIFICATION.json', 'eda_lceda_revA/VERIFICATION.json', 'pcb/VERIFICATION.json', 'hardware/pcb/VERIFICATION.json']);
    if (verificationPath) {
      rawSpec.pcb = mergeVerificationJson(rawSpec.pcb, verificationPath);
    }

    const boardBomPath = sources.board_bom
      ? resolveLocalAssetPath(sources.board_bom, baseDirs)
      : findFirstExisting(baseDirs, ['BOARD_BOM.csv', 'eda_lceda_revA/BOARD_BOM.csv', 'pcb/BOARD_BOM.csv', 'hardware/BOARD_BOM.csv', 'hardware/pcb/BOARD_BOM.csv']);
    let enhancedBom = Array.isArray(entry.bom) && entry.bom.length > 0 ? entry.bom : undefined;
    if (!enhancedBom && boardBomPath) {
      const parsedBom = parseBoardBomCsv(boardBomPath);
      if (parsedBom.length > 0) enhancedBom = parsedBom;
    }

    if (!rawSpec.pin_check || rawSpec.pin_check.length === 0) {
      const pinPath = sources.pin_check
        ? resolveLocalAssetPath(sources.pin_check, baseDirs)
        : findFirstExisting(baseDirs, ['PIN_CHECK.csv', 'docs/PIN_CHECK.csv', 'hardware/PIN_CHECK.csv']);
      if (pinPath) {
        const pins = parsePinCheckCsv(pinPath);
        if (pins.length > 0) rawSpec.pin_check = pins;
      }
    }

    if (!rawSpec.wiring_routes || rawSpec.wiring_routes.length === 0) {
      const routesPath = sources.wiring_routes
        ? resolveLocalAssetPath(sources.wiring_routes, baseDirs)
        : findFirstExisting(baseDirs, ['ROUTES.csv', 'WIRING_ROUTES.csv', 'docs/ROUTES.csv', 'hardware/ROUTES.csv']);
      if (routesPath) {
        const routes = parseWiringRoutesCsv(routesPath);
        if (routes.length > 0) rawSpec.wiring_routes = routes;
      }
    }

    if (!rawSpec.qc_gates || rawSpec.qc_gates.length === 0) {
      const qcPath = sources.qc_gates
        ? resolveLocalAssetPath(sources.qc_gates, baseDirs)
        : findFirstExisting(baseDirs, ['QC_RECORD.csv', 'QC_GATES.csv', 'docs/QC_RECORD.csv', 'hardware/QC_RECORD.csv']);
      if (qcPath) {
        const gates = parseQcRecordCsv(qcPath);
        if (gates.length > 0) rawSpec.qc_gates = gates;
      }
    }

    // Upload all local images & fab files
    let uploadedImages = 0;
    let uploadedFiles = 0;

    if (Array.isArray(rawSpec.model_gallery)) {
      for (const item of rawSpec.model_gallery) {
        const up = await uploadEngineeringAsset('image', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedImages++;
      }
    }
    if (Array.isArray(rawSpec.scene_previews)) {
      for (const item of rawSpec.scene_previews) {
        const up = await uploadEngineeringAsset('image', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedImages++;
      }
    }
    if (Array.isArray(rawSpec.software_ui)) {
      for (const item of rawSpec.software_ui) {
        const up = await uploadEngineeringAsset('image', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedImages++;
      }
    }
    if (rawSpec.pcb && Array.isArray(rawSpec.pcb.images)) {
      for (const item of rawSpec.pcb.images) {
        const up = await uploadEngineeringAsset('image', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedImages++;
      }
    }
    if (rawSpec.pcb && Array.isArray(rawSpec.pcb.fab_files)) {
      for (const item of rawSpec.pcb.fab_files) {
        const up = await uploadEngineeringAsset('file', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedFiles++;
      }
    }
    if (Array.isArray(rawSpec.assembly_gallery)) {
      for (const item of rawSpec.assembly_gallery) {
        const up = await uploadEngineeringAsset('image', item.url, slug, baseDirs);
        item.url = up.url;
        if (!up.reused) uploadedImages++;
      }
    }

    const uploadedPhaseFiles = [];
    if (Array.isArray(entry.phase_files)) {
      for (const pf of entry.phase_files) {
        if (!pf || !pf.phase || !pf.name || !pf.url) continue;
        const up = await uploadEngineeringAsset('file', pf.url, slug, baseDirs);
        if (!up.reused) uploadedFiles++;
        uploadedPhaseFiles.push({ phase: pf.phase, name: String(pf.name).slice(0, 120), url: up.url });
      }
    }

    if (dryRun) {
      console.log(
        `  [DRY SYNC OK] ${slug} | model=${rawSpec.model_gallery?.length || 0} | scenes=${rawSpec.scene_previews?.length || 0} | pcb=${rawSpec.pcb ? 'Y' : '-'} (imgs=${rawSpec.pcb?.images?.length || 0}, fab=${rawSpec.pcb?.fab_files?.length || 0}) | asm=${rawSpec.assembly_gallery?.length || 0} | ui=${rawSpec.software_ui?.length || 0} | routes=${rawSpec.wiring_routes?.length || 0} | pins=${rawSpec.pin_check?.length || 0} | qc=${rawSpec.qc_gates?.length || 0} | phase_files=${uploadedPhaseFiles.length} | bom=${enhancedBom?.length || 0}`,
      );
      results.push({
        slug,
        dryRun: true,
        uploadedImages,
        uploadedFiles,
        phaseFiles: uploadedPhaseFiles,
        bomCount: enhancedBom?.length || 0,
        bom: enhancedBom || [],
        engineering_spec: rawSpec,
      });
      continue;
    }

    // Lossless merge: inspect existing project first so thumbnail, model_url, phases, and github_url are never overwritten.
    let existing = null;
    try {
      const got = await mcpCall('get_project', { project: slug });
      existing = got.project || null;
    } catch (e) {
      if (!String(e.message).includes('-32004')) throw e;
    }

    let syncedProject;
    let mode;
    if (existing) {
      const mergedSpec = {
        ...(existing.engineering_spec || {}),
        ...rawSpec,
      };

      let mergedPhaseUpdates;
      if (uploadedPhaseFiles.length > 0 && Array.isArray(existing.phases)) {
        const touchedKeys = new Set(uploadedPhaseFiles.map((pf) => pf.phase));
        mergedPhaseUpdates = existing.phases
          .filter((p) => touchedKeys.has(p.key))
          .map((p) => {
            const files = Array.isArray(p.files) ? p.files.map((f) => ({ name: f.name, url: f.url })) : [];
            for (const pf of uploadedPhaseFiles.filter((x) => x.phase === p.key)) {
              const idx = files.findIndex((f) => f.name === pf.name);
              if (idx >= 0) files[idx] = { name: pf.name, url: pf.url };
              else files.push({ name: pf.name, url: pf.url });
            }
            const nextPhase = {
              key: p.key,
              status: p.status,
              summary_zh: p.summary_zh || '',
              summary_en: p.summary_en || '',
              files,
              assembly: Array.isArray(p.assembly) ? p.assembly : [],
            };
            if (p.model_url) nextPhase.model_url = p.model_url;
            return nextPhase;
          });
      }

      const updatePayload = {
        project: slug,
        engineering_spec: mergedSpec,
        ...(mergedPhaseUpdates && mergedPhaseUpdates.length > 0 ? { phases: mergedPhaseUpdates } : {}),
        ...(enhancedBom ? { bom: enhancedBom } : {}),
      };
      const updated = await mcpCall('update_project', updatePayload);
      syncedProject = updated.project || updated;
      mode = 'UPDATED_LOSSLESS';
    } else {
      const catalogMeta = CATALOG.find((c) => c.slug === slug);
      const titleZh = entry.title_zh || catalogMeta?.title_zh;
      const titleEn = entry.title_en || catalogMeta?.title_en;
      const category = entry.category || catalogMeta?.category;
      if ((!titleZh && !titleEn) || !category) {
        throw new Error(`Project "${slug}" does not exist on server yet; provide title_zh/title_en and category or ingest base project first.`);
      }
      assertAllowedCategory(category, `--sync-engineering ${slug}`);
      const upserted = await mcpCall('upsert_project', {
        slug,
        ...(titleZh ? { title_zh: titleZh } : {}),
        ...(titleEn ? { title_en: titleEn } : {}),
        ...(entry.description_zh ? { description_zh: entry.description_zh } : {}),
        ...(entry.description_en ? { description_en: entry.description_en } : {}),
        category,
        difficulty: entry.difficulty ?? catalogMeta?.difficulty ?? 3,
        ...(entry.cost_estimate !== undefined ? { cost_estimate: entry.cost_estimate } : catalogMeta ? { cost_estimate: catalogMeta.cost_estimate } : {}),
        ...(enhancedBom ? { bom: enhancedBom } : {}),
        engineering_spec: rawSpec,
      });
      syncedProject = upserted.project || upserted;
      mode = 'UPSERTED_NEW';
    }

    console.log(
      `  [${mode}] ${slug} -> id=${syncedProject.id} imgs=${uploadedImages} files=${uploadedFiles} pcb3d=${syncedProject.has_pcb_3d} fab=${syncedProject.has_lceda_pcb} ui=${syncedProject.has_software_ui} asm=${syncedProject.has_assembly_gallery} scenes=${syncedProject.has_scene_previews} model=${syncedProject.has_model_gallery}`,
    );
    if (rawSpec.pcb && rawSpec.pcb.fab_ready !== true && syncedProject.has_lceda_pcb) {
      console.warn(
        `  [HARD-GATE WARN] ${slug} has pcb.fab_ready=${rawSpec.pcb.fab_ready} but server reported has_lceda_pcb=true — verify backend featureCounts.lceda_pcb only counts fab_ready===true projects!`,
      );
    }
    results.push({
      slug,
      id: syncedProject.id,
      mode,
      uploadedImages,
      uploadedFiles,
      bomCount: syncedProject.bom?.length ?? 0,
      has_pcb_3d: syncedProject.has_pcb_3d,
      has_lceda_pcb: syncedProject.has_lceda_pcb,
      has_software_ui: syncedProject.has_software_ui,
      has_assembly_gallery: syncedProject.has_assembly_gallery,
      has_scene_previews: syncedProject.has_scene_previews,
      has_model_gallery: syncedProject.has_model_gallery,
    });
  }

  console.log(`\nCompleted engineering sync for ${results.length}/${items.length} project(s) (${dryRun ? 'DRY RUN' : 'LIVE'}).`);
  if (reportPath) {
    fs.mkdirSync(path.dirname(path.resolve(reportPath)), { recursive: true });
    fs.writeFileSync(reportPath, JSON.stringify({ apiUrl: API_URL, who, count: results.length, results }, null, 2));
    console.log(`Saved report to ${reportPath}`);
  }
}

async function main() {
  const args = process.argv.slice(2);
  const dryRun = args.includes('--dry-run');
  const cleanupSamples = args.includes('--cleanup-samples');
  const verifyOnly = args.includes('--verify');
  const batchIdx = args.indexOf('--batch');
  const batchFilter = batchIdx >= 0 && args[batchIdx + 1] ? Number(args[batchIdx + 1]) : null;
  const onlyIdx = args.indexOf('--only');
  const onlySet = onlyIdx >= 0 && args[onlyIdx + 1]
    ? new Set(args[onlyIdx + 1].split(',').map((s) => s.trim()).filter(Boolean))
    : null;
  const reportIdx = args.indexOf('--report');
  const reportPath = reportIdx >= 0 ? args[reportIdx + 1] : null;
  const syncEngIdx = args.indexOf('--sync-engineering');
  const syncEngTarget = syncEngIdx >= 0 ? args[syncEngIdx + 1] : null;

  const offsetIdx = args.indexOf('--offset');
  const offsetVal = offsetIdx >= 0 && args[offsetIdx + 1] ? Math.max(0, Math.trunc(Number(args[offsetIdx + 1])) || 0) : 0;
  const limitIdx = args.indexOf('--limit');
  const limitVal = limitIdx >= 0 && args[limitIdx + 1] ? Math.max(1, Math.trunc(Number(args[limitIdx + 1])) || 1) : null;

  if (syncEngIdx >= 0) {
    if (!syncEngTarget) throw new Error('--sync-engineering requires a <slug_or_manifest|all> argument');
    await syncEngineeringTarget(syncEngTarget, { dryRun, reportPath, onlySet, offset: offsetVal, limit: limitVal });
    return;
  }

  if (verifyOnly) {
    const allProjects = [];
    let offset = 0;
    let total = 0;
    while (true) {
      const page = await mcpCall('list_projects', { limit: 100, offset }, '');
      total = page.total;
      const batch = page.projects || [];
      allProjects.push(...batch);
      if (batch.length < 100 || allProjects.length >= total) break;
      offset += batch.length;
    }
    const restRes = await fetch(`${API_URL}/api/projects?limit=1`);
    if (!restRes.ok) throw new Error(`GET /api/projects?limit=1 failed with HTTP ${restRes.status}`);
    const restJson = await restRes.json();
    const counts = restJson.counts || {};
    const countKeys = Object.keys(counts).sort();
    const expectedCountKeys = [...ALLOWED_CATEGORIES].sort();
    const expectedCounts = Object.fromEntries(expectedCountKeys.map((k) => [k, 0]));
    for (const entry of CATALOG) expectedCounts[entry.category] = (expectedCounts[entry.category] || 0) + 1;

    const slugs = new Set(allProjects.map((p) => p.slug));
    const expected = new Set(CATALOG.map((c) => c.slug));
    const missing = [...expected].filter((s) => !slugs.has(s));
    const extra = [...slugs].filter((s) => !expected.has(s));
    const samplesLeft = LEGACY_SAMPLE_SLUGS.filter((s) => slugs.has(s));
    const disallowedCategoriesInProjects = [...new Set(allProjects.map((p) => p.category).filter((c) => !ALLOWED_CATEGORIES.has(c)))];
    const disallowedCountKeys = countKeys.filter((k) => !ALLOWED_CATEGORIES.has(k));
    const papercraftCount = allProjects.filter((p) => p.category === 'papercraft').length;
    const papercraftInCounts = Object.hasOwn(counts, 'papercraft');
    const countsMatch =
      countKeys.length === expectedCountKeys.length &&
      expectedCountKeys.every((k) => counts[k] === expectedCounts[k]);

    const summary = {
      total,
      restTotal: restJson.total,
      fetched: allProjects.length,
      unique: slugs.size,
      expected: CATALOG.length,
      missing,
      extra,
      samplesLeft,
      papercraftCount,
      papercraftInCounts,
      disallowedCategoriesInProjects,
      disallowedCountKeys,
      counts,
      expectedCounts,
      countsMatch,
    };
    console.log(JSON.stringify(summary, null, 2));
    if (
      total !== CATALOG.length ||
      restJson.total !== CATALOG.length ||
      slugs.size !== CATALOG.length ||
      missing.length ||
      extra.length ||
      samplesLeft.length ||
      papercraftCount !== 0 ||
      papercraftInCounts ||
      disallowedCategoriesInProjects.length ||
      disallowedCountKeys.length ||
      !countsMatch
    ) {
      process.exit(1);
    }
    return;
  }

  if (cleanupSamples) {
    if (!API_TOKEN) throw new Error('GUILD_API_TOKEN (admin) is required for --cleanup-samples');
    const who = await mcpCall('whoami', {});
    console.log('Authenticated as:', JSON.stringify(who));
    if (who.role !== 'admin') throw new Error(`Expected admin role for --cleanup-samples, got ${who.role}`);
    const deleted = [];
    for (const slug of LEGACY_SAMPLE_SLUGS) {
      try {
        await mcpCall('delete_project', { project: slug });
        console.log(`  [DELETED SAMPLE] ${slug}`);
        deleted.push({ slug, status: 'deleted' });
      } catch (e) {
        if (String(e.message).includes('-32004')) {
          console.log(`  [ALREADY ABSENT] ${slug}`);
          deleted.push({ slug, status: 'absent' });
        } else {
          throw e;
        }
      }
    }
    const after = await mcpCall('list_projects', { limit: 100 });
    console.log(`Cleanup done. Live total projects: ${after.total}`);
    if (reportPath) fs.writeFileSync(reportPath, JSON.stringify({ who, deleted, totalAfter: after.total }, null, 2));
    return;
  }

  if (!dryRun && !API_TOKEN) {
    throw new Error('GUILD_API_TOKEN environment variable is required (or pass --dry-run)');
  }

  let targets = CATALOG;
  if (batchFilter) targets = targets.filter((c) => c.batch === batchFilter);
  if (onlySet) targets = targets.filter((c) => onlySet.has(c.slug));

  let who = null;
  if (!dryRun) {
    who = await mcpCall('whoami', {});
    console.log('whoami:', JSON.stringify(who));
    if (!who.authenticated) throw new Error('Authentication failed in whoami');
  } else {
    console.log(`[DRY RUN] Validating ${targets.length} project payloads locally...`);
  }
  const results = [];

  for (const entry of targets) {
    assertAllowedCategory(entry.category, `catalog ${entry.slug}`);
    const projDir = path.join(PROJECTS_DIR, entry.slug);
    if (!fs.existsSync(projDir)) throw new Error(`Missing project dir: ${projDir}`);

    const thumbPath = path.join(projDir, 'docs', 'images', 'thumb.jpg');
    if (!fs.existsSync(thumbPath)) throw new Error(`Missing thumb.jpg for ${entry.slug}`);

    const { glb, stl } = pickModels(projDir);
    const exclude = new Set([glb, stl].filter(Boolean));
    const deliverableFiles = pickDeliverableFiles(projDir, exclude);
    const bom = parseBomFromCsv(entry.slug, path.join(projDir, 'hardware', 'bom.csv'));
    if (!bom.length) throw new Error(`Empty BOM parsed for ${entry.slug}`);
    const { desc_zh, desc_en } = extractReadmeDescriptions(
      path.join(projDir, 'README.md'),
      entry.title_zh,
      entry.title_en,
    );

    const uploaded = { thumb: null, glb: null, stl: null, files: [] };

    if (dryRun) {
      uploaded.thumb = { url: `/assets/thumbs/dry-${entry.slug}-thumb.jpg`, size_bytes: fs.statSync(thumbPath).size };
      if (glb) uploaded.glb = { origName: path.basename(glb), url: `/assets/models/dry-${path.basename(glb)}`, size_bytes: fs.statSync(glb).size };
      if (stl) uploaded.stl = { origName: path.basename(stl), url: `/assets/models/dry-${path.basename(stl)}`, size_bytes: fs.statSync(stl).size };
      for (const f of deliverableFiles) {
        uploaded.files.push({ origName: path.basename(f), url: `/assets/files/dry-${path.basename(f)}`, size_bytes: fs.statSync(f).size });
      }
    } else {
      // 1. Thumbnail via MCP upload_asset (small JPEG <= 350 KB)
      uploaded.thumb = await uploadViaMcp('thumb', thumbPath, sanitizeAssetName(entry.slug, 'thumb.jpg'));

      // 2. 3D Models via POST /api/assets multipart (supports up to 50 MB)
      if (glb) {
        const up = await uploadViaMultipart('model', glb, sanitizeAssetName(entry.slug, path.basename(glb)));
        uploaded.glb = { origName: path.basename(glb), ...up };
      }
      if (stl) {
        const up = await uploadViaMultipart('model', stl, sanitizeAssetName(entry.slug, path.basename(stl)));
        uploaded.stl = { origName: path.basename(stl), ...up };
      }

      // 3. Key deliverable files via POST /api/assets
      for (const f of deliverableFiles) {
        const up = await uploadViaMultipart('file', f, sanitizeAssetName(entry.slug, path.basename(f)));
        uploaded.files.push({ origName: path.basename(f), ...up });
      }
    }

    const phases = buildPhases(entry, projDir, uploaded);
    const payload = {
      slug: entry.slug,
      title_zh: entry.title_zh,
      title_en: entry.title_en,
      description_zh: desc_zh,
      description_en: desc_en,
      category: entry.category,
      phases,
      bom,
      cost_estimate: entry.cost_estimate,
      difficulty: entry.difficulty,
      license: 'MIT',
      github_url: `${GITHUB_REPO}/tree/main/projects/${entry.slug}`,
      thumbnail: uploaded.thumb.url,
    };

    if (dryRun) {
      console.log(
        `  [DRY OK] #${String(entry.number).padStart(2, '0')} ${entry.slug.padEnd(36)} | cat=${entry.category.padEnd(14)} | bom=${bom.length} | cost=¥${entry.cost_estimate} | glb=${uploaded.glb ? 'Y' : '-'} | stl=${uploaded.stl ? 'Y' : '-'} | files=${uploaded.files.length}`,
      );
      results.push({ number: entry.number, slug: entry.slug, category: entry.category, dryRun: true, bomCount: bom.length, cost: entry.cost_estimate, hasGlb: !!uploaded.glb, hasStl: !!uploaded.stl, fileCount: uploaded.files.length });
    } else {
      const upserted = await mcpCall('upsert_project', payload);
      const proj = upserted.project || upserted;
      console.log(
        `  [${upserted.created ? 'CREATED' : 'UPDATED'}] #${String(entry.number).padStart(2, '0')} ${entry.slug} -> id=${proj.id} thumb=${uploaded.thumb.url} glb=${uploaded.glb?.url || '-'} stl=${uploaded.stl?.url || '-'}`,
      );
      results.push({
        number: entry.number,
        slug: entry.slug,
        id: proj.id,
        created: Boolean(upserted.created),
        category: entry.category,
        cost_estimate: entry.cost_estimate,
        difficulty: entry.difficulty,
        bom_count: bom.length,
        thumbnail: uploaded.thumb.url,
        glb_url: uploaded.glb?.url || null,
        stl_url: uploaded.stl?.url || null,
        files_uploaded: uploaded.files.map((x) => ({ name: x.origName, url: x.url, size_bytes: x.size_bytes })),
      });
    }
  }

  console.log(`\nCompleted ${results.length}/${targets.length} projects (${dryRun ? 'DRY RUN' : 'LIVE'}).`);
  if (reportPath) {
    fs.mkdirSync(path.dirname(path.resolve(reportPath)), { recursive: true });
    fs.writeFileSync(reportPath, JSON.stringify({ apiUrl: API_URL, who, count: results.length, results }, null, 2));
    console.log(`Saved report to ${reportPath}`);
  }
}

main().catch((err) => {
  console.error('INGEST ERROR:', err?.message || err);
  process.exit(1);
});

