# Google Maps B2B Lead Generation

A Python scraper for collecting B2B business leads from Google Maps using `playwright` with async browser automation, real-time lead scoring, and n8n webhook delivery.

## Goal

The goal of this project is to automate B2B lead prospecting from Google Maps with real-time scoring and delivery:

1. Accept GPS coordinates as input to target a specific geographic area
2. Open Google Maps and search for a business keyword at the given location
3. Collect all business listing URLs from the search feed via infinite scroll
4. Visit each business page and extract name, rating, reviews, address, phone, and website
5. Scrape the business website for a contact email across homepage, contact, and about pages
6. Score each lead based on rating, review count, phone presence, email presence, and website status
7. Grade each lead as A, B, or C and send it to an n8n webhook in real-time
8. Send a final summary payload once all leads are collected

## Usage

```bash
python3 main.py "lat, lng"
```

Example:
```bash
python3 main.py "-6.2088, 106.8456"
```

## Target

The scraper targets any geographic area specified by GPS coordinates. Keyword, zoom level, and lead limit are configured at the top of `main.py`:

- **keyword** — business type to search (e.g. `cafe`, `salon`, `apotek`)
- **zoom_level** — Google Maps zoom (14 = district level)
- **max_leads** — maximum leads to collect per run

## Data Extracted

The scraper collects the following fields for each business:

- Business name
- Rating
- Review count
- Full address
- Phone number
- Website URL
- Email (scraped from the business website)
- GPS coordinates (extracted from the Maps URL)
- Score (0–100)
- Grade (A / B / C)

## Output

- **Per-lead POST** to n8n webhook as each lead is processed
- **Summary POST** at the end with total count, grade breakdown, and contact coverage

> Webhook URL is configured via `N8N_WEBHOOK_URL` in `.env`. Set `BRIGHTDATA_GOOGLEMAPS_WEBSOCKET` to route traffic through a BrightData proxy, or leave it empty to use a local browser.

## Demo

[demo](https://vt.tiktok.com/ZSQhUXGUg/)

