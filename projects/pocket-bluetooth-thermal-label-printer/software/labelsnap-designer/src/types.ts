export type ElementType = 'text' | 'barcode' | 'qr' | 'smd' | 'image' | 'shape';

export type DitherMode = 'floyd-steinberg' | 'atkinson' | 'bayer4x4' | 'threshold';

export type SmdPackageId =
  | 'res_0603'
  | 'cap_0603'
  | 'res_0402'
  | 'cap_0805'
  | 'res_1206'
  | 'led_0603'
  | 'diode_sod123'
  | 'sot23'
  | 'soic8'
  | 'qfn32'
  | 'usbc'
  | 'esp32_s3';

export type MediaWidthMm = 15 | 25 | 30 | 40 | 50 | 58;

export interface BaseElement {
  id: string;
  type: ElementType;
  x: number; // 203 DPI dots
  y: number; // 203 DPI dots
  width: number; // 203 DPI dots
  height: number; // 203 DPI dots
  rotation: 0 | 90 | 180 | 270;
}

export interface TextElement extends BaseElement {
  type: 'text';
  text: string;
  fontSize: number;
  fontFamily: string;
  bold: boolean;
  italic: boolean;
  align: 'left' | 'center' | 'right';
  inverted: boolean;
  pillRadius: number;
}

export interface BarcodeElement extends BaseElement {
  type: 'barcode';
  value: string;
  showText: boolean;
  barScale: number;
}

export interface QrElement extends BaseElement {
  type: 'qr';
  value: string;
  ecLevel: 'L' | 'M' | 'Q' | 'H';
}

export interface SmdElement extends BaseElement {
  type: 'smd';
  packageId: SmdPackageId;
  partLabel: string;
  subLabel: string;
}

export interface ImageElement extends BaseElement {
  type: 'image';
  dataUrl: string;
  name: string;
  dither: DitherMode;
  threshold: number;
  contrast: number;
  invert: boolean;
}

export interface ShapeElement extends BaseElement {
  type: 'shape';
  shape: 'rect' | 'divider' | 'dashed';
  strokeWidth: number;
  cornerRadius: number;
}

export type LabelElement =
  | TextElement
  | BarcodeElement
  | QrElement
  | SmdElement
  | ImageElement
  | ShapeElement;

export interface LabelDocument {
  title: string;
  mediaWidthMm: MediaWidthMm;
  labelHeightMm: number;
  gapMode: 'die-cut' | 'continuous';
  darkness: number; // 1..15
  encodingMode: 'gsv0' | 'rle';
  elements: LabelElement[];
}

export interface RasterOutput {
  widthDots: number; // always <= 384 (multiple of 8)
  widthBytes: number; // <= 48
  heightDots: number;
  bitmap: Uint8Array; // MSB-first 1-bit packed (widthBytes * heightDots)
  totalBlackDots: number;
  fillPercent: number;
  maxLineDots: number;
  peakStrobePhases: number;
  lineZonePhases: number[]; // per-line strobe phases needed at 128 dots/phase
  estimatedPrintMs: number;
}
