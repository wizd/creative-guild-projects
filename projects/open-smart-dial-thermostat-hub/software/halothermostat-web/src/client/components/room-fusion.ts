import type { RoomProbe, ThermostatState } from '../../shared/types.js';

export interface FusionCallbacks {
  onUpdateProbe: (id: number, patch: Partial<RoomProbe>) => Promise<void>;
  onCreateProbe: (input: { name: string; temp_c: number; humidity_rh: number; weight: number }) => Promise<void>;
  onDeleteProbe: (id: number) => Promise<void>;
}

export function renderRoomFusion(
  mount: HTMLElement,
  state: ThermostatState,
  probes: RoomProbe[],
  lang: 'zh' | 'en',
  cb: FusionCallbacks,
): void {
  const bias = (state.local_raw_temp_c - state.local_comp_temp_c).toFixed(2);

  mount.innerHTML = `
    <div class="thermal-comp-banner">
      <span>
        ${lang === 'zh' ? '本机 SHT41 原始读数' : 'Local SHT41 Raw'}: <strong>${state.local_raw_temp_c.toFixed(1)}°C</strong>
        → ${lang === 'zh' ? '热隔离+自发热补偿后' : 'Self-Heat Compensated'}: <strong>${state.local_comp_temp_c.toFixed(1)}°C</strong>
        (−${bias}°C)
      </span>
      <span>
        ${lang === 'zh' ? '多房间融合控制温度' : 'Fused Control Temp'}: <strong>${state.fused_temp_c.toFixed(2)}°C</strong> · ${Math.round(state.fused_humidity_rh)}% RH
      </span>
    </div>

    <div class="probes-grid">
      ${probes
        .map(
          (p) => `
        <div class="probe-card ${p.enabled ? '' : 'disabled'}" data-probe-id="${p.id}">
          <div class="probe-top">
            <div>
              <div class="probe-name">${p.name}</div>
              <div style="font-size:0.71rem;color:var(--text-muted);">
                ${p.is_local ? (lang === 'zh' ? '主壁挂板载 SHT41' : 'Wall SHT41 Primary') : `BLE/MQTT · ${p.battery_pct}% 🔋`}
              </div>
            </div>
            <div class="probe-readout">${p.temp_c.toFixed(1)}°C</div>
          </div>

          <div class="probe-slider-row">
            <span>${lang === 'zh' ? '温度' : 'Temp'}</span>
            <input type="range" class="pr-temp" min="12" max="32" step="0.5" value="${p.temp_c.toFixed(1)}" aria-label="${p.name} temperature" />
          </div>

          <div class="probe-slider-row">
            <span>${lang === 'zh' ? '权重' : 'Wt'} ${p.weight.toFixed(1)}</span>
            <input type="range" class="pr-weight" min="0" max="2" step="0.2" value="${p.weight.toFixed(1)}" aria-label="${p.name} weight" />
          </div>

          <div class="probe-toggles">
            <label><input type="checkbox" class="pr-enabled" ${p.enabled ? 'checked' : ''} /> ${lang === 'zh' ? '参与融合' : 'Enabled'}</label>
            <label><input type="checkbox" class="pr-occ" ${p.occupied ? 'checked' : ''} /> ${lang === 'zh' ? '有人(1.5×)' : 'Occupied (1.5×)'}</label>
            ${
              p.is_local
                ? ''
                : `<button type="button" class="btn-ghost pr-del" style="padding:2px 7px;font-size:0.7rem;">✕</button>`
            }
          </div>
        </div>`,
        )
        .join('')}
    </div>

    <form class="probe-form" id="add-probe-form">
      <input type="text" id="new-probe-name" placeholder="${lang === 'zh' ? '新增房间副探头名称（如：书房）' : 'New satellite room name (e.g. Study)'}" required />
      <input type="number" id="new-probe-temp" step="0.5" min="10" max="35" value="20.5" aria-label="New probe temperature" />
      <input type="number" id="new-probe-weight" step="0.2" min="0.2" max="2.0" value="0.8" aria-label="New probe weight" />
      <button type="submit" class="btn-primary">${lang === 'zh' ? '+ 添加探头' : '+ Add Probe'}</button>
    </form>
  `;

  mount.querySelectorAll<HTMLElement>('.probe-card').forEach((card) => {
    const id = Number(card.dataset.probeId ?? 0);
    card.querySelector<HTMLInputElement>('.pr-temp')?.addEventListener('change', (e) => {
      const val = Number((e.target as HTMLInputElement).value);
      void cb.onUpdateProbe(id, { temp_c: val });
    });
    card.querySelector<HTMLInputElement>('.pr-weight')?.addEventListener('change', (e) => {
      const val = Number((e.target as HTMLInputElement).value);
      void cb.onUpdateProbe(id, { weight: val });
    });
    card.querySelector<HTMLInputElement>('.pr-enabled')?.addEventListener('change', (e) => {
      void cb.onUpdateProbe(id, { enabled: (e.target as HTMLInputElement).checked });
    });
    card.querySelector<HTMLInputElement>('.pr-occ')?.addEventListener('change', (e) => {
      void cb.onUpdateProbe(id, { occupied: (e.target as HTMLInputElement).checked });
    });
    card.querySelector<HTMLButtonElement>('.pr-del')?.addEventListener('click', () => {
      void cb.onDeleteProbe(id);
    });
  });

  const form = mount.querySelector<HTMLFormElement>('#add-probe-form');
  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    const nameEl = mount.querySelector<HTMLInputElement>('#new-probe-name');
    const tempEl = mount.querySelector<HTMLInputElement>('#new-probe-temp');
    const weightEl = mount.querySelector<HTMLInputElement>('#new-probe-weight');
    if (!nameEl || !nameEl.value.trim()) return;
    void cb.onCreateProbe({
      name: nameEl.value.trim(),
      temp_c: Number(tempEl?.value ?? 21.0),
      humidity_rh: 46.0,
      weight: Number(weightEl?.value ?? 0.8),
    });
    nameEl.value = '';
  });
}
