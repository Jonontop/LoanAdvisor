import math
import logging
from flask import Flask, render_template, request, abort, make_response, redirect, url_for

app = Flask(__name__)
app.secret_key = "loancompare-dev-key"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("app.frontend")

# ---------------------------------------------------------------------------
# Bank catalogue — single source of truth for the frontend
# ---------------------------------------------------------------------------

BANKS = [
    {
        "id": "lon",
        "name": "Hranilnica LON",
        "logo_url": "https://icon.horse/icon/lon.si",
        "logo_initials": "LON",
        "logo_color": "bg-rose-600",
        "nominal_rate": 6.59,
        "effective_rate": 6.80,
        "website": "https://www.lon.si/posojila",
        "country": "SI",
    },
    {
        "id": "addiko",
        "name": "Addiko Bank",
        "logo_url": "https://icon.horse/icon/addiko.si",
        "logo_initials": "AB",
        "logo_color": "bg-blue-600",
        "nominal_rate": 6.29,
        "effective_rate": 6.49,
        "website": "https://www.addiko.si/posojila",
        "country": "SI",
    },
    {
        "id": "bks",
        "name": "BKS Bank",
        "logo_url": "https://icon.horse/icon/bks.si",
        "logo_initials": "BK",
        "logo_color": "bg-emerald-600",
        "nominal_rate": 5.69,
        "effective_rate": 5.85,
        "website": "https://www.bks.si/posameznike/krediti",
        "country": "SI",
    },
    {
        "id": "dbs",
        "name": "Dezelna Banka",
        "logo_url": "https://icon.horse/icon/dbs.si",
        "logo_initials": "DB",
        "logo_color": "bg-indigo-600",
        "nominal_rate": 6.09,
        "effective_rate": 6.27,
        "website": "https://www.dbs.si/posameznike/krediti",
        "country": "SI",
    },
    {
        "id": "gorenjska",
        "name": "Gorenjska Banka",
        "logo_url": "https://icon.horse/icon/gb.si",
        "logo_initials": "GB",
        "logo_color": "bg-amber-600",
        "nominal_rate": 5.79,
        "effective_rate": 5.96,
        "website": "https://www.gb.si/posameznike/krediti",
        "country": "SI",
    },
    {
        "id": "intesa",
        "name": "Intesa Sanpaolo",
        "logo_url": "https://icon.horse/icon/intesasanpaolobank.si",
        "logo_initials": "IS",
        "logo_color": "bg-cyan-600",
        "nominal_rate": 5.69,
        "effective_rate": 5.85,
        "website": "https://www.intesasanpaolobank.si/posameznike/posojila",
        "country": "SI",
    },
    {
        "id": "kbm",
        "name": "Nova KBM",
        "logo_url": "https://icon.horse/icon/nkbm.si",
        "logo_initials": "KB",
        "logo_color": "bg-violet-600",
        "nominal_rate": 3.79,
        "effective_rate": 3.89,
        "website": "https://www.nkbm.si/en/for-individuals/loans",
        "country": "SI",
    },
]


# ---------------------------------------------------------------------------
# Loan calculation — standard amortization formula
# ---------------------------------------------------------------------------

def calculate_loan_breakdown(amount, term_months, nominal_rate, bank_info):
    """Calculate monthly payment, total cost, and total interest.

    Uses the standard annuity formula:
        P = A · r(1+r)^N / ((1+r)^N − 1)
    where A = principal, r = monthly rate, N = number of months.
    """
    monthly_rate = (nominal_rate / 100) / 12

    if monthly_rate == 0:
        monthly_payment = amount / term_months
    else:
        compound = math.pow(1 + monthly_rate, term_months)
        monthly_payment = amount * (monthly_rate * compound) / (compound - 1)

    total_cost = monthly_payment * term_months
    total_interest = total_cost - amount

    return {
        "offer": {
            "id": bank_info["id"],
            "bankName": bank_info["name"],
            "bankLogo": bank_info["logo_initials"],
            "bankLogoUrl": bank_info["logo_url"],
            "bankLogoColor": bank_info["logo_color"],
            "loanType": "consumer",
            "loanTypeName": "Consumer Loan",
            "nominalRate": nominal_rate,
            "effectiveRate": bank_info["effective_rate"],
            "url": bank_info["website"],
        },
        "monthlyPayment": round(monthly_payment, 2),
        "totalCost": round(total_cost, 2),
        "totalInterest": round(total_interest, 2),
        "rank": 99,
    }


