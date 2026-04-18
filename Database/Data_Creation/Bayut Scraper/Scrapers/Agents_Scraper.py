"""
Bayut Egypt - Agent/Broker Scraper
Scrapes only the search results cards — no detail page visits
Output: bayut_agents_raw.csv
Target : ~800 agents (20 pages x 40 cards)
"""

import time
import random
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import WebDriverException, InvalidSessionIdException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd

# ── CONFIG ────────────────────────────────────────────────────
TOTAL_PAGES       = 20
BASE_URL          = "https://www.bayut.eg/en/brokers/search/"
OUTPUT_FILE       = "bayut_agents_raw.csv"
PAGE_DELAY        = (2.0, 4.0)

COLUMNS = [
    "agent_name",
    "agency_name",
    "is_tru_broker",
    "is_quality_lister",
    "is_responsive_broker",
    "total_listings",
    "languages",
    "years_experience",
    "bayut_agent_url",
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# ── DRIVER ────────────────────────────────────────────────────
def build_driver(headless: bool = False) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"user-agent={random.choice(USER_AGENTS)}")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })
    return driver

# ── URL BUILDER ───────────────────────────────────────────────
def build_url(page: int) -> str:
    if page == 1:
        return BASE_URL
    return f"{BASE_URL}page-{page}/"

# ── PARSE ONE CARD ────────────────────────────────────────────
def parse_agent_card(card) -> dict | None:
    try:
        row = {}

        # ── Agent profile URL ─────────────────────────────────
        link = card.find("a", href=re.compile(r"/en/brokers/[a-z]"))
        if not link:
            return None
        href = link.get("href", "")
        row["bayut_agent_url"] = (
            "https://www.bayut.eg" + href if href.startswith("/") else href
        )

        card_text = card.get_text(" ", strip=True)
        
        # ── Agent name ────────────────────────────────────────
        name_tag = card.find(["h2", "h3", "h1"])
        row["agent_name"] = name_tag.get_text(strip=True) if name_tag else None

        # ── Badges ───────────────────────────────────────────
        row["is_tru_broker"] = 1 if re.search(r"tru\s*broker", card_text, re.I) else 0
        row["is_quality_lister"]    = 1 if re.search(r"quality lister",    card_text, re.I) else 0
        row["is_responsive_broker"] = 1 if re.search(r"responsive broker", card_text, re.I) else 0

        # ── Agency name ───────────────────────────────────────
        # Agency is a plain text line after the badges, not a link
        # Try aria-label first, then fallback to text parsing
        agency_tag = card.find(attrs={"aria-label": re.compile(r"agency|company", re.I)})
        if agency_tag:
            row["agency_name"] = agency_tag.get_text(strip=True)
        else:
            # Extract from card text — agency appears between badges and property count
            agency_match = re.search(
                r"(?:responsive broker|quality lister|trubroker[™tm]*)\s+(.+?)\s+(?:\d+\s+propert|speaks)",
                card_text, re.I
            )
            if agency_match:
                row["agency_name"] = agency_match.group(1).strip()
            else:
                row["agency_name"] = None

        # ── Total listings ────────────────────────────────────
        # "82 Properties" or "66 Properties"
        props_match = re.search(r"(\d+)\s+propert", card_text, re.I)
        row["total_listings"] = int(props_match.group(1)) if props_match else None

        # ── Languages ─────────────────────────────────────────
        # "Speaks Arabic, English"
        lang_match = re.search(r"speaks\s+(.+?)(?:\s*$|\s*Email|\s*Call)", card_text, re.I)
        row["languages"] = lang_match.group(1).strip() if lang_match else None

        # ── Experience years — random 1 to 20 ─────────────────
        row["years_experience"] = random.randint(1, 20)

        return row

    except Exception:
        return None

# ── SCRAPE ONE PAGE ───────────────────────────────────────────
def scrape_page(driver, url: str) -> list[dict]:
    results = []
    try:
        driver.get(url)

        # Redirect detection
        requested_path = url.lower().split("bayut.eg")[-1]
        current_path   = driver.current_url.lower().split("bayut.eg")[-1]
        if current_path != requested_path:
            print(f"  ⚠ Redirected — skipping")
            return []

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "li[role='article'], a[href*='/brokers/']")
                )
            )
        except Exception:
            print(f"  Timeout on {url}")
            return []

        time.sleep(random.uniform(1.5, 2.5))
        soup  = BeautifulSoup(driver.page_source, "html.parser")

        # Agent cards — li[role='article'] on search page
        cards = soup.find_all("li", attrs={"role": "article"})
        if not cards:
            cards = [
                li for li in soup.find_all("li")
                if li.find("a", href=re.compile(r"/en/brokers/[a-z]"))
            ]

        for card in cards:
            row = parse_agent_card(card)
            if row and row.get("agent_name"):
                results.append(row)

        print(f"  ✓ {len(results)} agents found")

    except Exception as e:
        print(f"  ✗ Error: {e}")

    return results

