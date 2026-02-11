from typing import Dict, List

NICHES: Dict[str, List[str]] = {
    "web3": ["web3", "blockchain", "crypto", "ethereum", "solidity", "smart contract", "nft"],
    "defi": ["defi", "dex", "liquidity", "yield", "staking", "amm", "lending"],
    "ai": ["ai", "artificial intelligence", "ml", "machine learning", "llm", "nlp"],
    "backend": ["backend", "api", "microservice", "python", "django", "fastapi", "node"],
    "frontend": ["frontend", "react", "vue", "svelte", "typescript", "ui"],
    "fullstack": ["fullstack", "full stack", "mern", "next.js", "nuxt"],
    "devops": ["devops", "kubernetes", "docker", "ci/cd", "aws", "gcp", "azure"],
    "security": ["security", "audit", "pentest", "vulnerability", "bug bounty"],
    "data": ["data", "analytics", "data engineer", "etl", "warehouse"],
}


def classify_niches(content: str) -> List[str]:
    if not content:
        return []

    text = content.lower()
    tags: List[str] = []
    for niche, keywords in NICHES.items():
        if any(keyword in text for keyword in keywords):
            tags.append(niche)

    return tags