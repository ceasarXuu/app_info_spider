from playwright.sync_api import sync_playwright
import time
from .db import DB
from .image_utils import download_image, get_image_hash, save_icon, _save_thumbnail
from .utils import get_random_user_agent, random_sleep

# Tencent MyApp URLs
TENCENT_HOME_URL = "https://sj.qq.com/"
TENCENT_LIST_URL = "https://sj.qq.com/app"

def fetch_tencent_apps(limit=200):
    """
    Scrape Tencent MyApp (Yingyongbao) for top apps.
    Returns list of dict: {'id': pkg, 'name': name, 'icon': url}
    """
    print(f"Scraping Tencent MyApp (Android CN) for top {limit} apps...")
    
    results = {}
    
    try:
        with sync_playwright() as p:
            user_agent = get_random_user_agent()
            browser = p.chromium.launch()
            context = browser.new_context(user_agent=user_agent)
            page = context.new_page()
            
            # Navigate to App List page which usually has a ranking or popular list
            print(f"  Navigating to {TENCENT_LIST_URL}")
            page.goto(TENCENT_LIST_URL, timeout=60000)
            page.wait_for_timeout(3000)
            
            # Scroll to load more
            # Estimate: 20 apps per screen? 
            max_scrolls = max(5, limit // 10)
            
            for i in range(max_scrolls):
                # Validating if we have enough
                if len(results) >= limit:
                    break
                
                # Scraping Logic:
                # We look for links containing /appdetail/
                # Structure assumption: 
                # Container -> A (href=.../appdetail/pkg) -> Img (Icon) + Text (Name)
                # OR
                # Container -> Img
                #           -> Name
                
                # Heuristic extraction using JS to be fast and handle DOM traversal
                items = page.evaluate('''() => {
                    const data = [];
                    // Find all links to app details
                    const links = Array.from(document.querySelectorAll('a[href*="/appdetail/"]'));
                    
                    links.forEach(link => {
                        const href = link.href;
                        const pkg = href.split('/appdetail/')[1].split('?')[0];
                        
                        // Try to find name and icon relative to this link
                        // Case A: The link wraps the entire card or icon
                        // Case B: The link is just the name
                        
                        let name = link.innerText.trim();
                        let icon = "";
                        
                        // Look for img inside header or near
                        const img = link.querySelector('img');
                        if (img) {
                            icon = img.src;
                        } else {
                            // Link might be text, try to find img in parent container
                            // Go up 1-2 levels
                            let parent = link.parentElement;
                            if (parent) {
                                const parentImg = parent.querySelector('img');
                                if (parentImg) icon = parentImg.src;
                                
                                if (!name) name = parent.innerText.trim();
                                
                                // Try one more level up for card container
                                if (!icon || !name) {
                                    let grandParent = parent.parentElement;
                                    if(grandParent) {
                                        const gpImg = grandParent.querySelector('img');
                                        if (gpImg && !icon) icon = gpImg.src;
                                        if (grandParent.innerText && (!name || name.length < 2)) name = grandParent.innerText.trim();
                                    }
                                }
                            }
                        }
                        
                        if (pkg && name && icon) {
                            data.push({
                                id: pkg,
                                name: name.split('\\n')[0], // Take first line if multiple
                                icon: icon
                            });
                        }
                    });
                    return data;
                }''')
                
                for item in items:
                    pkg = item.get('id')
                    if pkg and pkg not in results:
                        # Clean name
                        name = item.get('name', '').strip()
                        # Sometimes name captures too much text (e.g. "Name\nScore\nDownload")
                        # We try to heuristically clean it if it's too long? 
                        # For now, trust the split('\n')[0] from JS.
                        
                        results[pkg] = item
                
                print(f"  Scroll {i+1}: Found {len(results)} apps...")
                
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                random_sleep(1, 2)
            
            browser.close()
            
    except Exception as e:
        print(f"Error scraping Tencent: {e}")
        
    return list(results.values())[:limit]

def run_tencent_spider(limit, output_root):
    db = DB()
    print(f"Starting Tencent Spider (Android CN)...")
    
    apps = fetch_tencent_apps(limit)
    print(f"Found {len(apps)} apps from Tencent MyApp")
    
    country = 'cn'
    
    for app in apps:
        try:
            app_id = app['id']
            name = app['name']
            icon_url = app['icon']
            
            # skip invalid
            if not app_id or not icon_url:
                continue
            
            # 1. Upsert App
            db.upsert_app('android', app_id)
            
            # 2. Upsert Localization
            # We treat Tencent data as 'cn' localization for this Android app
            db.upsert_localization('android', app_id, country, name)
            
            # 3. Process Icon
            # Optimization: Check DB hash? 
            # We just download.
            
            image_bytes = download_image(icon_url)
            if image_bytes:
                icon_hash = get_image_hash(image_bytes)
                save_icon(image_bytes, 'android', app_id, icon_hash, output_root)
                db.upsert_icon('android', app_id, country, icon_url, icon_hash)
                
        except Exception as e:
            print(f"Error processing tencent app {app.get('id')}: {e}")
            
    db.close()
