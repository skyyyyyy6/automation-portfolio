import asyncio
import os
import re
import sys
import httpx
from urllib.parse import quote_plus
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv()

brightdata_websocket = os.getenv("BRIGHTDATA_GOOGLEMAPS_WEBSOCKET")
webhook_url = os.getenv("N8N_WEBHOOK_URL")

keyword = "cafe"
zoom_level = 14
max_leads = 50

navigation_timeout = 120_000
item_timeout = 30_000

blocked_types_brightdata = {"image", "media", "font", "stylesheet", "ping", "other"}
blocked_types_local = {"ping", "other"}

blocked_hosts = [
    "googletagmanager.com",
    "google-analytics.com",
    "doubleclick.net",
    "googlesyndication.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "analytics.google.com",
    "googleadservices.com",
    "pagead2.googlesyndication.com",
    "stats.g.doubleclick.net",
    "adservice.google.com",
    "adsense.google.com",
    "lh3.googleusercontent.com",
    "lh4.googleusercontent.com",
    "lh5.googleusercontent.com",
    "lh6.googleusercontent.com",
    "streetviewpixels-pa.googleapis.com",
    "khms0.googleapis.com",
    "khms1.googleapis.com",
    "webchannel-pa.googleapis.com",
    "csi.gstatic.com",
    "play.google.com",
]

email_pattern = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
ignored_email_domains = {
    "example.com", "sentry.io", "google.com", "schema.org", "w3.org",
    "wixpress.com", "squarespace.com", "amazonaws.com", "cloudflare.com",
    "jquery.com", "apple.com", "microsoft.com",
}


async def find_email(website_url):
    if not website_url:
        return ""
    pages_to_check = [
        website_url,
        website_url.rstrip("/") + "/contact",
        website_url.rstrip("/") + "/kontak",
        website_url.rstrip("/") + "/about",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True, verify=False) as client:
            for page_url in pages_to_check:
                try:
                    response = await client.get(page_url, headers=headers)
                    for email in email_pattern.findall(response.text):
                        domain = email.split("@")[-1].lower()
                        if domain not in ignored_email_domains and not email.startswith(("noreply", "no-reply")) and len(email) < 60:
                            return email
                except Exception:
                    continue
    except Exception:
        pass
    return ""


def calculate_score(business):
    points = 0
    rating = float(business.get("rating") or 0)
    reviews = int(business.get("reviews") or 0)

    points += round((rating / 5) * 25)

    if reviews >= 500:
        points += 20
    elif reviews >= 100:
        points += 25
    elif reviews >= 50:
        points += 15
    else:
        points += 5

    if business.get("phone"):
        points += 20
    if business.get("email"):
        points += 15
    if not business.get("website"):
        points += 15
    else:
        points += 5

    grade = "A" if points >= 70 else ("B" if points >= 45 else "C")
    return min(points, 100), grade


async def send_lead(lead_data):
    if not webhook_url:
        return
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(webhook_url, json=lead_data)
    except Exception as e:
        print(f"webhook error: {e}")


