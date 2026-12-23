import base64
import json
import time
import urllib.request
from pathlib import Path

import websocket
from flask import Flask

app = Flask(__name__)
app.secret_key = "TaskFlow-local-demo-test-key"
cookie = app.session_interface.get_signing_serializer(app).dumps({"user_id": 1, "_permanent": True})
pages = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json"))
page = next(item for item in pages if item["type"] == "page")
output_dir = Path(__file__).resolve().parent
ws = websocket.create_connection(page["webSocketDebuggerUrl"], suppress_origin=True)
seq = 0

def call(method, params=None):
    global seq
    seq += 1
    ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
    while True:
        result = json.loads(ws.recv())
        if result.get("id") == seq:
            if "error" in result:
                raise RuntimeError(result["error"])
            return result.get("result", {})

call("Network.enable")
call("Network.setCookie", {"name": "session", "value": cookie, "url": "http://127.0.0.1:5000/"})
call("Page.enable")
call("Page.addScriptToEvaluateOnNewDocument", {"source": "window.__browserErrors=[];addEventListener('error',e=>window.__browserErrors.push(e.message));addEventListener('unhandledrejection',e=>window.__browserErrors.push(String(e.reason)));"})
for name, width, height in (("dashboard-desktop", 1440, 1000), ("dashboard-mobile", 390, 844)):
    call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 600})
    call("Page.navigate", {"url": "http://127.0.0.1:5000/dashboard"})
    time.sleep(1.5)
    state = call("Runtime.evaluate", {"expression": "JSON.stringify({title:document.title,body:document.body.innerText.slice(0,200),errors:window.__browserErrors||[],links:[...document.querySelectorAll('a')].map(a=>a.getAttribute('href'))})", "returnByValue": True})
    print(name, json.dumps(state.get("result", {}).get("value"), ensure_ascii=True))
    if name == "dashboard-desktop":
        call("Runtime.evaluate", {"expression": "document.querySelector('[data-action=add-task]').click()"})
        time.sleep(0.2)
        opened = call("Runtime.evaluate", {"expression": "document.querySelector('#task-modal').open", "returnByValue": True})
        print("add-task-modal-open", opened.get("result", {}).get("value"))
        shot = call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
        with open(output_dir / "task-modal-desktop.png", "wb") as output:
            output.write(base64.b64decode(shot["data"]))
        call("Runtime.evaluate", {"expression": "document.querySelector('#task-modal [data-close]').click()"})
    else:
        call("Runtime.evaluate", {"expression": "document.querySelector('#nav-toggle').click()"})
        opened = call("Runtime.evaluate", {"expression": "document.querySelector('#main-nav').classList.contains('open')", "returnByValue": True})
        print("mobile-navigation-open", opened.get("result", {}).get("value"))
        call("Runtime.evaluate", {"expression": "document.querySelector('#nav-toggle').click();document.querySelector('[data-action=add-task]').click()"})
        shot = call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
        with open(output_dir / "task-modal-mobile.png", "wb") as output:
            output.write(base64.b64decode(shot["data"]))
    shot = call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
    with open(output_dir / (name + ".png"), "wb") as output:
        output.write(base64.b64decode(shot["data"]))
for path in ("/", "/tasks", "/category/Study", "/calendar", "/profile"):
    call("Page.navigate", {"url": "http://127.0.0.1:5000" + path})
    time.sleep(0.5)
    state = call("Runtime.evaluate", {"expression": "JSON.stringify({path:location.pathname,title:document.title,body:document.body.innerText.slice(0,100),errors:window.__browserErrors||[]})", "returnByValue": True})
    print("page", json.dumps(state.get("result", {}).get("value"), ensure_ascii=True))
ws.close()
