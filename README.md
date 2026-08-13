# Groundwater Depletion Prediction using GRACE Satellite Data + Deep Learning

Predicting and downscaling groundwater depletion in the Delhi NCR region (Delhi +
Gurugram, Faridabad, Noida, Ghaziabad) using NASA GRACE-FO satellite gravity data,
CGWB well records, and deep learning (CNN + LSTM).

**Note on scope:** GRACE's raw resolution (~300 km/grid cell) is coarser than the
entire NCR area (~50-90 km). We use a buffered region (NCR + surrounding districts)
as model input context, then downscale to NCR-specific detail, validated against
local CGWB well data. This makes the downscaling step the core technical contribution
of the project, not an afterthought.

## Project Structure
```
groundwater-dl-project/
├── data/
│   ├── raw/            # Raw downloaded data (GRACE .nc files, CGWB exports) - gitignored
│   └── processed/       # Cleaned/aligned datasets ready for modeling - gitignored
├── notebooks/            # Jupyter notebooks for exploration
├── src/                  # Reusable Python scripts
│   ├── day1_setup.py     # Environment check + data download
│   ├── day2_clean_align.py
│   ├── day3_cnn_downscale.py
│   ├── day4_lstm_forecast.py
├── outputs/               # Trained models, plots, results - gitignored (except maybe key plots)
├── requirements.txt
├── .env.example           # Template for credentials (never commit real .env)
├── .gitignore
└── README.md
```

## Setup Instructions

### 1. Clone and create a virtual environment
```bash
git clone <your-repo-url>
cd groundwater-dl-project
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up NASA Earthdata credentials
1. Create a free account: https://urs.earthdata.nasa.gov/
2. Copy `.env.example` to `.env`
3. Fill in your username and password in `.env` (this file is gitignored — it will NOT be pushed to GitHub)

### 4. Run Day 1 setup
```bash
python src/day1_setup.py
```

## Data Sources
- GRACE-FO satellite data: NASA PO.DAAC (free, requires Earthdata login) — global grid, we crop to NCR + buffer
- Groundwater well data: Central Ground Water Board (CGWB) via India-WRIS (free, manual download)
  - NCR spans multiple states, so wells need to be pulled separately for:
    - Delhi
    - Haryana (Gurugram, Faridabad districts)
    - Uttar Pradesh (Gautam Buddh Nagar/Noida, Ghaziabad districts)
  - Combine these into one CSV before running Day 2 (cleaning/alignment)
- Rainfall: CHIRPS (free)

## Status
- [x] Day 1: Environment setup + raw data access
- [ ] Day 2-3: Data cleaning + alignment
- [ ] Day 4-6: CNN downscaling model
- [ ] Day 7-8: LSTM forecasting model
- [ ] Day 9-10: Dashboard + write-up
