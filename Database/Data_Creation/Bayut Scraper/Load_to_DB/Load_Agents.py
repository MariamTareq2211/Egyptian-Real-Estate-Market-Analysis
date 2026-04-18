import pandas as pd
import pyodbc

# ── CONNECTION ────────────────────────────────────────────────

SERVER   = "MARIAM-TAREK"       # <-- change this
DATABASE = "realstate_db"

CONN_STR = (
    f"DRIVER={{SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
)

INPUT_FILE = "Data/bayut_agents_raw.csv"   # path relative to project root


# ── LOAD & PREPARE ────────────────────────────────────────────

def load_and_prepare(filepath: str) -> pd.DataFrame:
    print(f"\n📂 Reading: {filepath}")
    df = pd.read_csv(filepath, encoding="utf-8-sig")
    print(f"   {len(df)} rows loaded from CSV")

    # Rename CSV columns → DB column names
    df = df.rename(columns={
        "agent_name":           "Full_Name",
        "agency_name":          "Agency_Name",
        "is_tru_broker":        "Is_Tru_Broker",
        "is_quality_lister":    "Is_Quality_Lister",
        "is_responsive_broker": "Is_Responsive_Broker",
        "total_listings":       "Total_Listings",
        "languages":            "Languages",
        "years_experience":     "Years_EXP",
        "bayut_agent_url":      "Bayut_Agent_URL",
    })

    # Keep only DB columns in the correct order
    db_columns = [
        "Full_Name", "Agency_Name",
        "Is_Tru_Broker", "Is_Quality_Lister", "Is_Responsive_Broker",
        "Total_Listings", "Languages", "Years_EXP",
        "Bayut_Agent_URL",
    ]
    df = df[[c for c in db_columns if c in df.columns]]

    # Bit columns — ensure 0/1 integers
    bit_cols = ["Is_Tru_Broker", "Is_Quality_Lister", "Is_Responsive_Broker"]
    for col in bit_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # Int columns
    int_cols = ["Total_Listings", "Years_EXP"]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # Replace NaN with None so pyodbc sends NULL
    df = df.where(pd.notnull(df), None)

    #Drop rows missing required Name field
    before = len(df)
    df = df.dropna(subset=["Full_Name"])
    dropped = before - len(df)
    if dropped:
        print(f"Dropped {dropped} rows with missing Name")

    print(f"{len(df)} rows ready for insert")
    return df


# ── INSERT ────────────────────────────────────────────────────

def insert_to_db(df: pd.DataFrame):
    print(f"\nConnecting to SQL Server...")
    try:
        conn   = pyodbc.connect(CONN_STR)
        cursor = conn.cursor()
        print(f"Connected to [{DATABASE}]")
    except Exception as e:
        print(f"Connection failed: {e}")
        print(f"Check SERVER name in CONN_STR at the top of this script.")
        return

    columns      = list(df.columns)
    placeholders = ", ".join(["?" for _ in columns])
    col_names    = ", ".join(columns)
    insert_sql   = f"INSERT INTO Agents ({col_names}) VALUES ({placeholders})"

    print(f"\n⬆  Inserting {len(df)} rows into Agents...")

    success = 0
    skipped = 0
    errors  = 0

    for idx, row in df.iterrows():
        values = [None if (not isinstance(v, str) and pd.isna(v)) else v for v in row]
        try:
            cursor.execute(insert_sql, values)
            success += 1
            if success % 100 == 0:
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
            print(f"Row {idx} error: {e}")

    conn.commit()
    cursor.close()
    conn.close()

    print(f"\n{'═' * 50}")
    print(f"   Insert complete!")
    print(f"   Inserted : {success}")
    print(f"   Skipped  : {skipped}  (duplicates — Bayut_Agent_URL already exists)")
    print(f"   Errors   : {errors}")
    print(f"{'═' * 50}")


# ── VERIFY ────────────────────────────────────────────────────

def verify_insert():
    try:
        conn   = pyodbc.connect(CONN_STR)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM Agents")
        total = cursor.fetchone()[0]
        print(f"\nVerification — Agents table:")
        print(f" Total rows : {total}")

        cursor.execute("""
            SELECT TOP 5 Name, Agency_Name, Years_EXP, Total_Listings
            FROM Agents
            ORDER BY Agent_ID DESC
        """)
        rows = cursor.fetchall()
        print(f"\n   Last 5 inserted:")
        print(f"   {'Name':<30} {'Agency':<30} {'Exp':>5} {'Listings':>8}")
        print(f"   {'-'*30} {'-'*30} {'-'*5} {'-'*8}")
        for r in rows:
            print(f"   {str(r[0]):<30} {str(r[1]):<30} {str(r[2]):>5} {str(r[3]):>8}")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Verification failed: {e}")


# ── ENTRY POINT ───────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  PropIQ — Agents CSV → SQL Server Loader")
    print("=" * 50)

    # Step 1: Load
    df = load_and_prepare(INPUT_FILE)

    # Step 2: Preview
    print(f"\n   Preview (first 3 rows):")
    print(df.head(3).to_string())

    # Step 3: Confirm
    confirm = input(f"\n   Insert {len(df)} rows into Agents? (y/n): ")
    if confirm.lower() != "y":
        print("   Cancelled.")
    else:
        # Step 4: Insert
        insert_to_db(df)

        # Step 5: Verify
        verify_insert()