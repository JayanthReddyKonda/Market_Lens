"""
MarketLens NLP Pipeline
=======================
Regex-based entity extraction + Gemini narrative generation.
Designed for high-speed, grounded financial analysis.
"""

import re
import asyncio
import logging
from typing import Optional
from dataclasses import dataclass, field

from google import genai
from google.genai import types

from config import settings

logger = logging.getLogger(__name__)


@dataclass
class ExtractedEntities:
    """Container for extracted entities."""
    organizations: list[str] = field(default_factory=list)
    percentages: list[str] = field(default_factory=list)
    money: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    quantities: list[str] = field(default_factory=list)
    raw_text: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "ORG": self.organizations,
            "PERCENT": self.percentages,
            "MONEY": self.money,
            "DATE": self.dates,
            "QUANTITY": self.quantities
        }
    
    def to_context_string(self) -> str:
        """Format entities as context string for Gemini prompt."""
        parts = []
        if self.organizations:
            parts.append(f"Organizations: {', '.join(self.organizations)}")
        if self.percentages:
            parts.append(f"Percentages: {', '.join(self.percentages)}")
        if self.money:
            parts.append(f"Monetary values: {', '.join(self.money)}")
        if self.dates:
            parts.append(f"Dates: {', '.join(self.dates)}")
        if self.quantities:
            parts.append(f"Quantities: {', '.join(self.quantities)}")
        return "; ".join(parts) if parts else "No specific entities extracted"


class RegexEntityExtractor:
    """
    Regex-based entity extraction for financial documents.
    
    Extracts: ORG, PERCENT, MONEY, DATE, QUANTITY
    """
    
    # Regex patterns for extraction
    PATTERNS = {
        "PERCENT": re.compile(r'\b(\d+(?:\.\d+)?)\s*%', re.IGNORECASE),
        "MONEY": re.compile(r'(?:₹|Rs\.?|INR|USD|\$)\s*(\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:cr|crore|lakh|million|billion|mn|bn))?)', re.IGNORECASE),
        "DATE": re.compile(r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})', re.IGNORECASE),
        "QUANTITY": re.compile(r'\b(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:shares|units|lots|qty)', re.IGNORECASE),
    }
    
    # Common Indian company suffixes for ORG detection
    ORG_PATTERNS = re.compile(r'\b([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*)*\s+(?:Ltd|Limited|Corp|Corporation|Inc|Industries|Pharma|Bank|Finance|Motors|Steel|Power|Energy|Infra|Tech|Software|Solutions)\.?)\b')
    
    def __init__(self):
        """Initialize the regex extractor."""
        logger.info("RegexEntityExtractor initialized")
    
    def extract(self, text: str) -> ExtractedEntities:
        """
        Extract financial entities from text using regex.
        
        Args:
            text: Raw text from corporate filings
            
        Returns:
            ExtractedEntities object with categorized entities
        """
        if not text or not text.strip():
            return ExtractedEntities()
        
        entities = ExtractedEntities(raw_text=text[:500])
        
        # Extract percentages
        for match in self.PATTERNS["PERCENT"].finditer(text):
            value = match.group(0)
            if value not in entities.percentages:
                entities.percentages.append(value)
        
        # Extract money
        for match in self.PATTERNS["MONEY"].finditer(text):
            value = match.group(0)
            if value not in entities.money:
                entities.money.append(value)
        
        # Extract dates
        for match in self.PATTERNS["DATE"].finditer(text):
            value = match.group(0)
            if value not in entities.dates:
                entities.dates.append(value)
        
        # Extract quantities
        for match in self.PATTERNS["QUANTITY"].finditer(text):
            value = match.group(0)
            if value not in entities.quantities:
                entities.quantities.append(value)
        
        # Extract organizations
        for match in self.ORG_PATTERNS.finditer(text):
            value = match.group(1)
            if value not in entities.organizations:
                entities.organizations.append(value)
        
        logger.debug(
            f"Extracted: {len(entities.organizations)} ORGs, "
            f"{len(entities.percentages)} PERCENTs, {len(entities.money)} MONEYs"
        )
        
        return entities


