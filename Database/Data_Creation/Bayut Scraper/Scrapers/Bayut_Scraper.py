"""
Bayut Egypt - Property Scraper 
Scrapes apartments, Villas, Studios (Sale/Rent) across Cairo, Giza, Alexandria
Output: bayut_properties_raw.csv
"""

import time
import random
import csv
import os
import re
from datetime import date
from datetime import datetime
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

CITIES = ["cairo", "giza", "alexandria","matruh","suez"]
PROPERTY_TYPES = ["apartments", "villas" ,"chalet"]  # # studio --> apartment with 0 beds
PURPOSES       = ["for-sale", "for-rent"]
PAGE_PER_COMBO = 3

# Neighborhood 
# Format: ("bayut-url-slug", "DB Neighborhood Name", city_id)
NEIGHBORHOODS = [
    ("downtown-cairo","Downtown Cairo",1,"cairo"),
    ("new-cairo-1st-settlement","1st Settlement",1,"cairo"),
    ("new-cairo-3rd-settlement","3rd Settlement",1,"cairo"),
    ("new-cairo-5th-settlement-south-of-academy-2","South of Academy",1,"cairo"),
    ("obour-city","Obour City",1, "cairo"),
    ("6th-of-october-dreamland","Dreamland Compound",2, "giza"),
    ("6th-of-october-al-motamayez-district","Al Motamayez District", 2, "giza"),
    ("sidi-beshr",        "Sidi Beshr",        3, "alexandria"),
    ("borg-al-arab",      "Borg al-Arab",      3, "alexandria"),
    ("glim",              "Glim",             3, "alexandria"),
    ("smoha",             "Smoha",            3, "alexandria"),
    ("montazah",          "Montazah",           3, "alexandria"),
    ("loran",         "Loran",         3, "alexandria"),
    ("kafr-abdo",         "Kafr Abdo",         3, "alexandria"),
    ("north-coast-sidi-abdel-rahman-hacienda-bay","Hacienda Bay",4, "matruh"),
    ("north-coast-alamein-2-marina-1-2","Marina 1",4, "matruh"),
    ("north-coast-sidi-abdel-rahman-marassi","Marassi", 4, "matruh"),
    ("north-coast-sidi-abdel-rahman-amwaj", "Amwaj", 4, "matruh"),
    ("north-coast-alamein-2-porto-marina-2","Porto Marina",4, "matruh"),
    ("north-coast-sidi-abdel-rahman", "Sidi Abdel Rahman", 4, "matruh"),
    ("north-coast-alamein-2-new-alamein-city","New Alamein City", 4, "matruh"),
    ("ain-sukhna","Mountain View Sokhna", 5, "suez"),
    ("ain-sukhna-al-galala-city","Al Galala City",5, "suez"),
    ("ain-sukhna-porto-sokhna","Porto Sokhna",5, "suez"),
    ("ain-sukhna-il-monte-galala","Il Monte Galala",5, "suez"),
]

NEIGHBORHOOD_PROJECTS = {
    "maadi":              {"promenade maadi"},
    "heliopolis":         {"marriott residence"},
    "nasr city":          {"tag sultan"},
    "katameya":           {"stone park compound", "katameya heights compound","katameya residence compound"},
    "rehab city":         {"al rehab city"},
    "5th settlement":     {"palm hills new cairo compound", "fifth square compound",
                           "mivida compound", "hyde park new cairo compound","mountain view icity compound"},
    "mostakbal city":     {"bloomfields", "la mirada", "sarai"},
    "new capital city":   {"noor city", "il bosco"},
    "sheikh zayed":       {"sodic east", "new zayed", "zed west compound", "elysium"},
    "hadayek october":    {"rock eden", "sun capital"},
    "westown area":       {"sodic westown compound"},
    "beverly hills":      {"beverly hills compound"},
    "october gardens":    {"garden hills compound"},
    "hacienda bay":       {"hacienda bay"},
    "marassi":            {"marassi"},
    "amwaj":              {"amwaj"},
    "marina 1":             {"marina 1"},
    "new alamein city":        {"new alamein city"},
    "mountain view sokhna": {"telal sokhna", "azha", "the groove", "la vista gardens"},
    "al galala city":        {"al galala city"},
    "porto sokhna":       {"porto sokhna"},
    "il monte galala":    {"il monte galala"},
}

