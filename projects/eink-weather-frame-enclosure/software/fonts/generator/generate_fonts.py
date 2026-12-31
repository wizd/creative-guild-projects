#!/usr/bin/env python3
"""
Daybreak-296 (晨光 296) Pixel Font Generator
Generates compact 1-bit C PROGMEM bitmap font headers for ESP32-C3 + 2.9" E-Ink (296x128).

Outputs (into ../bitmap/ and optionally synced to ../../firmware/include/assets/):
  - font_ascii_6x12.h   : Printable ASCII 0x20-0x7E (6x12)
  - font_ascii_8x16.h   : Printable ASCII 0x20-0x7E (8x16)
  - font_temp_large.h   : Large bold temperature glyphs (0-9, -, +, ., °, C, F, %, space)
  - font_cn_12.h        : 12x12 Chinese pixel glyphs (sorted Unicode table for binary search)
  - font_cn_16.h        : 16x16 Chinese pixel glyphs (sorted Unicode table for binary search)
  - font_manifest.json  : Glyph counts, byte sizes, and codepoint coverage
  - ../preview/fonts_preview.png : Visual inspection sheet
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Comprehensive built-in Simplified Chinese character set:
# Weather conditions, UI/status, dates/weekdays, battery/portal instructions,
# and 350+ Chinese prefecture-level / provincial / major global city names.
BUILTIN_CN_GROUPS = [
    # Weather & environment
    "晴多云少阴阵强雷小中大暴特冻雨雪夹雾浓霾度扬沙浮尘风微和清劲疾烈暴狂飓龙卷热带冷热未知体感湿力级紫外线空气优良轻重污染压能见日出落降水量概率转间局部伴有",
    # Date, time, status
    "周一二三四五六日天今明后昨早晚午上下凌晨傍夜年月日时分秒更新同步离线缓存省电免打扰当前最高低温度城市预报实时趋势",
    # UI, WiFi portal, battery, alignment, hardware, error messages
    "晨光电子墨水屏相框量过请插入充电连接手机脑热点浏览器打开配置模式保存重启成功失败网络未无信号超时正在刷新演示对位测试四边外框左排线固件版本双击复位键进入待机休眠保护电源已断开恢复出厂设置默认及时充满按右侧立即唤醒自动弹出页或填完与装方向异常如需重新秒内将在核对路由器检查求解析实况亮案第钟",
    # China provinces, municipalities, major cities & tourist/tech hubs
    "北京上海天津重庆香港澳门台北高雄中南新竹桃园",
    "河北石家庄唐山秦皇岛邯郸邢台保定张家口承德沧州廊坊衡水",
    "山西太原大同阳泉长治晋城朔州晋中运城忻州临汾吕梁",
    "内蒙古呼和浩特包头乌海赤峰通辽鄂尔多斯呼伦贝尔巴彦淖尔乌兰察布兴安锡林郭勒阿拉善",
    "辽宁沈阳大连鞍山抚顺本溪丹东锦州营口阜新辽阳盘锦铁岭朝阳葫芦岛",
    "吉林长春吉林四平辽源通化白山松原白城延边",
    "黑龙江哈尔滨齐齐哈尔鸡西鹤岗双鸭山大庆伊春佳木斯七台河牡丹江黑河绥化大兴安岭",
    "江苏南京无锡徐州常州苏州南通连云港淮安盐城扬州镇江泰州宿迁昆山义乌",
    "浙江杭州宁波温州嘉兴湖州绍兴金华衢州舟山台州丽水余杭萧山",
    "安徽合肥芜湖蚌埠淮南马鞍山淮北铜陵安庆黄山滁州阜阳宿州六安亳州池州宣城",
    "福建福州厦门莆田三明泉州漳州南平龙岩宁德",
    "江西南昌景德镇萍乡九江新余鹰潭赣州吉安宜春抚州上饶",
    "山东济南青岛淄博枣庄东营烟台潍坊济宁泰安威海日照临沂德州聊城滨州菏泽",
    "河南郑州开封洛阳平顶山安阳鹤壁新乡焦作濮阳许昌漯河三门峡南阳商丘信阳周口驻马店",
    "湖北武汉黄石十堰宜昌襄阳鄂州荆门孝感荆州黄冈咸宁随州恩施",
    "湖南长沙株洲湘潭衡阳邵阳岳阳常德张家界益阳郴州永州怀化娄底湘西",
    "广东广州韶关深圳珠海汕头佛山江门湛江茂名肇庆惠州梅州汕尾河源阳江清远东莞中山潮州揭阳云浮顺德",
    "广西南宁柳州桂林梧州北海防城港钦州贵港玉林百色贺州河池来宾崇左",
    "海南海口三亚三沙儋州文昌琼海万宁",
    "四川成都自贡攀枝花泸州德阳绵阳广元遂宁内江乐山南充眉山宜宾广安达州雅安巴中资阳阿坝甘孜凉山",
    "贵州贵阳六盘水遵义安顺毕节铜仁黔西南东南",
    "云南昆明曲靖玉溪保山昭通丽江普洱临沧楚雄红河文山西双版纳大理德宏怒江迪庆",
    "西藏拉萨日喀则昌都林芝山南那曲阿里",
    "陕西西安铜川宝鸡咸阳渭南延安汉中榆林安康商洛",
    "甘肃兰州嘉峪关金昌白银天水武威张掖平凉酒泉庆阳定西陇南临夏甘南",
    "青海西宁海东海北黄南海南果洛玉树海西",
    "宁夏银川石嘴山吴忠固原中卫",
    "新疆乌鲁木齐克拉玛依吐鲁番哈密昌吉博尔塔拉巴音郭楞阿克苏克孜勒苏喀什和田伊犁塔城阿勒泰",
    # Major international cities & punctuation
    "东京大阪京都横滨札幌福冈冲绳首尔釜山济州新加坡曼谷清迈普吉吉隆坡槟城胡志明河内马尼拉雅加达巴厘岛伦敦曼彻斯特爱丁堡巴黎里昂马赛柏林慕尼黑法兰克福汉堡阿姆斯特丹布鲁塞尔苏黎世日内瓦维也纳罗马米兰威尼斯马德里巴塞罗那里斯本斯德哥尔摩奥斯陆哥本哈根赫尔辛基莫斯科纽约洛杉矶旧金山硅谷圣何塞西雅图芝加哥波士顿华盛顿奥斯汀休斯顿迈阿密多伦多温哥华蒙特利尔渥太华悉尼墨尔本布里斯班珀斯奥克兰迪拜多哈开罗约翰内斯堡圣保罗布宜诺斯艾利斯墨西哥城",
    "°℃℉—·、，。：；！？（）【】",
]

WQY_FONT_PATH = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
LIBERATION_BOLD_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
LIBERATION_MONO_PATH = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
FREE_MONO_BOLD_PATH = "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf"


def pack_bitmap_rows(img_1bit: Image.Image) -> list[int]:
    """Pack a monochrome image (0=white, 1/255=black) row-major MSB-first."""
    w, h = img_1bit.size
    row_bytes = (w + 7) // 8
    out: list[int] = []
    px = img_1bit.load()
    for y in range(h):
        for bx in range(row_bytes):
            val = 0
            for bit in range(8):
                x = bx * 8 + bit
                if x < w and px[x, y]:
                    val |= 1 << (7 - bit)
            out.append(val)
    return out


def render_glyph_centered(
    ch: str,
    font: ImageFont.FreeTypeFont,
    cell_w: int,
    cell_h: int,
    threshold: int = 128,
    y_bias: int = 0,
    use_1bit_hint: bool = False,
) -> Image.Image:
    """Render a single character cleanly into a cell_w x cell_h 1-bit image (255=ink, 0=bg)."""
    if ch == " ":
        return Image.new("L", (cell_w, cell_h), 0)

    if use_1bit_hint:
        # Render directly onto 1-bit canvas to activate embedded bitmap strikes (e.g. WQY Sharp)
        canvas_w, canvas_h = cell_w * 2, cell_h * 2
        tmp = Image.new("1", (canvas_w, canvas_h), 0)
        draw = ImageDraw.Draw(tmp)
        draw.text((cell_w // 2, cell_h // 2), ch, fill=1, font=font)
        bbox = tmp.getbbox()
        out = Image.new("L", (cell_w, cell_h), 0)
        if not bbox:
            return out
        crop = tmp.crop(bbox).convert("L")
        cw, ch_h = crop.size
        if cw > cell_w or ch_h > cell_h:
            crop = crop.resize((min(cw, cell_w), min(ch_h, cell_h)), Image.Resampling.NEAREST)
            cw, ch_h = crop.size
        ox = (cell_w - cw) // 2
        oy = (cell_h - ch_h) // 2 + y_bias
        oy = max(0, min(cell_h - ch_h, oy))
        out.paste(crop, (ox, oy))
        return out.point(lambda p: 255 if p > 0 else 0)

    # Anti-aliased render + crisp thresholding
    canvas_w, canvas_h = cell_w * 3, cell_h * 3
    tmp = Image.new("L", (canvas_w, canvas_h), 0)
    draw = ImageDraw.Draw(tmp)
    draw.text((cell_w, cell_h), ch, fill=255, font=font)
    bbox = tmp.getbbox()
    out = Image.new("L", (cell_w, cell_h), 0)
    if not bbox:
        return out

    # Preserve baseline alignment for ASCII/digits by computing metrics against reference
    crop = tmp.crop(bbox)
    cw, ch_h = crop.size
    if cw > cell_w or ch_h > cell_h:
        scale = min(cell_w / cw, cell_h / ch_h)
        crop = crop.resize((max(1, round(cw * scale)), max(1, round(ch_h * scale))), Image.Resampling.LANCZOS)
        cw, ch_h = crop.size
    ox = (cell_w - cw) // 2
    oy = (cell_h - ch_h) // 2 + y_bias
    oy = max(0, min(cell_h - ch_h, oy))
    out.paste(crop, (ox, oy))
    return out.point(lambda p: 255 if p >= threshold else 0)


def render_ascii_set(
    font_path: str,
    font_index: int,
    font_size: int,
    cell_w: int,
    cell_h: int,
    baseline_y: int,
    threshold: int = 128,
    use_1bit: bool = False,
) -> dict[int, Image.Image]:
    """Render printable ASCII 0x20..0x7E with consistent typographic baseline."""
    font = ImageFont.truetype(font_path, font_size, index=font_index)
    glyphs: dict[int, Image.Image] = {}
    for code in range(0x20, 0x7F):
        ch = chr(code)
        if ch == " ":
            glyphs[code] = Image.new("L", (cell_w, cell_h), 0)
            continue
        if ch == "W" and cell_w == 6 and cell_h == 12:
            # Crisp symmetric 5x8 pixel 'W' in 6x12 cell
            out = Image.new("L", (cell_w, cell_h), 0)
            rows = [
                "10001",
                "10001",
                "10001",
                "10101",
                "10101",
                "10101",
                "11011",
                "01010",
            ]
            for ry, rstr in enumerate(rows):
                for rx, bit in enumerate(rstr):
                    if bit == "1":
                        out.putpixel((rx, 2 + ry), 255)
            glyphs[code] = out
            continue
        if ch == "W" and cell_w == 8 and cell_h == 16:
            # Crisp symmetric 7x11 pixel 'W' in 8x16 cell
            out = Image.new("L", (cell_w, cell_h), 0)
            rows = [
                "1000001",
                "1000001",
                "1000001",
                "1001001",
                "1001001",
                "1001001",
                "1010101",
                "1010101",
                "1100011",
                "0100010",
                "0100010",
            ]
            for ry, rstr in enumerate(rows):
                for rx, bit in enumerate(rstr):
                    if bit == "1":
                        out.putpixel((rx, 2 + ry), 255)
            glyphs[code] = out
            continue
        mode = "1" if use_1bit else "L"
        tmp = Image.new(mode, (cell_w * 3, cell_h * 3), 0)
        draw = ImageDraw.Draw(tmp)
        # Draw at anchor 'ls' (left baseline) at x=cell_w, y=cell_h + baseline_y
        if use_1bit:
            draw.text((cell_w, cell_h + baseline_y), ch, fill=1, font=font, anchor="ls")
            tmp_l = tmp.convert("L")
        else:
            draw.text((cell_w, cell_h + baseline_y), ch, fill=255, font=font, anchor="ls")
            tmp_l = tmp.point(lambda p: 255 if p >= threshold else 0)

        bbox = tmp_l.getbbox()
        out = Image.new("L", (cell_w, cell_h), 0)
        if bbox:
            x0, y0, x1, y1 = bbox
            gw = x1 - x0
            # Keep 1px right margin where glyph fits; for naturally wide glyphs (M/W),
            # re-render at 1px smaller font size rather than lossy NEAREST squishing.
            max_w = max(1, cell_w - 1)
            if gw > max_w and font_size >= 11:
                smaller = ImageFont.truetype(font_path, font_size - 1, index=font_index)
                tmp2 = Image.new("L", (cell_w * 3, cell_h * 3), 0)
                d2 = ImageDraw.Draw(tmp2)
                d2.text((cell_w, cell_h + baseline_y), ch, fill=255, font=smaller, anchor="ls")
                tmp_l = tmp2.point(lambda p: 255 if p >= 115 else 0)
                bbox = tmp_l.getbbox()
                if bbox:
                    x0, y0, x1, y1 = bbox
                    gw = x1 - x0

            dst_x0 = max(0, (cell_w - gw) // 2) if gw >= cell_w else max(0, (max_w - gw) // 2)
            for y in range(y0, y1):
                dy = y - cell_h
                if 0 <= dy < cell_h:
                    for x in range(x0, x1):
                        dx = dst_x0 + (x - x0)
                        if 0 <= dx < cell_w and tmp_l.getpixel((x, y)):
                            out.putpixel((dx, dy), 255)
        glyphs[code] = out
    return glyphs


def render_large_temp_glyphs() -> tuple[int, list[tuple[int, int, Image.Image]]]:
    """
    Generate crisp bold 44px-tall temperature glyphs matching Daybreak-296 Phase 1 aesthetic:
    characters: '0'..'9', '-', '+', '.', '°', 'C', 'F', '%', ' '
    """
    cell_h = 44
    font = ImageFont.truetype(LIBERATION_BOLD_PATH, 48)
    chars = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "-", "+", ".", "°", "C", "F", "%", " "]
    baseline_y = 39
    result: list[tuple[int, int, Image.Image]] = []

    for ch in chars:
        cp = ord(ch)
        if ch == " ":
            w = 10
            result.append((cp, w, Image.new("L", (w, cell_h), 0)))
            continue
        if ch == "°":
            # Hand-crafted crisp hollow degree circle (14x44) at top
            w = 14
            img = Image.new("L", (w, cell_h), 0)
            draw = ImageDraw.Draw(img)
            draw.ellipse((1, 3, 12, 14), fill=255)
            draw.ellipse((4, 6, 9, 11), fill=0)
            result.append((cp, w, img))
            continue
        if ch == "-":
            w = 16
            img = Image.new("L", (w, cell_h), 0)
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle((1, 20, 14, 26), radius=2, fill=255)
            result.append((cp, w, img))
            continue

        tmp = Image.new("L", (80, 80), 0)
        draw = ImageDraw.Draw(tmp)
        draw.text((20, 16 + baseline_y), ch, fill=255, font=font, anchor="ls")
        bw = tmp.point(lambda p: 255 if p >= 122 else 0)
        bbox = bw.getbbox()
        if not bbox:
            result.append((cp, 12, Image.new("L", (12, cell_h), 0)))
            continue
        x0, y0, x1, y1 = bbox
        gw = x1 - x0
        pad_x = 1
        target_w = gw + pad_x * 2
        if ch in "0123456789":
            target_w = max(25, target_w)
        out = Image.new("L", (target_w, cell_h), 0)
        dst_x0 = (target_w - gw) // 2
        for y in range(y0, y1):
            dy = y - 16
            if 0 <= dy < cell_h:
                for x in range(x0, x1):
                    dx = dst_x0 + (x - x0)
                    if 0 <= dx < target_w and bw.getpixel((x, y)):
                        out.putpixel((dx, dy), 255)
        result.append((cp, target_w, out))

    result.sort(key=lambda item: item[0])
    return cell_h, result


def render_cn_glyphs(chars: Sequence[str], size: int) -> list[tuple[int, Image.Image]]:
    """Render Simplified Chinese pixel glyphs at 12x12 or 16x16 using WenQuanYi Zen Hei Sharp."""
    # Index 2 is 'WenQuanYi Zen Hei Sharp' which contains embedded 12px and 16px hand-tuned bitmaps!
    font = ImageFont.truetype(WQY_FONT_PATH, size, index=2)
    out: list[tuple[int, Image.Image]] = []
    for ch in chars:
        cp = ord(ch)
        if ch == "°":
            # Hand-crafted crisp superscript degree ring at top-left so "22°" looks typographically balanced
            img = Image.new("L", (size, size), 0)
            d = ImageDraw.Draw(img)
            if size <= 12:
                d.rectangle((1, 1, 4, 4), outline=255, width=1)
                img.putpixel((1, 1), 0)
                img.putpixel((4, 1), 0)
                img.putpixel((1, 4), 0)
                img.putpixel((4, 4), 0)
                img.putpixel((2, 1), 255)
                img.putpixel((3, 1), 255)
                img.putpixel((1, 2), 255)
                img.putpixel((4, 2), 255)
                img.putpixel((1, 3), 255)
                img.putpixel((4, 3), 255)
                img.putpixel((2, 4), 255)
                img.putpixel((3, 4), 255)
            else:
                d.ellipse((1, 1, 6, 6), outline=255, width=1)
            out.append((cp, img))
            continue
        img = render_glyph_centered(ch, font, size, size, use_1bit_hint=True)
        out.append((cp, img))
    out.sort(key=lambda item: item[0])
    return out


def format_hex_bytes(data: Sequence[int], indent: str = "  ", per_line: int = 16) -> str:
    lines: list[str] = []
    for i in range(0, len(data), per_line):
        chunk = data[i : i + per_line]
        lines.append(indent + ", ".join(f"0x{b:02X}" for b in chunk) + ",")
    return "\n".join(lines)


def write_ascii_header(path: Path, name: str, cell_w: int, cell_h: int, glyphs: dict[int, Image.Image]) -> int:
    row_bytes = (cell_w + 7) // 8
    bytes_per_glyph = row_bytes * cell_h
    all_bytes: list[int] = []
    for code in range(0x20, 0x7F):
        all_bytes.extend(pack_bitmap_rows(glyphs[code]))

    guard = f"DAYBREAK_{name.upper()}_H"
    content = f"""#ifndef {guard}