class GeminiNarrativeGenerator:
    """
    Generative narrative creation using Gemini Flash-Lite.
    
    Uses the google-genai SDK with async client for high concurrency.
    Configured for deterministic, grounded financial reporting.
    """
    
    MODEL_ID = "gemini-2.0-flash"  # Use standard flash model (more quota available)
    TEMPERATURE = 0.1  # Low temperature for deterministic output
    TOP_P = 0.95  # High probability mass for focused generation
    MAX_OUTPUT_TOKENS = 256  # Concise 2-sentence narratives
    
    NARRATIVE_PROMPT_TEMPLATE = """Act as a Quantitative Analyst. Write a 2-sentence causal explanation for the price move.

CRITICAL GROUNDING RULES:
- The ONLY entities you may reference are from this verified list: [{entities}]
- If the entity list is EMPTY or contains NO specific financial news for TODAY, you MUST respond with:
  "Statistical anomaly detected. Price movement may be driven by technical factors, liquidity, or broader market sentiment."
- NEVER invent earnings reports, management statements, acquisitions, or any news not explicitly in the provided data
- NEVER fabricate company names, percentages, or monetary values not in the verified list

Context:
- Ticker: {ticker}
- Current Price: ₹{price}
- Price Direction: {direction}
- Price Change: {delta_percent}% from 30-day mean
- Z-Score: {z_score} (anomaly threshold: 2.5)

Verified Filing Text (if available):
{filing_context}

Requirements:
1. Use objective, institutional-grade language
2. If filing_context is "No recent filings available" or empty, state "No specific news detected" and attribute to technical/liquidity factors
3. Keep response to exactly 2 sentences
4. When in doubt, be conservative - statistical deviation is a valid explanation

Causal Narrative:"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Google AI API key (falls back to settings.GOOGLE_API_KEY)
        """
        self.api_key = api_key or settings.GOOGLE_API_KEY
        
        if not self.api_key:
            logger.warning(
                "GOOGLE_API_KEY not set. Gemini narrative generation disabled."
            )
            self.client = None
        else:
            self.client = genai.Client(api_key=self.api_key)
            logger.info(f"Gemini client initialized with model: {self.MODEL_ID}")
    
    async def generate(
        self,
        ticker: str,
        z_score: float,
        price: float,
        direction: str,
        delta_percent: float,
        entities: ExtractedEntities,
        filing_context: str = ""
    ) -> str:
        """
        Generate causal narrative using Gemini Flash.
        
        Args:
            ticker: Stock ticker symbol
            z_score: Calculated Z-score
            price: Current market price
            direction: Price movement direction (UP/DOWN)
            delta_percent: Percentage change from mean
            entities: Extracted entities from regex patterns
            filing_context: Additional context from corporate filings
            
        Returns:
            Generated 2-sentence causal narrative
        """
        if not self.client:
            return self._generate_fallback_narrative(
                ticker, z_score, direction, delta_percent
            )
        
        # Build prompt
        prompt = self.NARRATIVE_PROMPT_TEMPLATE.format(
            ticker=ticker,
            z_score=round(z_score, 2),
            price=round(price, 2),
            direction=direction,
            delta_percent=round(delta_percent, 2),
            entities=entities.to_context_string(),
            filing_context=filing_context[:1000] if filing_context else "No recent filings available"
        )
        
        try:
            # Use async API for non-blocking generation
            response = await self.client.aio.models.generate_content(
                model=self.MODEL_ID,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=self.TEMPERATURE,
                    top_p=self.TOP_P,
                    max_output_tokens=self.MAX_OUTPUT_TOKENS,
                )
            )
            
            narrative = response.text.strip()
            logger.info(f"Generated narrative for {ticker}: {len(narrative)} chars")
            return narrative
            
        except Exception as e:
            logger.error(f"Gemini API error for {ticker}: {e}")
            return self._generate_fallback_narrative(
                ticker, z_score, direction, delta_percent
            )
    
    def _generate_fallback_narrative(
        self,
        ticker: str,
        z_score: float,
        direction: str,
        delta_percent: float
    ) -> str:
        """
        Generate rule-based fallback narrative when Gemini is unavailable.
        ALWAYS returns "Technical Volatility" style response - NO hallucinations.
        
        Args:
            ticker: Stock ticker
            z_score: Z-score value
            direction: Price direction
            delta_percent: Percentage change
            
        Returns:
            Grounded fallback narrative string
        """
        magnitude = "significant" if abs(z_score) > 3.0 else "notable"
        movement = "surge" if direction == "UP" else "decline"
        
        # Clean ticker for display
        clean_ticker = ticker.replace(".NS", "").replace(".BO", "")
        
        return (
            f"{clean_ticker} experienced a {magnitude} price {movement} of "
            f"{abs(delta_percent):.1f}% with a Z-score of {z_score:.2f}. "
            f"No specific corporate news detected; movement appears driven by "
            f"technical factors, liquidity conditions, or broader market sentiment."
        )


