from __future__ import annotations

import logging
import signal
import threading
from dataclasses import dataclass
from time import sleep
from typing import Any

from tb_device_mqtt import TBDeviceMqttClient

from admin_server import AdminHttpServer
from config import Settings, load_settings
from logging_utils import configure_logging
from msfusion import MSFusionGateway, Scene
from system_info import collect_telemetry

logger = logging.getLogger("expomsfusionagent")


@dataclass(slots=True)
class RpcResult:
    success: bool
    message: str
    data: dict[str, Any] | None = None


class MSFusionController:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._current_scene_index = 0

    def _ordered_scenes(self, scenes: list[Scene]) -> list[Scene]:
        if not scenes:
            return []

        by_id = {scene.id: scene for scene in scenes}
        by_name = {scene.name: scene for scene in scenes}

        if self.settings.scene_order_names:
            ordered = [by_name[name] for name in self.settings.scene_order_names if name in by_name]
            if ordered:
                return ordered

        if self.settings.scene_order_ids:
            ordered = [by_id[scene_id] for scene_id in self.settings.scene_order_ids if scene_id in by_id]
            if ordered:
                return ordered

        return scenes

    async def _list_scenes_async(self) -> list[Scene]:
        async with MSFusionGateway(self.settings.msfusion_ws_url) as gateway:
            await gateway.login(self.settings.msfusion_user, self.settings.msfusion_password)
            scenes = await gateway.list_scenes()
        return self._ordered_scenes(scenes)

    async def _screen_startup_async(self) -> int:
        async with MSFusionGateway(self.settings.msfusion_ws_url) as gateway:
            await gateway.login(self.settings.msfusion_user, self.settings.msfusion_password)
            return await gateway.screen_startup()

    async def _screen_shutdown_async(self) -> int:
        async with MSFusionGateway(self.settings.msfusion_ws_url) as gateway:
            await gateway.login(self.settings.msfusion_user, self.settings.msfusion_password)
            return await gateway.screen_shutdown()

    async def _switch_scene_async(self, scene_id: str) -> int:
        async with MSFusionGateway(self.settings.msfusion_ws_url) as gateway:
            await gateway.login(self.settings.msfusion_user, self.settings.msfusion_password)
            return await gateway.switch_scene(scene_id)

    def list_scenes(self) -> list[Scene]:
        import asyncio

        return asyncio.run(self._list_scenes_async())

    def screen_startup(self) -> int:
        import asyncio

        return asyncio.run(self._screen_startup_async())

    def screen_shutdown(self) -> int:
        import asyncio

        return asyncio.run(self._screen_shutdown_async())

    def switch_scene(self, scene_id: str | None = None, scene_name: str | None = None, index: int | None = None) -> RpcResult:
        import asyncio

        with self._lock:
            scenes = asyncio.run(self._list_scenes_async())
            if not scenes:
                return RpcResult(False, "未获取到任何场景")

            target: Scene | None = None
            if scene_id:
                target = next((scene for scene in scenes if scene.id == scene_id), None)
            elif scene_name:
                target = next((scene for scene in scenes if scene.name == scene_name), None)
            elif index is not None:
                if 0 <= index < len(scenes):
                    target = scenes[index]
                    self._current_scene_index = index
            else:
                self._current_scene_index %= len(scenes)
                self._current_scene_index = (self._current_scene_index + 1) % len(scenes)
                target = scenes[self._current_scene_index]

            if target is None:
                return RpcResult(False, "目标场景不存在", {"available_scenes": [scene.name for scene in scenes]})

            status = asyncio.run(self._switch_scene_async(target.id))
            if index is None:
                for scene_index, scene in enumerate(scenes):
                    if scene.id == target.id:
                        self._current_scene_index = scene_index
                        break
            return RpcResult(
                True,
                "场景切换成功",
                {"scene_id": target.id, "scene_name": target.name, "status": status},
            )