STANDALONE_ONLY_NEIGHBORHOODS = {
    n.lower() for _, n, _id, _city in NEIGHBORHOODS
    if n.lower() not in NEIGHBORHOOD_PROJECTS
}

# delay to avoid being banned from the site
SEARCH_PAGE_DELAY = (2.0, 4.0)
DETAIL_PAGE_DELAY = (2.5, 4.5)
OUTPUT_FILE = "bayut_properties_raw.csv"
COLUMNS = [
    "source_platform",      # always "Bayut"
    "city_id",                 # 1 -> Cairo / 2 -> Giza / 3 -> Alexandria / 4 -> NC / 5 -> Sokhna
    "neighborhood",         # example: "New Cairo"
    "project_name",
    "property_type",        # Apartment / Villa / Studio
    "listing_purpose",      # Sale / Rent
    "price_egp", "down_payment_egp","size_sqm","bedrooms","bathrooms",
    "rent_period",   # Monthly / Daily / Weekly / Yearly — NULL for sale 
    "floor_number",         
    "is_furnished",         
    "completion_status",     # Off-Plan / Ready
    "ownership_type",        # Primary / Resale
    "has_parking","has_pool","has_gym","has_security","has_elevator","has_balcony", "has_central_ac",
    "listing_date",         # date scraped (today)
    "listing_status",       # always "Active" 
    "bayut_property_id",    # extracted from URL for deduplication
    "bayut_url",            # full listing URL
    "monthly_rent_egp",
]


#--------------------------------------------------------------
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

def build_driver(headless: bool = True) -> webdriver.Chrome:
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
#---------------------------------------------------------

def build_url(city_slug: str, neighborhood_slug: str,prop_type: str, purpose: str, page: int) -> str:
    """
        → https://www.bayut.eg/en/cairo/apartments-for-sale-in-garden-city/
      cairo / garden-city / apartments / for-sale / page 2
        → https://www.bayut.eg/en/cairo/apartments-for-sale-in-garden-city/page-2/
    """
    base = f"https://www.bayut.eg/en/{city_slug}/{prop_type}-{purpose}-in-{neighborhood_slug}/"
    if page > 1:
        base += f"page-{page}/"
    return base
 
def scrape_search_page(driver, url: str, neighborhood_name: str, city_id: int,
                       prop_type: str, purpose: str) -> list[dict]:
    """
    Load one search results page, extract lightweight data from listing cards.
    Returns list of partial dicts — will be enriched in Phase 2.
    """
    results = []
    try:
        driver.get(url)

        # ── DETECT REDIRECT ───────────────────────────────────
        requested_path = url.lower().split("bayut.eg")[-1]
        current_path   = driver.current_url.lower().split("bayut.eg")[-1]
        if current_path != requested_path:
            print(f"  ⚠ Redirected — 0 real listings, skipping")
            return []
        # ─────────────────────────────────────────────────────

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "li[role='article'][aria-label='Listing'], article")
                )
            )
        except Exception:
            print(f"  Timeout waiting for listings on {url}")
            return []

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(1)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)
        time.sleep(random.uniform(1.0, 2.0))

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # ── GET ALL LISTING CARDS ──────────────────────────────
        all_cards = soup.find_all(
            "li", attrs={"role": "article", "aria-label": "Listing"}
        )
        if not all_cards:
            all_cards = soup.find_all("article")

        # Use Bayut's "1 to N of total" counter to trim discover more
        real_count  = len(all_cards)
        count_match = re.search(
            r"1\s+to\s+(\d+)\s+of\s+\d+",
            soup.get_text(" ", strip=True)
        )
        if count_match:
            real_count = int(count_match.group(1))

        cards = all_cards[:real_count]

        if real_count < len(all_cards):
            print(f"  ℹ {real_count} real / {len(all_cards)} total "
                  f"(discover more trimmed)")
        # ───────────────────────────────────────────────────────

        for card in cards:
            row = parse_listing_card(
                card, neighborhood_name, city_id, prop_type, purpose
            )
            if row and row.get("price_egp"):
                results.append(row)

        print(f"  ✓ {len(results)} real cards found")

    except Exception as e:
        print(f"  ✗ Error scraping search page: {e}")

    return results
