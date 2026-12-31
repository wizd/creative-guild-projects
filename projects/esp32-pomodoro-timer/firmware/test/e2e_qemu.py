"""End-to-end test: boots the real firmware image in Espressif's QEMU and drives its HTTP API.

    idf.py -B build-qemu -D SDKCONFIG=build-qemu/sdkconfig \
           -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.qemu" build
    python3 test/e2e_qemu.py build-qemu

QEMU=<command> overrides the emulator. The QEMU build runs one "minute" in 0.4 s and sleeps
after 20 idle seconds. The emulator has no Wi-Fi, I2C, RMT, LEDC or ADC: those need real hardware.
"""
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8080"
MINUTE = 0.4


def request(path, data=None, headers=None):
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    req = urllib.request.Request(BASE + path, data=body, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def state():
    return json.loads(request("/api/state")[1])


def post(path, data=b""):
    status, body = request(path, data, {"X-Pomodoro": "1"})
    return status, json.loads(body) if body[:1] == b"{" else body


def act(what):
    assert post("/api/action?do=" + what) == (200, {"ok": True})
    time.sleep(0.15)  # the snapshot refreshes every 100 ms
    return state()


def wait_for(check, timeout, what):
    end = time.time() + timeout
    while time.time() < end:
        try:
            result = check()
            if result:
                return result
        except OSError:
            pass
        time.sleep(0.05)
    raise AssertionError("timeout: " + what)


def step(name):
    print("ok  ", name, flush=True)


def main(build):
    build = Path(build).resolve()
    work = Path(tempfile.mkdtemp())
    flash, log = work / "flash.bin", work / "serial.log"
    image = bytearray(b"\xff" * (4 << 20))
    for offset, name in json.loads((build / "flasher_args.json").read_text())["flash_files"].items():
        blob = (build / name).read_bytes()
        image[int(offset, 0):int(offset, 0) + len(blob)] = blob
    flash.write_bytes(image)
    qemu = subprocess.Popen(shlex.split(os.environ.get("QEMU", "qemu-system-riscv32")) + [
        "-M", "esp32c3", "-display", "none", "-monitor", "none", "-serial", f"file:{log}",
        "-drive", f"file={flash},if=mtd,format=raw", "-nic", "user,model=open_eth,hostfwd=tcp:127.0.0.1:8080-:80"])
    serial = lambda: log.read_text(errors="replace")
    try:
        s = wait_for(state, 60, "boot")
        assert (s["phase"], s["run"], s["round"], s["rounds"]) == ("work", "ready", 1, 4), s
        assert s["remaining_ms"] == 25 * MINUTE * 1000
        step("boots with defaults 25/5/15, 4 rounds")

        status, page = request("/")
        assert status == 200 and b"</html>" in page
        assert request("/nope")[0] == 404
        assert request("/api/action?do=press", b"")[0] == 403 and state()["run"] == "ready"
        assert request("/api/config", {"work": 1})[0] == 403
        assert post("/api/action?do=explode")[0] == 400
        assert post("/api/config", b"x" * 2000)[0] == 413
        step("page served; cross-site, unknown and oversized requests refused")

        info_page = request("/api/screen")[1]
        assert len(info_page) == 1024 and any(info_page)
        assert act("right")["remaining_ms"] == 26 * 400 and act("left")["remaining_ms"] == 25 * 400
        assert act("press")["run"] == "running"
        a, _ = state(), time.sleep(1)
        assert 800 < a["remaining_ms"] - state()["remaining_ms"] < 1400
        s = act("press")
        time.sleep(0.5)
        assert s["run"] == "paused" and state()["remaining_ms"] == s["remaining_ms"]
        assert request("/api/screen")[1] != info_page  # the first-start hint makes way for the clock
        step("knob adjusts, press starts and pauses, countdown keeps real time")

        before = json.loads(request("/api/config")[1])
        for bad, field in (({"work": 0}, "work"), ({"rounds": 9}, "rounds"), ({"password": "123"}, "password")):
            assert post("/api/config", bad) == (400, {"ok": False, "field": field})
        assert json.loads(request("/api/config")[1]) == before
        new = {"work": 3, "short": 1, "long": 2, "rounds": 2, "auto_start": 1, "brightness": 10, "volume": 30}
        assert post("/api/config", new) == (200, {"ok": True, "restart": False})
        time.sleep(0.2)
        config = json.loads(request("/api/config")[1])
        assert all(config[k] == v for k, v in new.items()), config
        step("invalid settings rejected, valid ones applied without restart")

        act("switch"), act("switch"), act("switch")  # a paused phase keeps its length, a fresh one gets the new plan
        assert state()["phase"] == "work" and state()["remaining_ms"] == 3 * 400
        seen = []
        act("press")
        end = time.time() + 6
        while time.time() < end and len(seen) < 6:
            s = state()
            if not seen or seen[-1] != (s["phase"], s["round"]):
                seen.append((s["phase"], s["round"]))
            time.sleep(0.03)
        assert seen == [("work", 1), ("short", 1), ("work", 2), ("long", 2), ("work", 1), ("short", 1)], seen
        assert "3136 Hz, volume 30" in serial()  # G7 only occurs in the end-of-work tune
        step("auto-start walks work, short, work, long, work and plays the tune")

        assert post("/api/config", {"auto_start": 0, "work": 42, "ssid": "Café \"5\"", "password": "correct horse"}) == \
            (200, {"ok": True, "restart": True})
        wait_for(lambda: serial().count("main_task: Calling app_main") == 2, 30, "restart")
        config = json.loads(wait_for(lambda: request("/api/config")[1], 60, "second boot"))
        assert config["work"] == 42 and config["ssid"] == "Café \"5\"" and config["has_password"] is True
        assert "correct horse" not in json.dumps(config) and "correct horse" not in serial()
        assert state()["remaining_ms"] == 42 * 400
        step("changing Wi-Fi restarts, settings survive, password never leaves the device")

        act("press")
        time.sleep(1)
        assert state()["run"] == "running"
        act("press")
        started = time.time()
        wait_for(lambda: "deep sleep, press the knob" in serial(), 30, "deep sleep")
        assert 18 < time.time() - started < 24, time.time() - started
        step("enters deep sleep after the idle timeout")
        assert "Guru Meditation" not in serial() and "assert failed" not in serial()
        step("no crash in the serial log")
    except BaseException:
        print(serial()[-3000:])
        raise
    finally:
        qemu.kill()


if __name__ == "__main__":
    main(sys.argv[1])
