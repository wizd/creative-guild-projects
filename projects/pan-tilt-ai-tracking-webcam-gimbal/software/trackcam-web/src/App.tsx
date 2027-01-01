import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  DEFAULT_PID,
  DEFAULT_PROFILE,
  GimbalEngine,
  GimbalTelemetry,
  MECHANICAL_LIMITS,
  MotionProfile,
  PidParams,
  PresetSlot,
  TUNING_PROFILES,
} from "./core/gimbalEngine";
import {
  DemoScenario,
  detectWebcamSubject,
  evaluateVirtualPresenter,
  SubjectPose,
} from "./core/virtualScene";
import { SerialBridge, SerialLogEntry } from "./core/serialBridge";
import { Lang, STRINGS } from "./core/i18n";
import { TrackingCanvas } from "./components/TrackingCanvas";
import { GimbalVisualizer, TelemetrySample } from "./components/GimbalVisualizer";
import { ControlPanel } from "./components/ControlPanel";
import { SerialConsole } from "./components/SerialConsole";

export const App: React.FC = () => {
  const engineRef = useRef<GimbalEngine>(new GimbalEngine());
  const serialRef = useRef<SerialBridge>(new SerialBridge());
  const webcamVideoRef = useRef<HTMLVideoElement | null>(null);
  const webcamHelperCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const simTimeRef = useRef(0);
  const logIdRef = useRef(1);
  const lastGestureRef = useRef<string>("none");

  const [lang, setLang] = useState<Lang>("zh");
  const [mode, setMode] = useState<"virtual" | "webcam">("virtual");
  const [scenario, setScenario] = useState<DemoScenario>("walk");
  const [autoTrack, setAutoTrack] = useState<boolean>(true);
  const [hwConnected, setHwConnected] = useState<boolean>(false);
  const [notice, setNotice] = useState<string>("");

  const [pid, setPid] = useState<PidParams>({ ...DEFAULT_PID });
  const [profile, setProfile] = useState<MotionProfile>({ ...DEFAULT_PROFILE });
  const [presets, setPresets] = useState<[PresetSlot, PresetSlot, PresetSlot]>([
    ...engineRef.current.presets,
  ] as [PresetSlot, PresetSlot, PresetSlot]);
  const [manualPose, setManualPose] = useState({ pan: 25, tilt: 6 });

  const [telemetry, setTelemetry] = useState<GimbalTelemetry>(() =>
    engineRef.current.getTelemetry(),
  );
  const [subject, setSubject] = useState<SubjectPose>(() =>
    evaluateVirtualPresenter("walk", 0, { pan: 25, tilt: 6 }),
  );
  const [errVec, setErrVec] = useState({ x: 0, y: 0 });
  const [webcamBox, setWebcamBox] = useState<{
    x: number;
    y: number;
    w: number;
    h: number;
    conf: number;
  } | null>(null);
  const [history, setHistory] = useState<TelemetrySample[]>([]);
  const [logs, setLogs] = useState<SerialLogEntry[]>([
    {
      id: 0,
      ts: "00:00",
      dir: "SYS",
      text: "TrackCam AI v2.0 Console Ready · Virtual ESP32-S3 200Hz Engine Active",
    },
  ]);

  const t = STRINGS[lang];

  const appendLog = useCallback((dir: "TX" | "RX" | "SYS", text: string) => {
    const sec = Math.floor(simTimeRef.current);
    const ts = `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;
    const id = logIdRef.current++;
    setLogs((prev) => [...prev.slice(-28), { id, ts, dir, text }]);
  }, []);

  const sendCommand = useCallback(
    (cmd: string) => {
      appendLog("TX", cmd);
      const reply = engineRef.current.executeCommand(cmd);
      appendLog("RX", reply);
      setPresets([...engineRef.current.presets] as [PresetSlot, PresetSlot, PresetSlot]);
      setTelemetry(engineRef.current.getTelemetry());
      if (serialRef.current.isConnected()) {
        serialRef.current.send(cmd).catch(() => {});
      }
    },
    [appendLog],
  );

  // Sync mode switches for real webcam
  useEffect(() => {
    let stream: MediaStream | null = null;
    if (mode === "webcam") {
      if (!navigator.mediaDevices?.getUserMedia) {
        setNotice(STRINGS[lang].webcamError);
        setMode("virtual");
        return;
      }
      navigator.mediaDevices
        .getUserMedia({ video: { width: 640, height: 360 }, audio: false })
        .then((s) => {
          stream = s;
          if (webcamVideoRef.current) {
            webcamVideoRef.current.srcObject = s;
          }
          setNotice("");
        })
        .catch(() => {
          setNotice(STRINGS[lang].webcamError);
          setMode("virtual");
        });
    }
    return () => {
      stream?.getTracks().forEach((tr) => tr.stop());
    };
  }, [mode, lang]);

  // 30 FPS UI loop driving 200 Hz deterministic gimbal sub-steps (6-7 ticks per frame)
  useEffect(() => {
    let rafId = 0;
    let lastTs = performance.now();

    const frame = (now: number) => {
      const dtReal = Math.min(0.05, Math.max(0.005, (now - lastTs) / 1000));
      lastTs = now;
      simTimeRef.current += dtReal;

      const engine = engineRef.current;
      const pose = evaluateVirtualPresenter(scenario, simTimeRef.current, manualPose);

      // Handle gesture transitions during virtual choreography
      if (mode === "virtual" && pose.gesture !== lastGestureRef.current) {
        lastGestureRef.current = pose.gesture;
        if (pose.gesture === "peace_whiteboard" && autoTrack) {
          engine.recallPreset(2);
          appendLog("SYS", "Gesture ✌️ detected -> PRESET 2 (Whiteboard)");
        }
      }

      // Compute tracking error
      let ex = 0;
      let ey = 0;
      let conf = 0;

      if (mode === "webcam" && webcamVideoRef.current && webcamVideoRef.current.readyState >= 2) {
        if (!webcamHelperCanvasRef.current) {
          webcamHelperCanvasRef.current = document.createElement("canvas");
          webcamHelperCanvasRef.current.width = 160;
          webcamHelperCanvasRef.current.height = 90;
        }
        const hc = webcamHelperCanvasRef.current;
        const hctx = hc.getContext("2d", { willReadFrequently: true });
        if (hctx) {
          hctx.drawImage(webcamVideoRef.current, 0, 0, hc.width, hc.height);
          const det = detectWebcamSubject(hctx, hc.width, hc.height);
          ex = det.errX;
          ey = det.errY;
          conf = det.conf;
          setWebcamBox({
            x: det.box.x * (760 / 160),
            y: det.box.y * (428 / 90),
            w: det.box.w * (760 / 160),
            h: det.box.h * (428 / 90),
            conf: det.conf,
          });
        }
      } else {
        const cur = engine.getTelemetry();
        ex = (pose.worldPanDeg - cur.pan) / (MECHANICAL_LIMITS.fovH / 2);
        ey = (pose.worldTiltDeg - cur.tilt) / (MECHANICAL_LIMITS.fovV / 2);
        conf = pose.confidence;
      }

      // Sub-step firmware at exact 200 Hz (5 ms)
      const subSteps = Math.max(1, Math.round(dtReal / MECHANICAL_LIMITS.controlDt));
      let latest = engine.getTelemetry();
      for (let i = 0; i < subSteps; i++) {
        if (autoTrack && latest.state !== "PRESET_MOVE" && latest.state !== "HOMING") {
          const curSub = engine.getTelemetry();
          const subEx =
            mode === "virtual"
              ? (pose.worldPanDeg - curSub.pan) / (MECHANICAL_LIMITS.fovH / 2)
              : ex;
          const subEy =
            mode === "virtual"
              ? (pose.worldTiltDeg - curSub.tilt) / (MECHANICAL_LIMITS.fovV / 2)
              : ey;
          engine.setTrackingError(subEx, subEy, conf);
        }
        latest = engine.tick(MECHANICAL_LIMITS.controlDt);
      }

      setSubject(pose);
      setErrVec({ x: ex, y: ey });
      setTelemetry(latest);
      setHistory((prev) => [
        ...prev.slice(-119),
        {
          pan: latest.pan,
          tilt: latest.tilt,
          panVel: latest.panVel,
          tiltVel: latest.tiltVel,
        },
      ]);

      rafId = requestAnimationFrame(frame);
    };

    rafId = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(rafId);
  }, [scenario, manualPose, autoTrack, mode, appendLog]);

  const handleToggleSerial = async () => {
    if (hwConnected) {
      await serialRef.current.disconnect();
      setHwConnected(false);
      appendLog("SYS", "Disconnected WebSerial -> Virtual ESP32-S3 Simulator");
      return;
    }
    if (!SerialBridge.isSupported()) {
      appendLog("SYS", "WebSerial unavailable in this browser; staying in Virtual ESP32-S3 Sim");
      return;
    }
    const ok = await serialRef.current.connect((line) => appendLog("RX", line));
    if (ok) {
      setHwConnected(true);
      appendLog("SYS", "Connected to ESP32-S3 USB-CDC @ 115200 bps");
      sendCommand("PING");
    } else {
      appendLog("SYS", "Serial port selection cancelled");
    }
  };

  const handleUpdatePid = (next: PidParams) => {
    setPid(next);
    engineRef.current.setPid(next);
    const cmd = `SET_PID ${next.kp.toFixed(2)} ${next.ki.toFixed(2)} ${next.kd.toFixed(2)} ${next.deadzone.toFixed(3)} ${profile.maxVel} ${profile.maxAccel} ${profile.maxJerk}`;
    if (serialRef.current.isConnected()) serialRef.current.send(cmd).catch(() => {});
  };

  const handleUpdateProfile = (next: MotionProfile) => {
    setProfile(next);
    engineRef.current.setProfile(next);
    const nextPid = { ...pid, outputLimit: next.maxVel };
    setPid(nextPid);
    engineRef.current.setPid(nextPid);
  };

  const handleApplyTuningPreset = (key: keyof typeof TUNING_PROFILES) => {
    const chosen = TUNING_PROFILES[key];
    setPid({ ...chosen.pid });
    setProfile({ ...chosen.profile });
    engineRef.current.setPid(chosen.pid);
    engineRef.current.setProfile(chosen.profile);
    sendCommand(
      `SET_PID ${chosen.pid.kp.toFixed(2)} ${chosen.pid.ki.toFixed(2)} ${chosen.pid.kd.toFixed(2)} ${chosen.pid.deadzone.toFixed(3)} ${chosen.profile.maxVel} ${chosen.profile.maxAccel} ${chosen.profile.maxJerk}`,
    );
  };

  const handleRecallPreset = (slot: 1 | 2 | 3) => {
    setAutoTrack(false);
    sendCommand(`PRESET ${slot}`);
  };

  const handleSavePreset = (slot: 1 | 2 | 3) => {
    const cur = engineRef.current.getTelemetry();
    sendCommand(`SAVE_PRESET ${slot} ${cur.pan.toFixed(1)} ${cur.tilt.toFixed(1)}`);
  };

  const handleTogglePrivacy = () => {
    const inPrivacy =
      telemetry.state === "PRIVACY_PARKING" || telemetry.state === "PRIVACY_PARKED";
    if (!inPrivacy) setAutoTrack(false);
    sendCommand(`PRIVACY ${inPrivacy ? 0 : 1}`);
  };

  const handleHardwareButtonClick = () => {
    const result = engineRef.current.pressHardwareButton(performance.now());
    if (result === "double_click_privacy") {
      setAutoTrack(false);
      appendLog("SYS", "SW1 Double-Click (≤400ms) -> Privacy Bow-Down Mode Toggled");
    } else {
      setAutoTrack(false);
      appendLog("SYS", `SW1 Single-Click -> Recall Preset ${engineRef.current.getTelemetry().activePreset}`);
    }
    setTelemetry(engineRef.current.getTelemetry());
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-dot" />
          <div>
            <h1>TrackCam AI</h1>
            <p>{t.brandSub}</p>
          </div>
        </div>

        <div className="topbar-controls">
          <div className="seg-group">
            <button
              type="button"
              className={`seg-btn ${mode === "virtual" ? "seg-active" : ""}`}
              onClick={() => setMode("virtual")}
            >
              {t.modeVirtual}
            </button>
            <button
              type="button"
              className={`seg-btn ${mode === "webcam" ? "seg-active" : ""}`}
              onClick={() => setMode("webcam")}
            >
              {t.modeWebcam}
            </button>
          </div>

          {mode === "virtual" && (
            <select
              aria-label={t.scenarioLabel}
              className="scenario-select"
              data-testid="scenario-select"
              value={scenario}
              onChange={(e) => setScenario(e.target.value as DemoScenario)}
            >
              {(Object.keys(t.scenarios) as DemoScenario[]).map((key) => (
                <option key={key} value={key}>
                  {t.scenarios[key]}
                </option>
              ))}
            </select>
          )}

          <button
            type="button"
            className={`btn btn-sm ${hwConnected ? "btn-emerald" : "btn-ghost"}`}
            onClick={handleToggleSerial}
          >
            {hwConnected ? t.disconnectSerial : t.connectSerial}
          </button>

          <button
            type="button"
            className="btn btn-sm btn-ghost"
            data-testid="btn-home"
            onClick={() => {
              setAutoTrack(false);
              sendCommand("HOME");
            }}
          >
            {t.homeBtn}
          </button>

          <button
            type="button"
            className="btn btn-sm btn-danger"
            data-testid="btn-stop"
            onClick={() => {
              setAutoTrack(false);
              sendCommand("STOP");
            }}
          >
            {t.stopBtn}
          </button>

          <button
            type="button"
            className="btn btn-sm btn-ghost mono"
            data-testid="lang-toggle"
            onClick={() => setLang((prev) => (prev === "zh" ? "en" : "zh"))}
          >
            {lang === "zh" ? "EN" : "中文"}
          </button>
        </div>
      </header>

      {notice && <div className="notice-bar">{notice}</div>}

      <main className="workspace-grid">
        <section className="stage-col">
          <TrackingCanvas
            mode={mode}
            lang={lang}
            telemetry={telemetry}
            subject={subject}
            deadzone={pid.deadzone}
            autoTrack={autoTrack}
            errVec={errVec}
            webcamVideoRef={webcamVideoRef}
            webcamBox={webcamBox}
            onManualMove={(p, tl) => {
              setScenario("manual");
              setManualPose({ pan: p, tilt: tl });
            }}
          />
          <GimbalVisualizer lang={lang} telemetry={telemetry} history={history} />
          <SerialConsole lang={lang} logs={logs} onSendCommand={sendCommand} />
        </section>

        <aside className="side-col">
          <div className="status-strip">
            <span className={`pill ${hwConnected ? "pill-ok" : "pill-sim"}`}>
              {hwConnected ? t.hwBadge : t.simBadge}
            </span>
            <span className="mono state-chip" data-testid="gimbal-state">
              {telemetry.state}
            </span>
          </div>
          <ControlPanel
            lang={lang}
            telemetry={telemetry}
            presets={presets}
            pid={pid}
            profile={profile}
            autoTrack={autoTrack}
            onToggleAutoTrack={() => {
              setAutoTrack((prev) => {
                const next = !prev;
                if (next && (telemetry.state === "PRIVACY_PARKED" || telemetry.state === "PRIVACY_PARKING")) {
                  sendCommand("PRIVACY 0");
                }
                return next;
              });
            }}
            onRecallPreset={handleRecallPreset}
            onSavePreset={handleSavePreset}
            onTogglePrivacy={handleTogglePrivacy}
            onHardwareButtonClick={handleHardwareButtonClick}
            onUpdatePid={handleUpdatePid}
            onUpdateProfile={handleUpdateProfile}
            onApplyTuningPreset={handleApplyTuningPreset}
          />
        </aside>
      </main>
    </div>
  );
};
