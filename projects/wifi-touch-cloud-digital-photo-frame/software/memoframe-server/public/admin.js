const state = {
  photos: [],
  favoriteOnly: false,
  uploadUrl: "",
};

const els = {
  qrImg: document.getElementById("qrImg"),
  uploadUrlText: document.getElementById("uploadUrlText"),
  copyUrlBtn: document.getElementById("copyUrlBtn"),
  openUploadLink: document.getElementById("openUploadLink"),
  hwStatusTag: document.getElementById("hwStatusTag"),
  luxSlider: document.getElementById("luxSlider"),
  luxValLabel: document.getElementById("luxValLabel"),
  simDarkBtn: document.getElementById("simDarkBtn"),
  simDayBtn: document.getElementById("simDayBtn"),
  btnFavHw: document.getElementById("btnFavHw"),
  btnNextHw: document.getElementById("btnNextHw"),
  settingsForm: document.getElementById("settingsForm"),
  cfgFrameName: document.getElementById("cfgFrameName"),
  cfgInterval: document.getElementById("cfgInterval"),
  cfgWeather: document.getElementById("cfgWeather"),
  cfgNightStart: document.getElementById("cfgNightStart"),
  cfgNightEnd: document.getElementById("cfgNightEnd"),
  cfgKenBurns: document.getElementById("cfgKenBurns"),
  cfgNightSleep: document.getElementById("cfgNightSleep"),
  cfgAutoBright: document.getElementById("cfgAutoBright"),
  settingsStatus: document.getElementById("settingsStatus"),
  photoCount: document.getElementById("photoCount"),
  filterAll: document.getElementById("filterAll"),
  filterFav: document.getElementById("filterFav"),
  galleryGrid: document.getElementById("galleryGrid"),
  emailWebhookForm: document.getElementById("emailWebhookForm"),
  emailFrom: document.getElementById("emailFrom"),
  emailSubject: document.getElementById("emailSubject"),
  emailFile: document.getElementById("emailFile"),
  emailStatus: document.getElementById("emailStatus"),
};

function renderDevice(device) {
  if (!device) return;
  els.luxSlider.value = String(Math.min(300, Math.round(device.lux)));
  els.luxValLabel.textContent = `${device.lux} lx · PWM ${device.pwmDutyPercent}%`;
  els.hwStatusTag.textContent = device.isSleeping ? "息屏睡眠中" : "正常亮屏";
  els.hwStatusTag.className = device.isSleeping ? "tag sleep" : "tag ok";
}

function populateConfig(config) {
  if (!config) return;
  els.cfgFrameName.value = config.frameName || "";
  els.cfgInterval.value = String(config.slideIntervalSec || 12);
  els.cfgWeather.value = config.weatherLabel || "";
  els.cfgNightStart.value = config.nightStart || "22:30";
  els.cfgNightEnd.value = config.nightEnd || "07:00";
  els.cfgKenBurns.checked = Boolean(config.kenBurnsEnabled);
  els.cfgNightSleep.checked = Boolean(config.nightSleepEnabled);
  els.cfgAutoBright.checked = Boolean(config.autoBrightnessEnabled);
}

function renderGallery() {
  const list = state.favoriteOnly
    ? state.photos.filter((p) => p.isFavorite)
    : state.photos;
  els.photoCount.textContent = String(list.length);
  els.galleryGrid.replaceChildren();

  if (!list.length) {
    const p = document.createElement("p");
    p.className = "panel-sub";
    p.textContent = state.favoriteOnly ? "暂无收藏照片，可在客厅相框点击爱心或下方收藏。" : "暂无照片";
    els.galleryGrid.appendChild(p);
    return;
  }

  for (const photo of list) {
    const card = document.createElement("article");
    card.className = "photo-card";

    const img = document.createElement("img");
    img.src = photo.thumbUrl;
    img.alt = photo.caption || photo.senderName;

    const body = document.createElement("div");
    body.className = "photo-body";

    const meta = document.createElement("div");
    meta.className = "photo-meta";
    const sender = document.createElement("span");
    sender.className = "photo-sender";
    sender.textContent = `${photo.senderName} · ${photo.source === "email" ? "邮件" : photo.source === "seed" ? "示例" : "扫码"}`;
    const dim = document.createElement("span");
    dim.className = "photo-dim";
    dim.textContent = `${photo.width}×${photo.height} (EXIF:${photo.origOrientation})`;
    meta.append(sender, dim);

    const cap = document.createElement("p");
    cap.className = "photo-caption";
    cap.textContent = photo.caption || "（无留言）";

    const actions = document.createElement("div");
    actions.className = "card-actions";

    const favBtn = document.createElement("button");
    favBtn.type = "button";
    favBtn.className = photo.isFavorite ? "mini-btn fav-on" : "mini-btn";
    favBtn.textContent = `♥ ${photo.heartCount} ${photo.isFavorite ? "已收藏" : "收藏"}`;
    favBtn.addEventListener("click", async () => {
      await fetch(`/api/photos/${encodeURIComponent(photo.id)}/favorite`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ isFavorite: !photo.isFavorite }),
      });
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "mini-btn del";
    delBtn.textContent = "删除";
    delBtn.addEventListener("click", async () => {
      await fetch(`/api/photos/${encodeURIComponent(photo.id)}`, { method: "DELETE" });
    });

    actions.append(favBtn, delBtn);
    body.append(meta, cap, actions);
    card.append(img, body);
    els.galleryGrid.appendChild(card);
  }
}

