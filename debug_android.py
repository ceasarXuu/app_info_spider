from playwright.sync_api import sync_playwright
import os
import time

def debug():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        # Go to Apps home
        url = "https://play.google.com/store/apps?hl=en&gl=us"
        print(f"Navigating to {url}")
        page.goto(url)
        page.wait_for_timeout(3000)
        
        # Try to find "Top charts" button
        # It's usually a button or link with text "Top charts"
        try:
            # Look for button with name "Top charts"
            top_charts_btn = page.get_by_role("button", name="Top charts")
            if top_charts_btn.count() > 0:
                print("Found Top Charts button. Clicking...")
                top_charts_btn.click()
            else:
                # Try finding text
                print("Button not found, looking for text 'Top charts'...")
                page.get_by_text("Top charts").click()
                
            page.wait_for_timeout(5000)
            print(f"Current URL: {page.url}")
            
        except Exception as e:
            print(f"Could not navigate to Top Charts: {e}")
        
        # Screenshot
        page.screenshot(path="output/android_debug_nav.png")
        print("Screenshot saved to output/android_debug_nav.png")
        
        # Dump hrefs containing 'details'
        hrefs = page.evaluate('''() => {
            return Array.from(document.querySelectorAll('a')).map(a => a.href)
        }''')
        
        app_links = [h for h in hrefs if '/store/apps/details?id=' in h]
        print(f"Found {len(app_links)} app links.")
        for href in app_links[:10]:
            print(href)
            
        browser.close()

if __name__ == '__main__':
    debug()
