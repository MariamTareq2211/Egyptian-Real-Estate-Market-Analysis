import pandas as pd
import pyodbc

# ── CONNECTION ────────────────────────────────────────────────

SERVER   = "Mariam-Tarek"       # <-- change this
DATABASE = "realstate_db"

CONN_STR = (
    f"DRIVER={{SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
)

# Both CSVs will be merged before inserting
FILE_CHECKPOINT = "Data/bayut_checkpoint_6950.csv"
FILE_RAW        = "Data/bayut_properties_raw.csv"


# ── NEIGHBORHOOD NAME MAP (CSV name → DB Neighborhood_Name) ──
# Used to look up Neighborhood_ID from the Neighborhoods table

NEIGHBORHOOD_NAME_MAP = {
    "Garden City":"Garden City",
    "Maadi":"Maadi",
    "Heliopolis":"Heliopolis",
    "Zamalek":"Zamalek",
    "Nasr City":"Nasr City",
    "New Heliopolis":"New Heliopolis",
    "Katameya":"Katameya",
    "Downtown Cairo":"Downtown Cairo",
    "Ain Shams":"Ain Shams",
    "1st Settlement":"1st Settlement",
    "3rd Settlement":"3rd Settlement",
    "South of Academy":"South of Academy",
    "Rehab City":"Rehab City",
    "Madinaty":"Madinaty",
    "Shorouk City":"Shorouk City",
    "Badr City":"Badr City",
    "Obour City":"Obour City",
    "5th Settlement":"5th Settlement",
    "Mostakbal City":"Mostakbal City",
    "New Capital City":"New Capital City",
    "Dokki":"Dokki",
    "Mohandessin":"Mohandessin",
    "Smart Village Area":"Smart Village Area",
    "Dreamland Compound":"Dreamland Compound",
    "Sheikh Zayed":"Sheikh Zayed",
    "Hadayek October":"Hadayek October",
    "Haram":"Haram",
    "Westown Area":"Westown Area",
    "Al Motamayez District":"Al Motamayez District",
    "Beverly Hills":"Beverly Hills",
    "October Gardens":"October Gardens",
    "Stanley":"Stanley",
    "San Stefano":"San Stefano",
    "Miami":"Miami",
    "Agami":"Agami",
    "Mandara":"Mandara",
    "Sidi Beshr":"Sidi Beshr",
    "Borg al-Arab":"Borg al-Arab",
    "Glim":"Glim",
    "Smoha":"Smoha",
    "Montazah":"Montazah",
    "Loran":"Loran",
    "Kafr Abdo":"Kafr Abdo",
    "Hacienda Bay":"Hacienda Bay",
    "Marina 1":"Marina 1",
    "Marassi":"Marassi",
    "Amwaj":"Amwaj",
    "Porto Marina":"Porto Marina",
    "Sidi Abdel Rahman":"Sidi Abdel Rahman",
    "New Alamein City":"New Alamein City",
    "Porto Sokhna":"Porto Sokhna",
    "Mountain View Sokhna":"Mountain View Sokhna",
    "Il Monte Galala":"Il Monte Galala",
    "Al Galala City":"Al Galala City",
    "Ein Bay":"Ein Bay"
}

def fetch_project_lookup(conn) -> dict:
    """
    Returns a dict keyed by Project_Name (lowercase) -> Project_ID.
    """
    cursor = conn.cursor()
    # Adjust column names if they are different in your Projects table
    cursor.execute("SELECT Project_ID, Project_Name FROM Projects")
    rows = cursor.fetchall()
    cursor.close()
    # Store keys as lowercase for easier matching
    return {str(r[1]).strip().lower(): r[0] for r in rows}

# ── LOAD NEIGHBORHOOD ID LOOKUP FROM DB ───────────────────────

def fetch_neighborhood_lookup(conn) -> dict:
    """
    Returns a dict keyed by (Neighborhood_Name, City_ID) → Neighborhood_ID
    so we never hardcode IDs and always stay in sync with the DB.
    """
    cursor = conn.cursor()
    cursor.execute("SELECT Neighborhood_ID, Neighborhood_Name, City_ID FROM Neighborhoods")
    rows = cursor.fetchall()
    cursor.close()
    return {(r[1], r[2]): r[0] for r in rows}


# ── LOAD & PREPARE ────────────────────────────────────────────

