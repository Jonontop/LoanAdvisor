from pydantic import BaseModel, Field
from typing import List, Optional

class LoanOffer(BaseModel):
    id: str
    bankId: str
    bankName: str
    bankLogo: str
    loanType: str  # "consumer" | "car" | "mortgage" | "student"
    loanTypeName: str
    minAmount: float
    maxAmount: float
    minTermMonths: int
    maxTermMonths: int
    nominalRate: float
    effectiveRate: float
    features: List[str]
    url: str
    lastUpdated: str

class ScraperResult(BaseModel):
    bankId: str
    offers: List[LoanOffer]

class BankMetadata(BaseModel):
    id: str
    name: str
    logoUrl: str
    website: str
    country: str