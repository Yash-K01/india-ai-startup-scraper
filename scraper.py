import requests
import pandas as pd
from playwright.sync_api import sync_playwright
import re
import json

DATA_URL = "https://indiaaistartups.com/data/startups.json"

response = requests.get(DATA_URL, timeout=30)
response.raise_for_status()

data = response.json()

startups = data["startups"]

print("Total records available:", len(startups))

records = []

for startup in startups[:100]:
    records.append({
        "name": startup.get("name"),
        "website": startup.get("website"),
        "sector": ", ".join(startup.get("sectors", [])),
        "location": startup.get("city"),
        "description": startup.get("about"),
        "profile_url": startup.get("url"),
        "source_url": startup.get("source"),
        "founded": startup.get("founded")
    })

df = pd.DataFrame(records)

df.to_csv("startups.csv", index=False, encoding="utf-8-sig")

print("\nCSV created successfully!")
print("Records collected:", len(df))

with sync_playwright() as p:

    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    page.goto(
        "https://indiaaistartups.com/map",
        wait_until="networkidle",
        timeout=60000
    )

    page.locator("svg").first.wait_for()

    print("\nPlaywright Map Inspection")
    print("Page title:", page.title())

    main_text = page.locator("main").inner_text()

    city_records = []

    for line in main_text.splitlines():
        match = re.search(
            r"^\s*\d{2}\s+(.+?)\s+(\d+)\s*$",
            line
        )

        if match:
            city_records.append({
                "city": match.group(1).strip(),
                "startup_count": int(match.group(2))
            })

    city_df = pd.DataFrame(city_records)
    city_df.to_csv(
        "map_city_counts.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("Cities extracted:", len(city_records))
    print(city_df)

    svg_data = page.locator("svg").evaluate_all("""
        svgs => svgs.map((svg, index) => ({
            index: index,
            title: svg.querySelector("title")?.textContent || "",
            ariaLabel: svg.getAttribute("aria-label"),
            role: svg.getAttribute("role"),
            text: svg.textContent.trim(),
            circles: svg.querySelectorAll("circle").length,
            paths: svg.querySelectorAll("path").length
        }))
    """)

    with open("map_svg_inspection.json", "w", encoding="utf-8") as f:
        json.dump(svg_data, f, indent=4, ensure_ascii=False)

    page.screenshot(
        path="playwright_map.png",
        full_page=True
    )

    browser.close()

print("\nPlaywright extraction completed.")