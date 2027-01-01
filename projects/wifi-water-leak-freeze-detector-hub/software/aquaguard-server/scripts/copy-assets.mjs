import { cpSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

const srcPublic = resolve("src/public");
const distPublic = resolve("dist/public");
mkdirSync(distPublic, { recursive: true });
cpSync(srcPublic, distPublic, { recursive: true });