#  function for parsing the price
def parse_price(text:str) -> float:
    "convert price string to float EGP 5,500,000 --> 5500000.0 to be stored in the Database"
    if not text :
        return None
    text = text.strip()
    # Remove currency (EGP)
    text = re.sub(r"EGP\s*", "", text, flags=re.IGNORECASE).strip()
    # if no commas (e.g. "2.5M" not "2,500,000")
    if "," not in text:
        multipliers = {"B": 1_000_000_000, "M": 1_000_000, "K": 1_000}
        for suffix, mult in multipliers.items():
            match = re.search(rf"^([\d.]+)\s*{suffix}$", text, re.IGNORECASE)
            if match:
                return float(match.group(1)) * mult
    
    # number with commas — "10,680,000"
    text = text.replace(",", "").strip()
    match = re.search(r"[\d.]+", text)
    return float(match.group()) if match else None

def parse_listing_card(card,neighborhood_name: str,city_id: int,prop_type:str,purpose:str) -> dict |None:
    """
    Parse a single property card from the search results page. returns a dict matching COLUMNS, or None if parsing fails.
    """
    try:
        row = {}
        row["source_platform"] = "Bayut"
        row["city_id"] = city_id
        row["neighborhood"] = neighborhood_name 
        row["_reject"] = False  
        row["listing_purpose"] =  "Sale" if purpose == "for-sale" else "Rent"
        row["listing_date"] = str(date.today())
        row["listing_status"] = "Active"

        # URL & ID
        link = card.find("a", href=re.compile(r"/property/details"))
        if not link:
            return None
        href = link.get("href", "")
        row["bayut_url"] = (
            "https://www.bayut.eg" + href if href.startswith("/") else href
        )
        id_match = re.search(r"details-(\d+)" , href)
        row["bayut_property_id"] = id_match.group(1) if id_match else None

        # all text in the card
        card_text = card.get_text(" ", strip=True)

        # PRICE
        price_match = re.search(r"EGP\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:M|K|B)?",card_text, re.IGNORECASE)
        row["price_egp"] = parse_price(price_match.group(0)) if price_match else None

        # RENT PERIOD
        row["rent_period"] = None
        if purpose == "for-rent":
            period_match = re.search(
                r"/\s*(month|monthly|day|daily|week|weekly|year|yearly|night)",
                card_text, re.IGNORECASE
            )
            if period_match:
                period = period_match.group(1).lower()
                period_map = {
                    "month": "Monthly", "monthly": "Monthly",
                    "day":   "Daily",   "daily":   "Daily",
                    "week":  "Weekly",  "weekly":  "Weekly",
                    "year":  "Yearly",  "yearly":  "Yearly",
                    "night": "Daily",
                }
                row["rent_period"] = period_map.get(period, None)
            

        # DOWNPAYMENT
        if purpose == "for-sale":
            dp_match = re.search(r"[Dd]own\s*[Pp]ayment[:\s]*EGP\s*([\d,]+)" , card_text)
            if dp_match:
                row["down_payment_egp"] = float(dp_match.group(1).replace(",", ""))
        else:
            row["down_payment_egp"] = None

        # #NEIGHBORHOOD
        # # example: "Obour City, Cairo" — we need only the part before the comma
        # loc_match = re.search(rf"{city.capitalize()}\s*[>\/]\s*([A-Za-z\s\-']+)\s*[>\/]",card_text, re.IGNORECASE)
        # if loc_match:
        #     row["neighborhood"] = loc_match.group(1).strip()
 
        # SIZE
        size_match = re.search(r"([\d,]+(?:\.\d+)?)\s*Sq\.\s*M", card_text, re.IGNORECASE)
        if size_match:
            row["size_sqm"] = float(size_match.group(1).replace(",", ""))

        #BEDROOMS
        beds_match = re.search(r"(\d+)\s*(?:Bed|BR|bed)", card_text, re.IGNORECASE)
        if beds_match:
            row["bedrooms"] = int(beds_match.group(1))
        elif re.search(r"\bstudio\b", card_text, re.IGNORECASE):
            row["bedrooms"] = 0

        #BATHROOMS
        baths_match = re.search(r"(\d+)\s*Bath", card_text, re.IGNORECASE)
        if baths_match:
            row["bathrooms"] = int(baths_match.group(1))

        # Property type
        if row.get("bedrooms") == 0 or re.search(r"\bstudio\b", card_text, re.IGNORECASE):
            row["property_type"] = "Studio"
        elif prop_type in ("villas", "chalet"):   # ← chalet maps to Villa
            row["property_type"] = "Villa"
        else:
            row["property_type"] = "Apartment"

        return row 
    
    except Exception:
        return None

