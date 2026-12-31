export interface DeviceStatus {
  state: 'idle' | 'running' | 'paused' | 'homing' | 'estop';
  homed: boolean;
  ledBrightness: number;
  ledEnabled: boolean;
  ledMode: 'steady' | 'breathe';
  connected: boolean;
}

export interface PlaylistState {
  items: Array<{ id: string; title: string; slug: string; customThr?: string }>;
  loop: boolean;
  autoClear: boolean;
  currentIndex: number;
}

/**
 * REST client matching the ESP32-C3 embedded HTTP API contract (/api/*).
 * Gracefully falls back to local browser state when opened as a standalone static bundle.
 */
export class ZenSandApiClient {
  public connected = false;

  private async request<T>(url: string, init?: RequestInit): Promise<T | null> {
    try {
      const resp = await fetch(url, {
        ...init,
        headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
      });
      if (!resp.ok) return null;
      this.connected = true;
      return (await resp.json()) as T;
    } catch {
      this.connected = false;
      return null;
    }
  }

  public async getStatus(): Promise<DeviceStatus | null> {
    return this.request<DeviceStatus>('/api/status');
  }

  public async updateLight(brightness: number, enabled: boolean, mode: 'steady' | 'breathe'): Promise<void> {
    await this.request('/api/light', {
      method: 'POST',
      body: JSON.stringify({ brightness, enabled, mode }),
    });
  }

  public async syncPlaylist(playlist: PlaylistState): Promise<void> {
    await this.request('/api/playlist', {
      method: 'PUT',
      body: JSON.stringify({
        items: playlist.items.map((x) => ({ id: x.id, title: x.title, slug: x.slug })),
        loop: playlist.loop,
        auto_clear: playlist.autoClear,
        current_index: playlist.currentIndex,
      }),
    });
  }

  public async sendCommand(command: 'play' | 'pause' | 'stop' | 'home' | 'estop' | 'next', patternId?: string): Promise<void> {
    await this.request('/api/motion/command', {
      method: 'POST',
      body: JSON.stringify({ command, pattern_id: patternId }),
    });
  }
}
