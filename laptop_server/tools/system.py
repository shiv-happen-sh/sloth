import psutil

def get_battery_status() -> dict:
    """Get the current battery status of the system."""
    
    battery = psutil.sensors_battery()
    if battery is None:
        return {
            "present": False, 
            "message": "Battery information not available."
            }

    percent = battery.percent
    secs_left = battery.secsleft
    plugged = battery.power_plugged
    status = "Charging" if plugged else "Not Charging"

    return {
        "present": True,
        "secs_left": secs_left,
        "percentage": percent,
        "status": status
    }