async def send_summary(all_leads):
    if not webhook_url:
        return
    grade_count = {"A": 0, "B": 0, "C": 0}
    leads_with_phone = leads_with_email = 0
    for lead in all_leads:
        grade_count[lead["grade"]] += 1
        if lead["phone"] != "no phone":
            leads_with_phone += 1
        if lead["email"] != "no email":
            leads_with_email += 1
    summary = {
        "is_final": True,
        "koordinat": f"{latitude}, {longitude}",
        "total": len(all_leads),
        "grade_a": grade_count["A"],
        "grade_b": grade_count["B"],
        "grade_c": grade_count["C"],
        "has_phone": leads_with_phone,
        "has_email": leads_with_email,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(webhook_url, json=summary)
    except Exception as e:
        print(f"summary error: {e}")


async def block_unnecessary_requests(page):
    blocked_types = blocked_types_brightdata if brightdata_websocket else blocked_types_local

    async def handle_route(route, request):
        if request.resource_type in blocked_types:
            await route.abort()
            return
        for host in blocked_hosts:
            if host in request.url:
                await route.abort()
                return
        await route.continue_()

    await page.route("**/*", handle_route)


async def extract_business_data(page):
    return await page.evaluate("""
        () => {
            function fixDigits(s) {
                return s
                    .replace(/[٠-٩]/g, d => String(d.charCodeAt(0) - 0x0660))
                    .replace(/[۰-۹]/g, d => String(d.charCodeAt(0) - 0x06F0))
                    .replace(/[०-९]/g, d => String(d.charCodeAt(0) - 0x0966))
                    .replace(/[০-৯]/g, d => String(d.charCodeAt(0) - 0x09E6));
            }

            const h1 = document.querySelector("h1");
            const ratingPat = /^[1-5][.,]\\d(?:[^0-9]|$)/;
            const ratingEl = Array.from(document.querySelectorAll('[role="img"][aria-label]'))
                .find(el => ratingPat.test(fixDigits(el.getAttribute('aria-label') || '')));
            const ratingText = fixDigits(ratingEl?.getAttribute("aria-label") || "");

            const reviewPat = /^\\([\\d,.]+\\)$/;
            const reviewEl = Array.from(document.querySelectorAll('span, button'))
                .find(el => reviewPat.test(el.textContent?.trim() || ''));
            let reviewText = fixDigits(reviewEl?.textContent?.trim().replace(/[()]/g, '') || "");
            if (!reviewText) {
                const ariaEl = Array.from(document.querySelectorAll('[aria-label]'))
                    .find(el => /[\\d][\\d,.]* (review|ulasan)/i.test(el.getAttribute('aria-label') || ''));
                if (ariaEl) {
                    const match = fixDigits(ariaEl.getAttribute('aria-label')).match(/([\\d,.]+)/);
                    reviewText = match ? match[1].replace(/[,.]/g, '') : "";
                }
            }

            const addressEl = document.querySelector('[data-item-id="address"][aria-label]') ||
                              document.querySelector('[data-item-id="address"] [aria-label]');
            const phoneEl = document.querySelector('[data-item-id^="phone:tel"][aria-label]') ||
                            document.querySelector('[data-item-id^="phone:tel"] [aria-label]');
            const websiteEl = document.querySelector('a[data-item-id="authority"]');

            return {
                name:         h1?.textContent?.trim() || "",
                rating:       (ratingText.match(/^([1-5][.,]\\d)/)?.[1] || "").replace(",", "."),
                reviews:      reviewText.replace(/[,.]/g, "") || "",
                full_address: (addressEl?.getAttribute("aria-label") || "")
                    .replace(/^[^:]+:\\s*/i, "")
                    .replace(/[,،]\\s*(?:\\S*[^\\x00-\\x7F]\\S*|indon[eé]?sia)\\s*$/i, "")
                    .trim(),
                phone:        (phoneEl?.getAttribute("aria-label") || "").replace(/^[^:]+:\\s*/i, "").trim(),
                website:      websiteEl?.getAttribute("href") || "",
            };
        }
    """)


async def scroll_results(page):
    await page.evaluate("() => { const feed = document.querySelector('[role=\"feed\"]'); if (feed) feed.scrollBy(0, 2000); }")
    await asyncio.sleep(1.5)


async def reached_end(page):
    return await page.evaluate("""
        () => {
            for (const span of document.querySelectorAll("span")) {
                if (span.textContent.includes("You've reached the end") || span.textContent.includes("end of results")) return true;
            }
            return false;
        }
    """)


async def scrape(page):
    search_url = f"https://www.google.com/maps/search/{quote_plus(keyword)}/@{latitude},{longitude},{zoom_level}z"
    print(f"\n{area} | {latitude}, {longitude}")

    leads = []
    visited_urls = set()

    await page.goto(search_url, wait_until="domcontentloaded", timeout=navigation_timeout)
    try:
        await page.wait_for_selector('[role="feed"]', timeout=10_000)
    except Exception:
        await page.keyboard.press("Enter")
        await page.wait_for_selector('[role="feed"]', timeout=navigation_timeout)

    queue = []

    while len(leads) < max_leads:
        if not queue:
            for el in await page.query_selector_all('[role="feed"] a[href*="/maps/place/"]'):
                href = await el.get_attribute("href")
                if href and href not in visited_urls:
                    visited_urls.add(href)
                    queue.append(href)

            if not queue:
                if await reached_end(page):
                    break
                await scroll_results(page)
                continue

        place_url = queue.pop(0)

        try:
            await page.goto(place_url, wait_until="domcontentloaded", timeout=navigation_timeout)
            await page.wait_for_selector("h1", timeout=item_timeout)
            await asyncio.sleep(1.5)

            business = await extract_business_data(page)
            if not business.get("name"):
                continue

            coord_match = re.search(r'!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)', place_url)
            business["coordinates"] = f"{coord_match.group(1)}, {coord_match.group(2)}" if coord_match else ""
            business["email"] = await find_email(business.get("website", "")) if business.get("website") else ""

            score, grade = calculate_score(business)
            business["score"] = score
            business["grade"] = grade
            business["phone"] = business["phone"] or "no phone"
            business["email"] = business["email"] or "no email"
            business["website"] = business["website"] or "no website"
            business["full_address"] = business["full_address"] or "no address"
            business["coordinates"] = business["coordinates"] or "no coordinates"

            leads.append(business)
            print(f"  {len(leads)}/{max_leads}: {business['name']}")

            await send_lead(business)

        except Exception as e:
            print(f"  skip: {e}")

        if not queue and len(leads) < max_leads:
            try:
                await page.goto(search_url, wait_until="domcontentloaded", timeout=navigation_timeout)
                try:
                    await page.wait_for_selector('[role="feed"]', timeout=10_000)
                except Exception:
                    await page.keyboard.press("Enter")
                    await page.wait_for_selector('[role="feed"]', timeout=navigation_timeout)
                await scroll_results(page)
            except Exception as e:
                print(f"  nav error: {e}")
                break

    return leads[:max_leads]


def parse_coordinates(arg):
    parts = arg.replace(" ", "").split(",")
    return float(parts[0]), float(parts[1])


async def main():
    global keyword, area, latitude, longitude

    args = sys.argv[1:]
    coords_arg = next((a for a in args if "," in a and not a.startswith("--")), None)

    if not coords_arg:
        print("usage: python main.py \"lat, lng\"")
        sys.exit(1)

    latitude, longitude = parse_coordinates(coords_arg)
    area = f"{latitude:.4f}, {longitude:.4f}"

    async with async_playwright() as playwright:
        if brightdata_websocket:
            browser = await playwright.chromium.connect_over_cdp(brightdata_websocket)
        else:
            browser = await playwright.chromium.launch(
                headless=False,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
            )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
        )
        page = await context.new_page()
        await block_unnecessary_requests(page)

        leads = await scrape(page)

        await page.close()
        await context.close()
        await browser.close()

    print(f"\n{len(leads)} leads scraped." if leads else "\nno results.")
    await send_summary(leads)


if __name__ == "__main__":
    asyncio.run(main())
