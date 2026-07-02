from __future__ import annotations

import asyncio
import contextlib
import itertools
import json
from dataclasses import dataclass
from typing import Any

import websockets


@dataclass(slots=True, frozen=True)
class Scene:
    id: str
    name: str


class MSFusionClientError(RuntimeError):
    pass


class MSFusionGateway:
    def __init__(self, ws_url: str) -> None:
        self.ws_url = ws_url
        self.ws: Any | None = None
        self._id_gen = itertools.count(1)
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._recv_task: asyncio.Task[None] | None = None

    async def __aenter__(self) -> "MSFusionGateway":
        self.ws = await websockets.connect(self.ws_url)
        self._recv_task = asyncio.create_task(self._recv_loop())
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self.ws:
            await self.ws.close()
        if self._recv_task:
            self._recv_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._recv_task

    async def _recv_loop(self) -> None:
        assert self.ws is not None
        async for raw in self.ws:
            try:
                message = json.loads(raw)
            except Exception:
                continue

            message_id = message.get("id")
            if message_id in (None, 0):
                continue

            future = self._pending.pop(int(message_id), None)
            if future and not future.done():
                future.set_result(message)

    async def call(self, action: int, params: Any, timeout: float = 8.0) -> dict[str, Any]:
        assert self.ws is not None
        request_id = next(self._id_gen)
        request = {"id": request_id, "action": action, "params": params}
        future = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future

        try:
            await self.ws.send(json.dumps(request, ensure_ascii=False))
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError as exc:
            raise MSFusionClientError("MSFusion 调用超时") from exc
        except Exception as exc:
            raise MSFusionClientError(f"MSFusion 调用失败: {exc}") from exc
        finally:
            self._pending.pop(request_id, None)

    async def login(self, username: str, password: str) -> None:
        response = await self.call(257, {"user": username, "pwd": password}, timeout=5.0)
        status = (response.get("result") or {}).get("status")
        if status != 0:
            raise MSFusionClientError(f"MSFusion 登录失败, status={status}")

    async def list_scenes(self) -> list[Scene]:
        response = await self.call(
            4097,
            [
                {"type": "desktop", "detail": True},
                {"type": "signal", "detail": False},
                {"type": "scene", "detail": False},
                {"type": "plan", "detail": False},
            ],
        )
        resources = (response.get("result") or {}).get("resource", [])
        for resource in resources:
            if str(resource.get("type", "")).lower() != "scene":
                continue
            items = resource.get("list", []) or []
            return [
                Scene(id=str(item["id"]), name=str(item.get("name", "")))
                for item in items
                if item.get("id")
            ]
        return []

    async def switch_scene(self, scene_id: str) -> int:
        response = await self.call(12289, [{"id": scene_id, "type": "scene"}], timeout=12.0)
        status = (response.get("result") or {}).get("status")
        if status is None:
            raise MSFusionClientError("切换场景失败: 返回值缺少 status")
        return int(status)

    async def screen_startup(self) -> int:
        response = await self.call(3, {"data": "screen"}, timeout=8.0)
        status = (response.get("result") or {}).get("status")
        if status is None:
            raise MSFusionClientError("开屏失败: 返回值缺少 status")
        return int(status)

    async def screen_shutdown(self) -> int:
        response = await self.call(4, {"data": "screen"}, timeout=8.0)
        status = (response.get("result") or {}).get("status")
        if status is None:
            raise MSFusionClientError("关屏失败: 返回值缺少 status")
        return int(status)
