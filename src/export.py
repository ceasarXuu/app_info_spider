import json
import csv
import os
from .db import DB

def export_metadata(output_root):
    db = DB()
    cursor = db.conn.cursor()
    
    # metrics
    print("Starting export...")
    
    # 1. Fetch all apps
    cursor.execute("SELECT store, app_id, bundle_id, last_seen_at FROM apps")
    apps = cursor.fetchall()
    
    export_data = []
    
    for app in apps:
        store = app['store']
        app_id = app['app_id']
        
        item = {
            'store': store,
            'app_id': app_id,
            'bundle_id': app['bundle_id'],
            'last_seen_at': app['last_seen_at'],
            'localizations': {},
            'icons': {}
        }
        
        # Fetch localizations
        cursor.execute("SELECT country, name_localized FROM app_localizations WHERE store=? AND app_id=?", (store, app_id))
        locs = cursor.fetchall()
        for loc in locs:
            item['localizations'][loc['country']] = loc['name_localized']
            
        # Fetch icons
        cursor.execute("SELECT country, icon_url, icon_hash FROM app_icons WHERE store=? AND app_id=?", (store, app_id))
        icons = cursor.fetchall()
        for icon in icons:
            item['icons'][icon['country']] = {
                'url': icon['icon_url'],
                'hash': icon['icon_hash'],
                # We can also infer local path if needed, usually icons/store/app_id/hash.png
                'local_path': f"icons/{store}/{app_id}/{icon['icon_hash']}.png"
            }
            
        export_data.append(item)
        
    db.close()
    
    # Save JSON
    metadata_dir = os.path.join(output_root, 'metadata')
    os.makedirs(metadata_dir, exist_ok=True)
    
    json_path = os.path.join(metadata_dir, 'apps_metadata.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    
    print(f"Exported {len(export_data)} apps to {json_path}")
    
    # Save CSV (Flattened version - focusing on US, JP as examples or just summary)
    # Flexible CSV: store, app_id, name (US), name (JP), icon_hash (US)
    csv_path = os.path.join(metadata_dir, 'apps_metadata.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        # Header
        writer.writerow(['store', 'app_id', 'bundle_id', 'last_seen_at', 'name_us', 'name_jp', 'icon_hash_us'])
        
        for item in export_data:
            writer.writerow([
                item['store'],
                item['app_id'],
                item['bundle_id'],
                item['last_seen_at'],
                item['localizations'].get('us', ''),
                item['localizations'].get('jp', ''),
                item['icons'].get('us', {}).get('hash', '')
            ])
            
    print(f"Exported CSV to {csv_path}")
    
    # Generate Summary Dictionary
    ios_apps = [a for a in export_data if a['store'] == 'ios']
    android_apps = [a for a in export_data if a['store'] == 'android']
    
    # Intersection based on Bundle ID (iOS) matches Package Name (Android)
    ios_bundles = set(a['bundle_id'] for a in ios_apps if a['bundle_id'])
    android_pkgs = set(a['app_id'] for a in android_apps) # Android app_id IS the package name
    
    intersection_count = len(ios_bundles.intersection(android_pkgs))
    
    summary_path = os.path.join(output_root, 'summary.md')
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(f"# Execution Summary\n\n")
        f.write(f"**Total Apps Fetched**: {len(export_data)}\n\n")
        f.write(f"*   **iOS Apps**: {len(ios_apps)}\n")
        f.write(f"*   **Android Apps**: {len(android_apps)}\n")
        f.write(f"*   **Intersection (Same Bundle ID)**: {intersection_count}\n\n")
        f.write(f"### Details\n")
        f.write(f"- Data exported to `metadata/apps_metadata.csv`\n")
        f.write(f"- Icons stored in `icons/`\n")
        
    print(f"Generated Summary to {summary_path}")
    
    # Generate Merged Bundle Export
    export_merged_bundles(export_data, output_root)

def export_merged_bundles(export_data, output_root):
    """
    Export merged data keyed by bundle_id/package_name.
    For each unique bundle, collect all localizations and small icon paths.
    """
    print("Generating merged bundle export...")
    
    merged = {}
    
    for item in export_data:
        store = item['store']
        app_id = item['app_id']
        bundle_id = item.get('bundle_id')
        
        # Key determination:
        # - iOS: use bundle_id if available, otherwise skip
        # - Android: use app_id (which IS the package name)
        if store == 'ios':
            key = bundle_id
            if not key:
                continue  # Skip iOS apps without bundle_id
        else:  # android
            key = app_id
            
        if not key:
            continue
            
        # Initialize merged entry
        if key not in merged:
            merged[key] = {
                'bundle_id': key,
                'sources': [],
                'localizations': {},
                'icons_small': {}
            }
            
        # Add source info
        merged[key]['sources'].append({
            'store': store,
            'app_id': app_id
        })
        
        # Merge localizations
        for country, name in item['localizations'].items():
            if country not in merged[key]['localizations']:
                merged[key]['localizations'][country] = name
                
        # Merge small icons (use _small.png paths)
        for country, icon_info in item['icons'].items():
            if country not in merged[key]['icons_small']:
                # Convert path to small version
                original_path = icon_info['local_path']
                # icons/store/app_id/hash.png -> icons/store/app_id/hash_small.png
                small_path = original_path.replace('.png', '_small.png')
                merged[key]['icons_small'][country] = small_path
    
    # Save merged data
    merge_dir = os.path.join(output_root, 'merge')
    os.makedirs(merge_dir, exist_ok=True)
    
    # JSON format
    merged_list = list(merged.values())
    json_path = os.path.join(merge_dir, 'merged_bundles.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(merged_list, f, indent=2, ensure_ascii=False)
        
    print(f"Exported {len(merged_list)} merged bundles to {json_path}")
    
    # CSV format (flattened)
    csv_path = os.path.join(merge_dir, 'merged_bundles.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['bundle_id', 'sources', 'name_us', 'name_jp', 'name_cn', 'icon_small_us', 'icon_small_jp', 'icon_small_cn'])
        
        for bundle in merged_list:
            sources_str = ';'.join([f"{s['store']}:{s['app_id']}" for s in bundle['sources']])
            writer.writerow([
                bundle['bundle_id'],
                sources_str,
                bundle['localizations'].get('us', ''),
                bundle['localizations'].get('jp', ''),
                bundle['localizations'].get('cn', ''),
                bundle['icons_small'].get('us', ''),
                bundle['icons_small'].get('jp', ''),
                bundle['icons_small'].get('cn', '')
            ])
            
    print(f"Exported merged CSV to {csv_path}")

if __name__ == '__main__':
    # Test export
    export_metadata(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output'))