def from_detail (driver, row: dict) -> dict:
    "visit the property details page to extract the needed data"
    url = row.get("bayut_url")
    if not url:
        return row
    
    try:
        
        driver.get(url)
        time.sleep(random.uniform(2.0,3.5))
        soup = BeautifulSoup(driver.page_source,"html.parser")
        full_text = soup.get_text(" ",strip=True)

        # After full_text is created, add:
        try:
            date_tag = soup.find(attrs={"aria-label": re.compile(r"date", re.I)})
            if date_tag:
                date_text = date_tag.get_text(strip=True)
                parsed_date = datetime.strptime(date_text, "%d %B %Y")
                row["listing_date"] = parsed_date.strftime("%Y-%m-%d")
        except Exception:
            pass

        # Extract rent period from detail page
        if row.get("listing_purpose") == "Rent":
            period_match = re.search(
                r"/\s*(month|monthly|day|daily|week|weekly|year|yearly|night)"
                r"|per\s+(month|day|week|year|night)"
                r"|(monthly|daily|weekly|yearly|nightly)\s+rent",
                full_text, re.IGNORECASE
            )
            if period_match:
                # Get first non-None group
                period_raw = next(
                    (g.lower() for g in period_match.groups() if g is not None), None
                )
                period_map = {
                    "month": "Monthly", "monthly": "Monthly",
                    "day":   "Daily",   "daily":   "Daily",
                    "week":  "Weekly",  "weekly":  "Weekly",
                    "year":  "Yearly",  "yearly":  "Yearly",
                    "night": "Daily",   "nightly": "Daily",
                }
                row["rent_period"] = period_map.get(period_raw, "Monthly")
            elif not row.get("rent_period"):
                # Only default to Monthly if we couldn't find it anywhere
                row["rent_period"] = "Monthly"

        # project name
        # Project name + discover more filter
        header_tag = soup.find(attrs={"aria-label": "Property header"})
        if header_tag:
            header_text = header_tag.get_text(strip=True)
            parts       = [p.strip() for p in header_text.split(",")]
            first_part  = parts[0].strip() if parts else ""
            first_lower = first_part.lower()
            nbhd_lower  = row.get("neighborhood", "").lower()

            if first_lower == nbhd_lower:
                # Standalone property — first part IS the neighborhood ✅
                row["project_name"] = None

            elif nbhd_lower in STANDALONE_ONLY_NEIGHBORHOODS:
                # Standalone-only neighborhood but first part is NOT the neighborhood
                # → definitely a discover more card ❌
                row["_reject"] = True

            elif first_lower in {p.lower() for p in NEIGHBORHOOD_PROJECTS.get(nbhd_lower, set())}:
                # Known project for this neighborhood ✅
                clean = re.sub(
                    r"\s*(compound|tower|project|phase\s*\d+)$",
                    "", first_part, flags=re.IGNORECASE
                ).strip()
                row["project_name"] = clean

            else:
                # Not the neighborhood, not a known project here
                # → discover more card ❌
                row["_reject"] = True

        # Property Information Table
        # furnished & unfurnished
        propinfo_text = full_text.lower()
        if  "furnished" in propinfo_text:
            row["is_furnished"] = 0
            furn_match = re.search(r"furnish\w*[:\s]+(furnished|unfurnished)", full_text, re.IGNORECASE)
            if furn_match:
                row["is_furnished"] = 1 if furn_match.group(1).lower() == "furnished" else 0
            elif re.search(r"\bfurnished\b", full_text, re.IGNORECASE) and not re.search(r"\bunfurnished\b", full_text, re.IGNORECASE):
                row["is_furnished"] = 1

        if not row.get("bedrooms"):
            beds_match = re.search(r"(\d+)\s*(?:Bed|BR)", full_text, re.IGNORECASE)
            if beds_match:
                row["bedrooms"] = int(beds_match.group(1))

        if not row.get("bathrooms"):
            baths_match = re.search(r"(\d+)\s*(?:Bath|BA)", full_text, re.IGNORECASE)
            if baths_match:
                row["bathrooms"] = int(baths_match.group(1))

        
        # completion status
        if row.get("listing_purpose") == "Sale":
            if re.search(r"\boff.plan\b|\bof plan\b",full_text,re.IGNORECASE):
                row["completion_status"] = "Off-Plan"
            elif re.search(r"\bready\b|\bcompletion\s*:\s*ready\b", full_text, re.IGNORECASE):
                row["completion_status"] = "Ready"
            else:
                row["completion_status"] = "Ready" 
        else:
            row["completion_status"] = None  

        # Ownership type
        if row.get("listing_purpose") == "Sale":
            ownership_label = soup.find(string=re.compile(r"^Ownership$", re.I))
            if ownership_label:
                # Get the next sibling span which contains the value
                parent = ownership_label.find_parent()
                if parent:
                    siblings = parent.find_next_siblings()
                    for sib in siblings[:2]:
                        sib_text = sib.get_text(strip=True).lower()
                        if "resale" in sib_text or "secondary" in sib_text:
                            row["ownership_type"] = "Resale"
                            break
                        elif "primary" in sib_text:
                            row["ownership_type"] = "Primary"
                            break

            # Method 2: Fallback — only match "Resale" explicitly, default to Primary
            if not row.get("ownership_type"):
                if re.search(r"\bresale\b|\bsecondary\b", full_text, re.IGNORECASE):
                    row["ownership_type"] = "Resale"
                else:
                    row["ownership_type"] = "Primary"
        else:
            row["ownership_type"] = None

        
        # AMENITIES 
        amenity_text = full_text.lower()
        row["has_pool"] = 1 if re.search(r"\bswimming\s*pool\b|\bpool\b", amenity_text) else 0
        row["has_gym"] = 1 if re.search(r"\bgym\b|\bfitness\b|\bhealth\s*club\b", amenity_text) else 0
        row["has_parking"] = 1 if re.search(r"\bparking\b|\bgarage\b", amenity_text) else 0
        row["has_security"] = 1 if re.search(r"\bsecurity\b|\bguard\b|\b24/7\b|\bcctv\b", amenity_text) else 0
        row["has_elevator"] = 1 if re.search(r"\belevator\b|\blift\b", amenity_text) else 0
        row["has_balcony"] = 1 if re.search(r"\bbalcony\b|\bterrace\b", amenity_text) else 0
        row["has_central_ac"] = 1 if re.search(r"\bcentral\s*a/?c\b|\bcentral\s*air\b", amenity_text) else 0

        # Floor number (mn el description)
        floor_match = re.search(
            r"(?:floor|fl\.?)[:\s]*(\d+)"
            r"|(\d+)\s*(?:st|nd|rd|th)\s*floor"
            r"|[Dd]or[:\s]*(\d+)"
            r"|الدور[:\s]*(\d+)",
            full_text, re.IGNORECASE
        )
        if floor_match:
            # Get first non-None group
            floor_num = next(
                (int(g) for g in floor_match.groups() if g is not None), None
            )
            if floor_num is not None and 1 <= floor_num <= 50:
                row["floor_number"] = floor_num

    except (WebDriverException, InvalidSessionIdException):
        raise
    except Exception as e:
        print(f"  Detail page error for {url}: {e}")
    return row

