"""
DAY 1: Groundwater Depletion Prediction Project - Setup
Region: Delhi NCR (Delhi + Gurugram, Faridabad, Noida, Ghaziabad)
Run locally in VS Code (inside your activated virtual environment)
"""

import os
from dotenv import load_dotenv
import earthaccess
import xarray as xr
import pandas as pd
import matplotlib.pyplot as plt

# ------------------------------------------------------------
# NCR bounding box (with buffer, since GRACE resolution is coarse)
# Roughly covers Delhi + Gurugram + Faridabad + Noida + Ghaziabad + margin
# ------------------------------------------------------------
NCR_BOUNDS = {
    "lat_min": 27.8,
    "lat_max": 29.2,
    "lon_min": 76.5,
    "lon_max": 78.0,
}

# ------------------------------------------------------------
# STEP 1: Load credentials safely from .env (never hardcoded)
# ------------------------------------------------------------
load_dotenv()  # reads the .env file in your project root

username = os.getenv("EARTHDATA_USERNAME")
password = os.getenv("EARTHDATA_PASSWORD")

if not username or not password:
    raise ValueError(
        "Missing credentials. Copy .env.example to .env and fill in your "
        "NASA Earthdata username/password (create a free account at "
        "https://urs.earthdata.nasa.gov/ if you haven't already)."
    )

# earthaccess can read credentials from environment variables directly
os.environ["EARTHDATA_USERNAME"] = username
os.environ["EARTHDATA_PASSWORD"] = password


# ------------------------------------------------------------
# STEP 2: Authenticate with NASA Earthdata
# ------------------------------------------------------------
auth = earthaccess.login(strategy="environment")
print("Authenticated with NASA Earthdata:", auth.authenticated)


# ------------------------------------------------------------
# STEP 3: Search for GRACE-FO groundwater/water-storage data
# ------------------------------------------------------------
results = earthaccess.search_data(
    short_name="TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4",
    cloud_hosted=True,
)
print(f"Found {len(results)} GRACE-FO files")

if len(results) == 0:
    raise RuntimeError(
        "No GRACE-FO files found. The dataset short_name may have changed again. "
        "Check https://podaac.jpl.nasa.gov/GRACE for the current dataset ID "
        "and update the short_name in this script."
    )


# ------------------------------------------------------------
# STEP 4: Download data into data/raw/
# ------------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(DATA_DIR, exist_ok=True)

files = earthaccess.download(results, local_path=DATA_DIR)
print(f"Downloaded {len(files)} files to {DATA_DIR}")


# ------------------------------------------------------------
# STEP 5: Open GRACE file and crop to NCR region + buffer
# ------------------------------------------------------------
if files:
    ds = xr.open_dataset(files[0])
    print("Full dataset:")
    print(ds)

    # Crop to our NCR bounding box - GRACE lon is usually 0-360, not -180 to 180
    # so we may need to adjust; we'll confirm exact coordinate convention
    # once we see the real file and fix this if needed.
    try:
        ncr_ds = ds.sel(
            lat=slice(NCR_BOUNDS["lat_min"], NCR_BOUNDS["lat_max"]),
            lon=slice(NCR_BOUNDS["lon_min"], NCR_BOUNDS["lon_max"]),
        )
        print("\nCropped to NCR region:")
        print(ncr_ds)

        OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        ncr_ds.to_netcdf(os.path.join(OUTPUT_DIR, "grace_ncr_cropped.nc"))
        print("Saved cropped NCR GRACE data to data/processed/grace_ncr_cropped.nc")
    except Exception as e:
        print(f"Cropping failed ({e}) - likely a coordinate naming/range mismatch. "
              "Share the 'Full dataset' printout above and we'll fix the crop logic.")
else:
    print("No files downloaded - check Step 3 search results first.")


# ------------------------------------------------------------
# STEP 6: Load CGWB well data (Delhi NCR) - MANUAL DOWNLOAD REQUIRED
# ------------------------------------------------------------
# NCR spans multiple states, so you'll need to download and combine wells from:
#   1. Delhi
#   2. Haryana -> filter to Gurugram + Faridabad districts
#   3. Uttar Pradesh -> filter to Gautam Buddh Nagar (Noida) + Ghaziabad districts
#
# Steps:
# 1. Go to https://indiawris.gov.in/wris
# 2. Use the Ground Water Level data access tool
# 3. For each of the 3 states above: select the state/district, pick a
#    date range (start with last 5-10 years), export as CSV/Excel
# 4. Combine all rows into ONE file (add a "district" column if not present)
# 5. Save the combined file into: data/raw/ncr_groundwater_levels.csv
#
# TIP: if this manual combining is tedious, send me the individual files'
# column names and I'll write a script to merge them automatically.

well_data_path = os.path.join(DATA_DIR, "ncr_groundwater_levels.csv")

if os.path.exists(well_data_path):
    well_data = pd.read_csv(well_data_path)
    print(well_data.shape)
    print(well_data.head())
    print("Columns:", list(well_data.columns))
else:
    print(
        f"Well data not found at {well_data_path}. "
        "Download it manually from indiawris.gov.in and place it there."
    )


# ------------------------------------------------------------
# STEP 7: Quick sanity check plot (adjust column names once confirmed)
# ------------------------------------------------------------
if os.path.exists(well_data_path):
    try:
        well_data.plot(x="date", y="water_level", figsize=(10, 4),
                        title="Sample Well - Delhi NCR")
        plt.ylabel("Depth to water level (m)")

        OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        plt.savefig(os.path.join(OUTPUT_DIR, "day1_sanity_check.png"))
        print("Saved sanity check plot to outputs/day1_sanity_check.png")
    except KeyError as e:
        print(f"Column name mismatch: {e}. Share the real column names "
              "and we'll adjust this script.")

print("\n--- Day 1 complete ---")
