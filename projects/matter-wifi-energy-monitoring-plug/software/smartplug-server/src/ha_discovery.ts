import type { ChannelRecord } from "./types.js";

export interface HaDiscoveryEntry {
  topic: string;
  retain: boolean;
  payload: Record<string, unknown>;
}

export function buildHaDiscoveryPayloads(
  deviceId: string,
  baseTopic: string,
  haPrefix: string,
  channels: ChannelRecord[]
): HaDiscoveryEntry[] {
  const device = {
    identifiers: [deviceId],
    name: "SmartPlug Meter 04",
    manufacturer: "Creative Guild",
    model: "ESP32C3-INA3221-4CH",
    sw_version: "2.0.0",
  };
  const avail = `${baseTopic}/${deviceId}/status`;
  const entries: HaDiscoveryEntry[] = [];

  for (const ch of channels) {
    const cid = `ch${ch.id}`;
    const stateTopic = `${baseTopic}/${deviceId}/${cid}/telemetry`;
    const cmdTopic = `${baseTopic}/${deviceId}/${cid}/set`;

    entries.push({
      topic: `${haPrefix}/switch/${deviceId}_${cid}/config`,
      retain: true,
      payload: {
        name: `${ch.code} ${ch.device_label}`,
        unique_id: `${deviceId}_${cid}_switch`,
        command_topic: cmdTopic,
        state_topic: stateTopic,
        value_template: "{{ 'ON' if value_json.state in ['ON','SOFT_START'] else 'OFF' }}",
        payload_on: "ON",
        payload_off: "OFF",
        availability_topic: avail,
        device,
      },
    });

    const sensors: Array<[string, string, string, string, string, string]> = [
      ["power", "Power", "power", "measurement", "W", "{{ value_json.power_w }}"],
      ["voltage", "Voltage", "voltage", "measurement", "V", "{{ value_json.voltage_v }}"],
      ["current", "Current", "current", "measurement", "A", "{{ value_json.current_a }}"],
      [
        "energy",
        "Energy",
        "energy",
        "total_increasing",
        "kWh",
        "{{ (value_json.total_energy_wh / 1000) | round(4) }}",
      ],
    ];

    for (const [key, label, devClass, stateClass, unit, tpl] of sensors) {
      entries.push({
        topic: `${haPrefix}/sensor/${deviceId}_${cid}_${key}/config`,
        retain: true,
        payload: {
          name: `${ch.code} ${label}`,
          unique_id: `${deviceId}_${cid}_${key}`,
          state_topic: stateTopic,
          device_class: devClass,
          state_class: stateClass,
          unit_of_measurement: unit,
          value_template: tpl,
          availability_topic: avail,
          device,
        },
      });
    }
  }

  entries.push({
    topic: `${haPrefix}/sensor/${deviceId}_total_power/config`,
    retain: true,
    payload: {
      name: "Total Strip Power",
      unique_id: `${deviceId}_total_power`,
      state_topic: `${baseTopic}/${deviceId}/summary`,
      device_class: "power",
      state_class: "measurement",
      unit_of_measurement: "W",
      value_template: "{{ value_json.total_power_w }}",
      availability_topic: avail,
      device,
    },
  });

  return entries;
}
