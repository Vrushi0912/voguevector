# Deprecated module in Phase 2
# Import from the new scalable orchestration folder instead.

from app.services.scrapers.orchestrator import run_all_scrapers as scrape_all_platforms

__all__ = ["scrape_all_platforms"]
