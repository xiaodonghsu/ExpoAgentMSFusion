from __future__ import annotations

import psutil


def _normalize_address(address: str) -> str | None:
    if not address:
        return None
    if address == "00:00:00:00:00:00":
        return None
    return address.replace(":", "-")


def collect_network() -> dict[str, dict[str, object]]:
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    result: dict[str, dict[str, object]] = {}

    for name in sorted(stats):
        stat = stats[name]
        addresses: list[str] = []
        seen: set[str] = set()

        for addr in addrs.get(name, []):
            normalized = _normalize_address(getattr(addr, "address", ""))
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            addresses.append(normalized)

        result[name] = {
            "isup": bool(stat.isup),
            "speed": int(stat.speed or 0),
            "addresses": addresses,
        }
    return result


def collect_telemetry() -> dict[str, object]:
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_percent": psutil.virtual_memory().percent,
        "network": collect_network(),
    }
