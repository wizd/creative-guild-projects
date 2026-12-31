import React, { useEffect, useState } from 'react';
import {
  DEFAULT_DITHER_OPTIONS,
  type AdapterName,
  type ArtworkRecord,
  type DitherAlgorithm,
  type DitherOptions,
  type PaletteId,
  type ProceduralStyle,
  type ServerConfigInfo,
} from '../../shared/types';

interface Props {
  config: ServerConfigInfo | null;
  selectedArtwork: ArtworkRecord | null;
  busy: boolean;
  onGenerate: (payload: {
    prompt: string;
    style: ProceduralStyle;
    adapter: AdapterName;
    sourceType: 'text' | 'voice';
    ditherOptions: DitherOptions;
  }) => Promise<void>;
  onUpload: (payload: { title: string; imageBase64: string; ditherOptions: DitherOptions }) => Promise<void>;
  onRedither: (artworkId: string, ditherOptions: DitherOptions) => Promise<void>;
}

export const CreateStudio: React.FC<Props> = ({
  config,
  selectedArtwork,
  busy,
  onGenerate,
  onUpload,
  onRedither,
}) => {
  const [prompt, setPrompt] = useState('秋日水墨山水，一轮朱红落日与江面孤舟');
  const [style, setStyle] = useState<ProceduralStyle>('auto');
  const [adapter, setAdapter] = useState<AdapterName>(config?.defaultAdapter || 'offline-procedural');
  const [dither, setDither] = useState<DitherOptions>(selectedArtwork?.ditherOptions || DEFAULT_DITHER_OPTIONS);
  const [listening, setListening] = useState(false);

  useEffect(() => {
    if (selectedArtwork) {
      setDither(selectedArtwork.ditherOptions);
    }
  }, [selectedArtwork?.id]);

  const handleVoiceCapture = () => {
    const win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        onerror: () => void;
        start: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        onerror: () => void;
        start: () => void;
      };
    };
    const Rec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!Rec) {
      setPrompt('Starry aurora night over pine mountains with crescent moon');
      return;
    }
    const rec = new Rec();
    rec.lang = 'zh-CN';
    setListening(true);
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript;
      if (spoken) setPrompt(spoken);
    };
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    rec.start();
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        void onUpload({
          title: file.name.replace(/\.[^.]+$/, ''),
          imageBase64: reader.result,
          ditherOptions: dither,
        });
      }
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  return (
    <div className="list-stack">
      <div className="card">
        <div className="card-title">
          <span>Voice / Text Art Composer · 语音与文字生图</span>
        </div>

        <div className="field">
          <label htmlFor="prompt-input">
            <span>Prompt / 画面描述</span>
            <span>{prompt.length} chars</span>
          </label>
          <textarea
            id="prompt-input"
            rows={3}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="描述你想挂在墙上的画面，例如：浮世绘红日海浪、极简包豪斯几何、竹叶与朱砂果..."
          />
        </div>

        <div className="field">
          <label>Style Preset · 离线风格预设</label>
          <div className="style-grid">
            {(
              config?.styles || [
                { id: 'auto', label: 'Auto', zhLabel: '智能匹配' },
                { id: 'ink-wash', label: 'Ink Wash', zhLabel: '水墨山水' },
                { id: 'ukiyo-sunset', label: 'Ukiyo-e', zhLabel: '浮世绘落日' },
                { id: 'bauhaus', label: 'Bauhaus', zhLabel: '包豪斯几何' },
                { id: 'botanical-woodblock', label: 'Botanical', zhLabel: '植物版画' },
                { id: 'nocturne-cosmos', label: 'Nocturne', zhLabel: '星空夜曲' },
              ]
            ).map((s) => (
              <button
                key={s.id}
                type="button"
                className={`style-btn ${style === s.id ? 'active' : ''}`}
                onClick={() => setStyle(s.id)}
              >
                {s.zhLabel} · {s.label}
              </button>
            ))}
          </div>
        </div>

        <div className="field">
          <label htmlFor="adapter-select">Generation Engine · 生图适配器</label>
          <select
            id="adapter-select"
            value={adapter}
            onChange={(e) => setAdapter(e.target.value as AdapterName)}
          >
            {(config?.adapters || []).map((a) => (
              <option key={a.id} value={a.id} disabled={!a.configured}>
                {a.name} {a.configured ? '✓ Ready' : '(Configure in .env)'}
              </option>
            ))}
          </select>
        </div>

        <div className="btn-row">
          <button
            type="button"
            className="btn btn-accent"
            disabled={busy || !prompt.trim()}
            onClick={() => onGenerate({ prompt, style, adapter, sourceType: 'text', ditherOptions: dither })}
          >
            {busy ? 'Rendering...' : 'Generate 6-Color Art · 生成水墨画作'}
          </button>
          <button type="button" className="btn" disabled={busy} onClick={handleVoiceCapture}>
            {listening ? 'Listening...' : 'Voice Prompt · 语音输入'}
          </button>
          <label className="btn" style={{ margin: 0 }}>
            Upload PNG/JPG
            <input type="file" accept="image/png,image/jpeg" hidden onChange={handleFileChange} />
          </label>
        </div>
      </div>

      <div className="card">
        <div className="card-title">
          <span>Spectra 6 Floyd-Steinberg Dither Lab · 电子墨水抖动引擎</span>
        </div>

        <div className="slider-grid">
          <div className="field">
            <label htmlFor="dither-algo">Algorithm</label>
            <select
              id="dither-algo"
              value={dither.algorithm}
              onChange={(e) => setDither({ ...dither, algorithm: e.target.value as DitherAlgorithm })}
            >
              <option value="floyd-steinberg">Floyd-Steinberg (Error Diffusion)</option>
              <option value="atkinson">Atkinson (High-Contrast Print)</option>
              <option value="ordered-bayer">4×4 Ordered Bayer</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="dither-palette">Hardware Palette</label>
            <select
              id="dither-palette"
              value={dither.palette}
              onChange={(e) => setDither({ ...dither, palette: e.target.value as PaletteId })}
            >
              <option value="spectra6">Spectra 6 (6-Color E6)</option>
              <option value="acep7">ACeP 7-Color (F)</option>
            </select>
          </div>

          <div className="field">
            <label>
              <span>Saturation 饱和度</span>
              <span>{dither.saturation.toFixed(2)}×</span>
            </label>
            <input
              type="range"
              min={0.6}
              max={1.9}
              step={0.05}
              value={dither.saturation}
              onChange={(e) => setDither({ ...dither, saturation: Number(e.target.value) })}
            />
          </div>

          <div className="field">
            <label>
              <span>Contrast 对比度</span>
              <span>{dither.contrast.toFixed(2)}×</span>
            </label>
            <input
              type="range"
              min={0.7}
              max={1.5}
              step={0.04}
              value={dither.contrast}
              onChange={(e) => setDither({ ...dither, contrast: Number(e.target.value) })}
            />
          </div>

          <div className="field">
            <label>
              <span>Dither Strength 抖动强度</span>
              <span>{Math.round(dither.ditherStrength * 100)}%</span>
            </label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.04}
              value={dither.ditherStrength}
              onChange={(e) => setDither({ ...dither, ditherStrength: Number(e.target.value) })}
            />
          </div>

          <div className="field">
            <label>
              <span>Gamma 伽马</span>
              <span>{dither.gamma.toFixed(2)}</span>
            </label>
            <input
              type="range"
              min={0.75}
              max={1.4}
              step={0.05}
              value={dither.gamma}
              onChange={(e) => setDither({ ...dither, gamma: Number(e.target.value) })}
            />
          </div>
        </div>

        <div className="check-row">
          <label>
            <input
              type="checkbox"
              checked={dither.serpentine}
              onChange={(e) => setDither({ ...dither, serpentine: e.target.checked })}
            />
            Serpentine Scan (Anti-Banding)
          </label>
          <label>
            <input
              type="checkbox"
              checked={dither.realisticPreview}
              onChange={(e) => setDither({ ...dither, realisticPreview: e.target.checked })}
            />
            Physical E-Paper Pigment Simulation
          </label>
        </div>

        {selectedArtwork && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={busy}
            onClick={() => onRedither(selectedArtwork.id, dither)}
          >
            Re-Dither Current Artwork · 实时重算抖动
          </button>
        )}
      </div>
    </div>
  );
};
