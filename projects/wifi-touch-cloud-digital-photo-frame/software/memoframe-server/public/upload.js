const urlParams = new URLSearchParams(location.search);
const uploadToken = urlParams.get("token") || "";

const els = {
  frameTitle: document.getElementById("frameTitle"),
  wsStatus: document.getElementById("wsStatus"),
  heartNotice: document.getElementById("heartNotice"),
  form: document.getElementById("uploadForm"),
  senderInput: document.getElementById("senderInput"),
  photoInput: document.getElementById("photoInput"),
  dropPrompt: document.getElementById("dropPrompt"),
  previewImg: document.getElementById("previewImg"),
  captionInput: document.getElementById("captionInput"),
  charCount: document.getElementById("charCount"),
  submitBtn: document.getElementById("submitBtn"),
  feedback: document.getElementById("formFeedback"),
  recentList: document.getElementById("recentList"),
};

let recentPhotos = [];

// Remember family member nickname locally for zero-registration frictionless sharing
const savedName = localStorage.getItem("memoframe_sender_name");
if (savedName) els.senderInput.value = savedName;

els.captionInput.addEventListener("input", () => {
  els.charCount.textContent = `${els.captionInput.value.length} / 120`;
});

els.photoInput.addEventListener("change", () => {
  const file = els.photoInput.files?.[0];
  if (!file) {
    els.previewImg.classList.add("hidden");
    els.dropPrompt.classList.remove("hidden");
    return;
  }
  const objUrl = URL.createObjectURL(file);
  els.previewImg.src = objUrl;
  els.previewImg.classList.remove("hidden");
  els.dropPrompt.classList.add("hidden");
});

function renderRecent() {
  els.recentList.replaceChildren();
  const list = recentPhotos.slice(0, 8);
  if (!list.length) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent = "还没有发送记录，快来发第一张吧。";
    els.recentList.appendChild(empty);
    return;
  }

  for (const photo of list) {
    const row = document.createElement("article");
    row.className = "recent-item";
    row.dataset.photoId = photo.id;

    const img = document.createElement("img");
    img.className = "recent-thumb";
    img.src = photo.thumbUrl;
    img.alt = photo.caption || photo.senderName;

    const info = document.createElement("div");
    info.className = "recent-info";

    const top = document.createElement("div");
    top.className = "recent-top";
    const nameEl = document.createElement("span");
    nameEl.textContent = photo.senderName;
    top.appendChild(nameEl);

    const badge = document.createElement("span");
    badge.className = photo.heartCount > 0 ? "heart-badge liked" : "heart-badge";
    badge.textContent =
      photo.heartCount > 0 ? `♥ 客厅已点赞 (${photo.heartCount})` : "已送达相框";
    top.appendChild(badge);

    const cap = document.createElement("div");
    cap.className = "recent-caption";
    cap.textContent = photo.caption || "无留言";

    info.append(top, cap);
    row.append(img, info);
    els.recentList.appendChild(row);
  }
}

els.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = els.photoInput.files?.[0];
  if (!file) return;

  const senderName = els.senderInput.value.trim() || "家人";
  localStorage.setItem("memoframe_sender_name", senderName);

  const formData = new FormData();
  formData.append("photo", file);
  formData.append("senderName", senderName);
  formData.append("caption", els.captionInput.value.trim());
  if (uploadToken) formData.append("token", uploadToken);

  els.submitBtn.disabled = true;
  els.submitBtn.textContent = "正在自动摆正并推送到客厅...";
  els.feedback.classList.remove("error");
  els.feedback.textContent = "";

  try {
    const res = await fetch("/api/photos", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "发送失败");
    }

    els.feedback.textContent = "已实时送到客厅相框！对方点按屏幕即可回传爱心 ♥";
    els.captionInput.value = "";
    els.charCount.textContent = "0 / 120";
    els.photoInput.value = "";
    els.previewImg.classList.add("hidden");
    els.dropPrompt.classList.remove("hidden");

    recentPhotos = [data.photo, ...recentPhotos.filter((p) => p.id !== data.photo.id)];
    renderRecent();
  } catch (err) {
    els.feedback.classList.add("error");
    els.feedback.textContent = err instanceof Error ? err.message : "上传出错，请重试";
  } finally {
    els.submitBtn.disabled = false;
    els.submitBtn.textContent = "发送到客厅相框";
  }
});

function connectWs() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws?role=uploader`);

  ws.addEventListener("open", () => {
    els.wsStatus.textContent = "● 相框在线";
  });

  ws.addEventListener("message", (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === "init") {
        if (msg.payload.config?.frameName) {
          els.frameTitle.textContent = `发照片到 ${msg.payload.config.frameName}`;
        }
        recentPhotos = msg.payload.photos || [];
        renderRecent();
      } else if (msg.type === "photo:new") {
        const p = msg.payload;
        recentPhotos = [p, ...recentPhotos.filter((x) => x.id !== p.id)];
        renderRecent();
      } else if (msg.type === "photo:heart") {
        const updated = msg.payload.photo;
        const idx = recentPhotos.findIndex((x) => x.id === updated.id);
        if (idx >= 0) recentPhotos[idx] = updated;
        else recentPhotos.unshift(updated);
        renderRecent();
        els.heartNotice.textContent = `♥ ${msg.payload.message}（《${updated.caption || updated.senderName + "的照片"}》）`;
        els.heartNotice.classList.remove("hidden");
      } else if (msg.type === "photo:deleted") {
        recentPhotos = recentPhotos.filter((x) => x.id !== msg.payload.id);
        renderRecent();
      }
    } catch {
      // Ignore malformed frame
    }
  });

  ws.addEventListener("close", () => {
    els.wsStatus.textContent = "○ 重连中...";
    setTimeout(connectWs, 2500);
  });
}

connectWs();