def load_and_prepare(checkpoint_path: str, raw_path: str, nbhd_lookup: dict, proj_lookup: dict) -> pd.DataFrame:
    print(f"\n📂 Reading CSV files...")

    ckpt = pd.read_csv(checkpoint_path, encoding="utf-8-sig")
    raw  = pd.read_csv(raw_path,        encoding="utf-8-sig")
    
    df = pd.concat([ckpt, raw], ignore_index=True)
    df = df.drop_duplicates(subset="bayut_property_id", keep="first")

    # 1. Map Neighborhoods and Projects
    df["neighborhood_db"] = df["neighborhood"].map(NEIGHBORHOOD_NAME_MAP)
    
    def get_neighborhood_id(row):
        nbhd_name = row["neighborhood_db"]
        city_id   = int(row["city_id"]) if pd.notna(row["city_id"]) else None
        if nbhd_name is None or city_id is None:
            return None
        return nbhd_lookup.get((nbhd_name, city_id))

    df["Neighborhood_ID"] = df.apply(get_neighborhood_id, axis=1)

    def get_project_id(val):
        if pd.isna(val): return None
        return proj_lookup.get(str(val).strip().lower())

    df["Project_ID"] = df["project_name"].apply(get_project_id)

    # 2. RENAME COLUMNS (Do this before cleaning)
    df = df.rename(columns={
        "city_id":           "City_ID",
        "property_type":     "Property_Type",
        "listing_purpose":   "Listing_Purpose",
        "listing_status":    "Listing_Status",
        "source_platform":   "Source_Platform",
        "bayut_property_id": "Bayut_Property_ID",
        "bayut_url":         "Bayut_URL",
        "size_sqm":          "Size_Sqm",
        "bedrooms":          "Bedrooms",
        "bathrooms":         "Bathrooms",
        "floor_number":      "Floor_No",
        "is_furnished":      "Is_Furnished",
        "has_parking":       "Has_Parking",
        "has_pool":          "Has_Pool",
        "has_gym":           "Has_Gym",
        "has_security":      "Has_Security",
        "has_elevator":      "Has_Elevator",
        "has_balcony":       "Has_Balcony",
        "has_central_ac":    "Has_Central_AC",
        "price_egp":         "Price_EGP",
        "down_payment_egp":  "Down_Payment_EGP",
        "completion_status": "Completion_Status",
        "ownership_type":    "Ownership_Type",
        "rent_period":       "Rent_Period",
        "listing_date":      "Listing_Date",
    })

    # 3. CLEANING & COERCION (Now using the new uppercase names)
    # Bathrooms and Bedrooms are NOT NULL in your DB, so we must fill NaNs
    df["Bathrooms"] = pd.to_numeric(df["Bathrooms"], errors="coerce").fillna(1).astype(int)
    df["Bedrooms"]  = pd.to_numeric(df["Bedrooms"], errors="coerce").fillna(0).astype(int)
    
    # Handle Bit/Boolean columns
    bit_cols = ["Is_Furnished", "Has_Parking", "Has_Pool", "Has_Gym", 
                "Has_Security", "Has_Elevator", "Has_Balcony", "Has_Central_AC"]
    for col in bit_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # 4. Final selection and NULL handling
    db_columns = [
        "City_ID", "Neighborhood_ID", "Project_ID", "Property_Type", "Listing_Purpose", 
        "Listing_Status", "Source_Platform", "Bayut_Property_ID", "Bayut_URL",
        "Size_Sqm", "Bedrooms", "Bathrooms", "Floor_No", "Is_Furnished", 
        "Has_Parking", "Has_Pool", "Has_Gym", "Has_Security", "Has_Elevator", 
        "Has_Balcony", "Has_Central_AC", "Price_EGP", "Down_Payment_EGP",
        "Completion_Status", "Ownership_Type", "Rent_Period", "Listing_Date"
    ]
    df = df[[c for c in db_columns if c in df.columns]]
    df = df.where(pd.notnull(df), None)

    # 5. DROP ROWS MISSING CORE DATA
    required = ["City_ID", "Neighborhood_ID", "Property_Type", "Listing_Purpose", "Size_Sqm", "Price_EGP"]
    before = len(df)
    df = df.dropna(subset=required)
    
    print(f"   ✅ {len(df)} rows ready for insert")
    return df

# ── INSERT ────────────────────────────────────────────────────

