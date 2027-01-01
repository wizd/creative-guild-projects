const state = {
  photos: [],
  currentIndex: 0,
  config: null,
  device: null,
  kenBurnsToggle: false,
  manualWakeUntil: 0,
  slideTimer: null,
  toastTimer: null,
};

const els = {
  root: document.getElementById("kioskRoot"),
  backdrop: document.getElementById("backdropLayer"),
  photoImg: document.getElementById("photoImg"),
  hudTop: document.getElementById("hudTop"),
  clockTime: document.getElementById("clockTime"),
  clockDate: document.getElementById("clockDate"),
  weatherBadge: document.getElementById("weatherBadge"),
  luxBadge: document.getElementById("luxBadge"),
  wsBadge: document.getElementById("wsBadge"),
  senderName: document.getElementById("senderName"),
  sourceTag: document.getElementById("sourceTag"),
  photoTime: document.getElementById("photoTime"),
  captionText: document.getElementById("captionText"),
  heartBtn: document.getElementById("heartBtn"),
  heartCount: document.getElementById("heartCount"),
  nextBtn: document.getElementById("nextBtn"),
  heartBurst: document.getElementById("heartBurst"),
  toast: document.getElementById("toastBanner"),
  sleepOverlay: document.getElementById("sleepOverlay"),
  sleepClock: document.getElementById("sleepClock"),
  sleepReasonText: document.getElementById("sleepReasonText"),
};

function playChime(type = "arrival") {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const notes = type === "heart" ? [523.25, 659.25] : [587.33, 880.0];
    notes.forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      const start = ctx.currentTime + i * 0.13;
      gain.gain.setValueAtTime(0.001, start);
      gain.gain.exponentialRampToValueAtTime(0.08, start + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.38);
    });
  } catch {
    // Ignore autoplay restriction in headless environments
  }
}

function showToast(text) {
  els.toast.textContent = text;
  els.toast.classList.add("show");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    els.toast.classList.remove("show");
  }, 3400);
}

function updateClock() {
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, "0");
  const mm = String(now.getMinutes()).padStart(2, "0");
  const timeStr = `${hh}:${mm}`;
  els.clockTime.textContent = timeStr;
  els.sleepClock.textContent = timeStr;
  const weekdays = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
  els.clockDate.textContent = `${now.getMonth() + 1}月${now.getDate()}日 ${weekdays[now.getDay()]}`;
}

function formatSource(source) {
  if (source === "email") return "邮件附件直传";
  if (source === "seed") return "示例画廊";
  return "手机扫码传图";
}

function renderDeviceState() {
  if (!state.device) return;
  const d = state.device;
  const modeText = d.isSleeping ? "息屏睡眠" : `PWM ${d.pwmDutyPercent}%`;
  els.luxBadge.textContent = `☀ ${d.lux} lx · ${modeText}`;

  const wokenTemporarily = Date.now() < state.manualWakeUntil;
  const shouldSleep = d.isSleeping && !wokenTemporarily;
  els.sleepOverlay.classList.toggle("sleeping", shouldSleep);
  els.sleepOverlay.setAttribute("aria-hidden", shouldSleep ? "false" : "true");
  els.root.style.filter = shouldSleep ? "brightness(1)" : `brightness(${d.screenBrightness})`;

  if (d.sleepReason === "ambient_dark") {
    els.sleepReasonText.textContent = `BH1750 检测到房间关灯 (${d.lux} lx) · 自动息屏节能中`;
  } else {
    els.sleepReasonText.textContent = "夜间定时息屏中 · 轻触屏幕临时唤醒 30 秒";
  }
}

function applyConfig() {
  if (!state.config) return;
  els.hudTop.style.display = state.config.showClock ? "flex" : "none";
  els.weatherBadge.textContent = state.config.weatherLabel || "客厅相框";
  restartSlideTimer();
}

function currentPhoto() {
  if (!state.photos.length) return null;
  if (state.currentIndex >= state.photos.length) state.currentIndex = 0;
  return state.photos[state.currentIndex];
}