async function loadInitialConfig() {
  const res = await fetch("/api/config");
  const data = await res.json();
  state.uploadUrl = data.uploadUrl;
  els.qrImg.src = data.qrDataUrl;
  els.uploadUrlText.textContent = data.uploadUrl;
  els.openUploadLink.href = data.uploadUrl;
  populateConfig(data.config);
  renderDevice(data.device);
}

async function pushLux(lux) {
  const res = await fetch("/api/device/sensor", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lux }),
  });
  if (res.ok) {
    const data = await res.json();
    renderDevice(data.device);
  }
}

els.luxSlider.addEventListener("input", () => {
  void pushLux(Number(els.luxSlider.value));
});
els.simDarkBtn.addEventListener("click", () => void pushLux(1));
els.simDayBtn.addEventListener("click", () => void pushLux(160));

els.btnFavHw.addEventListener("click", async () => {
  await fetch("/api/device/button", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ button: "favorite" }),
  });
});

els.btnNextHw.addEventListener("click", async () => {
  await fetch("/api/device/button", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ button: "next" }),
  });
});

els.copyUrlBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(state.uploadUrl);
    els.copyUrlBtn.textContent = "已复制 ✓";
    setTimeout(() => (els.copyUrlBtn.textContent = "复制传图链接"), 1800);
  } catch {
    els.copyUrlBtn.textContent = "请手动复制上方链接";
  }
});

els.filterAll.addEventListener("click", () => {
  state.favoriteOnly = false;
  els.filterAll.classList.add("active");
  els.filterFav.classList.remove("active");
  renderGallery();
});

els.filterFav.addEventListener("click", () => {
  state.favoriteOnly = true;
  els.filterFav.classList.add("active");
  els.filterAll.classList.remove("active");
  renderGallery();
});

els.settingsForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    frameName: els.cfgFrameName.value.trim(),
    slideIntervalSec: Number(els.cfgInterval.value),
    weatherLabel: els.cfgWeather.value.trim(),
    nightStart: els.cfgNightStart.value,
    nightEnd: els.cfgNightEnd.value,
    kenBurnsEnabled: els.cfgKenBurns.checked,
    nightSleepEnabled: els.cfgNightSleep.checked,
    autoBrightnessEnabled: els.cfgAutoBright.checked,
  };
  const res = await fetch("/api/config", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  els.settingsStatus.textContent = res.ok ? "设置已同步到客厅相框 ✓" : "保存失败";
});

els.emailWebhookForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = els.emailFile.files?.[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("from", els.emailFrom.value.trim());
  formData.append("subject", els.emailSubject.value.trim());
  formData.append("attachments", file);

  els.emailStatus.textContent = "正在通过 Webhook 入库...";
  const res = await fetch("/api/webhooks/email", { method: "POST", body: formData });
  const data = await res.json();
  if (res.ok) {
    els.emailStatus.textContent = `邮件入库成功 (${data.ingestedCount} 张) 并已推送相框 ✓`;
    els.emailFile.value = "";
  } else {
    els.emailStatus.textContent = data.error || "入库失败";
  }
});

function connectWs() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws?role=admin`);
  ws.addEventListener("message", (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === "init") {
        state.photos = msg.payload.photos || [];
        renderDevice(msg.payload.device);
        renderGallery();
      } else if (msg.type === "photo:new") {
        state.photos = [msg.payload, ...state.photos.filter((p) => p.id !== msg.payload.id)];
        renderGallery();
      } else if (msg.type === "photo:heart") {
        const u = msg.payload.photo;
        const idx = state.photos.findIndex((p) => p.id === u.id);
        if (idx >= 0) state.photos[idx] = u;
        renderGallery();
      } else if (msg.type === "photo:updated") {
        const idx = state.photos.findIndex((p) => p.id === msg.payload.id);
        if (idx >= 0) state.photos[idx] = msg.payload;
        renderGallery();
      } else if (msg.type === "photo:deleted") {
        state.photos = state.photos.filter((p) => p.id !== msg.payload.id);
        renderGallery();
      } else if (msg.type === "device:state") {
        renderDevice(msg.payload);
      }
    } catch {
      // Ignore malformed frame
    }
  });
  ws.addEventListener("close", () => setTimeout(connectWs, 2500));
}

void loadInitialConfig();
connectWs();
