import sharp from "sharp";
import type { MemoFrameDB } from "./db.js";
import { processAndSaveImage } from "./imageProcessor.js";

/**
 * Generate original vector-rendered demo artworks on first boot so the frame
 * displays warm family-living-room artwork out of the box with zero third-party assets.
 */
function buildLakeWalkSvg(): Buffer {
  const svg = `
  <svg xmlns="http://www.w3.org/2000/svg" width="1280" height="750" viewBox="0 0 1280 750">
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#3E7C95"/>
        <stop offset="55%" stop-color="#87B8B9"/>
        <stop offset="100%" stop-color="#EBD8B7"/>
      </linearGradient>
      <linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#5194A4"/>
        <stop offset="100%" stop-color="#2E6478"/>
      </linearGradient>
    </defs>
    <rect width="1280" height="750" fill="url(#sky)"/>
    <circle cx="850" cy="210" r="76" fill="#FAF2D6" opacity="0.95"/>
    <path d="M0 390 Q210 250 420 350 T860 310 T1280 370 L1280 480 L0 480 Z" fill="#4B7B85"/>
    <path d="M0 420 Q300 320 620 395 T1280 390 L1280 520 L0 520 Z" fill="#325F6C"/>
    <rect x="0" y="445" width="1280" height="145" fill="url(#water)"/>
    <g fill="#F8EED3" opacity="0.65">
      <rect x="780" y="470" width="120" height="6" rx="3"/>
      <rect x="815" y="492" width="85" height="5" rx="2.5"/>
      <rect x="795" y="514" width="60" height="4" rx="2"/>
    </g>
    <path d="M0 545 Q420 495 820 555 T1280 520 L1280 750 L0 750 Z" fill="#6D8B4C"/>
    <path d="M0 595 Q360 560 720 610 T1280 575 L1280 750 L0 750 Z" fill="#365D3B"/>
    <path d="M590 750 Q630 620 720 540 L765 545 Q690 625 685 750 Z" fill="#E3D2AC"/>
    <g transform="translate(960, 415)">
      <rect x="0" y="25" width="92" height="55" fill="#F5ECD7"/>
      <polygon points="-10,28 46,-14 102,28" fill="#C45335"/>
      <rect x="34" y="46" width="20" height="34" fill="#8C4E32"/>
      <rect x="12" y="42" width="14" height="14" fill="#507F8C"/>
      <rect x="66" y="42" width="14" height="14" fill="#507F8C"/>
    </g>
    <g transform="translate(565, 520)">
      <circle cx="0" cy="0" r="13" fill="#2A3B4C"/>
      <path d="M-16 42 L0 12 L16 42 Z" fill="#D4663A"/>
      <circle cx="52" cy="-2" r="13" fill="#2A3B4C"/>
      <path d="M36 44 L52 10 L68 44 Z" fill="#2F5D7C"/>
      <circle cx="27" cy="18" r="9" fill="#2A3B4C"/>
      <path d="M18 46 L27 25 L36 46 Z" fill="#E2B249"/>
    </g>
    <g fill="#E9C46A" opacity="0.85">
      <circle cx="140" cy="645" r="5"/><circle cx="195" cy="670" r="4"/><circle cx="265" cy="635" r="5"/>
      <circle cx="340" cy="685" r="4"/><circle cx="885" cy="660" r="5"/><circle cx="980" cy="640" r="4"/>
      <circle cx="1080" cy="675" r="5"/><circle cx="1160" cy="630" r="4"/>
    </g>
  </svg>`;
  return Buffer.from(svg, "utf-8");
}

function buildMorningTeaSvg(): Buffer {
  const svg = `
  <svg xmlns="http://www.w3.org/2000/svg" width="1280" height="750" viewBox="0 0 1280 750">
    <defs>
      <linearGradient id="wall" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#F6EDE0"/>
        <stop offset="100%" stop-color="#E5D3B8"/>
      </linearGradient>
    </defs>
    <rect width="1280" height="750" fill="url(#wall)"/>
    <polygon points="0,0 560,0 320,750 0,750" fill="#FFF8EC" opacity="0.55"/>
    <rect x="0" y="510" width="1280" height="240" fill="#C99B6B"/>
    <rect x="0" y="510" width="1280" height="12" fill="#B28151"/>
    <g transform="translate(260, 220)">
      <ellipse cx="95" cy="300" rx="85" ry="22" fill="#B28151" opacity="0.4"/>
      <path d="M40 300 Q30 190 95 160 Q160 190 150 300 Z" fill="#EFEAE0" stroke="#D5CBB8" stroke-width="4"/>
      <path d="M95 165 Q65 95 25 75" fill="none" stroke="#3F6E4E" stroke-width="7" stroke-linecap="round"/>
      <path d="M95 165 Q105 80 140 45" fill="none" stroke="#2F593D" stroke-width="7" stroke-linecap="round"/>
      <path d="M95 165 Q135 120 185 110" fill="none" stroke="#4D7E5B" stroke-width="6" stroke-linecap="round"/>
      <ellipse cx="32" cy="70" rx="34" ry="16" transform="rotate(-25 32 70)" fill="#4D7E5B"/>
      <ellipse cx="145" cy="48" rx="36" ry="17" transform="rotate(28 145 48)" fill="#3F6E4E"/>
      <ellipse cx="185" cy="112" rx="30" ry="14" transform="rotate(-10 185 112)" fill="#5C8F6A"/>
    </g>
    <g transform="translate(700, 385)">
      <ellipse cx="120" cy="145" rx="115" ry="24" fill="#9E6E42" opacity="0.35"/>
      <rect x="42" y="40" width="156" height="102" rx="22" fill="#D26D47"/>
      <path d="M198 62 C238 62, 238 118, 198 118" fill="none" stroke="#D26D47" stroke-width="18" stroke-linecap="round"/>
      <ellipse cx="120" cy="44" rx="78" ry="18" fill="#F4EDE2"/>
      <ellipse cx="120" cy="45" rx="64" ry="12" fill="#8C5A3C"/>
      <path d="M95 10 Q85 -20 105 -45" fill="none" stroke="#FFFDF9" stroke-width="6" stroke-linecap="round" opacity="0.7"/>
      <path d="M135 5 Q148 -28 128 -55" fill="none" stroke="#FFFDF9" stroke-width="6" stroke-linecap="round" opacity="0.6"/>
    </g>
  </svg>`;
  return Buffer.from(svg, "utf-8");
}

export async function seedDemoPhotosIfEmpty(db: MemoFrameDB, mediaDir: string): Promise<void> {
  if (db.countPhotos() > 0) return;

  const samples = [
    {
      svg: buildMorningTeaSvg(),
      senderName: "小暖",
      caption: "周末清晨泡好热茶，愿爸爸妈妈每天都舒心自在",
      createdAt: new Date(Date.now() - 3600_000).toISOString(),
    },
    {
      svg: buildLakeWalkSvg(),
      senderName: "全家出游",
      caption: "湖畔散步的周日下午 · MemoFrame WiFi 零订阅家庭相框",
      createdAt: new Date().toISOString(),
    },
  ];

  for (const s of samples) {
    const pngBuf = await sharp(s.svg).png().toBuffer();
    const saved = await processAndSaveImage(pngBuf, mediaDir);
    db.insertPhoto({
      ...saved,
      senderName: s.senderName,
      caption: s.caption,
      source: "seed",
      createdAt: s.createdAt,
    });
  }
}