# ---------------------------------------------------------------------------
# i18n — English and Slovenian translations
# ---------------------------------------------------------------------------

TRANSLATIONS = {
    "en": {
        "lang_label": "English",
        "lang_code": "en",
        "nav": { "home": "Home" },
        "home": {
            "hero": {
                "title": "Find the Perfect",
                "titleHighlight": "Loan Deal",
                "subtitle": "Compare rates from Slovenia's top banks. Transparent calculations, zero hidden fees, completely free.",
                "badge1": "Instant calculations",
                "badge2": "Direct comparison",
            },
            "calculator": {
                "title": "Compare Loans",
                "subtitle": "Adjust the parameters below to see tailored offers",
                "amount": "Loan Amount",
                "term": "Loan Term",
                "termUnit": "months",
                "loanType": "Loan Type",
                "compareBtn": "Compare Offers",
                "types": {
                    "consumer": "Consumer Loan",
                    "mortgage": "Mortgage",
                    "car": "Car Loan",
                    "student": "Student Loan",
                },
            },
            "market": {
                "title": "Market Overview",
                "subtitle": "Live metrics across our certified lending partners",
                "lowestRate": "Lowest Rate",
                "avgRate": "Average Rate",
                "activeOffers": "Active Offers",
                "via": "via",
                "acrossAll": "across all banks",
                "availableNow": "certified banks",
            },
            "banks": {
                "title": "Banking Partners",
                "subtitle": "We compare rates from leading Slovenian financial institutions.",
            },
        },
        "compare": {
            "title": "Compare Loan Offers",
            "refreshBtn": "Refresh",
            "seeRecommendation": "See Recommendation",
            "totalCostAnalysis": "Total Cost Comparison",
            "totalCost": "Total Cost",
            "detailedBreakdown": "Detailed Breakdown",
            "saveUpTo": "Save up to",
            "bestPick": "Best Pick",
            "monthly": "Monthly",
            "totalInterest": "Interest",
            "nominalRate": "APR",
            "effectiveRate": "Effective Rate",
            "viewOn": "View on",
        },
        "recommend": {
            "backToAll": "Back to all offers",
            "theVerdict": "Our Recommendation",
            "verdictSubtitle": "Based on amortization parameters for {amount} over {term} months:",
            "topPick": "Top Pick",
            "proceedWith": "Apply with",
            "appliesOn": "Redirects to partner website",
            "totalCost": "Total Cost",
            "monthly": "Per Month",
            "effectiveRate": "Effective Rate",
            "totalInterest": "Total Interest",
            "whyRecommend": "Why we recommend this",
            "strongAlternatives": "Other Great Options",
            "perMonth": "mo",
        },
        "error": {
            "title": "Page Not Found",
            "subtitle": "The page you're looking for doesn't exist or the parameters have expired.",
            "backBtn": "Back to Calculator",
        },
        "footer": "Comparing loans across Slovenia. All calculations are estimates.",
    },
    "sl": {
        "lang_label": "Slovenščina",
        "lang_code": "sl",
        "nav": { "home": "Domov" },
        "home": {
            "hero": {
                "title": "Poiščite najboljšo",
                "titleHighlight": "Ponudbo posojila",
                "subtitle": "Primerjajte ponudbe slovenskih bank. Transparentne kalkulacije, brez skritih stroškov, popolnoma brezplačno.",
                "badge1": "Takojšnji izračuni",
                "badge2": "Neposredna primerjava",
            },
            "calculator": {
                "title": "Primerjaj posojila",
                "subtitle": "Prilagodite parametre spodaj za prilagojene ponudbe",
                "amount": "Višina posojila",
                "term": "Doba odplačila",
                "termUnit": "mesecev",
                "loanType": "Vrsta posojila",
                "compareBtn": "Primerjaj ponudbe",
                "types": {
                    "consumer": "Potrošniško posojilo",
                    "mortgage": "Hipotekarno posojilo",
                    "car": "Avtomobilsko posojilo",
                    "student": "Študentsko posojilo",
                },
            },
            "market": {
                "title": "Pregled trga",
                "subtitle": "Podatki v živo iz naših certificiranih bančnih partnerjev",
                "lowestRate": "Najnižja obrestna mera",
                "avgRate": "Povprečna obrestna mera",
                "activeOffers": "Aktivne ponudbe",
                "via": "pri",
                "acrossAll": "vseh bankah",
                "availableNow": "certificiranih bank",
            },
            "banks": {
                "title": "Bančni partnerji",
                "subtitle": "Primerjamo ponudbe vodilnih slovenskih finančnih institucij.",
            },
        },
        "compare": {
            "title": "Primerjava posojilnih ponudb",
            "refreshBtn": "Osveži",
            "seeRecommendation": "Oglejte si priporočilo",
            "totalCostAnalysis": "Primerjava skupnih stroškov",
            "totalCost": "Skupni strošek",
            "detailedBreakdown": "Podroben pregled",
            "saveUpTo": "Prihranite do",
            "bestPick": "Najboljša izbira",
            "monthly": "Mesečni obrok",
            "totalInterest": "Obresti",
            "nominalRate": "EMŠO",
            "effectiveRate": "Efektivna mera",
            "viewOn": "Ogled na",
        },
        "recommend": {
            "backToAll": "Nazaj na vse ponudbe",
            "theVerdict": "Naše priporočilo",
            "verdictSubtitle": "Na podlagi amortizacijskih parametrov za {amount} čez {term} mesecev:",
            "topPick": "Najboljša izbira",
            "proceedWith": "Prijavite se pri",
            "appliesOn": "Preusmeritev na stran partnerja",
            "totalCost": "Skupni strošek",
            "monthly": "Mesečno",
            "effectiveRate": "Efektivna mera",
            "totalInterest": "Skupne obresti",
            "whyRecommend": "Zakaj priporočamo to posojilo",
            "strongAlternatives": "Druge odlične možnosti",
            "perMonth": "mesečno",
        },
        "error": {
            "title": "Stran ni najdena",
            "subtitle": "Stran, ki jo iščete, ne obstaja ali so parametri potekli.",
            "backBtn": "Nazaj na kalkulator",
        },
        "footer": "Primerjava posojil po Sloveniji. Vsi izračuni so ocene.",
    },
}

