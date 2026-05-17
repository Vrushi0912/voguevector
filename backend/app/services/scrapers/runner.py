"""
Scraper Process Runner
──────────────────────
Runs scrapers inside a ProcessPoolExecutor worker so each worker gets
a fresh event loop. On Windows, uvicorn runs a SelectorEventLoop which
cannot spawn subprocesses (required by Playwright). This module provides
a top-level (picklable) function that sets WindowsProactorEventLoopPolicy
inside the worker process before running the scraper.
"""
import asyncio
import sys


def run_scraper_in_process(scraper_key: str, query: str) -> list:
    """
    Top-level function — safe to pickle for ProcessPoolExecutor.
    Each call gets a brand-new process with its own ProactorEventLoop.
    """
    # Force ProactorEventLoop in this worker process (Windows requirement)
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    scraper_map = {
        "amazon":   ("app.services.scrapers.amazon",   "AmazonScraper"),
        "flipkart": ("app.services.scrapers.flipkart", "FlipkartScraper"),
        "myntra":   ("app.services.scrapers.myntra",   "MyntraScraper"),
        "meesho":   ("app.services.scrapers.meesho",   "MeeshoScraper"),
        "ajio":     ("app.services.scrapers.ajio",     "AjioScraper"),
    }

    entry = scraper_map.get(scraper_key)
    if not entry:
        return []

    module_name, class_name = entry
    try:
        import importlib
        mod = importlib.import_module(module_name)
        cls = getattr(mod, class_name)
        scraper = cls()
        return asyncio.run(scraper.scrape(query))
    except Exception as exc:
        # Never crash the orchestrator — log and return empty
        try:
            from loguru import logger
            logger.error(f"[Runner:{scraper_key}] Error: {exc}")
        except Exception:
            print(f"[Runner:{scraper_key}] Error: {exc}", file=sys.stderr)
        return []
