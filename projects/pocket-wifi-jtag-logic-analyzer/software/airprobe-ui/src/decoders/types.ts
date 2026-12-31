export type ProtocolKind = "I2C" | "UART" | "SPI";

export interface DecodedEvent {
  id: number;
  protocol: ProtocolKind;
  channel: string;
  kind: string;
  startSample: number;
  endSample: number;
  timeUs: number;
  label: string;
  detail: string;
  hex?: string;
  ascii?: string;
  status: "ok" | "ack" | "nack" | "warn" | "error";
}
