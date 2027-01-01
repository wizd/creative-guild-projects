import type { LabelDocument, RasterOutput } from '../types';

export const LABELSNP_NUS_SERVICE_UUID = '6e400001-b5a3-f393-e0a9-e50e24dcca9e';
export const LABELSNP_NUS_RX_UUID = '6e400002-b5a3-f393-e0a9-e50e24dcca9e';

export interface TransportSupport {
  webBle: boolean;
  webSerial: boolean;
}

export function getTransportSupport(): TransportSupport {
  const nav = navigator as unknown as Record<string, unknown>;
  return {
    webBle: typeof nav.bluetooth !== 'undefined',
    webSerial: typeof nav.serial !== 'undefined',
  };
}

export async function sendViaWebBle(
  payload: Uint8Array,
  onProgress?: (pct: number) => void,
): Promise<string> {
  const nav = navigator as unknown as {
    bluetooth?: {
      requestDevice: (opts: unknown) => Promise<{
        name?: string;
        gatt?: {
          connect: () => Promise<{
            getPrimaryService: (uuid: string) => Promise<{
              getCharacteristic: (uuid: string) => Promise<{
                writeValueWithoutResponse?: (data: BufferSource) => Promise<void>;
                writeValue: (data: BufferSource) => Promise<void>;
              }>;
            }>;
          }>;
        };
      }>;
    };
  };

  if (!nav.bluetooth) {
    throw new Error('Web Bluetooth is unavailable in this browser. Use Chrome/Edge over HTTPS or export .escpos offline.');
  }

  const device = await nav.bluetooth.requestDevice({
    filters: [{ namePrefix: 'LabelSnap' }, { services: [LABELSNP_NUS_SERVICE_UUID] }],
    optionalServices: [LABELSNP_NUS_SERVICE_UUID],
  });
  const server = await device.gatt!.connect();
  const service = await server.getPrimaryService(LABELSNP_NUS_SERVICE_UUID);
  const rxChar = await service.getCharacteristic(LABELSNP_NUS_RX_UUID);

  const mtuChunk = 180;
  for (let off = 0; off < payload.length; off += mtuChunk) {
    const slice = payload.slice(off, Math.min(payload.length, off + mtuChunk));
    if (rxChar.writeValueWithoutResponse) {
      await rxChar.writeValueWithoutResponse(slice);
    } else {
      await rxChar.writeValue(slice);
    }
    onProgress?.(Math.min(100, Math.round(((off + slice.length) / payload.length) * 100)));
    await new Promise((r) => setTimeout(r, 12));
  }

  return device.name || 'LabelSnap-BT';
}

export async function sendViaWebSerial(
  payload: Uint8Array,
  onProgress?: (pct: number) => void,
): Promise<void> {
  const nav = navigator as unknown as {
    serial?: {
      requestPort: () => Promise<{
        open: (opts: { baudRate: number }) => Promise<void>;
        close: () => Promise<void>;
        writable: WritableStream<Uint8Array> | null;
      }>;
    };
  };

  if (!nav.serial) {
    throw new Error('Web Serial is unavailable in this browser. Use Chrome/Edge or export .escpos offline.');
  }

  const port = await nav.serial.requestPort();
  await port.open({ baudRate: 115200 });
  const writer = port.writable!.getWriter();
  try {
    const chunk = 512;
    for (let off = 0; off < payload.length; off += chunk) {
      const slice = payload.slice(off, Math.min(payload.length, off + chunk));
      await writer.write(slice);
      onProgress?.(Math.min(100, Math.round(((off + slice.length) / payload.length) * 100)));
    }
  } finally {
    writer.releaseLock();
    await port.close();
  }
}

export function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function exportEscPosFile(bytes: Uint8Array, baseName: string): void {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  triggerDownload(new Blob([copy], { type: 'application/octet-stream' }), `${baseName}.escpos`);
}

export function exportMonoPng(raster: RasterOutput, baseName: string): void {
  const c = document.createElement('canvas');
  c.width = raster.widthDots;
  c.height = raster.heightDots;
  const ctx = c.getContext('2d')!;
  const img = ctx.createImageData(raster.widthDots, raster.heightDots);

  for (let y = 0; y < raster.heightDots; y++) {
    for (let x = 0; x < raster.widthDots; x++) {
      const bit = (raster.bitmap[y * raster.widthBytes + (x >> 3)] >> (7 - (x & 7))) & 1;
      const v = bit ? 22 : 252;
      const o = (y * raster.widthDots + x) * 4;
      img.data[o] = v;
      img.data[o + 1] = v;
      img.data[o + 2] = v;
      img.data[o + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  c.toBlob((blob) => {
    if (blob) triggerDownload(blob, `${baseName}_203dpi.png`);
  }, 'image/png');
}

export function exportProjectJson(doc: LabelDocument, baseName: string): void {
  triggerDownload(
    new Blob([JSON.stringify(doc, null, 2)], { type: 'application/json' }),
    `${baseName}.labelsnp.json`,
  );
}
