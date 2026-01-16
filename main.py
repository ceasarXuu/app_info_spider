import argparse
import os
import sys

# Ensure src is in path if running from root without package install
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.spider_ios import run_ios_spider
from src.spider_android import run_android_spider
from src.export import export_metadata

def main():
    parser = argparse.ArgumentParser(description="App Info Spider")
    parser.add_argument('--countries', type=str, default='us,jp', help='Comma separated country codes (e.g. us,jp)')
    parser.add_argument('--limit', type=int, default=10, help='Number of apps to fetch per country')
    parser.add_argument('--skip-ios', action='store_true', help='Skip iOS crawling')
    parser.add_argument('--skip-android', action='store_true', help='Skip Android crawling')
    parser.add_argument('--output-dir', type=str, default='output', help='Output directory')
    
    args = parser.parse_args()
    
    countries = [c.strip().lower() for c in args.countries.split(',')]
    output_root = os.path.abspath(args.output_dir)
    os.makedirs(output_root, exist_ok=True)
    
    print(f"=== Starting Spider Job ===")
    print(f"Countries: {countries}")
    print(f"Limit: {args.limit}")
    print(f"Output: {output_root}")
    
    if not args.skip_ios:
        print("\n--- Running iOS Spider ---")
        run_ios_spider(countries, args.limit, output_root)
        
    if not args.skip_android:
        print("\n--- Running Android Spider ---")
        
        # Split execution: CN -> Tencent, Others -> Google Play
        tencent_countries = [c for c in countries if c == 'cn']
        google_countries = [c for c in countries if c != 'cn']
        
        if google_countries:
            run_android_spider(google_countries, args.limit, output_root)
            
        if tencent_countries:
            from src.spider_tencent import run_tencent_spider
            run_tencent_spider(args.limit, output_root)
        
    print("\n--- Running Export ---")
    export_metadata(output_root)
    
    print("\n=== Job Complete ===")

if __name__ == '__main__':
    main()
