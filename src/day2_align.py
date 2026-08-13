"""
DAY 2: Align CGWB well data with GRACE satellite grid cells
Builds the core training dataset: for each well reading, attach the
corresponding GRACE water storage anomaly value (nearest grid cell,
nearest month).
"""

import os
import pandas as pd
import xarray as xr

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
GRACE_PATH = os.path.join(BASE_DIR, "data", "processed", "grace_ncr_cropped.nc")
WELLS_PATH = os.path.join(BASE_DIR, "data", "raw", "ncr_groundwater_levels.csv")
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "processed", "training_data.csv")


def load_grace(path: str) -> xr.Dataset:
    ds = xr.open_dataset(path)
    print(f"GRACE grid: {ds.dims['lat']} lat x {ds.dims['lon']} lon, "
          f"{ds.dims['time']} monthly time steps")
    print(f"Time range: {ds.time.values.min()} to {ds.time.values.max()}")
    return ds


def load_wells(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    before = len(df)
    df = df.dropna(subset=["latitude", "longitude", "date"])
    print(f"Loaded {before} well readings ({before - len(df)} dropped for missing lat/lon/date)")
    return df


def attach_grace_values(wells: pd.DataFrame, grace: xr.Dataset) -> pd.DataFrame:
    """
    For each well reading, look up the nearest GRACE grid cell (by lat/lon)
    and the nearest monthly time step (by date), and attach that GRACE
    water storage anomaly value as a new column.

    Applies the JPL-recommended scale_factor correction, which corrects for
    signal leakage/smoothing bias inherent in the mascon solution - this is
    standard practice per JPL's own documentation, not optional cleanup.
    """
    lwe_values = []
    lwe_scaled_values = []
    grace_lat_used = []
    grace_lon_used = []
    grace_time_used = []

    for _, row in wells.iterrows():
        point = grace.sel(
            lat=row["latitude"],
            lon=row["longitude"],
            time=row["date"],
            method="nearest",
        )
        raw_lwe = float(point["lwe_thickness"].values)
        scale = float(point["scale_factor"].values)
        lwe_values.append(raw_lwe)
        lwe_scaled_values.append(raw_lwe * scale)
        grace_lat_used.append(float(point["lat"].values))
        grace_lon_used.append(float(point["lon"].values))
        grace_time_used.append(point["time"].values)

    wells = wells.copy()
    wells["grace_lwe_thickness_raw"] = lwe_values
    wells["grace_lwe_thickness_scaled"] = lwe_scaled_values
    wells["grace_grid_lat"] = grace_lat_used
    wells["grace_grid_lon"] = grace_lon_used
    wells["grace_time_matched"] = grace_time_used
    return wells


if __name__ == "__main__":
    print("--- Loading data ---")
    grace = load_grace(GRACE_PATH)
    wells = load_wells(WELLS_PATH)

    print("\n--- Attaching GRACE values to each well reading ---")
    print("(this loops over every well row - may take a minute for large files)")
    merged = attach_grace_values(wells, grace)

    print("\n--- Sanity check ---")
    print(merged[["state", "district", "latitude", "longitude", "date",
                   "water_level_mbgl", "grace_lwe_thickness_raw",
                   "grace_lwe_thickness_scaled",
                   "grace_grid_lat", "grace_grid_lon"]].head(10))

    print(f"\nUnique GRACE grid cells actually used: "
          f"{merged[['grace_grid_lat', 'grace_grid_lon']].drop_duplicates().shape[0]}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    merged.to_csv(OUTPUT_PATH, index=False)
    print(f"\nSaved training dataset to {OUTPUT_PATH} ({len(merged)} rows)")