import requests
import os
import time
from .utils import get_random_header, random_sleep
from .db import DB
from .image_utils import download_image, get_image_hash, save_icon

# Base URL for iTunes RSS
RSS_URL_TEMPLATE = "https://rss.applemarketingtools.com/api/v2/{country}/apps/top-free/{limit}/apps.json"

def fetch_rss(country, limit=200):
    # API tends to fail with 500 for large limits (e.g. 200) on applemarketingtools.
    # We implement a fallback strategy.
    
    limits_to_try = [limit]
    if limit > 50:
        if 50 not in limits_to_try: limits_to_try.append(50)
    if limit > 25:
         if 25 not in limits_to_try: limits_to_try.append(25)
         
    for current_limit in limits_to_try:
        url = RSS_URL_TEMPLATE.format(country=country, limit=current_limit)
        print(f"Fetching iOS RSS for {country} (limit={current_limit})...")
        random_sleep(1, 2) # Safety delay
        
        try:
            resp = requests.get(url, headers=get_random_header(), timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                results = data.get('feed', {}).get('results', [])
                if results:
                    return results
            elif resp.status_code >= 500:
                print(f"  Server error {resp.status_code} for limit {current_limit}, trying lower...")
                continue
            else:
                 resp.raise_for_status()
                 
        except Exception as e:
            print(f"  Error fetching iOS RSS for {country} (limit={current_limit}): {e}")
            
    print(f"Failed to fetch iOS RSS for {country} after retries.")
    return []

def fetch_metadata_batch(app_ids):
    """
    Fetch metadata (Bundle ID) for a batch of app IDs using iTunes Lookup API.
    Returns dict: { '123': 'com.example.app' }
    """
    if not app_ids:
        return {}
    
    # Split into chunks of 150 (limit is ~200)
    chunk_size = 150
    lookup_map = {}
    
    for i in range(0, len(app_ids), chunk_size):
        chunk = app_ids[i:i+chunk_size]
        id_str = ",".join(chunk)
        url = f"https://itunes.apple.com/lookup?id={id_str}"
        
        try:
            random_sleep(0.5, 1)
            resp = requests.get(url, headers=get_random_header(), timeout=20)
            resp.raise_for_status()
            data = resp.json()
            
            for item in data.get('results', []):
                numeric_id = str(item.get('trackId'))
                bundle_id = item.get('bundleId')
                if numeric_id and bundle_id:
                    lookup_map[numeric_id] = bundle_id
                    
        except Exception as e:
            print(f"Error fetching metadata batch: {e}")
            
    return lookup_map

def run_ios_spider(countries, limit, output_root):
    db = DB() 
    # db path is relative to src/db.py default, which handles itself.
    
    print(f"Starting iOS Spider for {countries}...")
    
    for country in countries:
        results = fetch_rss(country, limit)
        print(f"Found {len(results)} apps for {country}")
        
        if not results:
            continue
            
        # Collect IDs for batch lookup
        all_ids = [res.get('id') for res in results if res.get('id')]
        print(f"Fetching metadata for {len(all_ids)} apps...")
        bundle_id_map = fetch_metadata_batch(all_ids)
        
        for app in results:
            # RSS fields:
            # id, name, artworkUrl100, artistName, url
            app_id = app.get('id')
            name = app.get('name')
            # Fetch recovered bundle id
            bundle_id = bundle_id_map.get(str(app_id))
            
            # Upgrade resolution
            # Standard: .../100x100bb.jpg
            # We try to get 512x512 or 1024x1024
            original_icon = app.get('artworkUrl100')
            icon_url = original_icon
            if original_icon and '100x100' in original_icon:
                icon_url = original_icon.replace('100x100', '512x512')
            
            if not app_id:
                continue
                
            # 1. Upsert App (Store-level)
            db.upsert_app('ios', app_id, bundle_id=bundle_id)
            
            # 2. Upsert Localization (Country-level)
            db.upsert_localization('ios', app_id, country, name)
            
            # 3. Process Icon
            # Check if we already have a hash for this app/country to avoid re-downloading if URL hasn't changed?
            # Actually, URL might contain a token or version.
            # But the requirement says: "只要看到新 icon_url 或 pulled_at 到期 → 触发下载"
            # For simplicity in this v1, we always check current hash in DB.
            # If we want to be smarter, we can check if icon_url is same as in DB.
            
            # Optimization: Check if icon_url matches DB. If so, skip download.
            # We assume the RSS provides a fresh URL.
            
            existing_hash = db.get_existing_icon_hash('ios', app_id, country)
            
            # Perform download (or if we trust URL stability, we could skip).
            # But let's download to be safe and calculating hash as per PRD.
            # To go REALLY fast, we could check if URL changed. Usually iTunes URLs are stable for a version.
            # Let's download.
            
            image_bytes = download_image(icon_url)
            if image_bytes:
                icon_hash = get_image_hash(image_bytes)
                save_icon(image_bytes, 'ios', app_id, icon_hash, output_root)
                db.upsert_icon('ios', app_id, country, icon_url, icon_hash)
            else:
                print(f"Failed to download icon for ios {app_id} {country}")

    db.close()
