import { copyFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const pubDir = resolve(root, 'dist', 'public');
mkdirSync(pubDir, { recursive: true });
copyFileSync(resolve(root, 'src', 'client', 'index.html'), resolve(pubDir, 'index.html'));
copyFileSync(resolve(root, 'src', 'client', 'styles.css'), resolve(pubDir, 'styles.css'));
console.log('Copied static web assets to dist/public');