class HybridNLPPipeline:
    """
    Orchestrates the two-stage NLP pipeline.
    
    Stage 1: Regex entity extraction
    Stage 2: Gemini narrative generation
    """
    
    def __init__(self, gemini_api_key: Optional[str] = None):
        """
        Initialize the pipeline.
        
        Args:
            gemini_api_key: Optional API key for Gemini
        """
        self.entity_extractor = RegexEntityExtractor()
        self.gemini_generator = GeminiNarrativeGenerator(gemini_api_key)
        logger.info("HybridNLPPipeline initialized")
    
    async def process(
        self,
        ticker: str,
        z_score: float,
        price: float,
        direction: str,
        delta_percent: float,
        filing_text: str = ""
    ) -> tuple[ExtractedEntities, str]:
        """
        Process through the full NLP pipeline.
        
        Args:
            ticker: Stock ticker symbol
            z_score: Calculated Z-score
            price: Current price
            direction: Price movement direction
            delta_percent: Percentage change
            filing_text: Raw text from corporate filings
            
        Returns:
            Tuple of (ExtractedEntities, narrative_string)
        """
        # Stage 1: Regex entity extraction (fast)
        entities = self.entity_extractor.extract(filing_text)
        
        # Stage 2: Gemini narrative generation (async)
        narrative = await self.gemini_generator.generate(
            ticker=ticker,
            z_score=z_score,
            price=price,
            direction=direction,
            delta_percent=delta_percent,
            entities=entities,
            filing_context=filing_text
        )
        
        return entities, narrative
    
    async def batch_process(
        self,
        anomalies: list[dict]
    ) -> list[tuple[dict, ExtractedEntities, str]]:
        """
        Process multiple anomalies concurrently.
        
        Args:
            anomalies: List of anomaly dictionaries with keys:
                       ticker, z_score, price, direction, delta_percent, filing_text
                       
        Returns:
            List of tuples: (original_anomaly, entities, narrative)
        """
        tasks = []
        for anomaly in anomalies:
            task = self.process(
                ticker=anomaly["ticker"],
                z_score=anomaly["z_score"],
                price=anomaly["price"],
                direction=anomaly["direction"],
                delta_percent=anomaly["delta_percent"],
                filing_text=anomaly.get("filing_text", "")
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        processed = []
        for anomaly, result in zip(anomalies, results):
            if isinstance(result, Exception):
                logger.error(f"Pipeline error for {anomaly['ticker']}: {result}")
                entities = ExtractedEntities()
                narrative = self.gemini_generator._generate_fallback_narrative(
                    anomaly["ticker"],
                    anomaly["z_score"],
                    anomaly["direction"],
                    anomaly["delta_percent"]
                )
            else:
                entities, narrative = result
            
            processed.append((anomaly, entities, narrative))
        
        return processed
