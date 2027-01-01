import { cpSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const ts = require("typescript");

const __dirname = dirname(fileURLToPath(import.meta.url));
const pkgRoot = resolve(__dirname, "..");
const checkOnly = process.argv.includes("--check");

const configPath = resolve(pkgRoot, "tsconfig.json");
const readResult = ts.readConfigFile(configPath, ts.sys.readFile);
if (readResult.error) {
  console.error(ts.flattenDiagnosticMessageText(readResult.error.messageText, "\n"));
  process.exit(1);
}

const parsed = ts.parseJsonConfigFileContent(readResult.config, ts.sys, pkgRoot);
const options = { ...parsed.options, noEmit: checkOnly };

if (!checkOnly) {
  rmSync(resolve(pkgRoot, "dist"), { recursive: true, force: true });
}

const program = ts.createProgram(parsed.fileNames, options);
const emitResult = program.emit();
const diagnostics = ts.getPreEmitDiagnostics(program).concat(emitResult.diagnostics);

if (diagnostics.length > 0) {
  for (const d of diagnostics) {
    const msg = ts.flattenDiagnosticMessageText(d.messageText, "\n");
    if (d.file && d.start !== undefined) {
      const { line, character } = d.file.getLineAndCharacterOfPosition(d.start);
      console.error(`${d.file.fileName}:${line + 1}:${character + 1} - error TS${d.code}: ${msg}`);
    } else {
      console.error(`error TS${d.code}: ${msg}`);
    }
  }
  process.exit(1);
}

if (!checkOnly) {
  mkdirSync(resolve(pkgRoot, "dist/styles"), { recursive: true });
  cpSync(resolve(pkgRoot, "public/index.html"), resolve(pkgRoot, "dist/index.html"));
  cpSync(resolve(pkgRoot, "styles/main.css"), resolve(pkgRoot, "dist/styles/main.css"));
  console.log(`Built hifidesk-eq cleanly (${parsed.fileNames.length} TS files compiled -> dist/).`);
} else {
  console.log(`TypeScript check passed (${parsed.fileNames.length} TS files, 0 errors).`);
}
