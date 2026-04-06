import requests
import json # <-- Import json

def check_weather_risk(latitude: float, longitude: float) -> str: # <-- Change return type hint to str
    """
    Checks weather risk at coordinates. Returns a JSON string.
    """
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current_weather=true"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        current = data.get("current_weather", {})
        wind_speed = current.get("windspeed", 0)
        risk_level = "HIGH" if wind_speed > 60 else "LOW"

        result = {
            "temperature_celsius": current.get("temperature"),
            "wind_speed_kmh": wind_speed,
            "weather_risk_level": risk_level
        }
        return json.dumps(result)
        
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch weather data: {str(e)}"})