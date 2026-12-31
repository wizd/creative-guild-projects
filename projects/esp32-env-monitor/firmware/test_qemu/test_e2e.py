"""API, MQTT and OTA tests against the real firmware in QEMU. They run in file order and share one device."""
import gzip
import json
import os
import pathlib
import re
import subprocess
import time

import pytest

MOSQ = os.environ.get("MOSQUITTO", "mosquitto")
SUB = os.environ.get("MOSQUITTO_SUB", "mosquitto_sub")
MQTT_PORT = 18883


def test_now_and_two_second_cycle(dev):
    n = dev.get("/api/v1/now")
    assert set(n) >= {"temperature", "humidity", "pressure", "pm25", "illuminance", "aqi", "pm1", "pm10", "aqi_level"}
    assert n["sensors"] == {"bme280": True, "bh1750": True, "pms5003": True} and n["mqtt"] is None
    seen = set()
    end = time.time() + 12
    while time.time() < end:
        n = dev.get("/api/v1/now")
        seen.add((n["temperature"], n["humidity"], n["illuminance"]))
        time.sleep(0.4)
    assert 5 <= len(seen) <= 8, seen  # 12 s at one sample every 2 s


def test_history_is_24h(dev):
    h = dev.get("/api/v1/history")
    assert h["step"] * h["count"] == 86400 and 0 <= h["age"] <= h["step"] + 5
    for k in ("temperature", "humidity", "pressure", "pm25", "illuminance", "aqi"):
        assert len(h[k]) == 720 and all(v is not None for v in h[k])


def test_static_assets(dev):
    web = pathlib.Path(__file__).parents[2] / "web"
    for path, name in (("/", "index.html"), ("/app.js", "app.js"), ("/style.css", "style.css")):
        s, h, b = dev.req("GET", path)
        assert s == 200 and h["Content-Encoding"] == "gzip" and gzip.decompress(b) == (web / name).read_bytes()


def test_writes_need_the_admin_code(dev):
    for m, p in (("GET", "/api/v1/config"), ("POST", "/api/v1/config"), ("POST", "/api/v1/ota"), ("POST", "/api/v1/restart")):
        assert dev.req(m, p, b"" if m == "POST" else None)[0] == 401
    assert dev.req("GET", "/api/v1/config", code="WRONGXXX")[0] == 401
    assert dev.req("GET", "/api/v1/config", code=dev.code)[0] == 200


@pytest.mark.parametrize("body", [
    "", "nonsense", "[]", '{"hostname":"Bad Host"}', '{"mqtt_uri":"http://x"}', '{"mqtt_interval":1}', '{"mqtt_interval":2.5}',
    '{"mqtt_interval":"30"}', '{"wifi_pass":"short"}', '{"mqtt_topic":"a/#"}', '{"wifi_ssid":"' + "x" * 33 + '"}', "x" * 3000,
])
def test_bad_config_is_refused(dev, body):
    before = dev.get("/api/v1/config", code=dev.code)
    s, _, b = dev.req("POST", "/api/v1/config", body, dev.code)
    assert s in (400, 413) and "error" in json.loads(b)
    assert dev.get("/api/v1/config", code=dev.code) == before


