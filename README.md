# PVP Scraper — Italian Real Estate (Immobiliare.it)

Scrapes property prices per square meter (PVP — *Prezzo al metro quadro*) from Immobiliare.it listings.

## Project Structure

```
pvp/
├── pvp-scraper/
│   ├── pvp_scraper.py        # Main scraper — browses listing pages, extracts PVP data
│   ├── pvp_detail_scraper.py # Detail scraper — visits individual listing pages
│   └── jsonl_to_csv.py       # Converts JSONL output to CSV
├── pvp_sample.jsonl          # Sample scraped listing data (JSONL)
├── pvp_details.jsonl         # Detail-level scraped data (JSONL)
└── pvp_sample.csv            # CSV export of sample data
```

## Usage

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the main scraper
python pvp-scraper/pvp_scraper.py

# Scrape individual listing details
python pvp-scraper/pvp_detail_scraper.py

# Convert JSONL to CSV
python pvp-scraper/jsonl_to_csv.py
```

## Data Format

- **JSONL** — one JSON object per line, each representing a property listing
- **CSV** — tabular export with columns for price, area, location, PVP, etc.
