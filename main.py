from __future__ import annotations

import signal
import threading
import time

from db import WeatherDatabase
from scraper import BakuWeatherScraper


INTERVAL_SECONDS = 30 * 60


def run_monitor(interval_seconds: int = INTERVAL_SECONDS) -> None:
    db = WeatherDatabase("weather_baku.db")
    scraper = BakuWeatherScraper()
    stop_event = threading.Event()

    def handle_stop(signum: int, frame: object) -> None:
        print("\nОстановка мониторинга...")
        stop_event.set()

    signal.signal(signal.SIGINT, handle_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_stop)

    print(f"Мониторинг запущен. Интервал обновления: {interval_seconds // 60} мин. Для выхода нажмите Ctrl+C.")

    while not stop_event.is_set():
        started_at = time.monotonic()
        try:
            temp_c = scraper.fetch_temperature_c()
            db.insert_temperature(temp_c)
            latest_ts, latest_temp = db.get_latest(limit=1)[0]
            print(f"[{latest_ts}] Баку: {latest_temp:.1f} °C — сохранено в SQLite.")
        except Exception as exc:
            print(f"[Ошибка] Не удалось обновить погоду: {exc}")

        elapsed = time.monotonic() - started_at
        remaining = max(0.0, interval_seconds - elapsed)
        if stop_event.wait(timeout=remaining):
            break

    print("Работа завершена.")


if __name__ == "__main__":
    run_monitor()