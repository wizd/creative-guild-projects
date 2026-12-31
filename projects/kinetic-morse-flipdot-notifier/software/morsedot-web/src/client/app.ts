interface DotTelemetry {
  channel: number;
  color: "yellow" | "orange";
  lit: boolean;
  angleDeg: number;
  pulseUs: number;
  moving: boolean;
}

interface WebhookRule {
  id: string;
  name: string;
  matchSource: string;
  matchEvent: string;
  morseText: string;
  patternMask: number;
  priority: string;
  sound: boolean;
  enabled: boolean;
}

interface EventRecord {
  id: string;
  timestamp: string;
  source: string;
  eventType: string;
  text: string;
  morse: string;
  priority: string;
  suppressedByDnd: boolean;
}

interface DeviceStatus {
  mode: string;
  muted: boolean;
  dndActive: boolean;
  servoPowerEn: boolean;
  estCurrentMa: number;
  buzzerFreqHz: number;
  wallTime: string;
  queueDepth: number;
  activeText: string;
  activeMorse: string;
  progressPercent: number;
  progressLabel: string;
  pomodoro: { phase: string; elapsedSec: number; completedCycles: number };
  totalFlips: number;
  dots: DotTelemetry[];
  config: {
    wpm: number;
    muted: boolean;
    simulatedTime: string | null;
    dnd: { enabled: boolean; startHour: number; endHour: number };
  };
  recentEvents: EventRecord[];
}

const CLIENT_MORSE: Record<string, string> = {
  A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.", G: "--.",
  H: "....", I: "..", J: ".---", K: "-.-", L: ".-..", M: "--", N: "-.",
  O: "---", P: ".--.", Q: "--.-", R: ".-.", S: "...", T: "-", U: "..-",
  V: "...-", W: ".--", X: "-..-", Y: "-.--", Z: "--..",
  "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
  "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
};

function previewMorse(text: string): string {
  return text
    .trim()
    .toUpperCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => [...w].map((c) => CLIENT_MORSE[c]).filter(Boolean).join(" "))
    .filter(Boolean)
    .join(" / ") || "—";
}

let currentStatus: DeviceStatus | null = null;
let audioEnabled = false;
let audioCtx: AudioContext | null = null;
let lastFlipCount = 0;

function playMechanicalClick(freqHz = 690): void {
  if (!audioEnabled) return;
  try {
    audioCtx = audioCtx ?? new AudioContext();
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(freqHz, now);
    gain.gain.setValueAtTime(0.06, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.045);
    osc.connect(gain).connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + 0.05);
  } catch {
    // Browser audio policy may block before gesture; ignore safely
  }
}

async function apiPost(url: string, body: Record<string, unknown> = {}): Promise<unknown> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

function buildFaceplateDom(): void {
  const dotsRow = document.getElementById("dots-row")!;
  const colors: ("yellow" | "orange")[] = ["yellow", "yellow", "orange", "yellow", "orange", "orange", "yellow"];
  const legends = ["dit", "dit", "dah", "dit", "dah", "dah", "dit"];

  dotsRow.innerHTML = "";
  for (let i = 0; i < 7; i++) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dot-cell";
    btn.dataset.channel = String(i + 1);
    btn.setAttribute("data-testid", `flip-dot-${i + 1}`);
    btn.setAttribute("aria-label", `Flip dot channel ${i + 1}`);
    btn.innerHTML = `
      <span class="aperture">
        <span class="rotor" id="rotor-${i}" style="transform: rotateY(180deg)">
          <span class="disc-face disc-front ${colors[i]}"><span class="servo-foot"></span></span>
          <span class="disc-face disc-back"><span class="servo-foot"></span></span>
        </span>
      </span>
      <span class="dot-legend"><span class="legend-${legends[i]}"></span></span>
    `;
    btn.addEventListener("click", () => {
      if (!currentStatus) return;
      const next = currentStatus.dots.map((d, idx) => (idx === i ? !d.lit : d.lit));
      void apiPost("/api/dots", { dots: next });
    });
    dotsRow.appendChild(btn);
  }

  const grille = document.getElementById("acoustic-grille")!;
  grille.innerHTML = "";
  for (let i = 0; i < 68; i++) {
    const hole = document.createElement("span");
    hole.className = "grille-hole";
    grille.appendChild(hole);
  }
}

