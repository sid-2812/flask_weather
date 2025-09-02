from flask import Flask, render_template, request
import requests 

app = Flask(__name__)

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Minimal mapping for Open-Meteo weather codes
WEATHER_CODE_MAP = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Rain showers", 81: "Heavy rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm w/ slight hail", 99: "Thunderstorm w/ heavy hail"
}

def geocode_city(city):
    params = {"name": city, "count": 1, "language": "en", "format": "json"}
    r = requests.get(GEO_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    if not data.get("results"):
        return None
    res = data["results"][0]
    return {
        "name": res.get("name"),
        "lat": res["latitude"],
        "lon": res["longitude"],
        "country": res.get("country"),
        "admin1": res.get("admin1")
    }

def fetch_weather(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "timezone": "auto"
    }
    r = requests.get(WEATHER_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    current = data.get("current", {})
    code = current.get("weather_code")
    return {
        "time": current.get("time"),
        "temp": current.get("temperature_2m"),
        "feels_like": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "wind": current.get("wind_speed_10m"),
        "desc": WEATHER_CODE_MAP.get(code, f"Code {code}")
    }

@app.route("/", methods=["GET", "POST"])
def index():
    context = {"weather": None, "place": None, "error": None}
    if request.method == "POST":
        city = request.form.get("city", "").strip()
        if not city:
            context["error"] = "Enter a city name."
            return render_template("index.html", **context)
        try:
            place = geocode_city(city)
            if not place:
                context["error"] = "City not found."
                return render_template("index.html", **context)
            weather = fetch_weather(place["lat"], place["lon"])
            context["place"] = place
            context["weather"] = weather
            return render_template("index.html", **context)
        except requests.RequestException:
            context["error"] = "Network/API error. Try again."
            return render_template("index.html", **context)
    return render_template("index.html", **context)

if __name__ == "__main__":
    app.run(debug=True)
