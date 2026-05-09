#!/usr/bin/env python3
"""
Scraper for PVP - Italian judicial real estate auctions (pvp.giustizia.it).

Paginates through all listings and saves to JSONL (one JSON per line).

Delay behavior:
  --delay  N        Average delay between requests. Actual sleep is random
                    in range [N/2 .. 3*N/2] to avoid bot detection patterns.
  --page-delay N    Additional delay between pages (default: 10 seconds),
                    also jittered to [N/2 .. 3*N/2].

Usage:
    python3 pvp_scraper.py                                  # Emilia-Romagna default
    python3 pvp_scraper.py --regione "Lombardia"            # Custom region
    python3 pvp_scraper.py --regione ""                     # All of Italy
    python3 pvp_scraper.py --size 24 --output out.jsonl
    python3 pvp_scraper.py --max-pages 50 --delay 1.5 --page-delay 12
    python3 pvp_scraper.py --dry-run                        # Show totals only
"""

import argparse
import json
import random
import sys
import time
from datetime import datetime
from urllib import request, error


def jittered_delay(avg_s):
    """Sleep for a random duration centered on avg_s, ranging from avg_s/2 to 3*avg_s/2."""
    low = avg_s / 2.0
    high = avg_s + low
    sleep_for = random.uniform(low, high)
    time.sleep(sleep_for)


API_URL = "https://pvp.giustizia.it/ric-496b258c-986a1b71/ric-ms/ricerca/vendite"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://pvp.giustizia.it",
    "Referer": "https://pvp.giustizia.it/pvp/it/lista_annunci.page",
}


def fetch_page(search_body, request_delay_s, page_delay_s):
    """POST search to API, return parsed dict or None."""
    data = json.dumps(search_body).encode("utf-8")
    req = request.Request(API_URL, data=data, headers=HEADERS, method="POST")
    try:
        with request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as e:
        print(f"  HTTP {e.code}: {e.reason}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  Error: {e}", file=sys.stderr)
        return None
    finally:
        if request_delay_s > 0:
            jittered_delay(request_delay_s)
        if page_delay_s > 0:
            jittered_delay(page_delay_s)


def run(args):
    """Main scraping loop."""
    search = {
        "language": "it",
        "page": 0,
        "size": args.size,
        "searchWith": "Ricerca Geografica",
        "codTipoLotto": args.tipo_lotto,
        "raggioAzione": args.raggio,
        "nazione": args.nazione,
        "regione": args.regione,
    }

    # Dry run - just show totals
    if args.dry_run:
        print("=== DRY RUN ===", file=sys.stderr)
        print(json.dumps(search, indent=2, ensure_ascii=False), file=sys.stderr)
        r = fetch_page(search, request_delay_s=0, page_delay_s=0)
        if r and r.get("body"):
            b = r["body"]
            print(f"Total listings: {b['totalElements']:,}", file=sys.stderr)
            print(f"Total pages   : {b['totalPages']:,}", file=sys.stderr)
            print(f"Items/page    : {b['size']}", file=sys.stderr)
        return

    # Fetch page 0 for totals
    search["page"] = 0
    print("Fetching page 0 ...", file=sys.stderr)
    r0 = fetch_page(search, request_delay_s=0, page_delay_s=0)
    if not r0 or "body" not in r0:
        print("Failed to fetch first page.", file=sys.stderr)
        sys.exit(1)

    b0 = r0["body"]
    total_pages = b0["totalPages"]
    total_elems = b0["totalElements"]

    print(f"Total listings : {total_elems:,}", file=sys.stderr)
    print(f"Total pages    : {total_pages:,}", file=sys.stderr)
    print(f"Output         : {args.output}", file=sys.stderr)
    print(file=sys.stderr)

    # Write JSONL
    with open(args.output, "w", encoding="utf-8") as f:
        # Line 1: metadata
        meta = {
            "_meta": True,
            "source": "pvp.giustizia.it",
            "scraped_at": datetime.utcnow().isoformat() + "Z",
            "total_elements": total_elems,
            "total_pages": total_pages,
            "params": {
                "regione": args.regione,
                "nazione": args.nazione,
                "size": args.size,
                "raggio": args.raggio,
                "tipo_lotto": args.tipo_lotto,
            },
        }
        f.write(json.dumps(meta, ensure_ascii=False) + "\n")

        # Page 0
        items0 = b0.get("content", [])
        for item in items0:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
        written = len(items0)
        print(f"  Page 0/{total_pages-1}: {written} items", file=sys.stderr)

        # Determine max pages to fetch
        max_pg = args.max_pages if args.max_pages > 0 else total_pages

        # Remaining pages
        for pg in range(1, max_pg):
            if pg < args.start_page:
                continue

            search["page"] = pg
            result = fetch_page(search, request_delay_s=args.delay, page_delay_s=args.page_delay)
            if not result or "body" not in result:
                print(f"  Failed at page {pg}. Stopping.", file=sys.stderr)
                break

            items = result["body"].get("content", [])
            for item in items:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
            written += len(items)
            pct = (pg / total_pages) * 100
            print(f"  Page {pg}/{total_pages-1}: {len(items)} items ({pct:.1f}%, {written:,} total)", file=sys.stderr)

            if not items:
                print("  Empty page. Done.", file=sys.stderr)
                break

    print(f"\nDone! {written:,} listings -> {args.output}", file=sys.stderr)


def main():
    p = argparse.ArgumentParser(description="Scrape PVP judicial auction listings")
    p.add_argument("--regione", default="Emilia-Romagna", help="Region (default: Emilia-Romagna)")
    p.add_argument("--nazione", default="Italia", help="Country (default: Italia)")
    p.add_argument("--size", type=int, default=20, help="Items per page")
    p.add_argument("--raggio", type=int, default=25, help="Search radius in km")
    p.add_argument("--tipo-lotto", default="IMMOBILI", help="Lot type")
    p.add_argument("--start-page", type=int, default=0, help="Start from page N")
    p.add_argument("--output", default="pvp_listings.jsonl", help="Output JSONL file")
    p.add_argument("--delay", type=float, default=1.0, help="Average delay between requests (s). Actual jitter: [delay/2 .. 3*delay/2]")
    p.add_argument("--page-delay", type=float, default=10.0, help="Average delay between pages (s). Actual jitter: [page-delay/2 .. 3*page-delay/2]")
    p.add_argument("--max-pages", type=int, default=0, help="Max pages to fetch (0 = all)")
    p.add_argument("--dry-run", action="store_true", help="Show totals only")
    args = p.parse_args()
    run(args)


if __name__ == "__main__":
    main()