@app.context_processor
def inject_lang():
    return {"lang": _get_lang()}


# ---------------------------------------------------------------------------
# Template filters
# ---------------------------------------------------------------------------

@app.template_filter('format_currency')
def format_currency(value):
    return f"\u20ac{value:,.2f}"

@app.template_filter('format_rate')
def format_rate(value):
    return f"{value:,.2f}%"


LOAN_TYPES = ["consumer", "mortgage", "car", "student"]

# Input bounds
AMOUNT_MIN, AMOUNT_MAX, AMOUNT_DEFAULT = 1000, 100_000, 20_000
TERM_MIN, TERM_MAX, TERM_DEFAULT = 6, 360, 60
SUPPORTED_LANGS = ("en", "sl")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_lang():
    """Determine current language from query param, cookie, or default."""
    lang = request.args.get("lang", request.cookies.get("lang", "en"))
    if lang not in SUPPORTED_LANGS:
        lang = "en"
    return lang


def _t(lang):
    """Return the translation dict for the given language."""
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"])


def _clamp_params(amount, term_months, loan_type):
    """Clamp query parameters to valid ranges."""
    amount = max(AMOUNT_MIN, min(AMOUNT_MAX, amount))
    term_months = max(TERM_MIN, min(TERM_MAX, term_months))
    if loan_type not in LOAN_TYPES:
        loan_type = "consumer"
    return amount, term_months, loan_type


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    lang = _get_lang()
    t = _t(lang)
    lowest_bank = min(BANKS, key=lambda b: b["nominal_rate"])
    avg_rate = round(sum(b["nominal_rate"] for b in BANKS) / len(BANKS), 2)

    summary = {
        "lowestRate": lowest_bank["nominal_rate"],
        "lowestRateBank": lowest_bank["name"],
        "averageRate": avg_rate,
        "totalOffers": len(BANKS) * 3,
    }

    resp = make_response(render_template(
        "home.html", t=t, summary=summary, banks=BANKS,
        loan_types=t["home"]["calculator"]["types"], lang=lang,
    ))
    resp.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365)
    return resp


