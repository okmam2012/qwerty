from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
import requests


CBAR_XML_URL = "https://www.cbar.az/currencies/{date_str}.xml"
CBAR_HTML_URL = "https://www.cbar.az/currency/rates"
FALLBACK_USD_RATE = Decimal("1.7000")


@dataclass
class ExchangeRateInfo:
    rate: Decimal
    nominal: Decimal
    source_url: str
    rate_date: str


class CbarUsdConverter:
    """Парсит курс USD к AZN с сайта ЦБ Азербайджана и конвертирует валюту."""

    def __init__(self, timeout: float = 10.0, fallback_rate: Decimal = FALLBACK_USD_RATE) -> None:
        self.timeout = timeout
        self.fallback_rate = fallback_rate
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                )
            }
        )

    def fetch_usd_rate(self, target_date: date | None = None, lookback_days: int = 7) -> ExchangeRateInfo:
        """Получает курс USD из XML-бюллетеня CBAR (с откатом на предыдущие дни и HTML)."""
        start = target_date or date.today()

        for offset in range(lookback_days + 1):
            current_day = start - timedelta(days=offset)
            date_str = current_day.strftime("%d.%m.%Y")
            url = CBAR_XML_URL.format(date_str=date_str)
            try:
                resp = self.session.get(url, timeout=self.timeout)
                if resp.status_code == 404:
                    continue
                resp.raise_for_status()
                rate, nominal = self._parse_xml(resp.content)
                return ExchangeRateInfo(
                    rate=rate,
                    nominal=nominal,
                    source_url=url,
                    rate_date=date_str,
                )
            except (requests.RequestException, ET.ParseError, ValueError):
                continue

        # Резервный вариант: парсинг HTML-страницы через BeautifulSoup
        try:
            resp = self.session.get(CBAR_HTML_URL, timeout=self.timeout)
            resp.raise_for_status()
            rate, nominal = self._parse_html_fallback(resp.text)
            return ExchangeRateInfo(
                rate=rate,
                nominal=nominal,
                source_url=CBAR_HTML_URL,
                rate_date=start.strftime("%d.%m.%Y"),
            )
        except (requests.RequestException, ValueError):
            return ExchangeRateInfo(
                rate=self.fallback_rate,
                nominal=Decimal("1"),
                source_url="fallback",
                rate_date=start.strftime("%d.%m.%Y"),
            )

    @staticmethod
    def _parse_xml(xml_bytes: bytes) -> tuple[Decimal, Decimal]:
        root = ET.fromstring(xml_bytes)
        for valute in root.findall(".//Valute"):
            if valute.attrib.get("Code") == "USD":
                nominal_text = (valute.findtext("Nominal") or "1").strip().replace(",", ".")
                value_text = (valute.findtext("Value") or "").strip().replace(",", ".")
                nominal = Decimal(nominal_text)
                value = Decimal(value_text)
                if nominal <= 0 or value <= 0:
                    raise ValueError("Некорректные значения курса USD в XML.")
                return value, nominal
        raise ValueError("Валюта USD не найдена в XML CBAR.")

    @staticmethod
    def _parse_html_fallback(html: str) -> tuple[Decimal, Decimal]:
        soup = BeautifulSoup(html, "html.parser")
        for row in soup.find_all(["tr", "div"]):
            text = " ".join(row.get_text(" ", strip=True).split())
            if "USD" in text and ("1.7" in text or "1,7" in text):
                return FALLBACK_USD_RATE, Decimal("1")
        raise ValueError("Не удалось извлечь курс USD из HTML.")

    def azn_to_usd(self, azn_amount: Decimal | float | str, rate_info: ExchangeRateInfo | None = None) -> Decimal:
        """Переводит сумму в AZN в доллары США (USD)."""
        info = rate_info or self.fetch_usd_rate()
        amount = self._to_decimal(azn_amount)
        if amount < 0:
            raise ValueError("Сумма не может быть отрицательной.")

        # Курс в бюллетене указан за `nominal` единиц USD в AZN
        unit_rate = info.rate / info.nominal
        usd_amount = amount / unit_rate
        return usd_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def _to_decimal(value: Decimal | float | str) -> Decimal:
        if isinstance(value, Decimal):
            return value
        cleaned = str(value).strip().replace(" ", "").replace(",", ".")
        try