function renderStatus(s: DeviceStatus): void {
  if (s.totalFlips > lastFlipCount && lastFlipCount > 0 && !s.muted && !s.dndActive) {
    playMechanicalClick(s.buzzerFreqHz || 740);
  }
  lastFlipCount = s.totalFlips;
  currentStatus = s;

  document.getElementById("t-mode")!.textContent = s.dndActive ? "NIGHT_DND" : s.mode.toUpperCase();
  document.getElementById("t-rail")!.textContent = s.servoPowerEn ? "5V ACTIVE" : "SLEEP";
  document.getElementById("t-current")!.textContent = `${s.estCurrentMa} mA`;
  document.getElementById("t-time")!.textContent = s.wallTime;
  document.getElementById("t-flips")!.textContent = String(s.totalFlips);
  document.getElementById("morse-tape")!.textContent = s.activeMorse || "—";
  document.getElementById("active-text-val")!.textContent = s.activeText || "—";
  document.getElementById("queue-depth-val")!.textContent = String(s.queueDepth);

  const muteBtn = document.getElementById("btn-mute")!;
  muteBtn.classList.toggle("active", s.muted);
  document.getElementById("mute-label")!.textContent = s.muted ? "MUTE: ON" : "MUTE: OFF";

  // Update 7 3D flip-dot rotors
  s.dots.forEach((d, i) => {
    const rotor = document.getElementById(`rotor-${i}`);
    if (rotor) {
      rotor.style.transform = `rotateY(${d.angleDeg}deg)`;
    }
    const cell = document.querySelector(`[data-testid="flip-dot-${i + 1}"]`);
    if (cell) {
      cell.setAttribute("data-lit", d.lit ? "true" : "false");
    }
  });

  // Progress & Pomodoro
  const litDots = Math.round((s.progressPercent / 100) * 7);
  document.getElementById("progress-val")!.textContent = `${s.progressPercent}%`;
  document.getElementById("progress-dots-val")!.textContent = `${litDots} / 7 dots`;
  const rangeProg = document.getElementById("range-progress") as HTMLInputElement;
  if (document.activeElement !== rangeProg) rangeProg.value = String(s.progressPercent);

  document.getElementById("pom-phase")!.textContent = s.pomodoro.phase.toUpperCase();
  const mm = String(Math.floor(s.pomodoro.elapsedSec / 60)).padStart(2, "0");
  const ss = String(s.pomodoro.elapsedSec % 60).padStart(2, "0");
  document.getElementById("pom-elapsed")!.textContent = `${mm}:${ss}`;
  document.getElementById("pom-cycles")!.textContent = String(s.pomodoro.completedCycles);

  // Servo telemetry tiles
  const tel = document.getElementById("servo-telemetry")!;
  tel.innerHTML = s.dots
    .map(
      (d) => `
      <div class="servo-tile ${d.lit ? "lit" : ""}">
        <div><strong>CH${d.channel}</strong> · ${d.color.toUpperCase()}</div>
        <div>${d.lit ? "BRIGHT" : "DARK"} · ${Math.round(d.angleDeg)}°</div>
        <div class="event-meta">PWM ${d.pulseUs} µs</div>
      </div>`,
    )
    .join("");

  // Event feed
  const list = document.getElementById("event-list")!;
  if (s.recentEvents.length === 0) {
    list.innerHTML = `<li class="event-item"><span class="event-meta">No events yet — send Morse or trigger a webhook.</span></li>`;
  } else {
    list.innerHTML = s.recentEvents
      .map(
        (e) => `
        <li class="event-item">
          <div>
            <strong>${e.text}</strong> <span class="event-meta">[${e.source}/${e.eventType}]</span>
            <div class="event-meta">${e.morse || "—"} ${e.suppressedByDnd ? "· SUPPRESSED (DND/MUTE)" : ""}</div>
          </div>
          <span class="event-meta">${e.priority.toUpperCase()}</span>
        </li>`,
      )
      .join("");
  }
}

