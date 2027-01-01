import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import sharp from "sharp";

export interface ProcessedImageResult {
  id: string;
  filename: string;
  thumbFilename: string;
  width: number;
  height: number;
  origOrientation: number;
  fileSize: number;
}

const ALLOWED_FORMATS = new Set(["jpeg", "png", "webp", "avif", "tiff", "gif"]);
const MAX_UPLOAD_BYTES = 20 * 1024 * 1024; // 20 MB

/**
 * Zero-trust image ingestion pipeline:
 * 1. Validates buffer size and actual image header via libvips/sharp (ignores spoofed extensions).
 * 2. Reads original EXIF orientation (1..8) and applies auto-rotation so portrait/rotated phone shots render upright.
 * 3. Strips GPS & sensitive EXIF metadata while converting to crisp display WebP (<=1600px) + 480x360 cover thumbnail.
 */
export async function processAndSaveImage(
  buffer: Buffer,
  mediaDir: string,
): Promise<ProcessedImageResult> {
  if (!Buffer.isBuffer(buffer) || buffer.length === 0) {
    throw new Error("Empty image payload");
  }
  if (buffer.length > MAX_UPLOAD_BYTES) {
    throw new Error("Image exceeds 20 MB limit");
  }

  let meta: sharp.Metadata;
  try {
    meta = await sharp(buffer, { limitInputPixels: 64_000_000 }).metadata();
  } catch {
    throw new Error("Unsupported or corrupted image file");
  }

  if (!meta.format || !ALLOWED_FORMATS.has(meta.format)) {
    throw new Error(`Disallowed image format: ${meta.format ?? "unknown"}`);
  }

  const origOrientation = meta.orientation ?? 1;
  const id = crypto.randomUUID();
  const filename = `${id}.webp`;
  const thumbFilename = `${id}_thumb.webp`;

  fs.mkdirSync(mediaDir, { recursive: true });
  const mainPath = path.join(mediaDir, filename);
  const thumbPath = path.join(mediaDir, thumbFilename);

  // Rotate according to EXIF orientation, strip metadata (incl. GPS), fit inside 1600x1600 without upscaling
  const mainInfo = await sharp(buffer, { limitInputPixels: 64_000_000 })
    .rotate()
    .resize({ width: 1600, height: 1600, fit: "inside", withoutEnlargement: true })
    .webp({ quality: 88 })
    .toFile(mainPath);

  // Generate crisp 4:3 thumbnail for mobile history & admin gallery
  await sharp(buffer, { limitInputPixels: 64_000_000 })
    .rotate()
    .resize({ width: 480, height: 360, fit: "cover", position: "attention" })
    .webp({ quality: 82 })
    .toFile(thumbPath);

  return {
    id,
    filename,
    thumbFilename,
    width: mainInfo.width,
    height: mainInfo.height,
    origOrientation,
    fileSize: mainInfo.size,
  };
}

export function safeDeleteMediaFile(mediaDir: string, filename: string): void {
  if (!/^[a-zA-Z0-9_-]+\.(webp|jpg|jpeg|png)$/.test(filename)) return;
  const fullPath = path.join(mediaDir, filename);
  const resolved = path.resolve(fullPath);
  if (!resolved.startsWith(path.resolve(mediaDir) + path.sep)) return;
  try {
    if (fs.existsSync(resolved)) fs.unlinkSync(resolved);
  } catch {
    // Ignore cleanup race
  }
}
