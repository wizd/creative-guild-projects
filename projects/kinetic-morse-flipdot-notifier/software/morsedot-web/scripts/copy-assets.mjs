import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const srcPub = path.join(root, "src", "public");
const dstPub = path.join(root, "dist", "public");

fs.mkdirSync(dstPub, { recursive: true });
for (const file of fs.readdirSync(srcPub)) {
  fs.copyFileSync(path.join(srcPub, file), path.join(dstPub, file));
}
console.log("Copied static public assets to dist/public");
