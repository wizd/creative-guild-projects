import {
  FINDTAG_CHALLENGE_CHAR_UUID,
  FINDTAG_CTRL_CHAR_UUID,
  FINDTAG_SERVICE_UUID,
  FINDTAG_SERVICE_UUID16,
  FINDTAG_STATUS_CHAR_UUID,
  hmacSha256,
} from './protocol';

interface BluetoothRemoteGATTCharacteristicLike {
  readValue(): Promise<DataView>;
  writeValue(value: BufferSource): Promise<void>;
}

interface BluetoothRemoteGATTServiceLike {
  getCharacteristic(uuid: string): Promise<BluetoothRemoteGATTCharacteristicLike>;
}

interface BluetoothRemoteGATTServerLike {
  connected: boolean;
  connect(): Promise<BluetoothRemoteGATTServerLike>;
  disconnect(): void;
  getPrimaryService(uuid: string): Promise<BluetoothRemoteGATTServiceLike>;
}

interface BluetoothDeviceLike {
  id: string;
  name?: string;
  gatt?: BluetoothRemoteGATTServerLike;
}

interface NavigatorBluetoothLike {
  requestDevice(options: {
    filters: Array<{ services: Array<number | string> }>;
    optionalServices?: string[];
  }): Promise<BluetoothDeviceLike>;
}

export interface WebBluetoothConnection {
  deviceId: string;
  deviceName: string;
  sendCtrlCommand(opcode: number, p0: number, p1: number, epochKey: Uint8Array): Promise<void>;
  readStatus(): Promise<Uint8Array>;
  disconnect(): void;
}

export function isWebBluetoothSupported(): boolean {
  return typeof navigator !== 'undefined' && 'bluetooth' in navigator;
}

export async function connectRealFindTag(): Promise<WebBluetoothConnection> {
  if (!isWebBluetoothSupported()) {
    throw new Error('WEBBLUETOOTH_UNSUPPORTED');
  }

  const bt = (navigator as unknown as { bluetooth: NavigatorBluetoothLike }).bluetooth;
  const device = await bt.requestDevice({
    filters: [{ services: [FINDTAG_SERVICE_UUID16] }, { services: [FINDTAG_SERVICE_UUID] }],
    optionalServices: [FINDTAG_SERVICE_UUID],
  });

  if (!device.gatt) {
    throw new Error('GATT_UNAVAILABLE');
  }
  const server = await device.gatt.connect();
  const service = await server.getPrimaryService(FINDTAG_SERVICE_UUID);
  const ctrlChar = await service.getCharacteristic(FINDTAG_CTRL_CHAR_UUID);
  const statusChar = await service.getCharacteristic(FINDTAG_STATUS_CHAR_UUID);
  const challengeChar = await service.getCharacteristic(FINDTAG_CHALLENGE_CHAR_UUID);

  return {
    deviceId: device.id,
    deviceName: device.name || 'FindTag BLE',
    async sendCtrlCommand(opcode: number, p0: number, p1: number, epochKey: Uint8Array) {
      const chView = await challengeChar.readValue();
      const challenge = new Uint8Array(chView.buffer, chView.byteOffset, 8);
      const msg = new Uint8Array(11);
      msg.set(challenge, 0);
      msg[8] = opcode & 0xff;
      msg[9] = p0 & 0xff;
      msg[10] = p1 & 0xff;
      const mac = hmacSha256(epochKey, msg);
      const cmd = new Uint8Array(7);
      cmd[0] = opcode & 0xff;
      cmd[1] = p0 & 0xff;
      cmd[2] = p1 & 0xff;
      cmd.set(mac.subarray(0, 4), 3);
      await ctrlChar.writeValue(cmd);
    },
    async readStatus() {
      const dv = await statusChar.readValue();
      return new Uint8Array(dv.buffer, dv.byteOffset, dv.byteLength);
    },
    disconnect() {
      if (server.connected) server.disconnect();
    },
  };
}
