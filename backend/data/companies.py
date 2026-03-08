"""
MarketLens Company Data
=======================
Centralized company information for NSE Top 50 stocks.
Used by news aggregator, NSE scraper, and other services.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class CompanyInfo:
    """Company information for a stock"""
    ticker: str           # Yahoo Finance ticker (e.g., "RELIANCE.NS")
    symbol: str           # NSE symbol (e.g., "RELIANCE")
    name: str             # Full company name
    short_name: str       # Short name for display
    keywords: list[str]   # Search keywords for news matching
    sector: str           # Industry sector
    

# NSE Top 50 Company Database
COMPANY_DATABASE: dict[str, CompanyInfo] = {
    "RELIANCE.NS": CompanyInfo(
        ticker="RELIANCE.NS", symbol="RELIANCE",
        name="Reliance Industries Limited",
        short_name="Reliance",
        keywords=["reliance", "ril", "jio", "mukesh ambani", "reliance industries"],
        sector="Conglomerate"
    ),
    "TCS.NS": CompanyInfo(
        ticker="TCS.NS", symbol="TCS",
        name="Tata Consultancy Services Limited",
        short_name="TCS",
        keywords=["tcs", "tata consultancy", "tata tech"],
        sector="IT Services"
    ),
    "HDFCBANK.NS": CompanyInfo(
        ticker="HDFCBANK.NS", symbol="HDFCBANK",
        name="HDFC Bank Limited",
        short_name="HDFC Bank",
        keywords=["hdfc bank", "hdfc"],
        sector="Banking"
    ),
    "INFY.NS": CompanyInfo(
        ticker="INFY.NS", symbol="INFY",
        name="Infosys Limited",
        short_name="Infosys",
        keywords=["infosys", "infy", "salil parekh"],
        sector="IT Services"
    ),
    "ICICIBANK.NS": CompanyInfo(
        ticker="ICICIBANK.NS", symbol="ICICIBANK",
        name="ICICI Bank Limited",
        short_name="ICICI Bank",
        keywords=["icici bank", "icici"],
        sector="Banking"
    ),
    "HINDUNILVR.NS": CompanyInfo(
        ticker="HINDUNILVR.NS", symbol="HINDUNILVR",
        name="Hindustan Unilever Limited",
        short_name="HUL",
        keywords=["hindustan unilever", "hul", "unilever india"],
        sector="FMCG"
    ),
    "SBIN.NS": CompanyInfo(
        ticker="SBIN.NS", symbol="SBIN",
        name="State Bank of India",
        short_name="SBI",
        keywords=["sbi", "state bank", "state bank of india"],
        sector="Banking"
    ),
    "BHARTIARTL.NS": CompanyInfo(
        ticker="BHARTIARTL.NS", symbol="BHARTIARTL",
        name="Bharti Airtel Limited",
        short_name="Airtel",
        keywords=["bharti airtel", "airtel", "bharti"],
        sector="Telecom"
    ),
    "ITC.NS": CompanyInfo(
        ticker="ITC.NS", symbol="ITC",
        name="ITC Limited",
        short_name="ITC",
        keywords=["itc", "itc limited", "itc hotels"],
        sector="Conglomerate"
    ),
    "KOTAKBANK.NS": CompanyInfo(
        ticker="KOTAKBANK.NS", symbol="KOTAKBANK",
        name="Kotak Mahindra Bank Limited",
        short_name="Kotak Bank",
        keywords=["kotak", "kotak mahindra", "kotak bank"],
        sector="Banking"
    ),
    "LT.NS": CompanyInfo(
        ticker="LT.NS", symbol="LT",
        name="Larsen & Toubro Limited",
        short_name="L&T",
        keywords=["larsen", "l&t", "larsen toubro", "larsen and toubro"],
        sector="Infrastructure"
    ),
    "HCLTECH.NS": CompanyInfo(
        ticker="HCLTECH.NS", symbol="HCLTECH",
        name="HCL Technologies Limited",
        short_name="HCL Tech",
        keywords=["hcl tech", "hcl technologies", "hcl"],
        sector="IT Services"
    ),
    "AXISBANK.NS": CompanyInfo(
        ticker="AXISBANK.NS", symbol="AXISBANK",
        name="Axis Bank Limited",
        short_name="Axis Bank",
        keywords=["axis bank", "axis"],
        sector="Banking"
    ),
    "ASIANPAINT.NS": CompanyInfo(
        ticker="ASIANPAINT.NS", symbol="ASIANPAINT",
        name="Asian Paints Limited",
        short_name="Asian Paints",
        keywords=["asian paints", "asian paint"],
        sector="Consumer Goods"
    ),
    "MARUTI.NS": CompanyInfo(
        ticker="MARUTI.NS", symbol="MARUTI",
        name="Maruti Suzuki India Limited",
        short_name="Maruti",
        keywords=["maruti", "maruti suzuki", "suzuki india"],
        sector="Automobile"
    ),
    "SUNPHARMA.NS": CompanyInfo(
        ticker="SUNPHARMA.NS", symbol="SUNPHARMA",
        name="Sun Pharmaceutical Industries Limited",
        short_name="Sun Pharma",
        keywords=["sun pharma", "sun pharmaceutical"],
        sector="Pharma"
    ),
    "TITAN.NS": CompanyInfo(
        ticker="TITAN.NS", symbol="TITAN",
        name="Titan Company Limited",
        short_name="Titan",
        keywords=["titan", "titan company", "tanishq"],
        sector="Consumer Goods"
    ),
    "ULTRACEMCO.NS": CompanyInfo(
        ticker="ULTRACEMCO.NS", symbol="ULTRACEMCO",
        name="UltraTech Cement Limited",
        short_name="UltraTech",
        keywords=["ultratech", "ultratech cement"],
        sector="Cement"
    ),
    "BAJFINANCE.NS": CompanyInfo(
        ticker="BAJFINANCE.NS", symbol="BAJFINANCE",
        name="Bajaj Finance Limited",
        short_name="Bajaj Finance",
        keywords=["bajaj finance", "bajaj fin"],
        sector="Finance"
    ),
    "WIPRO.NS": CompanyInfo(
        ticker="WIPRO.NS", symbol="WIPRO",
        name="Wipro Limited",
        short_name="Wipro",
        keywords=["wipro"],
        sector="IT Services"
    ),
    "ONGC.NS": CompanyInfo(
        ticker="ONGC.NS", symbol="ONGC",
        name="Oil and Natural Gas Corporation Limited",
        short_name="ONGC",
        keywords=["ongc", "oil and natural gas"],
        sector="Oil & Gas"
    ),
    "NTPC.NS": CompanyInfo(
        ticker="NTPC.NS", symbol="NTPC",
        name="NTPC Limited",
        short_name="NTPC",
        keywords=["ntpc", "ntpc limited"],
        sector="Power"
    ),
    "NESTLEIND.NS": CompanyInfo(
        ticker="NESTLEIND.NS", symbol="NESTLEIND",
        name="Nestle India Limited",
        short_name="Nestle India",
        keywords=["nestle india", "nestle", "maggi"],
        sector="FMCG"
    ),
    "POWERGRID.NS": CompanyInfo(
        ticker="POWERGRID.NS", symbol="POWERGRID",
        name="Power Grid Corporation of India Limited",
        short_name="Power Grid",
        keywords=["power grid", "powergrid", "pgcil"],
        sector="Power"
    ),
    "M&M.NS": CompanyInfo(
        ticker="M&M.NS", symbol="M&M",
        name="Mahindra & Mahindra Limited",
        short_name="M&M",
        keywords=["mahindra", "m&m", "mahindra and mahindra"],
        sector="Automobile"
    ),
    "JSWSTEEL.NS": CompanyInfo(
        ticker="JSWSTEEL.NS", symbol="JSWSTEEL",
        name="JSW Steel Limited",
        short_name="JSW Steel",
        keywords=["jsw steel", "jsw"],
        sector="Steel"
    ),
    "TATASTEEL.NS": CompanyInfo(
        ticker="TATASTEEL.NS", symbol="TATASTEEL",
        name="Tata Steel Limited",
        short_name="Tata Steel",
        keywords=["tata steel"],
        sector="Steel"
    ),
    "ADANIENT.NS": CompanyInfo(
        ticker="ADANIENT.NS", symbol="ADANIENT",
        name="Adani Enterprises Limited",
        short_name="Adani Ent",
        keywords=["adani enterprises", "adani", "gautam adani"],
        sector="Conglomerate"
    ),
    "ADANIPORTS.NS": CompanyInfo(
        ticker="ADANIPORTS.NS", symbol="ADANIPORTS",
        name="Adani Ports and SEZ Limited",
        short_name="Adani Ports",
        keywords=["adani ports", "adani port", "apsez"],
        sector="Infrastructure"
    ),
    "COALINDIA.NS": CompanyInfo(
        ticker="COALINDIA.NS", symbol="COALINDIA",
        name="Coal India Limited",
        short_name="Coal India",
        keywords=["coal india", "cil"],
        sector="Mining"
    ),
    "TECHM.NS": CompanyInfo(
        ticker="TECHM.NS", symbol="TECHM",
        name="Tech Mahindra Limited",
        short_name="Tech Mahindra",
        keywords=["tech mahindra", "techm"],
        sector="IT Services"
    ),
    "HDFCLIFE.NS": CompanyInfo(
        ticker="HDFCLIFE.NS", symbol="HDFCLIFE",
        name="HDFC Life Insurance Company Limited",
        short_name="HDFC Life",
        keywords=["hdfc life", "hdfc insurance"],
        sector="Insurance"
    ),
    "BAJAJFINSV.NS": CompanyInfo(
        ticker="BAJAJFINSV.NS", symbol="BAJAJFINSV",
        name="Bajaj Finserv Limited",
        short_name="Bajaj Finserv",
        keywords=["bajaj finserv"],
        sector="Finance"
    ),
    "GRASIM.NS": CompanyInfo(
        ticker="GRASIM.NS", symbol="GRASIM",
        name="Grasim Industries Limited",
        short_name="Grasim",
        keywords=["grasim", "aditya birla", "grasim industries"],
        sector="Cement"
    ),
    "DRREDDY.NS": CompanyInfo(
        ticker="DRREDDY.NS", symbol="DRREDDY",
        name="Dr. Reddy's Laboratories Limited",
        short_name="Dr Reddy's",
        keywords=["dr reddy", "dr. reddy", "drl"],
        sector="Pharma"
    ),
    "DIVISLAB.NS": CompanyInfo(
        ticker="DIVISLAB.NS", symbol="DIVISLAB",
        name="Divi's Laboratories Limited",
        short_name="Divi's Lab",
        keywords=["divis lab", "divi's", "divislab"],
        sector="Pharma"
    ),
    "BRITANNIA.NS": CompanyInfo(
        ticker="BRITANNIA.NS", symbol="BRITANNIA",
        name="Britannia Industries Limited",
        short_name="Britannia",
        keywords=["britannia", "britannia industries"],
        sector="FMCG"
    ),
    "CIPLA.NS": CompanyInfo(
        ticker="CIPLA.NS", symbol="CIPLA",
        name="Cipla Limited",
        short_name="Cipla",
        keywords=["cipla"],
        sector="Pharma"
    ),
    "EICHERMOT.NS": CompanyInfo(
        ticker="EICHERMOT.NS", symbol="EICHERMOT",
        name="Eicher Motors Limited",
        short_name="Eicher Motors",
        keywords=["eicher", "royal enfield", "eicher motors"],
        sector="Automobile"
    ),
    "BPCL.NS": CompanyInfo(
        ticker="BPCL.NS", symbol="BPCL",
        name="Bharat Petroleum Corporation Limited",
        short_name="BPCL",
        keywords=["bpcl", "bharat petroleum"],
        sector="Oil & Gas"
    ),
    "INDUSINDBK.NS": CompanyInfo(
        ticker="INDUSINDBK.NS", symbol="INDUSINDBK",
        name="IndusInd Bank Limited",
        short_name="IndusInd Bank",
        keywords=["indusind bank", "indusind"],
        sector="Banking"
    ),
    "APOLLOHOSP.NS": CompanyInfo(
        ticker="APOLLOHOSP.NS", symbol="APOLLOHOSP",
        name="Apollo Hospitals Enterprise Limited",
        short_name="Apollo Hospitals",
        keywords=["apollo hospital", "apollo"],
        sector="Healthcare"
    ),
    "TATACONSUM.NS": CompanyInfo(
        ticker="TATACONSUM.NS", symbol="TATACONSUM",
        name="Tata Consumer Products Limited",
        short_name="Tata Consumer",
        keywords=["tata consumer", "tata tea", "tata coffee"],
        sector="FMCG"
    ),
    "SBILIFE.NS": CompanyInfo(
        ticker="SBILIFE.NS", symbol="SBILIFE",
        name="SBI Life Insurance Company Limited",
        short_name="SBI Life",
        keywords=["sbi life", "sbi insurance"],
        sector="Insurance"
    ),
    "HINDALCO.NS": CompanyInfo(
        ticker="HINDALCO.NS", symbol="HINDALCO",
        name="Hindalco Industries Limited",
        short_name="Hindalco",
        keywords=["hindalco", "novelis"],
        sector="Metals"
    ),
    "UPL.NS": CompanyInfo(
        ticker="UPL.NS", symbol="UPL",
        name="UPL Limited",
        short_name="UPL",
        keywords=["upl", "upl limited"],
        sector="Chemicals"
    ),
    "HEROMOTOCO.NS": CompanyInfo(
        ticker="HEROMOTOCO.NS", symbol="HEROMOTOCO",
        name="Hero MotoCorp Limited",
        short_name="Hero MotoCorp",
        keywords=["hero motocorp", "hero"],
        sector="Automobile"
    ),
    "BAJAJ-AUTO.NS": CompanyInfo(
        ticker="BAJAJ-AUTO.NS", symbol="BAJAJ-AUTO",
        name="Bajaj Auto Limited",
        short_name="Bajaj Auto",
        keywords=["bajaj auto", "bajaj"],
        sector="Automobile"
    ),
    "VEDL.NS": CompanyInfo(
        ticker="VEDL.NS", symbol="VEDL",
        name="Vedanta Limited",
        short_name="Vedanta",
        keywords=["vedanta", "vedl"],
        sector="Mining"
    ),
}


def get_company_info(ticker: str) -> Optional[CompanyInfo]:
    """Get company info for a ticker"""
    # Normalize ticker
    if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
        ticker = f"{ticker}.NS"
    return COMPANY_DATABASE.get(ticker)


def get_company_keywords(ticker: str) -> list[str]:
    """Get search keywords for a ticker"""
    info = get_company_info(ticker)
    if info:
        return info.keywords
    # Fallback: use symbol as keyword
    symbol = ticker.replace(".NS", "").replace(".BO", "").lower()
    return [symbol]


def get_company_name(ticker: str) -> str:
    """Get company name for a ticker"""
    info = get_company_info(ticker)
    if info:
        return info.name
    return ticker.replace(".NS", "").replace(".BO", "")


def get_search_query(ticker: str) -> str:
    """Get a Google-friendly search query for a ticker"""
    info = get_company_info(ticker)
    if info:
        return f"{info.short_name} stock NSE"
    symbol = ticker.replace(".NS", "").replace(".BO", "")
    return f"{symbol} stock NSE"


def get_all_tickers() -> list[str]:
    """Get list of all tracked tickers"""
    return list(COMPANY_DATABASE.keys())


def get_tickers_by_sector(sector: str) -> list[str]:
    """Get tickers for a specific sector"""
    return [
        ticker for ticker, info in COMPANY_DATABASE.items()
        if info.sector.lower() == sector.lower()
    ]


def get_all_sectors() -> list[str]:
    """Get list of all sectors"""
    return list(set(info.sector for info in COMPANY_DATABASE.values()))
