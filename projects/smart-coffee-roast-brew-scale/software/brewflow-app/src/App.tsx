import React, { useCallback, useEffect, useRef, useState } from 'react';
import type {
  Bean,
  BrewRecord,
  Recipe,
  SimulatorStatus,
  TelemetryFrame,
  TelemetryPoint,
} from '../shared/types';
import { api } from './api';
import { BeanInventory } from './components/BeanInventory';
import { BrewJournalCompare } from './components/BrewJournalCompare';
import { HardwareModal } from './components/HardwareModal';
import { LiveBrewDashboard } from './components/LiveBrewDashboard';
import { RecipeLibrary } from './components/RecipeLibrary';

type Tab = 'live' | 'journal' | 'beans' | 'recipes';

export const App: React.FC = () => {
  const [tab, setTab] = useState<Tab>('live');
  const [theme, setTheme] = useState<'light' | 'dark'>('light');
  const [hwModalOpen, setHwModalOpen] = useState(false);

  const [beans, setBeans] = useState<Bean[]>([]);
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [brews, setBrews] = useState<BrewRecord[]>([]);
  const [selectedRecipe, setSelectedRecipe] = useState<Recipe | null>(null);

  const [wsConnected, setWsConnected] = useState(false);
  const [connectedDevices, setConnectedDevices] = useState<string[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetryFrame | null>(null);
  const [curve, setCurve] = useState<TelemetryPoint[]>([]);
  const [simStatus, setSimStatus] = useState<SimulatorStatus | null>(null);

  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const refreshAll = useCallback(async () => {
    const [b, r, br] = await Promise.all([api.listBeans(), api.listRecipes(), api.listBrews()]);
    setBeans(b);
    setRecipes(r);
    setBrews(br);
    setSelectedRecipe((prev) => {
      if (prev) return r.find((x) => x.id === prev.id) ?? r[0] ?? null;
      return r[0] ?? null;
    });
  }, []);

  useEffect(() => {
    refreshAll().catch((err) => console.error('Initial load error:', err));
  }, [refreshAll]);

  // WebSocket live telemetry connection
  useEffect(() => {
    let alive = true;
    let reconnectTimer: number | null = null;

    const connect = () => {
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${proto}//${window.location.host}/ws`);
      wsRef.current = ws;

      ws.onopen = () => {
        if (alive) setWsConnected(true);
      };
      ws.onclose = () => {
        if (!alive) return;
        setWsConnected(false);
        reconnectTimer = window.setTimeout(connect, 2000);
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(String(ev.data)) as Record<string, unknown>;
          if (msg.type === 'snapshot') {
            setSimStatus((msg.status as SimulatorStatus) ?? null);
            setTelemetry((msg.latest as TelemetryFrame) ?? null);
            if (Array.isArray(msg.curve)) setCurve(msg.curve as TelemetryPoint[]);
            if (Array.isArray(msg.connectedDevices)) setConnectedDevices(msg.connectedDevices as string[]);
          } else if (msg.type === 'reset') {
            setSimStatus((msg.status as SimulatorStatus) ?? null);
            setTelemetry((msg.latest as TelemetryFrame) ?? null);
            setCurve([]);
          } else if (msg.type === 'status') {
            setSimStatus((msg.status as SimulatorStatus) ?? null);
            if (Array.isArray(msg.connectedDevices)) setConnectedDevices(msg.connectedDevices as string[]);
          } else if (msg.type === 'telemetry') {
            const frame = msg as unknown as TelemetryFrame;
            setTelemetry(frame);
            setCurve((prev) => {
              const last = prev[prev.length - 1];
              if (last && frame.tsMs < last.tsMs) {
                return [{ tsMs: frame.tsMs, weightG: frame.weightG, flowRateGps: frame.flowRateGps }];
              }
              if (last && frame.tsMs - last.tsMs < 400 && frame.state !== 'finished') {
                return prev;
              }
              return [...prev, { tsMs: frame.tsMs, weightG: frame.weightG, flowRateGps: frame.flowRateGps }];
            });
          }
        } catch {
          // Ignore malformed message
        }
      };
    };

    connect();
    return () => {
      alive = false;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, []);

  const sendScaleCommand = (action: 'tare' | 'timer_toggle' | 'timer_reset' | 'arm_auto') => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'command', action }));
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">BF</div>
          <div>
            <div className="brand-title">BrewFlow</div>
            <div className="brand-sub">Connected Pour-Over Scale & Flavor Journal</div>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Main navigation">
          <button
            type="button"
            className={`nav-tab ${tab === 'live' ? 'active' : ''}`}
            onClick={() => setTab('live')}
            data-testid="nav-live"
          >
            Live Brew
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === 'journal' ? 'active' : ''}`}
            onClick={() => setTab('journal')}
            data-testid="nav-journal"
          >
            Journal & Compare ({brews.length})
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === 'beans' ? 'active' : ''}`}
            onClick={() => setTab('beans')}
            data-testid="nav-beans"
          >
            Beans ({beans.length})
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === 'recipes' ? 'active' : ''}`}
            onClick={() => setTab('recipes')}
            data-testid="nav-recipes"
          >
            Recipes ({recipes.length})
          </button>
        </nav>

        <div className="topbar-actions">
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setHwModalOpen(true)}
            data-testid="open-hw-modal"
          >
            Hardware Link
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setTheme((t) => (t === 'light' ? 'dark' : 'light'))}
            data-testid="toggle-theme"
          >
            {theme === 'light' ? 'Dark Mode' : 'Light Mode'}
          </button>
        </div>
      </header>

      <main className="main-content">
        {tab === 'live' && (
          <LiveBrewDashboard
            beans={beans}
            recipes={recipes}
            selectedRecipe={selectedRecipe}
            onSelectRecipe={setSelectedRecipe}
            telemetry={telemetry}
            curve={curve}
            simStatus={simStatus}
            wsConnected={wsConnected}
            connectedDevices={connectedDevices}
            onSendScaleCommand={sendScaleCommand}
            onBrewSaved={refreshAll}
            onResetLocalCurve={(pts) => setCurve(pts ?? [])}
          />
        )}

        {tab === 'journal' && <BrewJournalCompare brews={brews} onChanged={refreshAll} />}

        {tab === 'beans' && <BeanInventory beans={beans} onChanged={refreshAll} />}

        {tab === 'recipes' && (
          <RecipeLibrary
            recipes={recipes}
            onLoadIntoLive={(r) => {
              setSelectedRecipe(r);
              setTab('live');
            }}
            onChanged={refreshAll}
          />
        )}
      </main>

      <HardwareModal
        open={hwModalOpen}
        onClose={() => setHwModalOpen(false)}
        wsConnected={wsConnected}
        connectedDevices={connectedDevices}
      />
    </div>
  );
};