#define {guard}

#include <stdint.h>
#ifdef ARDUINO
#include <pgmspace.h>
#else
#ifndef PROGMEM
#define PROGMEM
#endif
#endif

// Auto-generated by fonts/generator/generate_fonts.py (MIT License)
// Fixed-width ASCII bitmap font (0x20..0x7E), {cell_w}x{cell_h} px, {bytes_per_glyph} B/glyph
static const uint8_t {name}_WIDTH = {cell_w};
static const uint8_t {name}_HEIGHT = {cell_h};
static const uint8_t {name}_FIRST = 0x20;
static const uint8_t {name}_LAST = 0x7E;
static const uint8_t {name}_STRIDE = {bytes_per_glyph};

static const uint8_t {name}_DATA[{len(all_bytes)}] PROGMEM = {{
{format_hex_bytes(all_bytes)}
}};

#endif // {guard}
"""
    path.write_text(content, encoding="utf-8")
    return len(all_bytes)


def write_large_temp_header(path: Path, cell_h: int, glyphs: list[tuple[int, int, Image.Image]]) -> int:
    bitmap_pool: list[int] = []
    meta_lines: list[str] = []
    for cp, w, img in glyphs:
        offset = len(bitmap_pool)
        packed = pack_bitmap_rows(img)
        bitmap_pool.extend(packed)
        ch_label = chr(cp) if cp != ord("\\") else "bslash"
        meta_lines.append(f"  {{ 0x{cp:04X}u, {w:2d}u, {offset:4d}u }}, // '{ch_label}'")

    content = f"""#ifndef DAYBREAK_FONT_TEMP_LARGE_H
