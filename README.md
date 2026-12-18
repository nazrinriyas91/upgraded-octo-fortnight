# VANTAGE — VALORANT Utility Placement & Ability Analytics

**Cloud9 Sky's the Limit Hackathon 2026**

VANTAGE is a modular Python esports analytics platform built with **Streamlit**, **Pandas**, **NumPy**, **Plotly**, and **Pydantic** to analyze VALORANT utility placement, ability usage efficiency, round-by-round tactical patterns, and team performance comparisons.

---

## Key Features

1. **Match Analytics Dashboard** — High-level KPIs, Attack vs. Defense splits, economy-tier utility volume, and quick insights.
2. **Ability Usage Statistics** — Agent, ability slot, and utility category breakdowns, timing distributions, and impact conversion (when impact columns are provided).
3. **Map-Based Utility Distribution** — Interactive 2D tactical map heatmaps, placement scatter overlays, cast-to-landing trajectory vectors, and site-zone share.
4. **Round-by-Round Statistical Analysis** — Round progression timeline, utility spend vs. round outcome, and round event drill-down.
5. **Team Performance Comparison** — Side-by-side team radar profiles, utility category mix, and side-split deltas.
6. **Automated Statistical Insights** — Evidence-backed takeaways computed strictly from present dataset fields (with sample sizes and observed statistics).
7. **Data Hub (Upload & CSV Export)** — Schema-validated CSV ingestion, missing-field diagnostics, downloadable CSV template, and provenance-tagged CSV exports.

---

## Data Integrity & Provenance

VANTAGE enforces strict separation between **Synthetic Demonstration Data** (`DEMO_SYNTHETIC`) and **Verified Uploaded Match Data** (`VERIFIED_UPLOAD`):

- Built-in demonstration datasets are **programmatically generated synthetic scenarios** (`SYNTH_AZURE`, `SYNTH_CRIMSON`, etc.) and do **not** represent real VALORANT or VCT match statistics.
- All analytics depend strictly on columns present in the active dataset. Missing optional columns (e.g., `damage_dealt`, `led_to_kill`, `cast_x`/`cast_y`) are never fabricated and are clearly marked as unavailable for that dataset.

---

## Project Structure

```text
vantage/
├── app.py                          # Streamlit entry point & navigation shell
├── pyproject.toml                  # Project metadata & pytest configuration
├── requirements.txt                # Pinned Python dependencies
├── README.md
├── .streamlit/config.toml          # Dark esports theme configuration
├── assets/styles/theme.css         # Custom UI styles
├── data/
│   ├── demo/                       # Generated synthetic demonstration CSV
│   └── schemas/                    # Blank & sample upload templates
├── src/vantage/
│   ├── config.py                   # Map schematics, agent/ability catalogs, schema constants
│   ├── data/
│   │   ├── models.py               # Provenance, validation & DatasetBundle models
│   │   ├── loader.py               # CSV validation, normalization & CSV export helpers
│   │   └── demo_generator.py       # Deterministic synthetic demonstration data generator
│   ├── analytics/                  # Pure Pandas/NumPy analytics & insight modules
│   ├── visualization/              # Plotly dark theme, map plots & chart builders
│   └── ui/                         # Streamlit state, shared components & view pages
└── tests/                          # Automated pytest suite
```

---

## Setup & Execution (Windows)

The project uses an isolated Python 3.12 virtual environment (`.venv`).

1. **Activate the virtual environment (PowerShell):**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   *(Or run commands directly using `.\.venv\Scripts\python.exe`.)*

2. **Install dependencies (if setting up fresh):**
   ```powershell
   uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
   ```

3. **Run the automated test suite:**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   ```

4. **Launch the VANTAGE Streamlit dashboard:**
   ```powershell
   .\.venv\Scripts\streamlit.exe run app.py
   ```

---

## CSV Upload Schema

**Required columns:**
`match_id`, `map_name`, `round_number`, `side`, `team`, `player`, `agent`, `ability_name`

**Optional enrichment columns (enable additional charts & metrics when present):**
`ability_slot`, `ability_category`, `phase_time_sec`, `cast_x`, `cast_y`, `land_x`, `land_y`, `round_winner`, `buy_type`, `site_zone`, `targets_affected`, `damage_dealt`, `led_to_kill`, `led_to_assist`, `match_date`
