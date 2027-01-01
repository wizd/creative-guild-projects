export type ActionType =
  | 'hotkey'
  | 'media'
  | 'obs'
  | 'webhook'
  | 'folder'
  | 'back'
  | 'macro'
  | 'none';

export type MediaCommand =
  | 'play_pause'
  | 'next_track'
  | 'prev_track'
  | 'mute'
  | 'vol_up'
  | 'vol_down';

export type ObsCommand =
  | 'SetCurrentProgramScene'
  | 'ToggleRecord'
  | 'ToggleStream'
  | 'ToggleInputMute'
  | 'SetStudioModeEnabled';

export interface HotkeyBinding {
  ctrl: boolean;
  shift: boolean;
  alt: boolean;
  meta: boolean;
  key: string;
}

export interface ObsBinding {
  command: ObsCommand;
  target: string; // scene name or audio input name
}

export interface WebhookBinding {
  method: 'GET' | 'POST';
  url: string;
  body: string;
}

export interface MacroStepConfig {
  hotkey: string;
  delayMs: number;
}

export interface KeyVisual {
  iconType: 'emoji' | 'svg' | 'image';
  iconValue: string; // emoji char, preset svg id, or data URL
  label: string;
  bgStart: string;
  bgEnd: string;
  accentColor: string;
  showLabel: boolean;
}

export interface KeyConfig {
  id: string;
  title: string;
  visual: KeyVisual;
  actionType: ActionType;
  hotkey: HotkeyBinding;
  mediaCommand: MediaCommand;
  obs: ObsBinding;
  webhook: WebhookBinding;
  targetFolderId: string;
  macroSteps: MacroStepConfig[];
}

export interface DeckPage {
  id: string;
  name: string;
  keys: [KeyConfig, KeyConfig, KeyConfig, KeyConfig, KeyConfig, KeyConfig];
}

export interface DeckFolder {
  id: string;
  name: string;
  pages: DeckPage[];
}

export interface StreamKeyProfile {
  schemaVersion: 2;
  project: 'open-lcd-key-stream-deck';
  name: string;
  brightness: number;
  displayOption: 'ips_3_5' | 'six_gc9107';
  obsWsUrl: string;
  folders: DeckFolder[];
}

export interface ConsoleLogEntry {
  id: string;
  timestamp: string;
  kind: 'hid' | 'protocol' | 'obs' | 'webhook' | 'nav' | 'device';
  title: string;
  detail: string;
  hexPreview?: string;
}

export interface PresetActionItem {
  id: string;
  category: 'stream' | 'audio' | 'system' | 'folder';
  nameZh: string;
  nameEn: string;
  config: Omit<KeyConfig, 'id'>;
}
