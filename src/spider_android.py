from playwright.sync_api import sync_playwright
from google_play_scraper import app as get_app_details
import time
from .db import DB
from .image_utils import download_image, get_image_hash, save_icon
from .utils import get_random_user_agent, random_sleep

# Google Play Apps Home URL
APPS_HOME_URL = "https://play.google.com/store/apps"

def fetch_android_top_ids(country, limit=200):
    """
    Scrape the Google Play Store to get app IDs using Playwright.
    Attempts to navigate to Top Charts, but falls back to Home page content.
    """
    print(f"Scraping Android App IDs for {country} via Playwright...")
    
    app_ids = []
    
    try:
        with sync_playwright() as p:
            user_agent = get_random_user_agent()
            browser = p.chromium.launch() 
            context = browser.new_context(user_agent=user_agent)
            page = context.new_page()
            
            # Go to Apps home with country param
            url = f"{APPS_HOME_URL}?hl=en&gl={country}"
            print(f"  Navigating to {url}")
            page.goto(url, timeout=60000)
            page.wait_for_timeout(3000)
            
            # Try to click "Top charts"
            try:
                # Common selectors for "Top charts" button/tab
                # We try a few strategies
                top_chart_clicked = False
                
                # Strategy 1: exact text
                if not top_chart_clicked:
                    try:
                        page.get_by_text("Top charts", exact=False).first.click(timeout=3000)
                        print("  Clicked 'Top charts' by text")
                        top_chart_clicked = True
                        page.wait_for_timeout(3000)
                    except:
                        pass
                
                # Strategy 2: Role button
                if not top_chart_clicked:
                    try:
                        page.get_by_role("button", name="Top charts").first.click(timeout=3000)
                        print("  Clicked 'Top charts' button")
                        top_chart_clicked = True
                        page.wait_for_timeout(3000)
                    except:
                        pass
                        
                if not top_chart_clicked:
                     print("  Could not click 'Top charts', scraping Home page content instead.")
                
            except Exception as e:
                print(f"  Navigation warning: {e}")
            
            # Scroll and Collect
            max_scrolls = 20
            
            for i in range(max_scrolls):
                # 1. Collect Hrefs
                hrefs = page.evaluate('''() => {
                    return Array.from(document.querySelectorAll('a')).map(a => a.href)
                }''')
                
                new_count = 0
                for href in hrefs:
                    if '/store/apps/details?id=' in href:
                         try:
                            # Parse ID
                            aid = href.split('id=')[1].split('&')[0]
                            if aid not in app_ids:
                                app_ids.append(aid)
                                new_count += 1
                         except:
                            pass
                
                print(f"  Scroll {i+1}: Found {len(app_ids)} total unique apps (+{new_count} new)")
                
                if len(app_ids) >= limit:
                    break
                
                # 2. Scroll
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(2)
            
            browser.close()
            
        return app_ids[:limit]
        
    except Exception as e:
        print(f"Error scraping Android with Playwright for {country}: {e}")
        return app_ids

def run_android_spider(countries, limit, output_root):
    db = DB()
    print(f"Starting Android Spider (Playwright) for {countries}...")
    
    for country in countries:
        app_ids = fetch_android_top_ids(country, limit)
        print(f"Found {len(app_ids)} app IDs for {country}")
        
        for app_id in app_ids:
            try:
                # Get details using the library
                # Using country=country ensures we try to get localized data if available
                # lang='en' keeps the metadata fields predictable if we just want English, 
                # BUT PRD asks for localized name.
                # If we pass lang=country_code, google-play-scraper might work if it supports that code.
                # Let's try passing the country code as lang if len=2.
                lang_param = country if len(country) == 2 else 'en'
                
                details = get_app_details(
                    app_id,
                    lang=lang_param, 
                    country=country
                )
                
                title = details.get('title')
                icon_url = details.get('icon')
                
                # 1. Upsert App
                db.upsert_app('android', app_id)
                
                # 2. Upsert Localization
                db.upsert_localization('android', app_id, country, title)
                
                # 3. Process Icon
                image_bytes = download_image(icon_url)
                if image_bytes:
                    icon_hash = get_image_hash(image_bytes)
                    save_icon(image_bytes, 'android', app_id, icon_hash, output_root)
                    db.upsert_icon('android', app_id, country, icon_url, icon_hash)
            except Exception as e:
                print(f"Error processing android app {app_id}: {e}")
            
            # Rate limit
            random_sleep(1, 3)

    db.close()
