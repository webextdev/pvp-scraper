#!/usr/bin/env python3
"""
Fetch PVP detail data (including attachments) for one or more listing IDs.

Delay behavior:
  --delay  N        Average delay between requests. Actual sleep is random
                    in range [N/2 .. 3*N/2].
  --page-delay N    Delay between detail pages (default: 10 seconds),
                    also jittered to [N/2 .. 3*N/2].
  --download-delay N  Delay between attachment downloads (default: 2.0s),
                    also jittered.

Reads listing IDs from CLI args, a file, or a JSONL input file.
Outputs detail JSON (one per line) and optionally downloads PDF attachments.

Usage:
    python3 pvp_detail_scraper.py --ids 4571457                     # Single ID
    python3 pvp_detail_scraper.py --ids 4571457 1738450 1772673     # Multiple IDs
    python3 pvp_detail_scraper.py --ids-file ids.txt                # IDs from file
    python3 pvp_detail_scraper.py --input pvp_listings.jsonl        # Extract IDs from JSONL
    python3 pvp_detail_scraper.py --ids-file ids.txt --download --outdir /data/pdfs

Detail API endpoint:
    GET https://pvp.giustizia.it/ve-3f723b85-986a1b71/ve-ms/vendite/{ID}/restricted

Attachment downloads:
    GET https://resource-pvp.giustizia.it/allegati/{ID}/{filename}?versionId={VER}
"""

import argparse
import json
import os
import random
import sys
import time
from urllib import request, error
from urllib.parse import quote


def jittered_delay(avg_s):
    """Sleep for a random duration centered on avg_s, ranging from avg_s/2 to 3*avg_s/2."""
    low = avg_s / 2.0
    high = avg_s + low
    sleep_for = random.uniform(low, high)
    time.sleep(sleep_for)


DETAIL_API = "https://pvp.giustizia.it/ve-3f723b85-986a1b71/ve-ms/vendite/{id}/restricted"
ATTACHMENT_BASE = "https://resource-pvp.giustizia.it"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://pvp.giustizia.it",
    "Referer": "https://pvp.giustizia.it/pvp/it/detail_annunci.page",
}


def fetch_detail(annunci_id, delay_s):
    """Fetch detail data for one listing."""
    url = DETAIL_API.format(id=annunci_id)
    req = request.Request(url, headers=HEADERS)
    try:
        with request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("body"):
                return data["body"]
            return None
    except error.HTTPError as e:
        print(f"  HTTP {e.code} for ID {annunci_id}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  Error for ID {annunci_id}: {e}", file=sys.stderr)
        return None
    finally:
        if delay_s > 0:
            jittered_delay(delay_s)


def download_attachment(detail_body, annunci_id, outdir, download_delay_s=2.0):
    """Download all attachments for a listing."""
    allegati = detail_body.get("allegati", [])
    if not allegati:
        return 0

    listing_dir = os.path.join(outdir, str(annunci_id))
    os.makedirs(listing_dir, exist_ok=True)

    downloaded = 0
    for att in allegati:
        filename = att.get("nomeFile", f"attachment_{att.get('idAllegato')}")
        link = att.get("linkAllegato", "")

        if not link:
            continue

        # Build full URL from resource domain
        if link.startswith("/"):
            link = quote(link, safe="/:?=&")
            download_url = ATTACHMENT_BASE + link
        else:
            download_url = link

        filepath = os.path.join(listing_dir, filename)

        if os.path.exists(filepath):
            print(f"    Skipping (exists): {filename}", file=sys.stderr)
            downloaded += 1
            continue

        try:
            req = request.Request(download_url, headers={"User-Agent": HEADERS["User-Agent"]})
            with request.urlopen(req, timeout=60) as resp:
                content = resp.read()
                with open(filepath, "wb") as f:
                    f.write(content)
            size_kb = len(content) / 1024
            print(f"    Downloaded: {filename} ({size_kb:.1f} KB)", file=sys.stderr)
            downloaded += 1
        except Exception as e:
            print(f"    Failed: {filename} - {e}", file=sys.stderr)

        if download_delay_s > 0:
            jittered_delay(download_delay_s)

    return downloaded


