# PVP Scraper — Italian Judicial Real Estate Auctions

Scrapes property listings from [PVP.giustizia.it](https://pvp.giustizia.it) — the official Italian portal for judicial real estate auctions (*vendite immobiliari giudiziarie*).

## What It Does

Two-stage scraping pipeline:

1. **Listings** (`pvp_scraper.py`) — Paginates through search results, extracting basic listing data (price, location, type, court)
2. **Details** (`pvp_detail_scraper.py`) — Fetches full details per listing, including PDF attachments (deeds, survey plans, court rulings)

```
pvp_scraper.py ──► pvp_listings.jsonl ──► pvp_detail_scraper.py ──► pvp_details.jsonl
                                          └────────────► attachments/
                                                           ├── {id}/file1.pdf
                                                           └── {id}/file2.pdf
```

## Quick Start

```bash
# Check how many listings exist (dry run)
make dry-run REGION="Emilia-Romagna"

# Scrape listings
make scrape REGION="Emilia-Romagna" SIZE=20 PAGES=100

# Fetch details for scraped listings
make scrape-detail

# Fetch details + download PDF attachments
make scrape-detail-download

# Convert to CSV
make csv

# Filter by region name
make csv FILTER=Emilia
```

Or run scripts directly:

```bash
# Scrape listings (default: Emilia-Romagna)
python3 pvp-scraper/pvp_scraper.py --regione "Lombardia" --size 20 --max-pages 50

# Scrape all of Italy
python3 pvp-scraper/pvp_scraper.py --regione ""

# Fetch details + download PDFs
python3 pvp-scraper/pvp_detail_scraper.py \
    --input pvp_listings.jsonl \
    --download --outdir attachments \
    --limit 100

# Convert to CSV
python3 pvp-scraper/jsonl_to_csv.py pvp_listings.jsonl
```

## Scripts

### `pvp_scraper.py` — Listings Scraper

Paginates through the PVP search API and saves listings as JSONL.

| Argument | Default | Description |
|---|---|---|
| `--regione` | `Emilia-Romagna` | Region to search (empty = all Italy) |
| `--nazione` | `Italia` | Country filter |
| `--size` | `20` | Items per page |
| `--raggio` | `25` | Search radius (km) |
| `--tipo-lotto` | `IMMOBILI` | Lot type |
| `--delay` | `1.0` | Avg delay between requests (jittered ±50%) |
| `--page-delay` | `10.0` | Avg delay between pages (jittered ±50%) |
| `--max-pages` | `0` | Max pages to fetch (0 = all) |
| `--start-page` | `0` | Resume from page N |
| `--output` | `pvp_listings.jsonl` | Output file |
| `--dry-run` | | Show totals only, no scraping |

### `pvp_detail_scraper.py` — Detail Scraper

Fetches full details for individual listings, optionally downloading PDF attachments.

| Argument | Default | Description |
|---|---|---|
| `--ids` | | Space-separated listing IDs |
| `--ids-file` | | File with one ID per line |
| `--input` | | JSONL file to extract IDs from |
| `--output` | `pvp_details.jsonl` | Output file |
| `--download` | | Download PDF attachments |
| `--outdir` | `attachments` | Directory for PDFs |
| `--delay` | `1.0` | Avg delay between detail requests (s) |
| `--page-delay` | `10.0` | Avg delay between listings (s) |
| `--download-delay` | `2.0` | Avg delay between PDF downloads (s) |
| `--limit` | `0` | Limit to first N IDs (0 = all) |
| `--skip-download` | | Fetch details only, no PDFs |

### `jsonl_to_csv.py` — JSONL to CSV Converter

Converts JSONL output to flat CSV with flattened nested objects.

| Argument | Default | Description |
|---|---|---|
| `input` | *(required)* | Input JSONL file |
| `-o` | `*.csv` | Output CSV file |
| `-c` | all | Comma-separated column names to include |
| `-f` | none | Regex filter on JSON lines |
| `-n` | `0` | Limit to first N data rows |

## Data Format

### JSONL Output

First line is metadata, subsequent lines are listing objects:

```jsonl
{"_meta": true, "source": "pvp.giustizia.it", "scraped_at": "2025-01-01T00:00:00Z", "total_elements": 1234, "total_pages": 62, "params": {...}}
{"id": 4571457, "prezzoBaseAsta": 150000, "indirizzo": {"citta": "Roma", "cap": "00100", ...}, ...}
{"id": 4571458, ...}
```

### CSV Columns

| Column | Description |
|---|---|
| `id` | Listing ID |
| `tipo_lotto` | Lot type |
| `prezzo_base_asta` | Base auction price |
| `offerta_minima` | Minimum offer |
| `data_vendita` | Sale date |
| `citta` | City |
| `provincia` | Province |
| `latitudine` | Latitude |
| `longitudine` | Longitude |
| `tribunale` | Court |
| `desc_lotto` | Lot description |
| ... | *(and more — see `FIELDS` in script)* |

## Project Structure

```
pvp/
├── pvp-scraper/
│   ├── pvp_scraper.py        # Main listings scraper
│   ├── pvp_detail_scraper.py # Detail + attachment scraper
│   └── jsonl_to_csv.py       # JSONL → CSV converter
├── tests/                    # Test suite
├── Makefile                  # Build & run commands
├── requirements.txt          # Dependencies (stdlib only)
└── README.md                 # This file
```

## Requirements

- Python ≥ 3.9 (stdlib only — no pip packages needed)

## Bot Detection Prevention

All scripts use jittered delays (±50% random variation) to avoid patterns:
- Request delay: jittered around `--delay`
- Page delay: jittered around `--page-delay`
- Download delay: jittered around `--download-delay`

## License

Internal use only. Scrape responsibly and respect the source website's terms of service.