#define DAYBREAK_FONT_TEMP_LARGE_H

#include <stdint.h>
#ifdef ARDUINO
#include <pgmspace.h>
#else
#ifndef PROGMEM
#define PROGMEM
#endif
#endif

// Auto-generated by fonts/generator/generate_fonts.py (MIT License)
// Large bold proportional temperature font, height = {cell_h} px
struct LargeGlyphMeta {{
  uint16_t codepoint;
  uint8_t width;
  uint16_t offset;
}};

static const uint8_t FONT_TEMP_LARGE_HEIGHT = {cell_h};
static const uint16_t FONT_TEMP_LARGE_COUNT = {len(glyphs)};

static const LargeGlyphMeta FONT_TEMP_LARGE_META[{len(glyphs)}] PROGMEM = {{
{chr(10).join(meta_lines)}
}};

static const uint8_t FONT_TEMP_LARGE_BITMAPS[{len(bitmap_pool)}] PROGMEM = {{
{format_hex_bytes(bitmap_pool)}
}};

#endif // DAYBREAK_FONT_TEMP_LARGE_H
"""
    path.write_text(content, encoding="utf-8")
    return len(bitmap_pool) + len(glyphs) * 6


def write_cn_header(path: Path, name: str, size: int, glyphs: list[tuple[int, Image.Image]]) -> int:
    row_bytes = (size + 7) // 8
    stride = row_bytes * size
    codepoints = [cp for cp, _ in glyphs]
    bitmaps: list[int] = []
    for _, img in glyphs:
        bitmaps.extend(pack_bitmap_rows(img))

    cp_lines: list[str] = []
    for i in range(0, len(codepoints), 12):
        chunk = codepoints[i : i + 12]
        cp_lines.append("  " + ", ".join(f"0x{cp:04X}u" for cp in chunk) + ",")

    guard = f"DAYBREAK_{name.upper()}_H"
    content = f"""#ifndef {guard}
