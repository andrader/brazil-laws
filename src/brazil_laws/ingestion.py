import asyncio
import os
import hashlib
from playwright.async_api import async_playwright
from datetime import datetime

CACHE_DIR = "cache/html"

async def fetch_law_at_date(urn_base: str, date_obj: datetime, use_cache=True):
    date_str = date_obj.strftime("%Y-%m-%d")
    
    # Create a unique cache key based on URN and date
    cache_key = hashlib.md5(f"{urn_base}_{date_str}".encode()).hexdigest()
    
    if use_cache:
        if not os.path.exists(CACHE_DIR):
            os.makedirs(CACHE_DIR, exist_ok=True)
        cache_path = os.path.join(CACHE_DIR, f"{cache_key}.html")
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                return f.read()

    # Using the @DATE trick in the URN to load the historical version
    urn = f"{urn_base}@{date_str}"
    url = f"https://normas.leg.br/?urn={urn}"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        page = await context.new_page()
        
        try:
            for attempt in range(3):
                try:
                    await page.goto(url, wait_until="networkidle", timeout=90000)
                    selector = "#legislation-text-tab-content"
                    await page.wait_for_selector(selector, timeout=60000)
                    await asyncio.sleep(2)
                    content = await page.inner_html(selector)
                    
                    if use_cache:
                        with open(cache_path, "w", encoding="utf-8") as f:
                            f.write(content)
                    
                    return content
                except Exception as e:
                    if attempt == 2:
                        raise e
                    print(f"Attempt {attempt+1} failed for {urn}, retrying...")
                    await asyncio.sleep(5)
        finally:
            await browser.close()