class ExpoMSFusionAgent:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.controller = MSFusionController(settings)
        self.stop_event = threading.Event()
        self.client = TBDeviceMqttClient(settings.tb_host, settings.tb_port, username=settings.tb_access_token)
        self.client.set_server_side_rpc_request_handler(self._on_rpc_request)
        self.admin_server = AdminHttpServer(settings, self.controller) if settings.admin_http_enabled else None

    def _send_attributes(self) -> None:
        self.client.send_attributes(
            {
                "agent": "ExpoMSFusionAgent",
                "msfusion_ws_url": self.settings.msfusion_ws_url,
                "telemetry_interval_seconds": self.settings.telemetry_interval_seconds,
            }
        )

    def _send_switch_status_telemetry(self, switch_status: int) -> None:
        self.client.send_telemetry({"switch_status": switch_status})

    def _on_rpc_request(self, request_id: str, content: dict[str, Any]) -> None:
        logger.info("received rpc request_id=%s payload=%s", request_id, content)
        method = str(content.get("method", "")).strip()
        params = content.get("params")

        try:
            response = self._handle_rpc(method, params)
        except Exception as exc:
            logger.exception("rpc failed: %s", exc)
            response = {"success": False, "message": str(exc)}

        self.client.send_rpc_reply(str(request_id), response, wait_for_publish=True)

    def _handle_rpc(self, method: str, params: Any) -> dict[str, Any]:
        payload = params if isinstance(params, dict) else {}
        normalized = method.strip().lower()

        if normalized in {"screen_startup"}:
            status = self.controller.screen_startup()
            self._send_switch_status_telemetry(1)
            return {"success": True, "action": "screen_startup", "status": status}

        if normalized in {"screen_shutdown"}:
            status = self.controller.screen_shutdown()
            self._send_switch_status_telemetry(0)
            return {"success": True, "action": "screen_shutdown", "status": status}

        if normalized in {"key_press"}:
            index = payload.get("key")
            if index is None and isinstance(params, int):
                index = params
            if isinstance(index, str) and index.strip().isdigit():
                index = int(index.strip())
            else:
                index = None

            scene_name = payload.get("scene_name")
            if scene_name is None and isinstance(params, str) and not str(params).strip().isdigit():
                scene_name = params

            result = self.controller.switch_scene(
                scene_id=payload.get("scene_id"),
                scene_name=scene_name,
                index=index,
            )
            response = {"success": result.success, "message": result.message}
            if result.data:
                response.update(result.data)
            return response

        if normalized in {"listscenes", "getscenes", "场景列表"}:
            scenes = self.controller.list_scenes()
            return {
                "success": True,
                "scenes": [{"id": scene.id, "name": scene.name} for scene in scenes],
            }

        raise ValueError(f"不支持的 RPC 方法: {method}")

    def _telemetry_loop(self) -> None:
        psutil_ready = False
        while not self.stop_event.is_set():
            try:
                telemetry = collect_telemetry()
                self.client.send_telemetry(telemetry)
                if not psutil_ready:
                    psutil_ready = True
                    logger.info("first telemetry sent successfully")
            except Exception as exc:
                logger.exception("send telemetry failed: %s", exc)
            self.stop_event.wait(self.settings.telemetry_interval_seconds)

    def start(self) -> None:
        logger.info(
            "connecting to ThingsBoard host=%s port=%s interval=%ss",
            self.settings.tb_host,
            self.settings.tb_port,
            self.settings.telemetry_interval_seconds,
        )
        self.client.connect()
        self._send_attributes()

        if self.admin_server:
            self.admin_server.start()

        if self.settings.auto_switch_to_first:
            try:
                result = self.controller.switch_scene(index=0)
                logger.info("auto switch result=%s", result)
            except Exception:
                logger.exception("auto switch to first scene failed")

        telemetry_thread = threading.Thread(target=self._telemetry_loop, name="tb-telemetry", daemon=True)
        telemetry_thread.start()

        logger.info("ExpoMSFusionAgent started")
        try:
            while not self.stop_event.is_set():
                sleep(0.5)
        finally:
            self.stop_event.set()
            telemetry_thread.join(timeout=5)
            if self.admin_server:
                self.admin_server.stop()
            self.client.disconnect()
            logger.info("ExpoMSFusionAgent stopped")

    def stop(self, *_: Any) -> None:
        self.stop_event.set()


def main() -> None:
    settings = load_settings()
    logger.debug("settings=%s", settings)
    configure_logging(settings.log_level)
    agent = ExpoMSFusionAgent(settings)
    signal.signal(signal.SIGINT, agent.stop)
    signal.signal(signal.SIGTERM, agent.stop)
    agent.start()

if __name__ == "__main__":
    main()
