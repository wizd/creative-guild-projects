// 把网页用的天气图标和对勾导出成固件的 A8 点阵：pnpm icons
import { writeFileSync } from "node:fs";
import path from "node:path";
import { chromium } from "playwright-core";
import { renderToStaticMarkup } from "react-dom/server";
import { WeatherGlyph } from "../components/WeatherGlyph";

// 顺序与固件的 wx_icon_t 一致
const ICONS = ["clear", "partly", "cloudy", "rain", "thunder", "snow", "fog"] as const;
const CHECK =
  '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="#000" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

const svgs = [64, 32].flatMap((size) =>
  ICONS.map((icon) => ({
    size,
    svg: renderToStaticMarkup(<WeatherGlyph icon={icon} size={size} />).replace(
      "<svg",
      '<svg xmlns="http://www.w3.org/2000/svg"',
    ),
  })),
);

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
const page = await browser.newPage();
const pixels = await page.evaluate(
  async (list) => {
    const out: number[] = [];
    for (const { size, svg } of list) {
      const image = new Image();
      image.src = `data:image/svg+xml,${encodeURIComponent(svg)}`;
      await image.decode();
      const ctx = new OffscreenCanvas(size, size).getContext("2d")!;
      ctx.drawImage(image, 0, 0, size, size);
      const { data } = ctx.getImageData(0, 0, size, size);
      for (let i = 3; i < data.length; i += 4) out.push(data[i]);
    }
    return out;
  },
  [...svgs, { size: 18, svg: CHECK }],
);
await browser.close();
writeFileSync(
  path.resolve(import.meta.dirname, "../../firmware/components/board_ui/assets/icons.bin"),
  Uint8Array.from(pixels),
);
