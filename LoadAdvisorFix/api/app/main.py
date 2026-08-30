import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional

from app.models import LoanOffer, BankMetadata
from app.services import loan_service

# Logging Setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Boots up the scraper cycle on startup and cleans up on shutdown."""
    logger.info("Server booting up. Running initial scraping cycle in the background...")
    asyncio.create_task(loan_service.run_scraping_cycle())
    yield
    logger.info("Server shutting down.")


app = FastAPI(
    title="LoanAdvisor Core Engine API",
    description="Asynchronous Financial Comparison and Aggregator Service",
    version="2.0.0",
    lifespan=lifespan
)

# Crucial CORS setup allowing your React/Vite frontends to access the endpoints
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- REST ENDPOINTS ---

@app.get("/api/status")
async def get_status():
    """Returns runtime health, cached entries count, and sync age."""
    last_scraped = loan_service.last_scraped_at
    return {
        "status": "online",
        "cachedOffers": len(loan_service.get_raw_offers()),
        "lastScrapedAt": last_scraped.isoformat() + "Z" if last_scraped else None,
        "isCurrentlyScraping": loan_service.is_scraping
    }

@app.post("/api/scrape")
async def trigger_scrape(background_tasks: BackgroundTasks):
    """Triggers an off-cycle database refresh in the background."""
    background_tasks.add_task(loan_service.run_scraping_cycle)
    return {"message": "Scraper processing triggered in background task workers."}

@app.get("/api/banks", response_model=List[BankMetadata])
async def get_banks():
    """Returns full metadata for the supported banking institutions."""
    return loan_service.get_supported_banks()

@app.get("/api/summary")
async def get_summary():
    """Computes basic live market parameters for index pages."""
    return loan_service.get_market_summary()

@app.get("/api/offers", response_model=List[LoanOffer])
async def get_offers(
    bankId: Optional[str] = Query(None),
    loanType: Optional[str] = Query(None)
):
    """Returns raw, unfiltered loan products from memory."""
    offers = loan_service.get_raw_offers()
    if bankId:
        offers = [o for o in offers if o.bankId.lower() == bankId.lower()]
    if loanType:
        offers = [o for o in offers if o.loanType.lower() == loanType.lower()]
    return offers

@app.get("/api/compare")
async def get_compare(
    amount: float = Query(20000.0),
    termMonths: int = Query(60),
    loanType: str = Query("consumer")
):
    """Main search comparison logic endpoint."""
    data = loan_service.get_compare_offers(amount, termMonths, loanType)
    if not data["results"]:
        logger.warning(f"Search for amount={amount}, term={termMonths}, type={loanType} returned 0 results.")
    return data

@app.get("/api/recommend")
async def get_recommendation(
    amount: float = Query(20000.0),
    termMonths: int = Query(60),
    loanType: str = Query("consumer")
):
    """Recommends a best pick, providing comparison context."""
    rec = loan_service.get_recommendation(amount, termMonths, loanType)
    if not rec:
        raise HTTPException(
            status_code=404,
            detail=f"No active banking offers support borrowing €{amount} over {termMonths} months for type '{loanType}'."
        )
    return rec
