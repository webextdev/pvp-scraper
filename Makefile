.PHONY: scrape scrape-detail scrape-detail-download convert csv dry-run clean help

REGION  ?= Emilia-Romagna
SIZE    ?= 20
DELAY   ?= 1.0
PAGES   ?= 0          # 0 = all pages
START   ?= 0
OUTPUT  ?= pvp_listings.jsonl

# Colors for terminal
GREEN  := \033[0;32m
YELLOW := \033[0;33m
CYAN   := \033[0;36m
NC     := \033[0m       # No Color

help:
	@echo "$(CYAN)PVP Scraper - Commands$(NC)"
	@echo ""
	@echo "$(GREEN)Scraping$(NC)"
	@echo "  make scrape REGION=Lombardia SIZE=50   # Scrape listings for a region"
	@echo "  make scrape REGION=''                  # Scrape all of Italy"
	@echo "  make scrape-detail INPUT=$(OUTPUT)     # Fetch details for scraped listings"
	@echo "  make scrape-detail-download            # Fetch details + download PDFs"
	@echo "  make dry-run                           # Check total listings (no scraping)"
	@echo ""
	@echo "$(GREEN)Data$(NC)"
	@echo "  make csv                               # Convert JSONL to CSV"
	@echo "  make csv FILTER=Emilia                 # Filter by region name"
	@echo ""
	@echo "$(GREEN)Other$(NC)"
	@echo "  make clean                             # Remove generated files"
	@echo ""
	@echo "$(YELLOW)Examples$(NC)"
	@echo "  make scrape REGION=\\\"Emilia-Romagna\\\" SIZE=20 PAGES=10"
	@echo "  make scrape-detail INPUT=pvp_listings.jsonl LIMIT=100"

# --- Scraping ---

scrape:
	@echo "$(CYAN)Scraping PVP listings...$(NC)"
	python3 pvp-scraper/pvp_scraper.py \
		--regione "$(REGION)" \
		--size $(SIZE) \
		--delay $(DELAY) \
		--max-pages $(PAGES) \
		--start-page $(START) \
		--output $(OUTPUT)

scrape-detail:
	@echo "$(CYAN)Fetching listing details...$(NC)"
	python3 pvp-scraper/pvp_detail_scraper.py \
		--input $(OUTPUT) \
		--output pvp_details.jsonl \
		--delay $(DELAY)

scrape-detail-download:
	@echo "$(CYAN)Fetching details + downloading attachments...$(NC)"
	python3 pvp-scraper/pvp_detail_scraper.py \
		--input $(OUTPUT) \
		--output pvp_details.jsonl \
		--download \
		--outdir attachments \
		--delay $(DELAY)

dry-run:
	@echo "$(CYAN)Dry run - checking totals...$(NC)"
	python3 pvp-scraper/pvp_scraper.py \
		--regione "$(REGION)" \
		--size $(SIZE) \
		--dry-run

# --- Data conversion ---

csv:
	@echo "$(CYAN)Converting JSONL to CSV...$(NC)"
	python3 pvp-scraper/jsonl_to_csv.py $(OUTPUT) $(FILTER_FLAGS)

# --- Housekeeping ---

clean:
	@echo "$(YELLOW)Cleaning generated files...$(NC)"
	rm -f *.jsonl *.csv
	rm -rf attachments/
	@echo "$(GREEN)Clean complete.$(NC)"
