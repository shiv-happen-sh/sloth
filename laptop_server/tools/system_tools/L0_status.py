import platform
import shutil
import time
import psutil


def get_system_status() -> dict:
    """Get a snapshot of the laptop's CPU, RAM, disk space, battery, and uptime."""
    memory = psutil.virtual_memory()
    disk = shutil.disk_usage("/")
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