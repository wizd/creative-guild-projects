(() => {
  const $ = (id) => document.getElementById(id);

  let ws = null;
  let bleRxChar = null;
  let joyX = 0;
  let joyY = 0;
  let dragging = false;
  let keys = new Set();
  let speedScale = 0.75;
  let trail = [];
  let pidLoaded = false;

  const connDot = $('conn-dot');
  const connText = $('conn-text');
  const modeBadge = $('mode-badge');
  const joyPad = $('joy-pad');
  const joyKnob = $('joy-knob');
  const canvas = $('odom-canvas');
  const ctx = canvas.getContext('2d');

  function sendPacket(obj) {
    const payload = JSON.stringify(obj);
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(payload);
    }
    if (bleRxChar) {
      const enc = new TextEncoder();
      bleRxChar.writeValueWithoutResponse(enc.encode(payload)).catch(() => {});
    }
  }

  function connectWS() {
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${proto}//${location.host}/ws`);
    ws.onopen = () => {
      connDot.className = 'dot online';
      connText.textContent = 'WiFi WS Connected';
    };
    ws.onclose = () => {
      connDot.className = 'dot offline';
      connText.textContent = 'Reconnecting...';
      setTimeout(connectWS, 1500);
    };
    ws.onerror = () => ws.close();
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'telemetry') updateTelemetry(msg);
      } catch (_) {}
    };
  }

  function updateTelemetry(t) {
    $('ts-val').textContent = `t = ${t.ts} ms`;
    $('vbat-val').textContent = `${Number(t.vbat).toFixed(2)}V`;
    $('batt-pct').textContent = t.batt_pct;

    const fp = $('fault-pill');
    if (t.fault) {
      fp.textContent = 'DRV8833 FAULT';
      fp.className = 'pill pill-fault';
    } else {
      fp.textContent = 'H-BRIDGE OK';
      fp.className = 'pill pill-ok';
    }

    modeBadge.textContent = t.mode;
    document.querySelectorAll('.mode-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.mode === t.mode);
    });

    const sonar = Number(t.sonar_cm);
    $('sonar-val').textContent = `${sonar.toFixed(1)} cm`;
    const barPct = Math.min(100, Math.max(0, (sonar / 150) * 100));
    const bar = $('sonar-bar');
    bar.style.width = `${barPct}%`;
    bar.style.background = sonar < 22 ? '#ef4444' : sonar < 40 ? '#f59e0b' : '#10b981';

    const obsL = $('obs-l');
    const obsR = $('obs-r');
    obsL.textContent = t.obs_l ? 'LEFT IR: OBSTACLE' : 'LEFT IR: CLEAR';
    obsL.classList.toggle('tripped', !!t.obs_l);
    obsR.textContent = t.obs_r ? 'RIGHT IR: OBSTACLE' : 'RIGHT IR: CLEAR';
    obsR.classList.toggle('tripped', !!t.obs_r);

    $('line-err').textContent = `err: ${Number(t.line_err).toFixed(2)}`;
    if (Array.isArray(t.line)) {
      document.querySelectorAll('#line-leds .led').forEach((el, i) => {
        el.classList.toggle('on', !!t.line[i]);
      });
    }

    $('wl-rpm').innerHTML = `${Number(t.wl_rpm).toFixed(1)} <small>RPM</small>`;
    $('wr-rpm').innerHTML = `${Number(t.wr_rpm).toFixed(1)} <small>RPM</small>`;
    $('wl-tgt').textContent = Number(t.wl_tgt).toFixed(1);
    $('wr-tgt').textContent = Number(t.wr_tgt).toFixed(1);

    if (Array.isArray(t.i2c)) {
      $('i2c-list').textContent = `I2C: ${t.i2c.length ? t.i2c.join(', ') : 'none'}`;
    }

    if (t.odom) {
      $('odom-x').textContent = Number(t.odom.x).toFixed(3);
      $('odom-y').textContent = Number(t.odom.y).toFixed(3);
      $('odom-th').textContent = (Number(t.odom.theta) * 180 / Math.PI).toFixed(1);
      $('odom-v').textContent = Number(t.odom.v).toFixed(2);
      drawOdometry(t.odom);
    }

    if (t.pid && !pidLoaded) {
      $('pid-kp').value = t.pid.kp;
      $('pid-ki').value = t.pid.ki;
      $('pid-kd').value = t.pid.kd;
      pidLoaded = true;
    }
  }

  function drawOdometry(odom) {
    const last = trail[trail.length - 1];
    if (!last || Math.hypot(odom.x - last.x, odom.y - last.y) > 0.01) {
      trail.push({ x: odom.x, y: odom.y });
      if (trail.length > 300) trail.shift();
    }

    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    /* Grid */
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.12)';
    ctx.lineWidth = 1;
    for (let gx = 0; gx < w; gx += 40) {
      ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke();
    }
    for (let gy = 0; gy < h; gy += 40) {
      ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke();
    }

    const scale = 80; /* 80 px per meter */
    const cx = w / 2;
    const cy = h / 2;

    if (trail.length > 1) {
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 2;
      ctx.beginPath();
      trail.forEach((p, idx) => {
        const px = cx + p.x * scale;
        const py = cy - p.y * scale;
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.stroke();
    }

    /* Robot marker */
    const rx = cx + odom.x * scale;
    const ry = cy - odom.y * scale;
    ctx.save();
    ctx.translate(rx, ry);
    ctx.rotate(-odom.theta);
    ctx.fillStyle = '#10b981';
    ctx.beginPath();
    ctx.moveTo(12, 0);
    ctx.lineTo(-8, -7);
    ctx.lineTo(-5, 0);
    ctx.lineTo(-8, 7);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  /* Virtual Joystick */
  function setKnob(nx, ny) {
    joyX = Math.max(-1, Math.min(1, nx));
    joyY = Math.max(-1, Math.min(1, ny));
    const maxR = 66;
    joyKnob.style.transform = `translate(calc(-50% + ${joyX * maxR}px), calc(-50% - ${joyY * maxR}px))`;
    $('joy-x').textContent = joyX.toFixed(2);
    $('joy-y').textContent = joyY.toFixed(2);
  }

  function updateFromPointer(ev) {
    const rect = joyPad.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxR = rect.width * 0.34;
    let dx = (ev.clientX - cx) / maxR;
    let dy = -(ev.clientY - cy) / maxR;
    const r = Math.hypot(dx, dy);
    if (r > 1) { dx /= r; dy /= r; }
    setKnob(dx, dy);
  }

  joyPad.addEventListener('pointerdown', (ev) => {
    dragging = true;
    joyPad.setPointerCapture(ev.pointerId);
    updateFromPointer(ev);
    sendPacket({ type: 'joy', x: joyX, y: joyY, speed: speedScale });
  });
  joyPad.addEventListener('pointermove', (ev) => {
    if (!dragging) return;
    updateFromPointer(ev);
  });
  const endDrag = () => {
    if (!dragging) return;
    dragging = false;
    setKnob(0, 0);
    sendPacket({ type: 'joy', x: 0, y: 0, speed: speedScale });
  };
  joyPad.addEventListener('pointerup', endDrag);
  joyPad.addEventListener('pointercancel', endDrag);

  /* Keyboard WASD / Arrow control */
  window.addEventListener('keydown', (ev) => {
    if (ev.target.tagName === 'INPUT') return;
    if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(ev.code)) {
      keys.add(ev.code);
    }
  });
  window.addEventListener('keyup', (ev) => {
    keys.delete(ev.code);
    if (keys.size === 0 && !dragging) {
      setKnob(0, 0);
      sendPacket({ type: 'joy', x: 0, y: 0, speed: speedScale });
    }
  });

  /* 15 Hz joystick heartbeat */
  setInterval(() => {
    if (!dragging && keys.size > 0) {
      let kx = 0, ky = 0;
      if (keys.has('KeyW') || keys.has('ArrowUp'))    ky += 1;
      if (keys.has('KeyS') || keys.has('ArrowDown'))  ky -= 1;
      if (keys.has('KeyD') || keys.has('ArrowRight')) kx += 1;
      if (keys.has('KeyA') || keys.has('ArrowLeft'))  kx -= 1;
      setKnob(kx, ky);
    }
    if (dragging || keys.size > 0) {
      sendPacket({ type: 'joy', x: Number(joyX.toFixed(3)), y: Number(joyY.toFixed(3)), speed: speedScale });
    }
  }, 66);

  /* Mode buttons */
  document.querySelectorAll('.mode-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      sendPacket({ type: 'mode', mode: btn.dataset.mode });
    });
  });

  $('speed-slider').addEventListener('input', (ev) => {
    speedScale = Number(ev.target.value) / 100;
    $('speed-val').textContent = `${ev.target.value}%`;
  });

  $('btn-estop').addEventListener('click', () => {
    dragging = false;
    keys.clear();
    setKnob(0, 0);
    sendPacket({ type: 'estop' });
  });

  $('btn-odom-reset').addEventListener('click', () => {
    trail = [];
    sendPacket({ type: 'odom_reset' });
  });

  $('pid-form').addEventListener('submit', (ev) => {
    ev.preventDefault();
    const kp = parseFloat($('pid-kp').value);
    const ki = parseFloat($('pid-ki').value);
    const kd = parseFloat($('pid-kd').value);
    sendPacket({ type: 'pid', kp, ki, kd });
    $('pid-status').textContent = `Applied (${kp}/${ki}/${kd})`;
  });

  /* Web Bluetooth Direct Connect (BLE GATT 0xFFE0 / 0xFFE1 / 0xFFE2) */
  $('btn-ble').addEventListener('click', async () => {
    if (!navigator.bluetooth) {
      alert('Web Bluetooth is not supported in this browser. Use WiFi WebSocket instead.');
      return;
    }
    try {
      const dev = await navigator.bluetooth.requestDevice({
        filters: [{ services: [0xFFE0] }],
      });
      const server = await dev.gatt.connect();
      const svc = await server.getPrimaryService(0xFFE0);
      bleRxChar = await svc.getCharacteristic(0xFFE1);
      const txChar = await svc.getCharacteristic(0xFFE2);
      await txChar.startNotifications();
      txChar.addEventListener('characteristicvaluechanged', (ev) => {
        const text = new TextDecoder().decode(ev.target.value);
        try {
          const msg = JSON.parse(text);
          if (msg.type === 'telemetry') updateTelemetry(msg);
        } catch (_) {}
      });
      $('btn-ble').textContent = 'BLE Linked';
      $('btn-ble').classList.add('connected');
    } catch (err) {
      console.warn('BLE connect cancelled/failed:', err);
    }
  });

  connectWS();
})();