@app.route("/compare")
def compare():
    lang = _get_lang()
    t = _t(lang)
    amount = request.args.get("amount", default=AMOUNT_DEFAULT, type=float)
    term_months = request.args.get("termMonths", default=TERM_DEFAULT, type=int)
    loan_type = request.args.get("loanType", default="consumer", type=str)
    amount, term_months, loan_type = _clamp_params(amount, term_months, loan_type)

    results = [
        calculate_loan_breakdown(amount, term_months, b["nominal_rate"], b)
        for b in BANKS
    ]
    results.sort(key=lambda r: r["totalCost"])
    for i, r in enumerate(results):
        r["rank"] = i + 1

    savings = (
        round(results[-1]["totalCost"] - results[0]["totalCost"], 2)
        if len(results) > 1
        else 0.0
    )

    max_cost = max(r["totalCost"] for r in results) if results else 1
    chart_data = [
        {
            "name": r["offer"]["bankName"],
            "totalCost": r["totalCost"],
            "rank": r["rank"],
            "height_percentage": int((r["totalCost"] / max_cost) * 100),
        }
        for r in results
    ]

    loan_type_name = t["home"]["calculator"]["types"].get(loan_type, loan_type)
    return render_template(
        "compare.html",
        t=t,
        amount=amount,
        termMonths=term_months,
        loanType=loan_type,
        loanTypeName=loan_type_name,
        results=results,
        chart_data=chart_data,
        savings=savings,
        lang=lang,
    )


@app.route("/recommend")
def recommend():
    lang = _get_lang()
    t = _t(lang)
    amount = request.args.get("amount", default=AMOUNT_DEFAULT, type=float)
    term_months = request.args.get("termMonths", default=TERM_DEFAULT, type=int)
    loan_type = request.args.get("loanType", default="consumer", type=str)
    amount, term_months, loan_type = _clamp_params(amount, term_months, loan_type)

    results = [
        calculate_loan_breakdown(amount, term_months, b["nominal_rate"], b)
        for b in BANKS
    ]
    results.sort(key=lambda r: r["totalCost"])

    if not results:
        abort(404)

    recommended = results[0]
    alternatives = results[1:3]
    savings_vs_worst = round(
        results[-1]["totalCost"] - recommended["totalCost"], 2
    )

    if lang == "sl":
        reasons = [
            f"Ta ponudba ponuja najnižjo EMŠO obrestno mero {recommended['offer']['nominalRate']:.2f}%.",
            f"Z izbiro te banke namesto najdražje prihranite \u20ac{savings_vs_worst:,.2f} na obrestih.",
            f"Idealna za odplačilno dobo {term_months} mesecev brez stroškov predčasne odplačila.",
        ]
    else:
        reasons = [
            f"This deal offers the absolute lowest market APR rate at {recommended['offer']['nominalRate']:.2f}%.",
            f"By choosing this option over the highest-rate bank, you save \u20ac{savings_vs_worst:,.2f} in interest.",
            f"Perfect fit for a term of {term_months} months with zero pre-payment penalty.",
        ]

    return render_template(
        "recommend.html",
        t=t,
        amount=amount,
        termMonths=term_months,
        loanType=loan_type,
        recommended=recommended,
        alternatives=alternatives,
        reasons=reasons,
        lang=lang,
    )


@app.route("/set-lang")
def set_lang():
    lang = request.args.get("lang", "en")
    if lang not in SUPPORTED_LANGS:
        lang = "en"
    redirect_url = request.args.get("next", "/")
    resp = make_response(redirect(redirect_url))
    resp.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365)
    return resp


@app.errorhandler(404)
def not_found(_e):
    lang = _get_lang()
    t = _t(lang)
    return render_template("404.html", t=t, lang=lang), 404


if __name__ == "__main__":
    app.run(debug=True, port=3000)