def run_scraper():
    print("_" * 65)
    print("   Bayut Egypt Scraper")
    print(f"  Neighborhoods : {len(NEIGHBORHOODS)}")
    print(f"  Property types: {', '.join(PROPERTY_TYPES)}")
    print(f"  Purposes      : {', '.join(PURPOSES)}")
    print(f"  Pages/combo   : {PAGE_PER_COMBO}")
    print(f"  Est. listings : ~{len(NEIGHBORHOODS)*len(PROPERTY_TYPES)*len(PURPOSES)*PAGE_PER_COMBO*25}")
    print("_" * 65)
    driver   = build_driver(headless=False)
    phase1   = []    # rows from search pages
    seen_ids = set() # for deduplication

    # Phase 1 (Search results pages)

    print("\nPHASE 1 — Scraping search result pages...\n")
    try:  
        for slug, neighborhood_name, city_id, city_slug in NEIGHBORHOODS:
            for prop_type in PROPERTY_TYPES:
                for purpose in PURPOSES:
                    print(f"--> {neighborhood_name.upper()} | {prop_type} | {purpose}")
                    for page in range(1, PAGE_PER_COMBO + 1):
                        url = build_url(city_slug, slug, prop_type, purpose, page)
                        print(f"  Page {page}: {url}")
                        rows = scrape_search_page(
                            driver, url, neighborhood_name, city_id, prop_type, purpose
                        )
                        for row in rows:
                            pid = row.get("bayut_property_id")
                            if pid and pid in seen_ids:
                                continue
                            if pid:
                                seen_ids.add(pid)
                            phase1.append(row)

                        if not rows:
                            print(f"  Empty page — stopping early")
                            break

                    time.sleep(random.uniform(*SEARCH_PAGE_DELAY))

    except KeyboardInterrupt:
        print("\n Phase 1 interrupted by user — continuing with collected data")
 
    print(f"\n Phase 1 complete: {len(phase1)} unique listings collected")        

    # PHASE 2: Detail pages 
    print("\n PHASE 2 — Enriching from detail pages...\n")
    enriched = []
    i = 0
    while i < len(phase1):

        if i % 20 == 0 and i > 0:
            pause = random.uniform(20, 25)
            print(f"Taking a {pause:.0f}s break to avoid detection...")
            time.sleep(pause)

        row = phase1[i]
        url = row.get("bayut_url", "N/A")
        print(f"  [{i+1}/{len(phase1)}] {url[:70]}...")
        
        try:
            row = from_detail(driver, row)
            if row.pop("_reject", False):
                print(f"  ⚠ Rejected — discover more card")
                i += 1
                continue
            enriched.append(row)
            i += 1
            time.sleep(random.uniform(*DETAIL_PAGE_DELAY))
            # Checkpoint every 50 listings
            if i % 50 == 0:
                save_csv(enriched, f"bayut_checkpoint_{i}.csv")
                print(f"Checkpoint saved: bayut_checkpoint_{i}.csv")

        except (WebDriverException, InvalidSessionIdException):
            print(f"\n Chrome crashed at listing {i+1} — restarting driver...")
            try:
                driver.quit()
            except Exception:
                pass
            
            time.sleep(5)  # wait before restarting
            driver = build_driver(headless=False)
            print(f"Driver restarted — continuing from listing {i+1}")

    driver.quit()
    save_csv(enriched, OUTPUT_FILE, final=True)

