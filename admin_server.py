from __future__ import annotations

import json
import logging
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import urlparse

from config import Settings

logger = logging.getLogger("expomsfusionagent.admin")


INDEX_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>ExpoMSFusionAgent 管理</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #1d252d;
      --muted: #667481;
      --line: #d9e0e7;
      --primary: #0f766e;
      --primary-dark: #115e59;
      --danger: #b42318;
      --shadow: 0 14px 36px rgba(28, 39, 49, 0.08);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
    }
    header {
      border-bottom: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.92);
      backdrop-filter: blur(12px);
      position: sticky;
      top: 0;
      z-index: 5;
    }
    .bar {
      width: min(1120px, 100%);
      margin: 0 auto;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }
    h1 {
      margin: 0;
      font-size: 20px;
      line-height: 1.2;
      font-weight: 700;
    }
    main {
      width: min(1120px, 100%);
      margin: 0 auto;
      padding: 18px;
      display: grid;
      gap: 16px;
    }
    .grid {
      display: grid;
      grid-template-columns: 360px 1fr;
      gap: 16px;
      align-items: start;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }
    .panel-head {
      padding: 14px 16px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    h2 {
      margin: 0;
      font-size: 15px;
      line-height: 1.2;
    }
    .content { padding: 16px; }
    .status {
      display: grid;
      gap: 10px;
      margin: 0;
    }
    .row {
      display: grid;
      grid-template-columns: 120px minmax(0, 1fr);
      gap: 10px;
      align-items: baseline;
      font-size: 14px;
    }
    .key { color: var(--muted); }
    .value {
      overflow-wrap: anywhere;
      font-weight: 600;
    }
    .actions {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    button {
      min-height: 44px;
      border: 1px solid transparent;
      border-radius: 8px;
      padding: 10px 12px;
      background: var(--primary);
      color: white;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }
    button:hover { background: var(--primary-dark); }
    button:disabled {
      cursor: wait;
      opacity: 0.65;
    }
    button.secondary {
      background: #ffffff;
      color: var(--text);
      border-color: var(--line);
    }
    button.secondary:hover { background: #eef3f7; }
    button.danger { background: var(--danger); }
    .scenes {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
      gap: 10px;
    }
    .scene {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      min-height: 58px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      background: #fbfcfd;
    }
    .scene-name {
      min-width: 0;
      font-weight: 700;
      overflow-wrap: anywhere;
    }
    .scene-id {
      margin-top: 3px;
      color: var(--muted);
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .scene button {
      flex: 0 0 auto;
      min-height: 38px;
      padding: 8px 10px;
    }
    .message {
      border-left: 4px solid var(--primary);
      background: #eef7f6;
      padding: 10px 12px;
      border-radius: 6px;
      color: var(--text);
      font-size: 14px;
      min-height: 42px;
      overflow-wrap: anywhere;
    }
    .message.error {
      border-left-color: var(--danger);
      background: #fff1f0;
    }
    .empty {
      color: var(--muted);
      padding: 18px 0;
      text-align: center;
    }

    @media (max-width: 760px) {
      .bar {
        padding: 12px 14px;
        align-items: flex-start;
        flex-direction: column;
      }
      main { padding: 12px; }
      .grid { grid-template-columns: 1fr; }
      .actions { grid-template-columns: 1fr; }
      .row { grid-template-columns: 92px minmax(0, 1fr); }
      .scenes { grid-template-columns: 1fr; }
      h1 { font-size: 18px; }
    }
  </style>
</head>
<body>
  <header>
    <div class="bar">
      <h1>ExpoMSFusionAgent 管理</h1>
      <button class="secondary" id="refreshBtn" type="button">刷新</button>
    </div>
  </header>
  <main>
    <div id="message" class="message">正在加载...</div>
    <div class="grid">
      <section>
        <div class="panel-head"><h2>状态</h2></div>
        <div class="content">
          <dl class="status" id="status"></dl>
        </div>
      </section>
      <section>
        <div class="panel-head"><h2>控制</h2></div>
        <div class="content actions">
          <button id="startupBtn" type="button">开屏</button>
          <button class="danger" id="shutdownBtn" type="button">关屏</button>
        </div>
      </section>
    </div>
    <section>
      <div class="panel-head">
        <h2>场景</h2>
        <button class="secondary" id="sceneRefreshBtn" type="button">重新获取</button>
      </div>
      <div class="content">
        <div id="scenes" class="scenes"></div>
      </div>
    </section>
  </main>
  <script>
    const $ = (id) => document.getElementById(id);
    const busyButtons = ["refreshBtn", "sceneRefreshBtn", "startupBtn", "shutdownBtn"];

    function setBusy(isBusy) {
      busyButtons.forEach((id) => { $(id).disabled = isBusy; });
    }

    function showMessage(text, isError = false) {
      const el = $("message");
      el.textContent = text;
      el.classList.toggle("error", isError);
    }

    async function requestJson(url, options = {}) {
      const res = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...options
      });
      const data = await res.json();
      if (!res.ok || data.success === false) {
        throw new Error(data.message || `请求失败: ${res.status}`);
      }
      return data;
    }

    function renderStatus(data) {
      const rows = [
        ["服务", data.agent],
        ["ThingsBoard", `${data.tb_host}:${data.tb_port}`],
        ["MSFusion", data.msfusion_ws_url],
        ["遥测间隔", `${data.telemetry_interval_seconds}s`],
        ["HTTP", `${data.admin_http_host}:${data.admin_http_port}`]
      ];
      $("status").innerHTML = rows.map(([key, value]) => `
        <div class="row">
          <dt class="key">${key}</dt>
          <dd class="value">${escapeHtml(value)}</dd>
        </div>
      `).join("");
    }

    function renderScenes(scenes) {
      if (!scenes.length) {
        $("scenes").innerHTML = '<div class="empty">暂无场景</div>';
        return;
      }
      $("scenes").innerHTML = scenes.map((scene, index) => `
        <div class="scene">
          <div>
            <div class="scene-name">${escapeHtml(scene.name || `场景 ${index + 1}`)}</div>
            <div class="scene-id">${escapeHtml(scene.id)}</div>
          </div>
          <button type="button" data-scene-id="${escapeHtml(scene.id)}">切换</button>
        </div>
      `).join("");
      document.querySelectorAll("[data-scene-id]").forEach((button) => {
        button.addEventListener("click", () => switchScene(button.dataset.sceneId));
      });
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }

    async function loadAll() {
      setBusy(true);
      try {
        const [status, scenes] = await Promise.all([
          requestJson("/api/status"),
          requestJson("/api/scenes")
        ]);
        renderStatus(status);
        renderScenes(scenes.scenes || []);
        showMessage("已刷新");
      } catch (err) {
        showMessage(err.message, true);
      } finally {
        setBusy(false);
      }
    }

    async function runAction(action) {
      setBusy(true);
      try {
        const data = await requestJson(`/api/${action}`, { method: "POST", body: "{}" });
        showMessage(data.message || "操作成功");
      } catch (err) {
        showMessage(err.message, true);
      } finally {
        setBusy(false);
      }
    }

    async function switchScene(sceneId) {
      setBusy(true);
      try {
        const data = await requestJson("/api/switch-scene", {
          method: "POST",
          body: JSON.stringify({ scene_id: sceneId })
        });
        showMessage(data.message || "场景切换成功");
      } catch (err) {
        showMessage(err.message, true);
      } finally {
        setBusy(false);
      }
    }

    $("refreshBtn").addEventListener("click", loadAll);
    $("sceneRefreshBtn").addEventListener("click", loadAll);
    $("startupBtn").addEventListener("click", () => runAction("screen-startup"));
    $("shutdownBtn").addEventListener("click", () => runAction("screen-shutdown"));
    loadAll();
  </script>
</body>
</html>
"""


class AdminHttpServer:
    def __init__(self, settings: Settings, controller: Any) -> None:
        self.settings = settings
        self.controller = controller
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._server is not None:
            return

        handler = self._make_handler()
        self._server = ThreadingHTTPServer((self.settings.admin_http_host, self.settings.admin_http_port), handler)
        self._thread = threading.Thread(target=self._server.serve_forever, name="admin-http", daemon=True)
        self._thread.start()
        host, port = self._server.server_address[:2]
        logger.info("admin page started at http://%s:%s", host, port)

    def stop(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        if self._thread:
            self._thread.join(timeout=5)
        self._server = None
        self._thread = None
        logger.info("admin page stopped")

    def _make_handler(self) -> type[BaseHTTPRequestHandler]:
        settings = self.settings
        controller = self.controller

        class Handler(BaseHTTPRequestHandler):
            server_version = "ExpoMSFusionAgentAdmin/0.1"

            def log_message(self, format: str, *args: Any) -> None:
                logger.debug("%s - %s", self.address_string(), format % args)

            def do_GET(self) -> None:
                route = urlparse(self.path).path
                if route == "/":
                    self._send_html(INDEX_HTML)
                    return
                if route == "/api/status":
                    self._send_json(
                        {
                            "success": True,
                            "agent": "ExpoMSFusionAgent",
                            "tb_host": settings.tb_host,
                            "tb_port": settings.tb_port,
                            "telemetry_interval_seconds": settings.telemetry_interval_seconds,
                            "msfusion_ws_url": settings.msfusion_ws_url,
                            "admin_http_host": settings.admin_http_host,
                            "admin_http_port": settings.admin_http_port,
                        }
                    )
                    return
                if route == "/api/scenes":
                    self._handle(lambda: {"success": True, "scenes": [_scene_to_dict(scene) for scene in controller.list_scenes()]})
                    return
                self._send_json({"success": False, "message": "Not found"}, HTTPStatus.NOT_FOUND)

            def do_POST(self) -> None:
                route = urlparse(self.path).path
                payload = self._read_json()
                if route == "/api/screen-startup":
                    self._handle(lambda: {"success": True, "message": "开屏成功", "status": controller.screen_startup()})
                    return
                if route == "/api/screen-shutdown":
                    self._handle(lambda: {"success": True, "message": "关屏成功", "status": controller.screen_shutdown()})
                    return
                if route == "/api/switch-scene":
                    self._handle(lambda: _rpc_to_dict(controller.switch_scene(scene_id=payload.get("scene_id"))))
                    return
                self._send_json({"success": False, "message": "Not found"}, HTTPStatus.NOT_FOUND)

            def _handle(self, fn: Callable[[], dict[str, Any]]) -> None:
                try:
                    self._send_json(fn())
                except Exception as exc:
                    logger.exception("admin request failed: %s", exc)
                    self._send_json({"success": False, "message": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

            def _read_json(self) -> dict[str, Any]:
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length <= 0:
                    return {}
                raw = self.rfile.read(length)
                try:
                    data = json.loads(raw.decode("utf-8"))
                except json.JSONDecodeError:
                    return {}
                return data if isinstance(data, dict) else {}

            def _send_html(self, body: str, status: HTTPStatus = HTTPStatus.OK) -> None:
                data = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

            def _send_json(self, body: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
                data = json.dumps(body, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

        return Handler


def _scene_to_dict(scene: Any) -> dict[str, str]:
    return {"id": scene.id, "name": scene.name}


def _rpc_to_dict(result: Any) -> dict[str, Any]:
    response = {"success": result.success, "message": result.message}
    if result.data:
        response.update(result.data)
    return response
