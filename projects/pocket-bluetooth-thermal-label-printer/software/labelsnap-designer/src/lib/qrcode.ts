import QRCode from 'qrcode';

export interface QrMatrix {
  size: number;
  modules: Uint8Array; // size * size (1 = dark, 0 = light)
}

export function generateQrMatrix(text: string, ecLevel: 'L' | 'M' | 'Q' | 'H' = 'M'): QrMatrix {
  const safeText = text.trim() || 'LS-086';
  const qr = QRCode.create(safeText, { errorCorrectionLevel: ecLevel });
  const size = qr.modules.size;
  const modules = new Uint8Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      modules[y * size + x] = qr.modules.get(y, x) ? 1 : 0;
    }
  }
  return { size, modules };
}