async function refreshRules(): Promise<void> {
  const res = await fetch("/api/rules");
  const data = (await res.json()) as { rules: WebhookRule[] };
  const tbody = document.getElementById("rules-tbody")!;
  tbody.innerHTML = "";
  for (const r of data.rules) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><code>${r.matchSource}</code></td>
      <td><code>${r.matchEvent}</code></td>
      <td><strong>${r.morseText}</strong></td>
      <td>${r.priority}</td>
      <td><button class="btn-ghost" type="button" data-del-rule="${r.id}">Delete</button></td>
    `;
    tr.querySelector("[data-del-rule]")!.addEventListener("click", async () => {
      await fetch(`/api/rules/${encodeURIComponent(r.id)}`, { method: "DELETE" });
      await refreshRules();
    });
    tbody.appendChild(tr);
  }
}

function wireEvents(): void {
  // Tabs
  document.querySelectorAll<HTMLButtonElement>(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.tab!;
      document.querySelectorAll(".tab").forEach((t) => {
        t.classList.toggle("active", t === tab);
        t.setAttribute("aria-selected", t === tab ? "true" : "false");
      });
      document.querySelectorAll(".panel").forEach((p) => {
        p.classList.toggle("active", p.id === `panel-${target}`);
      });
    });
  });

  // Rear hardware buttons
  document.getElementById("btn-test-up")!.addEventListener("click", () => void apiPost("/api/test"));
  document.getElementById("btn-mute")!.addEventListener("click", () => {
    if (!currentStatus) return;
    void apiPost("/api/config", { muted: !currentStatus.muted });
  });
  document.getElementById("btn-audio")!.addEventListener("click", () => {
    audioEnabled = !audioEnabled;
    document.getElementById("audio-label")!.textContent = audioEnabled ? "ON" : "OFF";
    if (audioEnabled) playMechanicalClick(800);
  });
  document.getElementById("btn-all-on")!.addEventListener("click", () => void apiPost("/api/dots", { mask: 0b1111111 }));
  document.getElementById("btn-all-off")!.addEventListener("click", () => void apiPost("/api/dots", { mask: 0 }));

  // Morse form & presets
  const morseInput = document.getElementById("input-morse-text") as HTMLInputElement;
  const morsePreview = document.getElementById("live-morse-preview")!;
  morseInput.addEventListener("input", () => {
    morsePreview.textContent = previewMorse(morseInput.value);
  });
  document.getElementById("form-morse")!.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = morseInput.value.trim();
    if (!text) return;
    await apiPost("/api/morse", { text });
  });
  document.querySelectorAll<HTMLButtonElement>("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const txt = btn.dataset.preset!;
      morseInput.value = txt;
      morsePreview.textContent = previewMorse(txt);
      await apiPost("/api/morse", { text: txt });
    });
  });

  // Clock & WPM
  document.getElementById("btn-mode-clock")!.addEventListener("click", () => void apiPost("/api/mode", { mode: "morse_clock" }));
  document.getElementById("btn-mode-webhook")!.addEventListener("click", () => void apiPost("/api/mode", { mode: "webhook" }));
  const rangeWpm = document.getElementById("range-wpm") as HTMLInputElement;
  rangeWpm.addEventListener("input", () => {
    const wpm = Number(rangeWpm.value);
    document.getElementById("wpm-val")!.textContent = String(wpm);
    document.getElementById("unit-ms-val")!.textContent = String(Math.round(1200 / wpm));
  });
  rangeWpm.addEventListener("change", () => void apiPost("/api/config", { wpm: Number(rangeWpm.value) }));

  // Progress & Pomodoro
  const rangeProg = document.getElementById("range-progress") as HTMLInputElement;
  rangeProg.addEventListener("input", () => void apiPost("/api/progress", { percent: Number(rangeProg.value), label: "Manual Progress" }));
  document.querySelectorAll<HTMLButtonElement>("[data-pct]").forEach((btn) => {
    btn.addEventListener("click", () => void apiPost("/api/progress", { percent: Number(btn.dataset.pct), label: `Preset ${btn.dataset.pct}%` }));
  });
  document.getElementById("btn-pom-25")!.addEventListener("click", () => void apiPost("/api/progress", { pomodoro: { action: "start", workSec: 1500, breakSec: 300 } }));
  document.getElementById("btn-pom-demo")!.addEventListener("click", () => void apiPost("/api/progress", { pomodoro: { action: "start", workSec: 30, breakSec: 10 } }));
  document.getElementById("btn-pom-stop")!.addEventListener("click", () => void apiPost("/api/progress", { pomodoro: { action: "stop" } }));

  // Webhook Triggers
  document.getElementById("btn-wh-gh-pass")!.addEventListener("click", () =>
    void apiPost("/api/webhook/github", { action: "completed", workflow_run: { name: "CI", conclusion: "success" } }),
  );
  document.getElementById("btn-wh-gh-fail")!.addEventListener("click", () =>
    void apiPost("/api/webhook/github", { action: "completed", workflow_run: { name: "CI", conclusion: "failure" } }),
  );
  document.getElementById("btn-wh-mail")!.addEventListener("click", () => void apiPost("/api/webhook/generic", { event: "mail_new" }));
  document.getElementById("btn-wh-stock-up")!.addEventListener("click", () => void apiPost("/api/webhook/generic", { event: "stock_up" }));
  document.getElementById("btn-wh-stock-dn")!.addEventListener("click", () => void apiPost("/api/webhook/generic", { event: "stock_down" }));

  // Add custom rule
  document.getElementById("form-rule")!.addEventListener("submit", async (e) => {
    e.preventDefault();
    const matchSource = (document.getElementById("rule-source") as HTMLSelectElement).value;
    const matchEvent = (document.getElementById("rule-event") as HTMLInputElement).value.trim();
    const morseText = (document.getElementById("rule-morse") as HTMLInputElement).value.trim();
    const priority = (document.getElementById("rule-priority") as HTMLSelectElement).value;
    if (!matchEvent || !morseText) return;
    await apiPost("/api/rules", { name: matchEvent, matchSource, matchEvent, morseText, priority, sound: true });
    (document.getElementById("rule-event") as HTMLInputElement).value = "";
    (document.getElementById("rule-morse") as HTMLInputElement).value = "";
    await refreshRules();
  });

  // Night DND controls
  document.getElementById("btn-apply-dnd")!.addEventListener("click", async () => {
    const startHour = Number((document.getElementById("dnd-start-hour") as HTMLInputElement).value);
    const endHour = Number((document.getElementById("dnd-end-hour") as HTMLInputElement).value);
    const enabled = (document.getElementById("dnd-enabled") as HTMLInputElement).checked;
    const simulatedTime = (document.getElementById("sim-time") as HTMLInputElement).value.trim() || null;
    await apiPost("/api/config", {
      simulatedTime,
      dnd: { enabled, startHour, startMin: 0, endHour, endMin: 0, allowCritical: false },
    });
  });
  document.getElementById("btn-force-dnd")!.addEventListener("click", async () => {
    (document.getElementById("sim-time") as HTMLInputElement).value = "23:30";
    await apiPost("/api/mode", { mode: "night_dnd" });
  });
  document.getElementById("btn-wake-day")!.addEventListener("click", async () => {
    (document.getElementById("sim-time") as HTMLInputElement).value = "14:30";
    await apiPost("/api/config", { simulatedTime: "14:30" });
    await apiPost("/api/mode", { mode: "webhook" });
  });
}

async function boot(): Promise<void> {
  buildFaceplateDom();
  wireEvents();

  const initRes = await fetch("/api/status");
  renderStatus((await initRes.json()) as DeviceStatus);
  await refreshRules();

  const es = new EventSource("/api/events");
  es.onmessage = (ev) => {
    try {
      renderStatus(JSON.parse(ev.data) as DeviceStatus);
    } catch {
      // ignore malformed frame
    }
  };
}

void boot();