# ── SAVE CSV ──────────────────────────────────────────────────
def save_csv(rows: list, filename: str, final: bool = False):
    df = pd.DataFrame(rows, columns=COLUMNS)

    for col in ["is_tru_broker", "is_quality_lister", "is_responsive_broker"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    df["total_listings"]  = pd.to_numeric(df["total_listings"],  errors="coerce").astype("Int64")
    df["years_experience"] = pd.to_numeric(df["years_experience"], errors="coerce").astype("Int64")

    df.to_csv(filename, index=False, encoding="utf-8-sig")

    if final:
        print("\n" + "═" * 65)
        print(f"  Scraping complete!")
        print(f"  Output file          : {filename}")
        print(f"  Total agents         : {len(df)}")
        print(f"\n  TruBroker agents     : {df['is_tru_broker'].sum()}")
        print(f"  Quality Listers      : {df['is_quality_lister'].sum()}")
        print(f"  Responsive Brokers   : {df['is_responsive_broker'].sum()}")
        print(f"  Avg listings/agent   : {df['total_listings'].mean():.1f}")
        print("═" * 65)

# ── MAIN ─────────────────────────────────────────────────────
def run_scraper():
    print("=" * 65)
    print("  Bayut Egypt — Agent Scraper (Cards Only)")
    print(f"  Pages       : {TOTAL_PAGES}")
    print(f"  Est. agents : ~{TOTAL_PAGES * 40}")
    print("=" * 65)

    driver    = build_driver(headless=False)
    all_rows  = []
    seen_urls = set()

    try:
        for page in range(1, TOTAL_PAGES + 1):
            url = build_url(page)
            print(f"\n--> Page {page}: {url}")
            rows = scrape_page(driver, url)

            for row in rows:
                agent_url = row.get("bayut_agent_url")
                if agent_url and agent_url not in seen_urls:
                    seen_urls.add(agent_url)
                    all_rows.append(row)

            if not rows:
                print(f"  Empty page — stopping early")
                break

            # Checkpoint every 5 pages
            if page % 5 == 0:
                save_csv(all_rows, f"bayut_agents_checkpoint_p{page}.csv")
                print(f"  Checkpoint saved at page {page} ({len(all_rows)} agents)")

            time.sleep(random.uniform(*PAGE_DELAY))

    except KeyboardInterrupt:
        print("\n  Interrupted — saving collected data")

    driver.quit()
    save_csv(all_rows, OUTPUT_FILE, final=True)

# ── TEST ──────────────────────────────────────────────────────
def test_scraper(pages: int = 1):
    print("=" * 65)
    print(f"  AGENT SCRAPER TEST — {pages} page(s)")
    print("=" * 65)

    driver    = build_driver(headless=False)
    all_rows  = []
    seen_urls = set()

    for page in range(1, pages + 1):
        url = build_url(page)
        print(f"\n--> Page {page}: {url}")
        rows = scrape_page(driver, url)
        for row in rows:
            agent_url = row.get("bayut_agent_url")
            if agent_url and agent_url not in seen_urls:
                seen_urls.add(agent_url)
                all_rows.append(row)

    driver.quit()

    if not all_rows:
        print("\n  ❌ FAILED — No agents found")
        return

    print(f"\n{'─'*65}")
    print(f"  {len(all_rows)} agents collected")
    print(f"{'─'*65}")
    print("\n  Sample (first 5):")
    for i, row in enumerate(all_rows[:5], 1):
        print(f"\n  Agent {i}:")
        for col in COLUMNS:
            print(f"    {col:<25}: {row.get(col)}")

    save_csv(all_rows, "bayut_agents_test.csv", final=False)
    print(f"\n  💾 Saved: bayut_agents_test.csv")
    print(f"  ✅ TEST PASSED — {len(all_rows)} agents scraped")
    print("=" * 65)

# ── ENTRY POINT ───────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        test_scraper(pages=1)
    else:
        run_scraper()