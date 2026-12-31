export type PaletteId = 'spectra6' | 'acep7';
export type DitherAlgorithm = 'floyd-steinberg' | 'atkinson' | 'ordered-bayer';
export type AdapterName = 'offline-procedural' | 'openai-images' | 'comfyui';
export type ProceduralStyle =
  | 'auto'
  | 'ink-wash'
  | 'ukiyo-sunset'
  | 'bauhaus'
  | 'botanical-woodblock'
  | 'nocturne-cosmos';

export interface DitherOptions {
  palette: PaletteId;
  algorithm: DitherAlgorithm;
  serpentine: boolean;
  saturation: number; // 0.5 .. 2.0 (default 1.25 for vivid E-Ink pigments)
  contrast: number; // 0.6 .. 1.6 (default 1.08)
  gamma: number; // 0.7 .. 1.5 (default 1.0)
  ditherStrength: number; // 0.0 .. 1.0 (default 0.92)
  realisticPreview: boolean; // render physical matte E-Paper pigment tones vs idealized RGB
}

export const DEFAULT_DITHER_OPTIONS: DitherOptions = {
  palette: 'spectra6',
  algorithm: 'floyd-steinberg',
  serpentine: true,
  saturation: 1.25,
  contrast: 1.08,
  gamma: 1.0,
  ditherStrength: 0.92,
  realisticPreview: true,
};

export interface PaletteColor {
  name: string;
  zhName: string;
  nibble: number;
  idealRgb: [number, number, number];
  paperRgb: [number, number, number];
}

export interface ArtworkRecord {
  id: string;
  title: string;
  prompt: string;
  style: string;
  adapter: string;
  sourceType: 'text' | 'voice' | 'upload';
  width: number;
  height: number;
  ditherOptions: DitherOptions;
  sha256: string;
  crc32: number;
  epdSizeBytes: number;
  paletteHistogram: Record<string, number>;
  createdAt: string;
}

export interface PlaylistRecord {
  id: string;
  name: string;
  description: string;
  rotationMinutes: number;
  activeHoursStart: number;
  activeHoursEnd: number;
  artworkIds: string[];
  createdAt: string;
  updatedAt: string;
}

export interface DeviceRecord {
  id: string;
  name: string;
  location: string;
  token: string;
  orientation: 'landscape' | 'portrait';
  sleepMinutes: number;
  activePlaylistId: string | null;
  pinnedArtworkId: string | null;
  currentArtworkId: string | null;
  lastBatteryMv: number | null;
  lastBatteryPct: number | null;
  lastRssi: number | null;
  lastWakeReason: string | null;
  firmwareVersion: string | null;
  lastSeenAt: string | null;
  createdAt: string;
}

export interface ServerConfigInfo {
  version: string;
  display: {
    width: number;
    height: number;
    panelClass: string;
    epdHeaderBytes: number;
    epdPayloadBytes: number;
  };
  defaultAdapter: AdapterName;
  adapters: Array<{
    id: AdapterName;
    name: string;
    configured: boolean;
    requiresKey: boolean;
    note: string;
  }>;
  styles: Array<{
    id: ProceduralStyle;
    label: string;
    zhLabel: string;
  }>;
}
