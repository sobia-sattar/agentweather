"""Open the public dashboard like a stranger would: new browser, no account, no cookies.

Checks that every page renders real content and shows no error. Saves screenshots to ./shots.
Usage: python scripts/check_dashboard.py https://agentweather-pk.streamlit.app
"""
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = {"": ["Weather report", "Alerts", "Next 24 hours", "Humidity", "UV index", "Wind", "Precipitation", "AQI"],
         "history": ["hourly records from", "Data quality"], "models": ["Selected models", "RMSE", "Champion and challenger"],
         "drivers": ["Average effect on the forecast"], "drift": ["Data drift", "Model drift"],
         "agents": ["Forecast Agent", "Alert Agent", "Weather Report Agent", "Drift Agent", "Failed calls"]}
ERRORS = ["Traceback", "ModuleNotFoundError", "This app has encountered an error", "Could not download results",
          "Oh no.", "You do not have access"]


def text_of(page) -> str:
    out = []
    for frame in page.frames:
        try:
            out.append(frame.locator("body").inner_text(timeout=2000))
        except Exception:
            continue
    return "\n".join(out)


def main(base: str) -> int:
    shots, failed = Path("shots"), 0
    shots.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1360, "height": 1800})
        page = context.new_page()
        for path, wanted in PAGES.items():
            page.goto(f"{base.rstrip('/')}/{path}", timeout=90000)
            deadline, text, missing = time.time() + 180, "", wanted
            while time.time() < deadline and missing:
                for frame in page.frames:              # a free app that has slept shows a wake-up button
                    button = frame.get_by_role("button", name=re.compile("get this app back up", re.I))
                    if button.count():
                        button.first.click()
                time.sleep(3)
                text = text_of(page)
                missing = [w for w in wanted if w not in text]
            time.sleep(4)
            page.screenshot(path=shots / f"{path or 'today'}.png")
            errors = [e for e in ERRORS if e in text]
            ok = not missing and not errors
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'} /{path} missing={missing} errors={errors}")
            if path == "":
                print("\n".join("    " + line for line in text.splitlines() if line.strip())[:1500])
        browser.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
