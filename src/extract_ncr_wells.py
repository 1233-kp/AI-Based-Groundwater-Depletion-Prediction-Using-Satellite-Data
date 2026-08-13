"""
Extracts Delhi NCR groundwater well records (Delhi, Gurugram, Faridabad,
Gautam Buddha Nagar/Noida, Ghaziabad) from a CGWB national well-level PDF report.

Uses PyMuPDF (pure Python, no external tools needed - works on Windows/Mac/Linux).

Usage:
    python src/extract_ncr_wells.py data/raw/some_month_WL_report.pdf
Output:
    Appends cleaned rows into data/raw/ncr_groundwater_levels.csv
"""

import sys
import os
import re
import fitz  # PyMuPDF
import pandas as pd

KNOWN_STATES = {
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
}

# Both header casing variants seen across pages in CGWB PDFs
HEADER_TOKENS = {
    "State", "STATE_UT", "District", "DISTRICT", "Block", "BLOCK",
    "Village", "VILLAGE", "Latitute", "LATITUDE", "Longitude", "LONGITUDE",
    "Date", "WL(mbgl)",
}

TARGET_DISTRICT_KEYWORDS = {
    "Delhi": None,  # all of Delhi counts, no district filter needed
    "Haryana": ["Gurugram", "Gurgaon", "Faridabad"],
    "Uttar Pradesh": ["Gautam Buddha Nagar", "Gautam Budh Nagar", "Ghaziabad"],
}


def is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def is_date(s: str) -> bool:
    return bool(re.match(r"^\d{2}-\d{2}-\d{2}$", s))


def extract_lines(pdf_path: str) -> list:
    """Extract text from PDF, one field per line, using PyMuPDF (pure Python)."""
    doc = fitz.open(pdf_path)
    text = "".join(page.get_text() for page in doc)
    doc.close()
    raw_lines = [l.strip() for l in text.split("\n")]
    return [
        l for l in raw_lines
        if l and l not in HEADER_TOKENS and "Depth to Water Level" not in l
    ]


def parse_records(data_lines: list) -> list:
    """
    State-machine parser: walks the line-per-field text and reconstructs
    records, using known Indian state names to detect record boundaries.
    Handles missing WL values (some readings weren't recorded) by looking
    ahead rather than assuming a fixed field count.
    """
    records = []
    i, n = 0, len(data_lines)
    while i < n:
        if data_lines[i] in KNOWN_STATES:
            start_i = i
            try:
                state = data_lines[i]; i += 1
                district = data_lines[i]; i += 1
                block = data_lines[i]; i += 1
                village = data_lines[i]; i += 1
                lat = data_lines[i]; i += 1
                lon = data_lines[i]; i += 1
                date = data_lines[i]; i += 1

                if not (is_float(lat) and is_float(lon) and is_date(date)):
                    # Misaligned - resync by only advancing one line, not the full block
                    i = start_i + 1
                    continue

                wl = None
                if i < n and is_float(data_lines[i]) and data_lines[i] not in KNOWN_STATES:
                    wl = data_lines[i]
                    i += 1

                records.append({
                    "state": state,
                    "district": district,
                    "location": f"{block} {village}".strip(),
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "date": date,
                    "water_level_mbgl": float(wl) if wl is not None else None,
                })
            except IndexError:
                break
        else:
            i += 1
    return records


def filter_to_ncr(records: list) -> list:
    ncr = []
    for r in records:
        state = r["state"]
        if state not in TARGET_DISTRICT_KEYWORDS:
            continue
        keywords = TARGET_DISTRICT_KEYWORDS[state]
        if keywords is None:
            ncr.append(r)
        else:
            haystack = r["district"] + " " + r["location"]
            if any(kw in haystack for kw in keywords):
                ncr.append(r)
    return ncr


def extract_ncr_rows(pdf_path: str) -> pd.DataFrame:
    print(f"Extracting text from {pdf_path} ...")
    data_lines = extract_lines(pdf_path)
    print(f"Data lines found: {len(data_lines)}")

    all_records = parse_records(data_lines)
    print(f"Total parsed records (all of India): {len(all_records)}")

    ncr_records = filter_to_ncr(all_records)
    print(f"NCR-scoped records: {len(ncr_records)}")

    return pd.DataFrame(ncr_records)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python src/extract_ncr_wells.py path/to/report.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]
    df = extract_ncr_rows(pdf_path)

    # Source date format is DD-MM-YY
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%y", errors="coerce")

    output_path = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "ncr_groundwater_levels.csv")

    if os.path.exists(output_path):
        existing = pd.read_csv(output_path, parse_dates=["date"])
        combined = pd.concat([existing, df], ignore_index=True)
        combined = combined.drop_duplicates(subset=["latitude", "longitude", "date"])
        combined.to_csv(output_path, index=False)
        print(f"Appended to existing file. Total rows now: {len(combined)}")
    else:
        df.to_csv(output_path, index=False)
        print(f"Created new file with {len(df)} rows: {output_path}")