def save_csv(rows: list, filename: str, final: bool = False):
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["price_egp"] = pd.to_numeric(df["price_egp"], errors="coerce")
    df["size_sqm"] = pd.to_numeric(df["size_sqm"],errors="coerce")
    df["bedrooms"] = pd.to_numeric(df["bedrooms"],errors="coerce").astype("Int64")
    df["bathrooms"] = pd.to_numeric(df["bathrooms"], errors="coerce").astype("Int64")
    df["floor_number"] = pd.to_numeric(df["floor_number"],errors="coerce").astype("Int64")
    df["down_payment_egp"]= pd.to_numeric(df["down_payment_egp"],errors="coerce")
 
    # BIT columns — fill missing with 0
    bit_cols = ["is_furnished","has_parking","has_pool","has_gym",
                "has_security","has_elevator","has_balcony","has_central_ac"]
    
    def normalize_to_monthly(row):
        if row["listing_purpose"] != "Rent" or pd.isna(row["price_egp"]):
            return None
        multipliers = {"Daily":30,"Weekly":4.33,"Monthly": 1,"Yearly": 1/12,}
        period = row.get("rent_period", "Monthly")
        return row["price_egp"] * multipliers.get(period, 1)
    
    df["monthly_rent_egp"] = df.apply(normalize_to_monthly, axis=1)

    for col in bit_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
 
    df.to_csv(filename, index=False, encoding="utf-8-sig")

    if final:
        print("\n" + "═" * 65)
        print(f"  Scraping complete!")
        print(f"  Output file  : {filename}")
        print(f"  Total rows   : {len(df)}")
        print(f"\n  By city:")
        print(df["city_id"].value_counts().to_string())
        print(f"\n  By property type:")
        print(df["property_type"].value_counts().to_string())
        print(f"\n  By purpose:")
        print(df["listing_purpose"].value_counts().to_string())
        print(f"\n  By completion status:")
        print(df["completion_status"].value_counts().to_string())
        print(f"\n  Amenity coverage (% of listings):")
        for col in ["has_parking","has_pool","has_gym","has_security","has_elevator"]:
            pct = df[col].mean() * 100
            print(f"    {col:<20}: {pct:.1f}%")
        print("═" * 65)
 
