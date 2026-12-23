"""
Taller 1 - Servicio Web en la Nube (Python + Flask + Docker + AWS EC2).
Maestría en Computación para el Desarrollo de Aplicaciones Inteligentes - Universidad del Valle.
"""

from __future__ import annotations

import os
import socket
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request

from weather_service import CITIES, DEFAULT_CITY, get_weather_report, normalize_city_key

app = Flask(__name__)
APP_VERSION = "1.0.0"


@app.route("/", methods=["GET"])
def index():
    """Vista web principal con selector de ciudad, KPIs y tabla de pronóstico a 7 días."""
    requested_city = request.args.get("city", DEFAULT_CITY)
    report = get_weather_report(requested_city)
    city_options = [
        {"key": key, "name": data["name"], "department": data["department"]}
        for key, data in CITIES.items()
    ]
    return render_template(
        "index.html",
        report=report,
        cities=city_options,
        app_version=APP_VERSION,
    )


@app.route("/api/weather", methods=["GET"])
def api_weather_default():
    """Endpoint REST que retorna el reporte climático en formato JSON."""
    city = request.args.get("city", DEFAULT_CITY)
    return jsonify(get_weather_report(city)), 200


@app.route("/api/weather/<city>", methods=["GET"])
def api_weather_by_city(city: str):
    """Endpoint REST parametrizado por ciudad."""
    normalized = normalize_city_key(city)
    if city.strip().lower().replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u") not in CITIES:
        return (
            jsonify(
                {
                    "error": "Ciudad no soportada",
                    "requested": city,
                    "supported_cities": list(CITIES.keys()),
                }
            ),
            404,
        )
    return jsonify(get_weather_report(normalized)), 200


@app.route("/api/cities", methods=["GET"])
def api_cities():
    """Lista las ciudades disponibles en el servicio."""
    payload = [
        {
            "key": k,
            "name": v["name"],
            "department": v["department"],
            "altitude_m": v["altitude_m"],
        }
        for k, v in CITIES.items()
    ]
    return jsonify({"count": len(payload), "cities": payload}), 200


@app.route("/health", methods=["GET"])
def health():
    """Endpoint de diagnóstico para monitoreo y verificación del contenedor."""
    return (
        jsonify(
            {
                "status": "ok",
                "service": "colombia-weather-service",
                "version": APP_VERSION,
                "hostname": socket.gethostname(),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200,
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