def extract_ids_from_jsonl(filepath):
    """Extract listing IDs from a JSONL file."""
    ids = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("_meta"):
                continue
            if "id" in obj:
                ids.append(obj["id"])
    return ids


def main():
    parser = argparse.ArgumentParser(
        description="Fetch PVP listing details and download attachments"
    )

    # Input methods
    parser.add_argument("--ids", nargs="*", help="Listing IDs (space-separated)")
    parser.add_argument("--ids-file", help="File with one ID per line")
    parser.add_argument("--input", help="JSONL file to extract IDs from")

    parser.add_argument("--output", default="pvp_details.jsonl", help="Output JSONL file")
    parser.add_argument("--download", action="store_true", help="Download PDF attachments")
    parser.add_argument("--outdir", default="attachments", help="Directory for downloaded PDFs")
    parser.add_argument("--delay", type=float, default=1.0, help="Average delay between detail requests (s). Jitter: [delay/2 .. 3*delay/2]")
    parser.add_argument("--page-delay", type=float, default=10.0, help="Average delay between detail pages (s). Jitter: [page-delay/2 .. 3*page-delay/2]")
    parser.add_argument("--download-delay", type=float, default=2.0, help="Average delay between attachment downloads (s). Jitter: [download-delay/2 .. 3*download-delay/2]")
    parser.add_argument("--limit", type=int, default=0, help="Limit to first N IDs (0=all)")
    parser.add_argument("--skip-download", action="store_true", help="Only fetch details, no PDFs")
    args = parser.parse_args()

    # Collect IDs
    ids = []
    if args.ids:
        ids = [int(i) for i in args.ids]
    elif args.ids_file:
        with open(args.ids_file) as f:
            ids = [int(line.strip()) for line in f if line.strip() and not line.startswith("#")]
    elif args.input:
        ids = extract_ids_from_jsonl(args.input)

    if not ids:
        print("No listing IDs provided.", file=sys.stderr)
        sys.exit(1)

    if args.limit > 0:
        ids = ids[:args.limit]

    print(f"Listing IDs to process: {len(ids)}", file=sys.stderr)
    print(f"Output: {args.output}", file=sys.stderr)
    if args.download:
        print(f"Download dir: {args.outdir}", file=sys.stderr)
    print(file=sys.stderr)

    # Process
    total_downloaded = 0
    with open(args.output, "w", encoding="utf-8") as f:
        # Write metadata
        meta = {"_meta": True, "source": "pvp.giustizia.it/detail", "ids_processed": len(ids)}
        f.write(json.dumps(meta, ensure_ascii=False) + "\n")

        for i, ann_id in enumerate(ids):
            detail = fetch_detail(ann_id, delay_s=args.delay)

            if detail is None:
                print(f"[{i+1}/{len(ids)}] ID {ann_id}: FAILED", file=sys.stderr)
                continue

            # Write detail JSON
            record = {"id": ann_id, "detail": detail}
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

            allegati_count = len(detail.get("allegati", []))
            print(f"[{i+1}/{len(ids)}] ID {ann_id}: OK ({allegati_count} attachments)", file=sys.stderr)

            # Download attachments if requested
            if args.download and not args.skip_download:
                count = download_attachment(detail, ann_id, args.outdir, download_delay_s=args.download_delay)
                total_downloaded += count

            # Page delay between listings
            if args.page_delay > 0 and i < len(ids) - 1:
                jittered_delay(args.page_delay)

    print(f"\nDone! {len(ids)} IDs processed -> {args.output}", file=sys.stderr)
    if args.download:
        print(f"Total PDFs downloaded: {total_downloaded}", file=sys.stderr)


if __name__ == "__main__":
    main()