def test_scraper(num_neighborhoods: int = 2, pages: int = 1, detail_samples: int = 1):
    """
    Quick test — scrapes a small subset to verify extraction is working.
    
    num_neighborhoods : how many neighborhoods to test (default 2)
    pages             : pages per combo (default 1)
    detail_samples    : how many detail pages to enrich (default 3)
    
    Run with: python Bayut_Scraper.py --test
    """
    print("=" * 65)
    print("  SCRAPER TEST MODE")
    print(f"  Testing {num_neighborhoods} neighborhoods × "
          f"{len(PROPERTY_TYPES)} types × {len(PURPOSES)} purposes × {pages} page")
    print(f"  Then enriching {detail_samples} listings from detail pages")
    print("=" * 65)

    driver   = build_driver(headless=False)  # visible window so you can see it working
    phase1   = []
    seen_ids = set()

    # ── Phase 1: small subset ─────────────────────────────────
    test_neighborhoods = NEIGHBORHOODS[:num_neighborhoods]

    for slug, neighborhood_name, city_id, city_slug in test_neighborhoods:
        for prop_type in PROPERTY_TYPES:
            for purpose in PURPOSES:
                print(f"\n--> {neighborhood_name} | {prop_type} | {purpose}")
                url = build_url(city_slug, slug, prop_type, purpose, 1)
                print(f"  URL: {url}")
                rows = scrape_search_page(
                    driver, url, neighborhood_name, city_id, prop_type, purpose
                )
                for row in rows:
                    pid = row.get("bayut_property_id")
                    if pid and pid in seen_ids:
                        continue
                    if pid:
                        seen_ids.add(pid)
                    phase1.append(row)

    print(f"\n{'─'*65}")
    print(f"  Phase 1 result: {len(phase1)} unique listings collected")
    print(f"{'─'*65}")

    # ── Phase 1 validation ────────────────────────────────────
    if not phase1:
        print("\n  ❌ FAILED — No listings collected at all")
        print("     Check: is the URL returning results?")
        print("     Check: are article tags found on the page?")
        driver.quit()
        return

    df_phase1 = pd.DataFrame(phase1)
    print("\n  Phase 1 column fill rates:")
    check_cols = ["price_egp", "size_sqm", "bedrooms", "bathrooms",
                  "neighborhood", "city_id", "listing_purpose", "property_type",
                  "bayut_url", "bayut_property_id"]
    for col in check_cols:
        if col in df_phase1.columns:
            filled = df_phase1[col].notna().sum()
            total  = len(df_phase1)
            status = "✅" if filled / total >= 0.8 else "⚠️" if filled > 0 else "❌"
            print(f"  {status}  {col:<25}: {filled}/{total} ({filled/total*100:.0f}%)")
        else:
            print(f"  ❌  {col:<25}: COLUMN MISSING")

    # ── Phase 2: enrich only a few ────────────────────────────
    print(f"\n{'─'*65}")
    print(f"  Phase 2: enriching first {detail_samples} listings from detail pages...")
    print(f"{'─'*65}\n")

    enriched = []
    for i, row in enumerate(phase1[:detail_samples], 1):
        url = row.get("bayut_url", "N/A")
        print(f"  [{i}/{detail_samples}] {url[:70]}...")
        try:
            row = from_detail(driver, row)
            if row.pop("_reject", False):
                continue
            enriched.append(row)
            time.sleep(random.uniform(2.0, 3.5))
        except Exception as e:
            print(f"    ❌ Error: {e}")

    driver.quit()

    # ── Phase 2 validation ────────────────────────────────────
    if not enriched:
        print("\n  ❌ FAILED — Detail page enrichment returned nothing")
        return

    df_enriched = pd.DataFrame(enriched)
    print("\n  Phase 2 column fill rates:")
    detail_cols = ["project_name", "listing_date", "is_furnished",
                   "completion_status", "ownership_type", "rent_period",
                   "has_pool", "has_gym", "has_parking", "floor_number",
                   "down_payment_egp"]
    for col in detail_cols:
        if col in df_enriched.columns:
            filled = df_enriched[col].notna().sum()
            total  = len(df_enriched)
            status = "✅" if filled > 0 else "⚠️"
            print(f"  {status}  {col:<25}: {filled}/{total} ({filled/total*100:.0f}%)")
        else:
            print(f"  ❌  {col:<25}: COLUMN MISSING")

    # ── Print sample rows ─────────────────────────────────────
    print(f"\n{'─'*65}")
    print("  Sample data (first 3 enriched listings):")
    print(f"{'─'*65}")
    for i, row in enumerate(enriched, 1):
        print(f"\n  Listing {i}:")
        print(f"    neighborhood    : {row.get('neighborhood')}")
        print(f"    city_id         : {row.get('city_id')}")
        print(f"    project_name    : {row.get('project_name')}")
        print(f"    property_type   : {row.get('property_type')}")
        print(f"    listing_purpose : {row.get('listing_purpose')}")
        print(f"    price_egp       : {row.get('price_egp')}")
        print(f"    size_sqm        : {row.get('size_sqm')}")
        print(f"    bedrooms        : {row.get('bedrooms')}")
        print(f"    bathrooms       : {row.get('bathrooms')}")
        print(f"    completion      : {row.get('completion_status')}")
        print(f"    ownership       : {row.get('ownership_type')}")
        print(f"    is_furnished    : {row.get('is_furnished')}")
        print(f"    listing_date    : {row.get('listing_date')}")
        print(f"    has_pool        : {row.get('has_pool')}")
        print(f"    has_gym         : {row.get('has_gym')}")
        print(f"    has_parking     : {row.get('has_parking')}")
        print(f"    floor_number    : {row.get('floor_number')}")
        print(f"    rent_period     : {row.get('rent_period')}")
        print(f"    down_payment    : {row.get('down_payment_egp')}")
        print(f"    bayut_url       : {row.get('bayut_url', '')[:60]}...")

    # ── Save test output ──────────────────────────────────────
    save_csv(enriched, "bayut_test_output.csv", final=False)
    print(f"\n  💾 Test output saved: bayut_test_output.csv")
    print(f"\n  {'✅ TEST PASSED' if len(enriched) == detail_samples else '⚠️ PARTIAL'}"
          f" — {len(enriched)}/{detail_samples} listings enriched successfully")
    print("=" * 65)


# ── Entry point ───────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        test_scraper(num_neighborhoods=4, pages=2, detail_samples=300)
    else:
        run_scraper()
