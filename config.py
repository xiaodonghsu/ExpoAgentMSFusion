from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return int(value)


@dataclass(slots=True, frozen=True)
class Settings:
    tb_host: str
    tb_port: int
    tb_access_token: str
    telemetry_interval_seconds: int
    msfusion_ws_url: str
    msfusion_user: str
    msfusion_password: str
    scene_order_names: tuple[str, ...]
    scene_order_ids: tuple[str, ...]
    auto_switch_to_first: bool
    log_level: str
    admin_http_enabled: bool
    admin_http_host: str
    admin_http_port: int


def _split_csv(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ()
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def load_settings() -> Settings:
    return Settings(
        tb_host=os.getenv("TB_HOST", "192.168.4.244"),
        tb_port=_get_int("TB_PORT", 1883),
        tb_access_token=os.getenv("TB_ACCESS_TOKEN", "C7eg6gbs9RdigLwtw67q"),
        telemetry_interval_seconds=_get_int("TELEMETRY_INTERVAL_SECONDS", 30),
        msfusion_ws_url=os.getenv("MSFUSION_WS_URL", "ws://192.168.31.70:6973/"),
        msfusion_user=os.getenv("MSFUSION_USER", "admin"),
        msfusion_password=os.getenv("MSFUSION_PWD", "admin"),
        scene_order_names=_split_csv(os.getenv("SCENE_ORDER_NAMES")),
        scene_order_ids=_split_csv(os.getenv("SCENE_ORDER_IDS")),
        auto_switch_to_first=_get_bool("AUTO_SWITCH_TO_FIRST", False),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        admin_http_enabled=_get_bool("ADMIN_HTTP_ENABLED", True),
        admin_http_host=os.getenv("ADMIN_HTTP_HOST", "0.0.0.0"),
        admin_http_port=_get_int("ADMIN_HTTP_PORT", 18059),
    )