function renderCurrentPhoto() {
  const photo = currentPhoto();
  if (!photo) {
    els.photoImg.classList.remove("visible");
    els.senderName.textContent = "MemoFrame";
    els.captionText.textContent = "请扫描管理页二维码，发送第一张家庭照片";
    els.heartCount.textContent = "0";
    return;
  }

  els.photoImg.classList.remove("visible", "ken-burns-a", "ken-burns-b", "portrait-fit");
  const isPortraitPhoto = photo.height > photo.width;
  const isLandscapeScreen = window.innerWidth >= window.innerHeight;
  if (isPortraitPhoto && isLandscapeScreen) {
    els.photoImg.classList.add("portrait-fit");
  }
  els.backdrop.style.backgroundImage = `url("${photo.thumbUrl}")`;
  els.photoImg.src = photo.url;
  els.photoImg.alt = photo.caption || `${photo.senderName} 发送的照片`;

  requestAnimationFrame(() => {
    els.photoImg.classList.add("visible");
    if (state.config?.kenBurnsEnabled !== false) {
      state.kenBurnsToggle = !state.kenBurnsToggle;
      els.photoImg.classList.add(state.kenBurnsToggle ? "ken-burns-a" : "ken-burns-b");
    }
  });

  els.senderName.textContent = photo.senderName;
  els.sourceTag.textContent = formatSource(photo.source);
  els.captionText.textContent = photo.caption || "分享了一段温暖时光";
  els.heartCount.textContent = String(photo.heartCount);
  els.photoTime.textContent = new Date(photo.createdAt).toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function nextPhoto() {
  if (state.photos.length <= 1) return;
  state.currentIndex = (state.currentIndex + 1) % state.photos.length;
  renderCurrentPhoto();
  restartSlideTimer();
}

function restartSlideTimer() {
  clearInterval(state.slideTimer);
  const sec = Math.max(4, Number(state.config?.slideIntervalSec || 12));
  state.slideTimer = setInterval(() => {
    if (!state.device?.isSleeping) nextPhoto();
  }, sec * 1000);
}

async function sendHeartReceipt() {
  const photo = currentPhoto();
  if (!photo) return;
  els.heartBtn.classList.add("pulsing");
  els.heartBurst.textContent = "♥";
  els.heartBurst.classList.remove("active");
  void els.heartBurst.offsetWidth;
  els.heartBurst.classList.add("active");
  playChime("heart");

  try {
    const res = await fetch(`/api/photos/${encodeURIComponent(photo.id)}/react`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ deviceLabel: state.config?.frameName || "客厅相框" }),
    });
    if (res.ok) {
      const data = await res.json();
      photo.heartCount = data.photo.heartCount;
      photo.isFavorite = data.photo.isFavorite;
      els.heartCount.textContent = String(photo.heartCount);
      showToast(`已向 ${photo.senderName} 发送“已收到爱心回执” ❤️`);
    }
  } finally {
    setTimeout(() => els.heartBtn.classList.remove("pulsing"), 550);
  }
}

function handleWsMessage(msg) {
  switch (msg.type) {
    case "init":
      state.config = msg.payload.config;
      state.device = msg.payload.device;
      state.photos = msg.payload.photos || [];
      state.currentIndex = 0;
      applyConfig();
      renderDeviceState();
      renderCurrentPhoto();
      break;

    case "photo:new": {
      const incoming = msg.payload;
      state.photos = [incoming, ...state.photos.filter((p) => p.id !== incoming.id)];
      state.currentIndex = 0;
      renderCurrentPhoto();
      restartSlideTimer();
      playChime("arrival");
      showToast(`收到 ${incoming.senderName} 发来的新照片 ✨`);
      break;
    }

    case "photo:heart": {
      const updated = msg.payload.photo;
      const idx = state.photos.findIndex((p) => p.id === updated.id);
      if (idx >= 0) state.photos[idx] = updated;
      if (currentPhoto()?.id === updated.id) {
        els.heartCount.textContent = String(updated.heartCount);
      }
      break;
    }

    case "photo:updated": {
      const updated = msg.payload;
      const idx = state.photos.findIndex((p) => p.id === updated.id);
      if (idx >= 0) state.photos[idx] = updated;
      break;
    }

    case "photo:deleted": {
      const id = msg.payload.id;
      state.photos = state.photos.filter((p) => p.id !== id);
      if (state.currentIndex >= state.photos.length) state.currentIndex = 0;
      renderCurrentPhoto();
      break;
    }

    case "config:updated":
      state.config = msg.payload;
      applyConfig();
      break;

    case "device:state":
      state.device = msg.payload;
      renderDeviceState();
      break;

    case "kiosk:command":
      if (msg.payload.button === "favorite") {
        void sendHeartReceipt();
      } else if (msg.payload.button === "next") {
        nextPhoto();
      }
      break;
  }
}

function connectWs() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws?role=kiosk`);

  ws.addEventListener("open", () => {
    els.wsBadge.textContent = "● 实时连接";
    els.wsBadge.classList.remove("offline");
  });

  ws.addEventListener("message", (ev) => {
    try {
      handleWsMessage(JSON.parse(ev.data));
    } catch {
      // Ignore malformed frame
    }
  });

  ws.addEventListener("close", () => {
    els.wsBadge.textContent = "○ 重连中...";
    els.wsBadge.classList.add("offline");
    setTimeout(connectWs, 2500);
  });
}

// Interactive touch & physical button key bindings
els.heartBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  void sendHeartReceipt();
});

els.nextBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  nextPhoto();
});

// Tapping the main photo area sends a heart receipt (family-friendly Skylight-inspired UX)
els.root.addEventListener("click", () => {
  if (els.sleepOverlay.classList.contains("sleeping")) {
    state.manualWakeUntil = Date.now() + 30_000;
    renderDeviceState();
    setTimeout(renderDeviceState, 30_500);
    return;
  }
  void sendHeartReceipt();
});

window.addEventListener("keydown", (e) => {
  if (e.key === "f" || e.key === "F" || e.key === "l" || e.key === "L") {
    void sendHeartReceipt();
  } else if (e.key === "ArrowRight" || e.key === "n" || e.key === "N") {
    nextPhoto();
  }
});

updateClock();
setInterval(updateClock, 1000);
connectWs();
