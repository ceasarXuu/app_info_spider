from playwright.sync_api import sync_playwright
import os
import time

def debug_tencent():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        # Tencent MyApp Ranking or Home
        # Rank URL: sj.qq.com/myapp/rank.htm (older?) or just check home
        # Current observation: sj.qq.com usually has a list.
        # Let's try the root and see "Software" or "Game" tabs?
        # Or search for a direct "Rank" page.
        # Try a known deep link: https://sj.qq.com/app/list?name=Top
        # Actually simplest is just browse sj.qq.com and find the list.
        
        url = "https://sj.qq.com/"
        print(f"Navigating to {url}")
        page.goto(url)
        page.wait_for_timeout(5000)
        
        # Screenshot
        page.screenshot(path="output/tencent_debug.png")
        print("Screenshot saved to output/tencent_debug.png")
        
        # Dump links to see structure
        # We look for app-like links, usually /appdetail/ or pkgname
        hrefs = page.evaluate('''() => {
            return Array.from(document.querySelectorAll('a')).map(a => a.href)
        }''')
        
        print(f"Found {len(hrefs)} links.")
        for href in hrefs[:20]:
            print(href)
            
        # Also print some text content to see if we see "App Name"
        texts = page.evaluate('''() => {
             return Array.from(document.querySelectorAll('h3, div, span, p'))
                .map(el => el.innerText).filter(t => t.length > 2 && t.length < 20).slice(0,20)
        }''')
        print("Sample texts:", texts)
        
        browser.close()

if __name__ == '__main__':
    os.makedirs('output', exist_ok=True)
    debug_tencent()