def insert_to_db(df: pd.DataFrame, conn):
    columns      = list(df.columns)
    placeholders = ", ".join(["?" for _ in columns])
    col_names    = ", ".join(columns)
    insert_sql   = f"INSERT INTO Properties ({col_names}) VALUES ({placeholders})"

    cursor  = conn.cursor()
    success = 0
    skipped = 0
    errors  = 0

    print(f"\n⬆  Inserting {len(df)} rows into Properties...")

    for idx, row in df.iterrows():
        values = [None if (not isinstance(v, str) and pd.isna(v)) else v for v in row]
        try:
            cursor.execute(insert_sql, values)
            success += 1
            if success % 200 == 0:
                conn.commit()
                print(f"   [{success}/{len(df)}] rows inserted...")

        except pyodbc.IntegrityError as e:
            err_str = str(e).lower()
            if "unique" in err_str or "duplicate" in err_str:
                skipped += 1
            else:
                errors += 1
                print(f"   ⚠  Row {idx} integrity error: {e}")

        except Exception as e:
            errors += 1
            print(f"   ❌ Row {idx} error: {e}")
            print(f"      Values: {dict(zip(columns, values))}")

    conn.commit()
    cursor.close()

    print(f"\n{'═' * 50}")
    print(f"   ✅ Insert complete!")
    print(f"   Inserted : {success}")
    print(f"   Skipped  : {skipped}  (duplicates — Bayut_Property_ID already exists)")
    print(f"   Errors   : {errors}")
    print(f"{'═' * 50}")


# ── VERIFY ────────────────────────────────────────────────────

def verify_insert(conn):
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM Properties")
    total = cursor.fetchone()[0]
    print(f"\n📊 Verification — Properties table:")
    print(f"   Total rows : {total}")

    cursor.execute("""
        SELECT c.City_Name, COUNT(*) AS cnt
        FROM   Properties p
        JOIN   Cities c ON p.City_ID = c.City_ID
        GROUP  BY c.City_Name
        ORDER  BY cnt DESC
    """)
    print(f"\n   By city:")
    print(f"   {'City':<25} {'Count':>6}")
    print(f"   {'-'*25} {'-'*6}")
    for r in cursor.fetchall():
        print(f"   {r[0]:<25} {r[1]:>6}")

    cursor.execute("""
        SELECT Property_Type, COUNT(*) AS cnt
        FROM   Properties
        GROUP  BY Property_Type
    """)
    print(f"\n   By type:")
    for r in cursor.fetchall():
        print(f"   {r[0]:<15} {r[1]:>6}")

    cursor.execute("""
        SELECT Listing_Purpose, COUNT(*) AS cnt
        FROM   Properties
        GROUP  BY Listing_Purpose
    """)
    print(f"\n   By purpose:")
    for r in cursor.fetchall():
        print(f"   {r[0]:<10} {r[1]:>6}")

    cursor.close()


# ── ENTRY POINT ───────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  PropIQ — Properties CSV → SQL Server Loader")
    print("=" * 50)

    # Step 1: Connect
    print(f"\n🔌 Connecting to SQL Server...")
    try:
        conn = pyodbc.connect(CONN_STR)
        print(f"   ✅ Connected to [{DATABASE}]")
    except Exception as e:
        print(f"   ❌ Connection failed: {e}")
        print(f"      → Check SERVER name in CONN_STR at the top of this script.")
        exit(1)

    # Step 2: Fetch live neighborhood lookup from DB
    print(f"\n🗂  Fetching Neighborhood lookup from DB...")
    nbhd_lookup = fetch_neighborhood_lookup(conn)
    proj_lookup = fetch_project_lookup(conn)
    print(f"   {len(nbhd_lookup)} neighborhoods loaded")

    # Step 3: Load & prepare
    df = load_and_prepare(FILE_CHECKPOINT, FILE_RAW, nbhd_lookup, proj_lookup)

    # Step 4: Preview
    print(f"\n   Preview (first 3 rows):")
    print(df.head(3).to_string())

    # Step 5: Confirm
    confirm = input(f"\n   Insert {len(df)} rows into Properties? (y/n): ")
    if confirm.lower() != "y":
        print("   Cancelled.")
        conn.close()
    else:
        # Step 6: Insert
        insert_to_db(df, conn)

        # Step 7: Verify
        verify_insert(conn)
        conn.close()