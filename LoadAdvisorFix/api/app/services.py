import math
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.models import LoanOffer, BankMetadata
from app.scrapers import SCRAPER_REGISTRY, BANK_CATALOG

logger = logging.getLogger("app.services")

def calculate_loan_breakdown(amount: float, term_months: int, nominal_rate: float, effective_rate: float) -> Dict[str, float]:
    """Calculates amortization figures using standard formula."""
    monthly_nominal_rate = (nominal_rate / 100) / 12
    if monthly_nominal_rate == 0:
        monthly_payment = amount / term_months
    else:
        monthly_payment = amount * (
            (monthly_nominal_rate * math.pow(1 + monthly_nominal_rate, term_months)) /
            (math.pow(1 + monthly_nominal_rate, term_months) - 1)
        )
    
    total_cost = monthly_payment * term_months
    total_interest = total_cost - amount
    
    return {
        "monthlyPayment": round(monthly_payment, 2),
        "totalCost": round(total_cost, 2),
        "totalInterest": round(total_interest, 2)
    }

class LoanService:
    def __init__(self):
        self._offers: List[LoanOffer] = []
        self._last_scraped_at: Optional[datetime] = None
        self._is_scraping = False
        self._lock = asyncio.Lock()

    @property
    def last_scraped_at(self) -> Optional[datetime]:
        return self._last_scraped_at

    @property
    def is_scraping(self) -> bool:
        return self._is_scraping

    def get_raw_offers(self) -> List[LoanOffer]:
        return self._offers

    def get_supported_banks(self) -> List[BankMetadata]:
        return BANK_CATALOG

    async def run_scraping_cycle(self) -> bool:
        """Runs all registered scrapers concurrently without blocking requests."""
        async with self._lock:
            if self._is_scraping:
                logger.warning("Scraping operation already active. Call ignored.")
                return False
            
            self._is_scraping = True
            logger.info("Initializing scrapers cycle execution...")
            
            try:
                # Concurrent asynchronous execution of all tasks
                tasks = [scrape_fn() for scrape_fn in SCRAPER_REGISTRY.values()]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                updated_offers = []
                for res in results:
                    if isinstance(res, Exception):
                        logger.error(f"Scraper execution crashed with error: {res}")
                        continue
                    updated_offers.extend(res.offers)
                
                if updated_offers:
                    self._offers = updated_offers
                    self._last_scraped_at = datetime.now(timezone.utc)
                    logger.info(f"Scraping sync completed. Cache updated with {len(self._offers)} active offers.")
                    return True
                else:
                    logger.warning("All scrapers yielded empty sets. Fallback cache preserved.")
                    return False
            finally:
                self._is_scraping = False

    def get_market_summary(self) -> Dict[str, Any]:
        """Live stats summary displayed on the dashboard."""
        if not self._offers:
            return {
                "lowestRate": 0.0,
                "lowestRateBank": "N/A",
                "averageRate": 0.0,
                "totalOffers": 0
            }
        
        lowest_offer = min(self._offers, key=lambda x: x.nominalRate)
        total_nominal = sum(o.nominalRate for o in self._offers)
        avg_rate = round(total_nominal / len(self._offers), 2)
        
        return {
            "lowestRate": lowest_offer.nominalRate,
            "lowestRateBank": lowest_offer.bankName,
            "averageRate": avg_rate,
            "totalOffers": len(self._offers)
        }

    def get_compare_offers(self, amount: float, term_months: int, loan_type: str) -> Dict[str, Any]:
        """Main calculation loop that structures comparisons, rankings, and charts."""
        # Find offers that match the specified financial parameters
        eligible = [
            o for o in self._offers
            if o.loanType.lower() == loan_type.lower()
            and amount >= o.minAmount
            and amount <= o.maxAmount
            and term_months >= o.minTermMonths
            and term_months <= o.maxTermMonths
        ]
        
        results = []
        for o in eligible:
            breakdown = calculate_loan_breakdown(amount, term_months, o.nominalRate, o.effectiveRate)
            results.append({
                "offer": o.model_dump(),
                "monthlyPayment": breakdown["monthlyPayment"],
                "totalCost": breakdown["totalCost"],
                "totalInterest": breakdown["totalInterest"],
                "rank": 99
            })
            
        # Sort ascending by lowest total repayment cost
        results.sort(key=lambda x: x["totalCost"])
        for index, item in enumerate(results):
            item["rank"] = index + 1
            
        max_cost = max([item["totalCost"] for item in results]) if results else 1
        chart_data = [
            {
                "name": item["offer"]["bankName"],
                "totalCost": item["totalCost"],
                "rank": item["rank"],
                "heightPercentage": int((item["totalCost"] / max_cost) * 100)
            }
            for item in results
        ]
        
        savings = round(results[-1]["totalCost"] - results[0]["totalCost"], 2) if len(results) > 1 else 0.0
        
        return {
            "results": results,
            "chartData": chart_data,
            "savings": savings
        }

    def get_recommendation(self, amount: float, term_months: int, loan_type: str) -> Optional[Dict[str, Any]]:
        """Selects the best visual deal and compiles decision rationale."""
        comp = self.get_compare_offers(amount, term_months, loan_type)
        results = comp["results"]
        
        if not results:
            return None
            
        recommended = results[0]
        alternatives = results[1:3]  # Next 2 items
        worst_deal = results[-1]
        savings_vs_worst = round(worst_deal["totalCost"] - recommended["totalCost"], 2)
        
        reasons = [
            f"This loan provides the lowest nominal APR rate of {recommended['offer']['nominalRate']:.2f}% currently listed on the market.",
            f"Opting for {recommended['offer']['bankName']} instead of the highest-interest matching offer saves you up to €{savings_vs_worst:,.2f}.",
            f"Tailored solution designed for borrowing €{amount:,.2f} over a {term_months}-month horizon."
        ]
        
        return {
            "recommended": recommended,
            "alternatives": alternatives,
            "reasons": reasons
        }

# Global singleton
loan_service = LoanService()