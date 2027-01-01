import React, { useCallback, useState } from 'react';
import { CubeSimulator } from './components/CubeSimulator';
import { FaceConfigurator } from './components/FaceConfigurator';
import { FocusHeatmap } from './components/FocusHeatmap';
import type { AlertMode, FaceIndex } from './core/cubeEngine';
import type { FocusSession } from './core/heatmap';
import { FLASH_CAPACITY, generateDemoSessions } from './core/storage';

const REFERENCE_DATE_ISO = '2026-12-31';

export const App: React.FC = () => {
  const [lang, setLang] = useState<'zh' | 'en'>('zh');
  const [faceMinutes, setFaceMinutes] = useState<number[]>([5, 10, 15, 25, 45, 60]);
  const [alertMode, setAlertMode] = useState<AlertMode>('SILENT_HAPTIC');
  const [faceDownPause, setFaceDownPause] = useState<boolean>(true);
  const [hardwareMute, setHardwareMute] = useState<boolean>(false);
  const [sessions, setSessions] = useState<FocusSession[]>(() => generateDemoSessions(REFERENCE_DATE_ISO));

  const handleSessionComplete = useCallback(
    (faceIndex: FaceIndex, plannedMinutes: number, elapsedSeconds: number, completed: boolean) => {
      const refEpoch = Math.floor(Date.parse(`${REFERENCE_DATE_ISO}T15:30:00Z`) / 1000);
      const entry: FocusSession = {
        id: `sim-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        endEpochSec: refEpoch,
        elapsedSeconds,
        plannedMinutes,
        faceIndex,
        completed,
      };
      setSessions((prev) => [...prev, entry].slice(-FLASH_CAPACITY));
    },
    [],
  );

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="brand">
          <div className="brand-mark">SF</div>
          <div>
            <h1>StudyFocus Flip</h1>
            <p>
              {lang === 'zh'
                ? '重力翻转六面体专注计时魔方 · 开源硬件配套控制台'
                : 'Gravity-Flip 6-Face Haptic Productivity Cube · Open-Source Companion'}
            </p>
          </div>
        </div>

        <div className="top-actions">
          <span className="pill-badge">
            <span className="pill-dot" />
            RP2040 · LIS3DH · DRV2605L · 44×44mm
          </span>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setLang((l) => (l === 'zh' ? 'en' : 'zh'))}
            data-testid="btn-toggle-lang"
          >
            {lang === 'zh' ? 'EN' : '中文'}
          </button>
        </div>
      </header>

      <main>
        <div className="main-grid">
          <CubeSimulator
            lang={lang}
            faceMinutes={faceMinutes}
            alertMode={alertMode}
            faceDownPause={faceDownPause}
            hardwareMute={hardwareMute}
            onSessionComplete={handleSessionComplete}
          />
          <FaceConfigurator
            lang={lang}
            faceMinutes={faceMinutes}
            alertMode={alertMode}
            faceDownPause={faceDownPause}
            hardwareMute={hardwareMute}
            onChangeFaces={setFaceMinutes}
            onChangeAlertMode={setAlertMode}
            onChangeFaceDownPause={setFaceDownPause}
            onChangeHardwareMute={setHardwareMute}
          />
        </div>

        <FocusHeatmap
          lang={lang}
          sessions={sessions}
          faceMinutes={faceMinutes}
          referenceDateIso={REFERENCE_DATE_ISO}
          onImportSessions={setSessions}
          onLoadDemo={() => setSessions(generateDemoSessions(REFERENCE_DATE_ISO))}
        />
      </main>

      <footer className="footer-note">
        StudyFocus Flip · MIT Open-Source Hardware &amp; Software · Creative Guild Project #80 (gravity-flip-productivity-cube-timer)
      </footer>
    </div>
  );
};

export default App;
