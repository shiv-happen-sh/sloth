"""Read-only and safe functions"""
import ipaddress
import platform
import shutil
import socket
import time
from pathlib import Path
import psutil

"""FUNCTIONS ARE NOT REVIEWED YET"""

def get_system_status() -> dict:
    """Get a snapshot of the laptop's CPU, RAM, disk space, battery, and uptime."""
    memory = psutil.virtual_memory()
    # Resolves to '/' on Linux/macOS and 'C:\\' (or the user's home drive) on Windows
    root_path = Path.home().anchor or "/"
    disk = shutil.disk_usage(root_path)
    battery = psutil.sensors_battery()

    uptime_seconds = int(time.time() - psutil.boot_time())
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, _ = divmod(remainder, 60)

    status = {
        "os": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "ram": {
            "used_gb": round(memory.used / (1024**3), 2),
            "total_gb": round(memory.total / (1024**3), 2),
            "percent": memory.percent,
        },
        "disk": {
            "mount": root_path,
            "free_gb": round(disk.free / (1024**3), 2),
            "total_gb": round(disk.total / (1024**3), 2),
            "percent_used": round((disk.used / disk.total) * 100, 1),
        },
        "uptime": f"{hours}h {minutes}m",
    }

    if battery is not None:
        status["battery"] = {
            "percent": round(battery.percent, 1),
            "charging": battery.power_plugged,
        }
    else:
        status["battery"] = None

    return status


def get_top_processes(limit: int = 5) -> list[dict]:
    """Return the top running processes ordered by memory usage."""
    processes = []
    for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
        try:
            info = proc.info
            processes.append(
                {
                    "pid": info["pid"],
                    "name": info["name"],
                    "memory_percent": round(info["memory_percent"] or 0.0, 2),
                    "cpu_percent": round(info["cpu_percent"] or 0.0, 2),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(key=lambda item: item["memory_percent"], reverse=True)
    return processes[: max(1, min(limit, 20))]


def get_network_info() -> dict:
    """Get the laptop's hostname, active network interfaces (IP addresses), and total data sent/received."""
    hostname = socket.gethostname()
    addresses = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    io_counters = psutil.net_io_counters()

    interfaces = []
    for name, addr_list in addresses.items():
        nic_stats = stats.get(name)
        is_up = nic_stats.isup if nic_stats else False

        if not is_up:
            continue

        ipv4 = None
        ipv6 = None
        is_loopback = False

        for addr in addr_list:
            if addr.family not in (socket.AF_INET, socket.AF_INET6):
                continue

            # Strip zone identifiers on IPv6 addresses (e.g. 'fe80::1%eth0') before parsing
            raw_ip = addr.address.split("%")[0]
            try:
                if ipaddress.ip_address(raw_ip).is_loopback:
                    is_loopback = True
                    break
            except ValueError:
                continue

            if addr.family == socket.AF_INET:
                ipv4 = addr.address
            elif addr.family == socket.AF_INET6 and not ipv6:
                ipv6 = addr.address

        if is_loopback or (not ipv4 and not ipv6):
            continue

        interfaces.append(
            {
                "interface": name,
                "is_up": is_up,
                "speed_mbps": nic_stats.speed if nic_stats else 0,
                "ipv4": ipv4,
                "ipv6": ipv6,
            }
        )

    return {
        "hostname": hostname,
        "interfaces": interfaces,
        "traffic": {
            "sent_mb": round(io_counters.bytes_sent / (1024**2), 2),
            "received_mb": round(io_counters.bytes_recv / (1024**2), 2),
        },
    }