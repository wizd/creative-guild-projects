import { describe, expect, it } from 'vitest';
import {
  defaultCarrierHz,
  encodeProtocolPulses,
  evaluateClimateLinkage,
  formatIrHex,
  moveButtonToCell,
} from '../../src/core/irEngine';
import { INITIAL_MACROS, INITIAL_PANELS } from '../../src/core/templates';
import { generateHomeAssistantYaml } from '../../src/core/haExport';

describe('IR-Blaster Hub Web Engine', () => {
  it('encodes NEC, Samsung32, Sony SIRC, RC5, RC6, and AC_RAW pulse waveforms', () => {
    const nec = encodeProtocolPulses({ protocol: 'NEC', address: 0x04, command: 0x08, carrierHz: 38000 });
    expect(nec).toHaveLength(34);
    expect(nec[0]).toEqual({ markUs: 9000, spaceUs: 4500 });

    const samsung = encodeProtocolPulses({ protocol: 'SAMSUNG32', address: 0x07, command: 0x02, carrierHz: 38000 });
    expect(samsung).toHaveLength(34);
    expect(samsung[0]).toEqual({ markUs: 4500, spaceUs: 4500 });

    const sony = encodeProtocolPulses({ protocol: 'SONY_SIRC', address: 0x10, command: 0x15, bits: 12, carrierHz: 40000 });
    expect(sony).toHaveLength(13);
    expect(defaultCarrierHz('SONY_SIRC')).toBe(40000);

    const rc5 = encodeProtocolPulses({ protocol: 'RC5', address: 0x05, command: 0x1c, carrierHz: 36000 });
    expect(rc5).toHaveLength(14);
    expect(defaultCarrierHz('RC5')).toBe(36000);

    const rc6 = encodeProtocolPulses({ protocol: 'RC6', address: 0x00, command: 0x0c, carrierHz: 36000 });
    expect(rc6).toHaveLength(17);

    const ac = encodeProtocolPulses({
      protocol: 'AC_RAW',
      address: 0x20,
      command: 0x25,
      carrierHz: 38000,
      rawCompact: 'RAW:38000:340,170;45,130*4;45,45*6;45,2000',
    });
    expect(ac).toHaveLength(12);
    expect(ac[0]).toEqual({ markUs: 3400, spaceUs: 1700 });
    expect(formatIrHex({ protocol: 'NEC', address: 0x04, command: 0x08, carrierHz: 38000 })).toBe('NEC 0x04:0x08');
  });

  it('swaps and moves buttons cleanly on the drag-and-drop remote grid', () => {
    const buttons = INITIAL_PANELS[0].buttons;
    const movedEmpty = moveButtonToCell(buttons, 'tv-pwr', 3, 3);
    expect(movedEmpty.find((b) => b.id === 'tv-pwr')).toMatchObject({ col: 3, row: 3 });

    const swapped = moveButtonToCell(buttons, 'tv-pwr', 1, 0);
    expect(swapped.find((b) => b.id === 'tv-pwr')).toMatchObject({ col: 1, row: 0 });
    expect(swapped.find((b) => b.id === 'tv-hdmi1')).toMatchObject({ col: 0, row: 0 });
  });

  it('evaluates SHT40 climate hysteresis cleanly', () => {
    const base = { enabled: true, coolOnTempC: 27.5, coolOffTempC: 24.0, targetTempC: 25, acCooling: false };
    expect(evaluateClimateLinkage(base, 26.2)).toEqual({ action: 'NONE', nextCooling: false });
    expect(evaluateClimateLinkage(base, 28.0)).toEqual({ action: 'COOL_ON', nextCooling: true });
    expect(evaluateClimateLinkage({ ...base, acCooling: true }, 25.0)).toEqual({ action: 'NONE', nextCooling: true });
    expect(evaluateClimateLinkage({ ...base, acCooling: true }, 23.8)).toEqual({ action: 'AC_OFF', nextCooling: false });
  });

  it('generates valid Home Assistant MQTT YAML config', () => {
    const yaml = generateHomeAssistantYaml('hub01', INITIAL_PANELS, INITIAL_MACROS);
    expect(yaml).toContain('state_topic: "irhub/hub01/sensors"');
    expect(yaml).toContain('command_topic: "irhub/hub01/macro/movie_night/run"');
  });
});
