// 在 QEMU 里启动真实固件的闪存镜像
import { spawn } from "node:child_process";
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createConnection, createServer } from "node:net";
import { tmpdir } from "node:os";
import path from "node:path";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const freePort = () =>
  new Promise((r) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const { port } = s.address();
      s.close(() => r(port));
    });
  });

export async function startDevice(image) {
  const dir = mkdtempSync(path.join(tmpdir(), "board-qemu-"));
  const flash = path.join(dir, "flash.bin");
  const efuse = path.join(dir, "efuse.bin");
  const monitor = path.join(dir, "monitor.sock");
  const serialPath = path.join(dir, "serial.sock");
  copyFileSync(image, flash);
  // 与 idf.py qemu 相同：芯片版本 v0.3，其余为 0
  const fuses = Buffer.alloc(1024);
  fuses[38] = 0x0c;
  writeFileSync(efuse, fuses);
  const httpPort = await freePort();

  const qemu = spawn(process.env.QEMU_BIN ?? "qemu-system-xtensa", [
    "-M", "esp32s3", "-m", "8M",
    "-drive", `file=${flash},if=mtd,format=raw`,
    "-drive", `file=${efuse},if=none,format=raw,id=efuse`,
    "-global", "driver=nvram.esp32s3.efuse,property=drive,value=efuse",
    "-global", "driver=timer.esp32s3.timg,property=wdt_disable,value=true",
    "-global", "driver=ssi_psram,property=is_octal,value=true",
    "-nic", `user,model=open_eth,hostfwd=tcp:127.0.0.1:${httpPort}-:80`,
    "-display", "none", "-serial", `unix:${serialPath},server`, "-monitor", `unix:${monitor},server,nowait`,
  ]);
  let log = "";
  qemu.stderr.on("data", (d) => (log += d));
  // QEMU 会等串口连上才开机，不丢开头的日志
  let serial;
  for (let i = 0; !serial; i++) {
    await sleep(100);
    serial = await new Promise((resolve, reject) => {
      const c = createConnection(serialPath, () => resolve(c));
      c.on("error", (e) => (i < 50 ? resolve(null) : reject(new Error(`QEMU 没启动：${log || e}`))));
    });
  }
  serial.setEncoding("utf8").on("data", (d) => (log += d));

  return {
    setupUrl: `http://127.0.0.1:${httpPort}`,
    log: () => log,
    /** 等日志里出现 pattern；只看 since 之后的部分 */
    async waitLog(pattern, { since = 0, timeout = 60_000 } = {}) {
      for (let t = 0; t < timeout; t += 100) {
        const m = log.slice(since).match(pattern);
        if (m) return m;
        if (qemu.exitCode !== null) break;
        await sleep(100);
      }
      throw new Error(`没等到 ${pattern}，日志末尾：\n${log.slice(-3000)}`);
    },
    tap: (x, y) => serial.write(`tap ${x} ${y}\n`),
    swipe: (...p) => serial.write(`swipe ${p.join(" ")}\n`),
    async screenshot(file) {
      serial.write("show\n");  // 固件推一帧，然后等 screendump 取走
      await sleep(300);
      await new Promise((resolve, reject) => {
        const c = createConnection(monitor, () => c.write(`screendump ${file}\n`));
        c.on("error", reject);
        c.on("data", (d) => /\(qemu\) .*\(qemu\)/s.test((c.seen = (c.seen ?? "") + d)) && c.end());
        c.on("close", resolve);
        setTimeout(() => c.end(), 2000);
      });
    },
    async close() {
      if (qemu.exitCode === null) {
        await new Promise((r) => {
          qemu.once("exit", r);
          qemu.kill("SIGKILL");
        });
      }
      rmSync(dir, { recursive: true });
    },
  };
}
