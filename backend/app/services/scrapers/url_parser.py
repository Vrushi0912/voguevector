import asyncio
from playwright.async_api import async_playwright
import urllib.parse
from bs4 import BeautifulSoup

async def extract_title_from_url(url: str) -> str:
    """Extracts the product title from a given e-commerce URL."""
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.127 Safari/537.36"
            )
            # Short timeout, we just need the title
            await page.goto(url, timeout=15000, wait_until="domcontentloaded")
            
            # Try to get OpenGraph title or meta title first
            title = await page.evaluate('''() => {
                const og = document.querySelector('meta[property="og:title"]');
                if (og) return og.content;
                const metaTitle = document.querySelector('meta[name="title"]');
                if (metaTitle) return metaTitle.content;
                return document.title;
            }''')
            
            await browser.close()
            
            if title:
                # Clean up title (remove "Buy...", "| Amazon.in", etc.)
                clean_title = title.split('|')[0].split('-')[0].replace('Buy', '').strip()
                return clean_title
            
    except Exception as e:
        print(f"Failed to extract title from {url}: {e}")
        
    # Fallback to URL path
    parsed = urllib.parse.urlparse(url)
    path_parts = parsed.path.split('/')
    for part in path_parts:
        if len(part) > 10 and '-' in part:
            return part.replace('-', ' ')
    
    return "Product"

