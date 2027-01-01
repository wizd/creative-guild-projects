import React from 'react';

/**
 * Clean 1280x720 (16:9) publication-grade hero product render for Creative Guild (output/thumbnail.png).
 * Accessed via ?view=thumbnail and captured in headless Chromium.
 */
export const ThumbnailCard: React.FC = () => {
  const perimeterAngles = [-18, 54, 126, 198, 270];
  return (
    <div className="thumb-stage" data-testid="thumbnail-stage">
      {/* Subtle studio radial backdrop */}
      <div className="thumb-glow-red" />
      <div className="thumb-glow-cyan" />

      {/* Left: Clean Product Identity & Core Engineering Highlights */}
      <div className="thumb-left">
        <div className="thumb-kicker">
          <span className="thumb-dot" />
          CREATIVE GUILD · OPEN HARDWARE #74 · MIT
        </div>
        <h1 className="thumb-title">
          IR-Blaster Hub <span>360°</span>
        </h1>
        <p className="thumb-subtitle">
          全向智能红外万能遥控中枢 · 开源本地化
          <br />
          <span>Universal Smart TV, AC &amp; Home Assistant Wi-Fi IR Hub</span>
        </p>

        <div className="thumb-specs">
          <div className="thumb-spec-pill">
            <strong>Ø64mm</strong>
            <span>圆形双层 PCB</span>
          </div>
          <div className="thumb-spec-pill">
            <strong>6× 940nm</strong>
            <span>10m 无死角发射</span>
          </div>
          <div className="thumb-spec-pill">
            <strong>ESP32-C3</strong>
            <span>RMT + MQTT HA</span>
          </div>
          <div className="thumb-spec-pill">
            <strong>SHT40</strong>
            <span>温湿度空调联动</span>
          </div>
        </div>

        <div className="thumb-tags">
          <span>KiCad 8/9</span>
          <span>ESP-IDF C++17</span>
          <span>NEC / Sony / RC5 / RC6 / AC RAW</span>
          <span>STL / GLB</span>
        </div>
      </div>

      {/* Right: Studio Isometric 3D Hardware + Translucent Dome + Floating Remote Card */}
      <div className="thumb-right">
        <svg viewBox="0 0 600 560" className="thumb-hero-svg" aria-label="IR-Blaster Hub 360 Product Hero">
          <defs>
            <radialGradient id="floorGlow" cx="50%" cy="55%" r="50%">
              <stop offset="0%" stopColor="#ff2e63" stopOpacity="0.42" />
              <stop offset="55%" stopColor="#38bdf8" stopOpacity="0.14" />
              <stop offset="100%" stopColor="#070a11" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="baseBody" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#1c2230" />
              <stop offset="42%" stopColor="#2e374b" />
              <stop offset="100%" stopColor="#11151f" />
            </linearGradient>
            <radialGradient id="pcbSurface" cx="42%" cy="35%" r="65%">
              <stop offset="0%" stopColor="#18222e" />
              <stop offset="100%" stopColor="#0a0f16" />
            </radialGradient>
            <radialGradient id="frostedDome" cx="38%" cy="24%" r="72%">
              <stop offset="0%" stopColor="#ffffff" stopOpacity="0.34" />
              <stop offset="28%" stopColor="#ff4d7d" stopOpacity="0.18" />
              <stop offset="68%" stopColor="#1f1120" stopOpacity="0.58" />
              <stop offset="100%" stopColor="#0c0910" stopOpacity="0.86" />
            </radialGradient>
            <radialGradient id="ledHalo" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#ff3b6b" stopOpacity="1" />
              <stop offset="45%" stopColor="#ff3b6b" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#ff3b6b" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="copperTrace" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#fbbf24" />
              <stop offset="100%" stopColor="#d97706" />
            </linearGradient>
          </defs>

          {/* Ground reflection + 360° optical emission waves */}
          <ellipse cx="290" cy="392" rx="255" ry="118" fill="url(#floorGlow)" />
          <ellipse cx="290" cy="378" rx="242" ry="96" fill="none" stroke="#ff3b6b" strokeOpacity="0.38" strokeWidth="2" strokeDasharray="8 6" />
          <ellipse cx="290" cy="378" rx="198" ry="78" fill="none" stroke="#ff3b6b" strokeOpacity="0.58" strokeWidth="2.2" />
          <ellipse cx="290" cy="378" rx="156" ry="61" fill="none" stroke="#38bdf8" strokeOpacity="0.45" strokeWidth="1.5" strokeDasharray="4 4" />

          {/* Matte obsidian Ø70mm base cylinder */}
          <path
            d="M 136 336 L 136 376 A 154 62 0 0 0 444 376 L 444 336 Z"
            fill="url(#baseBody)"
            stroke="#3b4760"
            strokeWidth="1.5"
          />
          <ellipse cx="290" cy="336" rx="154" ry="62" fill="#232a3a" stroke="#475569" strokeWidth="1.5" />

          {/* USB-C recessed rear/side port highlight */}
          <rect x="268" y="380" width="44" height="14" rx="7" fill="#090b10" stroke="#94a3b8" strokeWidth="1.6" />
          <rect x="278" y="385" width="24" height="4" rx="2" fill="#38bdf8" opacity="0.85" />

          {/* Ø64mm Circular Matte-Black ENIG PCB inside dome */}
          <ellipse cx="290" cy="332" rx="138" ry="54" fill="url(#pcbSurface)" stroke="url(#copperTrace)" strokeWidth="2.2" />
          <ellipse cx="290" cy="332" rx="116" ry="44" fill="none" stroke="#d97706" strokeOpacity="0.45" strokeWidth="1.2" strokeDasharray="6 4" />

          {/* ESP32-C3-MINI-1-N4 RF Module */}
          <g transform="translate(244, 294)">
            <rect x="0" y="0" width="76" height="36" rx="4" fill="#cbd5e1" stroke="#64748b" strokeWidth="1.4" />
            <rect x="4" y="4" width="52" height="28" rx="2" fill="#94a3b8" />
            <text x="30" y="21" textAnchor="middle" fontSize="10" fill="#0f172a" fontFamily="monospace" fontWeight="800">
              ESP32-C3
            </text>
            {/* Meander PCB antenna */}
            <path d="M 60 8 L 70 8 L 70 14 L 62 14 L 62 20 L 70 20 L 70 26 L 60 26" fill="none" stroke="#f59e0b" strokeWidth="2" />
          </g>

          {/* SHT40 sensor & VS1838B RX module */}
          <rect x="358" y="330" width="22" height="14" rx="2" fill="#0284c7" stroke="#bae6fd" strokeWidth="1.2" />
          <rect x="210" y="336" width="26" height="18" rx="3" fill="#334155" stroke="#94a3b8" strokeWidth="1.2" />

          {/* 5x Perimeter 940nm High-Power IR LEDs with radial beam cones */}
          {perimeterAngles.map((deg) => {
            const rad = (deg * Math.PI) / 180;
            const lx = 290 + 114 * Math.cos(rad);
            const ly = 332 + 44 * Math.sin(rad);
            const bx = 290 + 210 * Math.cos(rad);
            const by = 332 + 82 * Math.sin(rad);
            return (
              <g key={deg}>
                <line x1={lx} y1={ly} x2={bx} y2={by} stroke="#ff3b6b" strokeOpacity="0.65" strokeWidth="3.5" strokeLinecap="round" />
                <circle cx={lx} cy={ly} r="22" fill="url(#ledHalo)" />
                <circle cx={lx} cy={ly} r="6.5" fill="#ff4d7d" stroke="#ffe4e6" strokeWidth="1.8" />
              </g>
            );
          })}

          {/* 1x Zenith Upward 940nm IR LED */}
          <line x1="290" y1="322" x2="290" y2="145" stroke="#ff3b6b" strokeOpacity="0.55" strokeWidth="4" strokeDasharray="6 6" />
          <circle cx="290" cy="322" r="28" fill="url(#ledHalo)" />
          <circle cx="290" cy="322" r="8" fill="#ff3b6b" stroke="#fff1f2" strokeWidth="2" />

          {/* Low-profile Smoked Frosted IR-Transparent Optical Dome */}
          <path
            d="M 138 334 C 138 205, 442 205, 442 334 A 152 60 0 0 1 138 334 Z"
            fill="url(#frostedDome)"
            stroke="rgba(255,255,255,0.28)"
            strokeWidth="1.8"
          />
          {/* Specular studio rim highlight */}
          <path
            d="M 178 272 C 212 224, 300 214, 362 240"
            fill="none"
            stroke="rgba(255,255,255,0.45)"
            strokeWidth="3.5"
            strokeLinecap="round"
          />

          {/* Floating Mini Web Studio Remote Preview Card (top right) */}
          <g transform="translate(394, 48)">
            <rect x="0" y="0" width="174" height="214" rx="18" fill="rgba(15, 23, 42, 0.92)" stroke="rgba(56, 189, 248, 0.45)" strokeWidth="1.6" />
            <text x="16" y="26" fontSize="10" fill="#38bdf8" fontFamily="monospace" fontWeight="700">
              WEB REMOTE STUDIO
            </text>
            <text x="16" y="42" fontSize="12" fill="#f8fafc" fontWeight="700">
              客厅 TV · 变频空调
            </text>
            {/* Virtual buttons */}
            <rect x="16" y="56" width="42" height="32" rx="8" fill="#be123c" />
            <text x="37" y="76" textAnchor="middle" fontSize="13" fill="#fff">⏻</text>
            <rect x="66" y="56" width="42" height="32" rx="8" fill="#0369a1" />
            <text x="87" y="75" textAnchor="middle" fontSize="10" fill="#fff" fontWeight="700">HDMI2</text>
            <rect x="116" y="56" width="42" height="32" rx="8" fill="#0f766e" />
            <text x="137" y="75" textAnchor="middle" fontSize="10" fill="#fff" fontWeight="700">25°C</text>

            <rect x="16" y="98" width="142" height="34" rx="8" fill="#1e293b" stroke="#334155" />
            <text x="87" y="119" textAnchor="middle" fontSize="11" fill="#f8fafc" fontWeight="600">
              ▶ 观影模式 Macro
            </text>

            {/* Mini oscillogram */}
            <rect x="16" y="144" width="142" height="52" rx="8" fill="#090d16" stroke="#1e293b" />
            <text x="24" y="159" fontSize="8.5" fill="#94a3b8" fontFamily="monospace">
              38kHz RMT · 24.8°C
            </text>
            <polyline
              fill="none"
              stroke="#fb7185"
              strokeWidth="1.8"
              points="24,186 24,168 40,168 40,186 50,186 50,168 56,168 56,186 68,186 68,168 74,168 74,186 84,186 84,168 90,168 90,186 106,186 106,168 112,168 112,186 124,186 124,168 130,168 130,186 148,186"
            />
          </g>

          {/* Engineering Callout Pointers */}
          <g fontFamily="monospace" fontSize="11" fill="#e2e8f0">
            <line x1="290" y1="158" x2="225" y2="124" stroke="#fda4af" strokeWidth="1.2" />
            <circle cx="290" cy="158" r="3" fill="#ff3b6b" />
            <text x="218" y="120" textAnchor="end" fill="#fda4af" fontWeight="700">ZENITH 940nm + 5× RING</text>
            <text x="218" y="135" textAnchor="end" fill="#94a3b8" fontSize="10">AO3400A 660mA Pulsed</text>

            <line x1="186" y1="422" x2="146" y2="466" stroke="#7dd3fc" strokeWidth="1.2" />
            <circle cx="186" cy="422" r="3" fill="#38bdf8" />
            <text x="148" y="484" textAnchor="start" fill="#7dd3fc" fontWeight="700">Ø70×24.5mm DOME</text>
            <text x="148" y="499" textAnchor="start" fill="#94a3b8" fontSize="10">Frosted IR-Transmissive</text>
          </g>
        </svg>
      </div>
    </div>
  );
};
