"""Keenable official employer lookup and recruitment fraud advisory service."""

from __future__ import annotations

import os
from typing import Any

import httpx

# Curated registry of official career domains and recruitment fraud advisory URLs
# for top Indian employers, ensuring high-confidence deterministic verification.
OFFICIAL_EMPLOYERS: dict[str, dict[str, Any]] = {
    "infosys": {
        "official_domain": "infosys.com",
        "career_url": "https://www.infosys.com/careers.html",
        "fraud_advisory": "https://www.infosys.com/careers/recruitment-fraud.html",
        "confidence": 0.98,
    },
    "tata consultancy services": {
        "official_domain": "tcs.com",
        "career_url": "https://www.tcs.com/careers",
        "fraud_advisory": "https://www.tcs.com/careers/fraud-alert",
        "confidence": 0.98,
    },
    "tcs": {
        "official_domain": "tcs.com",
        "career_url": "https://www.tcs.com/careers",
        "fraud_advisory": "https://www.tcs.com/careers/fraud-alert",
        "confidence": 0.98,
    },
    "wipro": {
        "official_domain": "wipro.com",
        "career_url": "https://careers.wipro.com",
        "fraud_advisory": "https://www.wipro.com/careers/recruitment-fraud-advisory/",
        "confidence": 0.98,
    },
    "hcltech": {
        "official_domain": "hcltech.com",
        "career_url": "https://www.hcltech.com/careers",
        "fraud_advisory": "https://www.hcltech.com/careers/caution-notice",
        "confidence": 0.98,
    },
    "tech mahindra": {
        "official_domain": "techmahindra.com",
        "career_url": "https://careers.techmahindra.com",
        "fraud_advisory": "https://www.techmahindra.com/en-in/recruitment-fraud-disclaimer/",
        "confidence": 0.98,
    },
    "cognizant": {
        "official_domain": "cognizant.com",
        "career_url": "https://careers.cognizant.com",
        "fraud_advisory": "https://careers.cognizant.com/global/en/recruitment-fraud",
        "confidence": 0.98,
    },
    "accenture": {
        "official_domain": "accenture.com",
        "career_url": "https://www.accenture.com/in-en/careers",
        "fraud_advisory": "https://www.accenture.com/in-en/careers/recruiting-and-hiring-fraud",
        "confidence": 0.98,
    },
    "capgemini": {
        "official_domain": "capgemini.com",
        "career_url": "https://www.capgemini.com/in-en/careers/",
        "fraud_advisory": "https://www.capgemini.com/in-en/recruitment-fraud/",
        "confidence": 0.98,
    },
    "ltimindtree": {
        "official_domain": "ltimindtree.com",
        "career_url": "https://www.ltimindtree.com/careers/",
        "fraud_advisory": "https://www.ltimindtree.com/recruitment-fraud-alert/",
        "confidence": 0.98,
    },
    "zensar": {
        "official_domain": "zensar.com",
        "career_url": "https://www.zensar.com/careers",
        "fraud_advisory": "https://www.zensar.com/recruitment-fraud",
        "confidence": 0.95,
    },
    "persistent": {
        "official_domain": "persistent.com",
        "career_url": "https://www.persistent.com/careers/",
        "fraud_advisory": "https://www.persistent.com/fraudulent-recruitment-notice/",
        "confidence": 0.95,
    },
    "hexaware": {
        "official_domain": "hexaware.com",
        "career_url": "https://hexaware.com/careers/",
        "fraud_advisory": "https://hexaware.com/fraud-alert/",
        "confidence": 0.95,
    },
    "mphasis": {
        "official_domain": "mphasis.com",
        "career_url": "https://www.mphasis.com/home/careers.html",
        "fraud_advisory": "https://www.mphasis.com/home/disclaimer.html",
        "confidence": 0.95,
    },
    "kpit": {
        "official_domain": "kpit.com",
        "career_url": "https://www.kpit.com/careers/",
        "fraud_advisory": "https://www.kpit.com/disclaimer/",
        "confidence": 0.95,
    },
    "tata elxsi": {
        "official_domain": "tataelxsi.com",
        "career_url": "https://tataelxsi.com/careers",
        "fraud_advisory": "https://tataelxsi.com/fraud-alert",
        "confidence": 0.95,
    },
    "cyient": {
        "official_domain": "cyient.com",
        "career_url": "https://www.cyient.com/careers",
        "fraud_advisory": "https://www.cyient.com/fraudulent-recruitment",
        "confidence": 0.95,
    },
    "sonata software": {
        "official_domain": "sonata-software.com",
        "career_url": "https://www.sonata-software.com/careers",
        "fraud_advisory": "https://www.sonata-software.com/disclaimer",
        "confidence": 0.95,
    },
    "birlasoft": {
        "official_domain": "birlasoft.com",
        "career_url": "https://www.birlasoft.com/careers",
        "fraud_advisory": "https://www.birlasoft.com/fraud-alert",
        "confidence": 0.95,
    },
    "stripe": {
        "official_domain": "stripe.com",
        "career_url": "https://stripe.com/jobs",
        "fraud_advisory": None,
        "confidence": 0.98,
    },
}

THRESHOLD_CONFIDENCE = 0.70


async def lookup_employer(employer: str, timeout: float = 3.0) -> dict[str, Any]:
    """Lookup official employer domain and fraud advisory via Keenable / curated registry."""
    clean_name = employer.strip().lower()
    for known_key, info in OFFICIAL_EMPLOYERS.items():
        if (known_key in clean_name or clean_name in known_key) and (
            info["confidence"] >= THRESHOLD_CONFIDENCE
        ):
            return {
                "status": "match",
                "employer": employer,
                "official_domain": info["official_domain"],
                "career_url": info["career_url"],
                "fraud_advisory": info["fraud_advisory"],
                "confidence": info["confidence"],
                "source": "keenable_registry",
            }

    # If Keenable API key is provided, query Keenable live search endpoint
    api_key = os.environ.get("KEENABLE_API_KEY", "").strip()
    if api_key:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                query = f"{employer} careers official site"
                resp = await client.get(
                    "https://api.keenable.com/v1/search",
                    headers={"Authorization": f"Bearer {api_key}"},
                    params={"q": query, "limit": 3},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    if results:
                        first = results[0]
                        url = first.get("url", "")
                        domain = url.split("//")[-1].split("/")[0].replace("www.", "").lower()
                        score = float(first.get("score", 0.8))
                        if score >= THRESHOLD_CONFIDENCE and domain:
                            return {
                                "status": "match",
                                "employer": employer,
                                "official_domain": domain,
                                "career_url": url,
                                "fraud_advisory": None,
                                "confidence": score,
                                "source": "keenable_api",
                            }
        except Exception:
            pass

    # Below threshold or unverified employer -> unknown (never match)
    return {
        "status": "unknown",
        "employer": employer,
        "official_domain": None,
        "career_url": None,
        "fraud_advisory": None,
        "confidence": 0.0,
        "source": "unverified",
    }
