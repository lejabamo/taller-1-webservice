"""
Módulo de consulta climática para ciudades de Colombia.
Puede ejecutarse como proceso CLI independiente o importarse desde el servicio web Flask.

Uso CLI:
    python weather_service.py Popayan
"""

from __future__ import annotations

import json
import os
import socket
import sys
from datetime import datetime, timezone
from typing import Any

import requests

CITIES: dict[str, dict[str, Any]] = {
    "popayan": {
        "name": "Popayán",
        "department": "Cauca",
        "lat": 2.4448,
        "lon": -76.6147,
        "altitude_m": 1760,
        "fallback": {"temp": 19.4, "humidity": 76, "wind_kmh": 8.2, "precip_mm": 1.4},
    },
    "cali": {
        "name": "Santiago de Cali",
        "department": "Valle del Cauca",
        "lat": 3.4516,
        "lon": -76.5320,
        "altitude_m": 1018,
        "fallback": {"temp": 25.8, "humidity": 68, "wind_kmh": 10.5, "precip_mm": 0.6},
    },
    "bogota": {
        "name": "Bogotá D.C.",
        "department": "Cundinamarca",
        "lat": 4.7110,
        "lon": -74.0721,
        "altitude_m": 2625,
        "fallback": {"temp": 14.2, "humidity": 78, "wind_kmh": 11.0, "precip_mm": 2.1},
    },
    "medellin": {
        "name": "Medellín",
        "department": "Antioquia",
        "lat": 6.2442,
        "lon": -75.5812,
        "altitude_m": 1495,
        "fallback": {"temp": 22.6, "humidity": 70, "wind_kmh": 7.8, "precip_mm": 1.0},
    },
    "barranquilla": {
        "name": "Barranquilla",
        "department": "Atlántico",
        "lat": 10.9685,
        "lon": -74.7813,
        "altitude_m": 18,
        "fallback": {"temp": 29.5, "humidity": 79, "wind_kmh": 16.4, "precip_mm": 0.2},
    },
    "cartagena": {
        "name": "Cartagena",
        "department": "Bolívar",
        "lat": 10.3910,
        "lon": -75.4794,
        "altitude_m": 2,
        "fallback": {"temp": 29.1, "humidity": 81, "wind_kmh": 14.8, "precip_mm": 0.4},
    },
    "pasto": {
        "name": "Pasto",
        "department": "Nariño",
        "lat": 1.2136,
        "lon": -77.2811,
        "altitude_m": 2527,
        "fallback": {"temp": 13.8, "humidity": 80, "wind_kmh": 9.4, "precip_mm": 1.8},
    },
}

DEFAULT_CITY = os.getenv("DEFAULT_CITY", "popayan").lower()
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def normalize_city_key(city: str | None) -> str:
    """Normaliza el nombre o clave de la ciudad."""
    if not city:
        return DEFAULT_CITY
    key = (
        city.strip()
        .lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
    )
    return key if key in CITIES else DEFAULT_CITY


def _build_fallback_daily(base_temp: float, base_precip: float) -> list[dict[str, Any]]:
    """Genera un resumen diario determinístico si la API externa no está disponible."""
    today = datetime.now(timezone.utc).date()
    offsets = [-0.6, 0.2, 0.8, -0.3, 0.5, 0.1, -0.4]
    days: list[dict[str, Any]] = []
    for idx, delta in enumerate(offsets):
        day_date = today.fromordinal(today.toordinal() + idx).isoformat()
        t_max = round(base_temp + 3.2 + delta, 1)
        t_min = round(base_temp - 3.5 + delta, 1)
        t_avg = round((t_max + t_min) / 2, 1)
        days.append(
            {
                "date": day_date,
                "temp_max_c": t_max,
                "temp_min_c": t_min,
                "temp_avg_c": t_avg,
                "precipitation_mm": round(max(0.0, base_precip + delta * 0.5), 1),
            }
        )
    return days


def get_weather_report(city_input: str | None = None, timeout: float = 5.0) -> dict[str, Any]:
    """
    Obtiene el reporte climático actual y el pronóstico de 7 días para una ciudad de Colombia,
    calculando métricas agregadas (promedio, mínimo y máximo).
    """
    city_key = normalize_city_key(city_input)
    meta = CITIES[city_key]
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    params = {
        "latitude": meta["lat"],
        "longitude": meta["lon"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "America/Bogota",
        "forecast_days": 7,
    }

    source = "open-meteo-live"
    daily_rows: list[dict[str, Any]] = []
    current_data: dict[str, Any] = {}

    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()

        cur = payload.get("current", {})
        current_data = {
            "temperature_c": round(float(cur.get("temperature_2m", meta["fallback"]["temp"])), 1),
            "humidity_pct": int(cur.get("relative_humidity_2m", meta["fallback"]["humidity"])),
            "wind_kmh": round(float(cur.get("wind_speed_10m", meta["fallback"]["wind_kmh"])), 1),
            "precipitation_mm": round(float(cur.get("precipitation", meta["fallback"]["precip_mm"])), 1),
        }

        daily = payload.get("daily", {})
        dates = daily.get("time", [])
        t_maxs = daily.get("temperature_2m_max", [])
        t_mins = daily.get("temperature_2m_min", [])
        precips = daily.get("precipitation_sum", [])

        for d, tmax, tmin, pr in zip(dates, t_maxs, t_mins, precips):
            tmax_f = round(float(tmax), 1)
            tmin_f = round(float(tmin), 1)
            daily_rows.append(
                {
                    "date": d,
                    "temp_max_c": tmax_f,
                    "temp_min_c": tmin_f,
                    "temp_avg_c": round((tmax_f + tmin_f) / 2, 1),
                    "precipitation_mm": round(float(pr), 1),
                }
            )
        if not daily_rows:
            raise ValueError("Respuesta diaria vacía desde Open-Meteo")
    except Exception:
        source = "fallback-cache"
        fb = meta["fallback"]
        current_data = {
            "temperature_c": fb["temp"],
            "humidity_pct": fb["humidity"],
            "wind_kmh": fb["wind_kmh"],
            "precipitation_mm": fb["precip_mm"],
        }
        daily_rows = _build_fallback_daily(fb["temp"], fb["precip_mm"])

    avg_temp_7d = round(sum(r["temp_avg_c"] for r in daily_rows) / len(daily_rows), 1)
    max_temp_7d = round(max(r["temp_max_c"] for r in daily_rows), 1)
    min_temp_7d = round(min(r["temp_min_c"] for r in daily_rows), 1)
    total_precip_7d = round(sum(r["precipitation_mm"] for r in daily_rows), 1)

    return {
        "city_key": city_key,
        "city": meta["name"],
        "department": meta["department"],
        "coordinates": {"lat": meta["lat"], "lon": meta["lon"]},
        "altitude_m": meta["altitude_m"],
        "source": source,
        "timestamp_utc": now_iso,
        "host_node": socket.gethostname(),
        "current": current_data,
        "summary_7d": {
            "avg_temp_c": avg_temp_7d,
            "max_temp_c": max_temp_7d,
            "min_temp_c": min_temp_7d,
            "total_precipitation_mm": total_precip_7d,
        },
        "daily": daily_rows,
    }


if __name__ == "__main__":
    arg_city = sys.argv[1] if len(sys.argv) >= 2 else DEFAULT_CITY
    report = get_weather_report(arg_city)
    print(json.dumps(report, indent=2, ensure_ascii=False))
