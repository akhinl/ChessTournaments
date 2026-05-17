import os
import re
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

KCA_URL = "https://keralachessassociation.com/events"


def fetch_events() -> list[dict]:
    resp = requests.get(KCA_URL, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    tables = soup.find_all("table")
    if not tables:
        return []

    today = datetime.now().date()
    cutoff = today + timedelta(days=90)
    events = []

    for table in tables:
        for row in table.find_all("tr")[1:]:
            cells = row.find_all("td")
            if len(cells) < 6:
                continue

            event_type = cells[0].get_text(strip=True)
            name_cell = cells[2].get_text(strip=True)
            date_text = cells[3].get_text(strip=True)
            district = cells[4].get_text(strip=True)

            name = re.sub(r"(Upcoming|Completed|Ongoing).*", "", name_cell).strip()

            try:
                start_str = date_text.split(" - ")[0].strip()
                end_part = date_text.split(" - ")[1].strip() if " - " in date_text else start_str
                year_match = re.search(r"\d{4}", end_part)
                year = year_match.group() if year_match else str(today.year)
                start_date = datetime.strptime(f"{start_str}, {year}", "%b %d, %Y").date()
            except (ValueError, IndexError):
                start_date = today

            if start_date < today or start_date > cutoff:
                continue

            link_tag = row.find("a")
            link = link_tag["href"] if link_tag else ""

            events.append({
                "type": event_type,
                "name": name,
                "date": date_text,
                "venue": district,
                "link": link,
            })

    return events


def format_telegram_message(events: list[dict]) -> str:
    if not events:
        return "No upcoming Kerala Chess Association events found in the next 90 days."

    lines = ["\u265a <b>Kerala Chess Association \u2014 Upcoming Events (Next 90 Days)</b>\n"]
    for i, e in enumerate(events, 1):
        lines.append(
            f"<b>{i}. {e['name']}</b>\n"
            f"   \U0001f4c5 {e['date']}\n"
            f"   \U0001f4cd {e['venue']}\n"
            f"   \U0001f3f7 {e['type']}\n"
            f"   \U0001f517 {e['link']}\n"
        )
    return "\n".join(lines)


def send_telegram(message: str) -> None:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=30,
    )
    resp.raise_for_status()


def main() -> None:
    events = fetch_events()
    message = format_telegram_message(events)
    send_telegram(message)
    print(f"Sent {len(events)} events to Telegram.")


if __name__ == "__main__":
    main()
