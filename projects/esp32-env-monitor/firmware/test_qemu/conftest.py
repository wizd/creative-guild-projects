"""Boots the ENVMON_SIM firmware in QEMU. See firmware/README.md for the environment variables."""
import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import pytest

BUILD = pathlib.Path(os.environ["SIM_BUILD"])
QEMU = os.environ.get("QEMU_BIN", "qemu-system-xtensa")
PORT = 18080


class Device:
    def __init__(self, tmp):
        self.flash, self.log = tmp / "flash.bin", tmp / "serial.log"
        subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32s3", "merge_bin", "--fill-flash-size", "8MB",
                        "-o", str(self.flash), "@flash_args"], cwd=BUILD, check=True, stdout=subprocess.DEVNULL)
        self.out = open(self.log, "wb")
        self.proc = None
        self.power_on()

    def power_on(self):
        self.proc = subprocess.Popen(
            # thread=single: with parallel vCPUs QEMU sporadically raises a bus error on the systimer
            # registers inside the FreeRTOS tick interrupt, which cannot be the firmware's doing
            [QEMU, "-nographic", "-accel", "tcg,thread=single", "-machine", "esp32s3", "-m", "4M", "-drive", f"file={self.flash},if=mtd,format=raw",
             "-nic", f"user,model=open_eth,hostfwd=tcp:127.0.0.1:{PORT}-:80",
             "-global", "driver=timer.esp32s3.timg,property=wdt_disable,value=true"],
            stdin=subprocess.DEVNULL, stdout=self.out, stderr=subprocess.STDOUT)
        self.wait_up()

    def power_off(self):
        self.proc.kill()
        self.proc.wait()

    def serial(self):
        return self.log.read_text(errors="replace")

    @property
    def code(self):
        return re.findall(r"admin code (\w{8})", self.serial())[-1]

    def req(self, method, path, body=None, code=None, timeout=60):
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
        try:
            c.request(method, path, body, {"X-Admin-Code": code} if code else {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def get(self, path, **kw):
        s, _, b = self.req("GET", path, **kw)
        assert s == 200, b
        return json.loads(b)

    def boots(self):
        return self.serial().count("Calling app_main()")

    def wait_up(self, after_boot=None, timeout=90):
        end = time.time() + timeout
        while time.time() < end:
            if after_boot is None or self.boots() > after_boot:
                try:
                    return self.get("/api/v1/info", timeout=3)
                except (OSError, http.client.HTTPException, AssertionError):
                    pass
            time.sleep(0.5)
        raise AssertionError("device did not come up:\n" + self.serial()[-3000:])

    def configure(self, **kw):
        n = self.boots()
        s, _, b = self.req("POST", "/api/v1/config", json.dumps(kw), self.code)
        assert s == 200, b
        self.wait_up(n)

    def ota(self, image):
        s, _, b = self.req("POST", "/api/v1/ota", image, self.code, timeout=240)
        return s, json.loads(b)


@pytest.fixture(scope="session")
def dev(tmp_path_factory):
    d = Device(tmp_path_factory.mktemp("dev"))
    yield d
    d.power_off()


@pytest.fixture(scope="session")
def image():
    return (BUILD / "envmon.bin").read_bytes()
