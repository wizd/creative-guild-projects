#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const srcPub = path.join(root, "src", "public");
const dstPub = path.join(root, "dist", "src", "public");

fs.mkdirSync(dstPub, { recursive: true });
for (const file of fs.readdirSync(srcPub)) {
  fs.copyFileSync(path.join(srcPub, file), path.join(dstPub, file));
}
