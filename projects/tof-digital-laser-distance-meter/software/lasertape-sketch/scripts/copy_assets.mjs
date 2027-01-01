import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, '..');
const srcPublic = path.join(root, 'public');
const dstPublic = path.join(root, 'dist', 'public');

fs.mkdirSync(dstPublic, { recursive: true });
for (const entry of fs.readdirSync(srcPublic)) {
  fs.copyFileSync(path.join(srcPublic, entry), path.join(dstPublic, entry));
}
console.log('Copied public assets to dist/public');