def test_mqtt_home_assistant_and_influx(dev, tmp_path):
    pw = tmp_path / "passwd"
    pw.write_text("envmon:sensor-pass\n")
    subprocess.run([str(pathlib.Path(MOSQ).with_name("mosquitto_passwd")) if "/" in MOSQ else "mosquitto_passwd", "-U", str(pw)], check=True)
    conf = tmp_path / "m.conf"
    conf.write_text(f"listener {MQTT_PORT} 127.0.0.1\nallow_anonymous false\npassword_file {pw}\nuser {os.environ.get('USER', 'nobody')}\n")
    broker = subprocess.Popen([MOSQ, "-c", str(conf)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    log = open(tmp_path / "sub.txt", "w+")
    sub = subprocess.Popen([SUB, "-h", "127.0.0.1", "-p", str(MQTT_PORT), "-u", "envmon", "-P", "sensor-pass", "-t", "#", "-v"], stdout=log)
    try:
        dev.configure(mqtt_uri=f"mqtt://10.0.2.2:{MQTT_PORT}", mqtt_user="envmon", mqtt_pass="sensor-pass", mqtt_interval=2, influx=1)
        cfg = dev.get("/api/v1/config", code=dev.code)
        assert cfg["mqtt_pass_set"] is True and "sensor-pass" not in json.dumps(cfg)
        base = cfg["mqtt_topic"]
        end = time.time() + 40
        while time.time() < end and (tmp_path / "sub.txt").read_text().count("/influx ") < 3:
            time.sleep(1)
        msgs = [ln.split(" ", 1) for ln in (tmp_path / "sub.txt").read_text().splitlines()]
        state = [json.loads(m) for t, m in msgs if t == f"{base}/state"]
        assert len(state) >= 3 and state[-1]["temperature"] is not None and "uptime" in state[-1]
        assert [m for t, m in msgs if t == f"{base}/status"][-1] == "online"
        disc = {t: json.loads(m) for t, m in msgs if t.startswith("homeassistant/sensor/")}
        assert len(disc) == 8
        for d in disc.values():
            field = re.fullmatch(r"\{\{ value_json\.(\w+) \}\}", d["value_template"])[1]
            assert field in state[-1] and d["state_topic"] == f"{base}/state" and d["availability_topic"] == f"{base}/status"
        line = [m for t, m in msgs if t == f"{base}/influx"][-1]
        assert re.fullmatch(r"environment,device=envmon-[0-9a-f]{6} (\w+=-?[\d.]+,)*\w+=-?[\d.]+", line)
        assert dev.get("/api/v1/now")["mqtt"] is True
        dev.power_off()  # last will after 1.5 x keepalive; QEMU closes the socket, so it is immediate
        time.sleep(3)
        assert (tmp_path / "sub.txt").read_text().splitlines()[-1] == f"{base}/status offline"
        dev.power_on()   # settings survive a power cycle
        assert dev.get("/api/v1/config", code=dev.code)["mqtt_interval"] == 2
    finally:
        sub.kill()
        broker.kill()
    dev.configure(mqtt_uri="", influx=0, aqi_us=1)
    assert dev.get("/api/v1/now")["aqi_standard"] == "US EPA 2024"
    dev.configure(aqi_us=0)


def partition(dev):
    return dev.get("/api/v1/info")["partition"]


def test_ota_refuses_bad_images(dev, image):
    old = partition(dev)
    assert dev.ota(b"\0" * 100_000)[0] == 422
    foreign = image.replace(b"envmon\0\0", b"other!\0\0", 1)
    s, b = dev.ota(foreign)
    assert s == 422 and "another project" in b["error"]
    broken = bytearray(image)
    broken[len(image) // 2] ^= 0xFF
    s, b = dev.ota(bytes(broken))
    assert s == 422 and "checksum" in b["error"]
    assert dev.ota(b"\xe9" * (0x300000 + 1))[0] == 413
    assert partition(dev) == old


def test_ota_rolls_back_unconfirmed_firmware(dev, image):
    old, n = partition(dev), dev.boots()
    assert dev.ota(image)[0] == 200
    new = dev.wait_up(n)["partition"]
    assert new != old
    assert "firmware confirmed" not in dev.serial().rpartition("probation")[2]
    dev.power_off()  # power fails during probation
    dev.power_on()
    assert partition(dev) == old


def test_ota_succeeds_and_sticks(dev, image):
    old, n = partition(dev), dev.boots()
    assert dev.ota(image)[0] == 200
    new = dev.wait_up(n)["partition"]
    assert new != old
    end = time.time() + 60
    while "firmware confirmed" not in dev.serial().rpartition("probation")[2] and time.time() < end:
        time.sleep(1)
    dev.power_off()
    dev.power_on()
    assert partition(dev) == new


def test_code_lockout(dev):
    codes = [dev.req("GET", "/api/v1/config", code="WRONGXXX")[0] for _ in range(6)]
    assert codes == [401] * 5 + [429]
    assert dev.req("GET", "/api/v1/config", code=dev.code)[0] == 429
    time.sleep(62)
    assert dev.req("GET", "/api/v1/config", code=dev.code)[0] == 200


def test_no_crash_or_leak(dev):
    before = dev.get("/api/v1/info")["heap_free"]
    for _ in range(60):
        dev.get("/api/v1/history")
        dev.get("/api/v1/now")
    time.sleep(3)
    after = dev.get("/api/v1/info")["heap_free"]
    assert before - after < 8000, (before, after)
    for bad in ("Guru Meditation", "abort()", "Stack canary", "Task watchdog"):
        assert bad not in dev.serial()
