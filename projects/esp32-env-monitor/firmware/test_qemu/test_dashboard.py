"""Browser tests: the embedded dashboard served by the real firmware in QEMU (Playwright + Chromium)."""
import os
import pathlib
import re

import pytest
from conftest import BUILD, PORT
from playwright.sync_api import expect, sync_playwright

URL = f"http://127.0.0.1:{PORT}/"
SHOTS = pathlib.Path(os.environ.get("SHOTS", BUILD / "screenshots"))


@pytest.fixture(scope="module")
def browser(dev):
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"), args=["--no-sandbox", "--disable-dev-shm-usage"])
        yield b
        b.close()


@pytest.fixture
def open_page(browser):
    made = []

    def make(w=1280, h=900, **kw):
        page = browser.new_context(viewport={"width": w, "height": h}, locale="zh-CN", **kw).new_page()
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" else None)
        made.append(page)
        page.goto(URL)
        return page

    yield make
    for p in made:
        p.context.close()


def ready(page):
    expect(page.locator(".series")).to_have_count(6, timeout=20000)
    expect(page.locator("#card-temperature .value")).to_contain_text(re.compile(r"\d"))


@pytest.mark.parametrize("name,kw", [
    ("desktop-light", {}), ("desktop-dark", {"color_scheme": "dark"}), ("mobile", {"w": 390, "h": 844, "device_scale_factor": 2}),
])
def test_layout(open_page, name, kw):
    page = open_page(**kw)
    ready(page)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("#sim")).to_be_visible()
    page.screenshot(path=SHOTS / f"dashboard-{name}.png", full_page=True)
    assert page.errors == []


def test_hover_keyboard_ranges_and_table(open_page):
    page = open_page()
    ready(page)
    box = page.locator("#card-pm25 .plot").bounding_box()
    page.mouse.move(box["x"] + box["width"] * 0.55, box["y"] + 60)
    expect(page.locator(".tip:visible")).to_have_count(6)  # one crosshair across all charts
    expect(page.locator("#card-pm25 .tip")).to_have_text(re.compile(r"\d+ μg/m³\d\d:\d\d"))
    page.screenshot(path=SHOTS / "dashboard-hover.png")
    page.mouse.move(5, 5)
    expect(page.locator(".tip:visible")).to_have_count(0)
    page.locator("#card-aqi .plot").focus()
    page.keyboard.press("Home")
    first = page.locator("#card-aqi .tip").inner_text()
    page.keyboard.press("End")
    assert page.locator("#card-aqi .tip").inner_text() != first
    page.get_by_role("button", name="1 小时", exact=True).click()
    expect(page.locator("#card-humidity .sub")).to_contain_text("近 1 小时")
    page.get_by_role("button", name="数据表").click()
    assert 29 <= page.locator("#table tbody tr").count() <= 30
    assert page.errors == []


def test_gaps_missing_sensor_and_empty_history(open_page, dev):
    h = dev.get("/api/v1/history")
    n = dev.get("/api/v1/now")
    h["pm25"][200:400] = [None] * 200
    for k in ("temperature", "humidity", "pressure"):
        h[k] = [None] * 720
        n[k] = None
    n["sensors"]["bme280"] = False
    n["uptime"] = 500
    page = open_page()
    page.route("**/api/v1/history", lambda r: r.fulfill(json=h))
    page.route("**/api/v1/now", lambda r: r.fulfill(json=n))
    page.reload()
    expect(page.locator("#card-temperature .value")).to_contain_text("--")
    expect(page.locator("#conn")).to_contain_text("无数据：BME280")
    expect(page.locator("#card-temperature .plot")).to_contain_text("这段时间没有数据")
    assert page.locator("#card-pm25 .series").get_attribute("d").count("M") == 2  # the gap is not bridged
    page.screenshot(path=SHOTS / "dashboard-missing-sensor.png")
    empty = {"step": 120, "count": 0, "age": 0, **{k: [] for k in ("temperature", "humidity", "pressure", "pm25", "illuminance", "aqi")}}
    page.route("**/api/v1/history", lambda r: r.fulfill(json=empty))
    page.reload()
    expect(page.locator(".plot text")).to_have_count(6)
    expect(page.locator("#card-aqi .plot")).to_contain_text("首个 2 分钟数据点")
    page.route("**/api/v1/now", lambda r: r.abort())
    expect(page.locator("#conn")).to_have_text("连接中断，正在重试…", timeout=8000)


def test_settings_and_ota(open_page, dev):
    page = open_page()
    page.get_by_role("button", name="设置").click()
    page.locator("#code").fill("WRONGXXX")
    page.get_by_role("button", name="解锁").click()
    expect(page.locator("#msg")).to_have_text("管理码不正确")
    page.locator("#code").fill(dev.code.lower())
    page.get_by_role("button", name="解锁").click()
    expect(page.locator("#config")).to_be_visible()
    page.screenshot(path=SHOTS / "settings.png")
    page.locator("[name=mqtt_uri]").fill("http://wrong")
    page.get_by_role("button", name="保存并重启").click()
    expect(page.locator("#msg")).to_contain_text("mqtt_uri")
    page.locator("[name=mqtt_uri]").fill("")
    page.locator("[name=temp_offset]").fill("-1.5")
    page.locator("[name=pm_period]").fill("5")
    n = dev.boots()
    page.get_by_role("button", name="保存并重启").click()
    expect(page.locator("#msg")).to_contain_text("正在重启")
    dev.wait_up(n)
    cfg = dev.get("/api/v1/config", code=dev.code)
    assert cfg["temp_offset"] == -15 and cfg["pm_period"] == 5

    before = dev.get("/api/v1/info")["partition"]
    page.locator("#ota input").set_input_files(BUILD / "partition_table" / "partition-table.bin")
    page.get_by_role("button", name="上传并更新").click()
    expect(page.locator("#msg")).to_contain_text("操作失败", timeout=30000)
    page.locator("#ota input").set_input_files(BUILD / "envmon.bin")
    page.get_by_role("button", name="上传并更新").click()
    expect(page.locator("#msg")).to_contain_text("更新完成", timeout=150000)
    assert dev.get("/api/v1/info")["partition"] != before
    # Chromium logs the expected 4xx responses; script errors are not allowed
    assert [e for e in page.errors if "Failed to load resource" not in e and "ERR_" not in e] == []
