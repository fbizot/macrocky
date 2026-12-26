# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
simulator_check.py -- used by workflows/simulator.yml: the extended simulator,
started by its launcher as a user would, seen from a real browser. Needs playwright
and Google Chrome.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000"
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sim", "extended")


def post(path, data):
    r = urllib.request.Request(URL + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=120))


def main():
    options = ["--no-browser", "--no-sound"]
    launcher = ["cmd", "/c", os.path.join(HERE, "Simulator.bat")] if os.name == "nt" else [os.path.join(HERE, "Simulator.command")]
    start = time.monotonic()
    with open("simulator.log", "w", encoding="utf-8") as log:
        simulator = subprocess.Popen(launcher + options, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
    while True:
        try:
            urllib.request.urlopen(URL + "/sim", timeout=2).read()
            break
        except OSError:
            if simulator.poll() is not None or time.monotonic() - start > 600:
                sys.exit("The simulator did not start: see simulator.log")
            time.sleep(1)
    print(f"Installed and started in {time.monotonic() - start:.0f} s")
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 1360, "height": 860}, locale="en-US")
        page.set_default_timeout(60000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL + "/sim")
        page.wait_for_timeout(4000)
        page.keyboard.press("Enter")
        with page.expect_websocket() as opened:
            page.evaluate("() => { window.watch = new WebSocket(`ws://${location.host}/sim/watch`); watch.onmessage = m => { window.rocky = JSON.parse(m.data); }; }")
        assert opened.value
        page.wait_for_function("window.rocky && rocky.standing && !rocky.busy")
        print("Standing, late by", page.evaluate("rocky.late_ms"), "ms")
        x = page.evaluate("rocky.pos[0]")
        page.keyboard.down("KeyW")
        page.wait_for_timeout(3000)
        page.keyboard.up("KeyW")
        walked = page.evaluate("rocky.pos[0]") - x
        print(f"Walked {walked:.2f} m")
        assert walked > 0.1
        page.screenshot(path="sim.png")
        # The round screen is another process, that writes raw images to a pipe
        size = page.evaluate("""() => new Promise(done => { const ws = new WebSocket(`ws://${location.host}/sim/ws`); ws.binaryType = 'arraybuffer';
            ws.onmessage = m => { if (typeof m.data !== 'string') { ws.close(); done(m.data.byteLength); } }; setTimeout(() => done(0), 20000); })""")
        print("Eye image:", size, "bytes")
        assert size > 500
        page.goto(URL + "/sim/studio")
        page.wait_for_timeout(2000)
        start = time.monotonic()
        page.click("#weigh")
        page.wait_for_function("document.querySelector('#w-verdict').className", timeout=120000)
        print(f"Computed in {time.monotonic() - start:.0f} s")
        print("Pose, with his real weight:", page.inner_text("#w-verdict"))
        assert page.get_attribute("#w-verdict", "class") == "ok"
        page.screenshot(path="studio.png")
        page.goto(URL + "/sim/emote-studio")
        page.select_option("#emote", "wave")
        page.wait_for_timeout(3000)
        page.screenshot(path="emote-studio.png")
        browser.close()
    result = post("/sim/physics", {"kind": "emote", "emote": json.load(urllib.request.urlopen(URL + "/sim/emotes/wave"))})
    print("Emote, with his real weight:", {k: v for k, v in result.items() if k != "frames"})
    assert result["verdict"] == "holds"
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(simulator.pid)], check=False)
    else:
        simulator.terminate()
    assert not errors, errors


if __name__ == "__main__":
    main()