#define {guard}

#include <stdint.h>
#ifdef ARDUINO
#include <pgmspace.h>
#else
#ifndef PROGMEM
#define PROGMEM
#endif
#endif

// Auto-generated by fonts/generator/generate_fonts.py (MIT License)
// Sorted Unicode {size}x{size} Chinese pixel font ({len(glyphs)} glyphs, {stride} B/glyph)
static const uint8_t {name}_SIZE = {size};
static const uint8_t {name}_STRIDE = {stride};
static const uint16_t {name}_COUNT = {len(glyphs)};

static const uint16_t {name}_CODEPOINTS[{len(codepoints)}] PROGMEM = {{
{chr(10).join(cp_lines)}
}};

static const uint8_t {name}_BITMAPS[{len(bitmaps)}] PROGMEM = {{
{format_hex_bytes(bitmaps)}
}};

#endif // {guard}
"""
    path.write_text(content, encoding="utf-8")
    return len(bitmaps) + len(codepoints) * 2


def build_preview_sheet(
    out_path: Path,
    ascii6: dict[int, Image.Image],
    ascii8: dict[int, Image.Image],
    temp_h: int,
    temp_glyphs: list[tuple[int, int, Image.Image]],
    cn12: list[tuple[int, Image.Image]],
    cn16: list[tuple[int, Image.Image]],
) -> None:
    """Create a 2x-scaled crisp visual inspection PNG covering all generated fonts."""
    W, H = 760, 520
    sheet = Image.new("RGB", (W, H), (248, 247, 242))
    draw = ImageDraw.Draw(sheet)

    def paste_1bit(im: Image.Image, x: int, y: int, color=(20, 20, 20), scale: int = 1):
        px = im.load()
        iw, ih = im.size
        for py in range(ih):
            for px_i in range(iw):
                if px[px_i, py]:
                    if scale == 1:
                        sheet.putpixel((x + px_i, y + py), color)
                    else:
                        draw.rectangle(
                            (x + px_i * scale, y + py * scale, x + (px_i + 1) * scale - 1, y + (py + 1) * scale - 1),
                            fill=color,
                        )

    def draw_label(text: str, x: int, y: int):
        draw.text((x, y), text, fill=(180, 40, 35))

    # Section 1: Large temperature digits
    draw_label("1. Large Temperature Font (44px tall, 1x scale)", 16, 10)
    cx = 16
    for cp, w, img in temp_glyphs:
        col = (200, 30, 30) if chr(cp) in ("°", "-") else (18, 18, 18)
        paste_1bit(img, cx, 32, color=col, scale=1)
        cx += w + 4

    # Section 2: ASCII 8x16 (2x scale)
    draw_label("2. ASCII 8x16 Pixel Font (shown at 2x scale)", 16, 92)
    sample_a8 = "Daybreak-296 ESP32-C3 12/31 08:30 192.168.4.1 85%"
    cx = 16
    for ch in sample_a8:
        paste_1bit(ascii8[ord(ch)], cx, 112, scale=2)
        cx += 15

    # Section 3: ASCII 6x12 (2x scale)
    draw_label("3. ASCII 6x12 Compact Pixel Font (shown at 2x scale)", 16, 156)
    sample_a6 = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz !@#%&()-/:."
    cx = 16
    for ch in sample_a6[:60]:
        paste_1bit(ascii6[ord(ch)], cx, 176, scale=2)
        cx += 12

    # Section 4: Chinese 16x16 (2x scale)
    draw_label(f"4. Chinese 16x16 Pixel Font ({len(cn16)} glyphs, WQY Sharp, shown at 2x scale)", 16, 212)
    cn16_map = {cp: im for cp, im in cn16}
    lines16 = [
        "北京上海广州深圳杭州成都重庆西安南京苏州",
        "晴多云阴小雨大雨雷阵雨雪雾霾大风体感湿度",
        "晨光电子墨水屏电量过低请插入充电进入配网",
    ]
    for li, line in enumerate(lines16):
        cx = 16
        for ch in line:
            if ord(ch) in cn16_map:
                paste_1bit(cn16_map[ord(ch)], cx, 232 + li * 38, scale=2)
            cx += 36

    # Section 5: Chinese 12x12 (2x scale)
    draw_label(f"5. Chinese 12x12 Compact Pixel Font ({len(cn12)} glyphs, WQY Sharp, shown at 2x scale)", 16, 360)
    cn12_map = {cp: im for cp, im in cn12}
    lines12 = [
        "周一二三四五六日今明后天更新同步离线省电模式演示对位测试",
        "武汉长沙郑州东莞青岛沈阳宁波昆明合肥佛山厦门福州济南大连",
        "哈尔滨长春无锡常州南通温州珠海惠州泉州南宁海口三亚贵阳拉萨",
    ]
    for li, line in enumerate(lines12):
        cx = 16
        for ch in line:
            if ord(ch) in cn12_map:
                paste_1bit(cn12_map[ord(ch)], cx, 382 + li * 32, scale=2)
            cx += 26

    sheet.save(out_path)


def collect_cn_chars(extra_chars: str = "") -> list[str]:
    seen = set()
    chars: list[str] = []
    for chunk in BUILTIN_CN_GROUPS + [extra_chars]:
        for ch in chunk:
            if ord(ch) > 0x7F and ch not in seen and not ch.isspace():
                seen.add(ch)
                chars.append(ch)
    chars.sort(key=ord)
    return chars


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Daybreak-296 C pixel font headers.")
    parser.add_argument("--extra-chars", default="", help="Additional Chinese/Unicode characters to include.")
    parser.add_argument("--no-sync-firmware", action="store_true", help="Do not copy headers into firmware/include/assets/.")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    fonts_root = script_dir.parent
    repo_root = fonts_root.parent
    bitmap_dir = fonts_root / "bitmap"
    preview_dir = fonts_root / "preview"
    fw_assets_dir = repo_root / "firmware" / "include" / "assets"

    bitmap_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    # 1. ASCII 6x12 (WenQuanYi Zen Hei Mono / Sharp @ 12px gives super crisp 6x12 pixel ASCII!)
    ascii6 = render_ascii_set(WQY_FONT_PATH, 2, 12, 6, 12, baseline_y=10, use_1bit=True)
    # 2. ASCII 8x16 (WenQuanYi Zen Hei Sharp @ 16px gives sharp 8x16 pixel ASCII!)
    ascii8 = render_ascii_set(WQY_FONT_PATH, 2, 16, 8, 16, baseline_y=13, use_1bit=True)
    # 3. Large temperature glyphs
    temp_h, temp_glyphs = render_large_temp_glyphs()
    # 4. Chinese 12x12 & 16x16
    cn_chars = collect_cn_chars(args.extra_chars)
    cn12 = render_cn_glyphs(cn_chars, 12)
    cn16 = render_cn_glyphs(cn_chars, 16)

    sz_a6 = write_ascii_header(bitmap_dir / "font_ascii_6x12.h", "FONT_ASCII_6X12", 6, 12, ascii6)
    sz_a8 = write_ascii_header(bitmap_dir / "font_ascii_8x16.h", "FONT_ASCII_8X16", 8, 16, ascii8)
    sz_tmp = write_large_temp_header(bitmap_dir / "font_temp_large.h", temp_h, temp_glyphs)
    sz_c12 = write_cn_header(bitmap_dir / "font_cn_12.h", "FONT_CN_12", 12, cn12)
    sz_c16 = write_cn_header(bitmap_dir / "font_cn_16.h", "FONT_CN_16", 16, cn16)

    manifest = {
        "generator": "fonts/generator/generate_fonts.py",
        "source_fonts": {
            "cjk_and_ascii": "WenQuanYi Zen Hei Sharp (embedded 12px/16px bitmap strikes)",
            "large_temp": "Liberation Sans Bold + custom degree/minus",
        },
        "fonts": {
            "font_ascii_6x12.h": {"size": "6x12", "glyphs": len(ascii6), "bytes": sz_a6},
            "font_ascii_8x16.h": {"size": "8x16", "glyphs": len(ascii8), "bytes": sz_a8},
            "font_temp_large.h": {"size": f"varx{temp_h}", "glyphs": len(temp_glyphs), "bytes": sz_tmp},
            "font_cn_12.h": {"size": "12x12", "glyphs": len(cn12), "bytes": sz_c12},
            "font_cn_16.h": {"size": "16x16", "glyphs": len(cn16), "bytes": sz_c16},
        },
        "total_flash_bytes": sz_a6 + sz_a8 + sz_tmp + sz_c12 + sz_c16,
        "cn_char_count": len(cn_chars),
        "cn_chars": "".join(cn_chars),
    }
    (bitmap_dir / "font_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    build_preview_sheet(preview_dir / "fonts_preview.png", ascii6, ascii8, temp_h, temp_glyphs, cn12, cn16)

    if not args.no_sync_firmware:
        fw_assets_dir.mkdir(parents=True, exist_ok=True)
        for fname in [
            "font_ascii_6x12.h",
            "font_ascii_8x16.h",
            "font_temp_large.h",
            "font_cn_12.h",
            "font_cn_16.h",
        ]:
            (fw_assets_dir / fname).write_text((bitmap_dir / fname).read_text(encoding="utf-8"), encoding="utf-8")

    print(
        f"Generated fonts OK: {len(cn_chars)} CN glyphs, "
        f"total PROGMEM = {manifest['total_flash_bytes']} bytes ({manifest['total_flash_bytes'] / 1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
