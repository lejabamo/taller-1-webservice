"""Pruebas unitarias e integración básica para el servicio web del Taller 1."""

import unittest

from app import app


class WeatherWebServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_health_endpoint(self) -> None:
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "colombia-weather-service")

    def test_cities_endpoint(self) -> None:
        resp = self.client.get("/api/cities")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertGreaterEqual(data["count"], 5)

    def test_weather_city_endpoint(self) -> None:
        resp = self.client.get("/api/weather/popayan")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["city_key"], "popayan")
        self.assertIn("summary_7d", data)
        self.assertEqual(len(data["daily"]), 7)

    def test_weather_invalid_city_returns_404(self) -> None:
        resp = self.client.get("/api/weather/ciudad_inexistente")
        self.assertEqual(resp.status_code, 404)

    def test_home_html_renders(self) -> None:
        resp = self.client.get("/?city=cali")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("Santiago de Cali", html)
        self.assertIn("Monitor Climático de Colombia", html)


if __name__ == "__main__":
    unittest.main()
