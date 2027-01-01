import re


class EvidenceVerifier:
    """
    Verifies whether supporting quotations exist in retrieved webpages.

    Also checks whether numerical claims contain the relevant
    metric labels in their supporting quotations.

    This checks evidence traceability and metric attribution,
    not complete semantic entailment.
    """

    METRIC_GROUPS = {
        "revenue": (
            "revenue",
            "revenues",
            "sales",
            "turnover",
        ),
        "net income": (
            "net income",
            "net profit",
            "profit after tax",
            "earnings",
        ),
        "gross margin": (
            "gross margin",
        ),
        "operating income": (
            "operating income",
            "operating profit",
        ),
        "capital expenditure": (
            "capital expenditure",
            "capital expenditures",
            "capex",
        ),
        "cash flow": (
            "cash flow",
            "operating cash",
        ),
        "market share": (
            "market share",
        ),
        "market size": (
            "market size",
            "market value",
            "industry revenue",
            "global market",
        ),
        "price": (
            "price",
            "prices",
            "pricing",
        ),
        "yield": (
            "yield",
            "yields",
        ),
        "capacity": (
            "capacity",
            "production volume",
            "wafers per month",
        ),
        "shipments": (
            "shipments",
            "units shipped",
            "unit shipments",
        ),
    }

    def __init__(self, min_quote_chars: int = 30):
        if (
            not isinstance(min_quote_chars, int)
            or isinstance(min_quote_chars, bool)
            or min_quote_chars < 1
        ):
            raise ValueError(
                "min_quote_chars must be a positive integer."
            )

        self.min_quote_chars = min_quote_chars

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize whitespace and case."""

        if not isinstance(text, str):
            return ""

        return re.sub(
            r"\s+",
            " ",
            text,
        ).strip().casefold()

    @staticmethod
    def _contains_phrase(text, phrase):
        """Check for a complete phrase rather than a partial word."""

        return bool(
            re.search(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                text,
            )
        )

    @classmethod
    def _missing_claim_metrics(cls, claim, quote):
        """
        Find claim metrics that are absent from the quotation.

        Example:
            Claim: Nvidia revenues were $215.9B.
            Quote: NVIDIA $215.9B

        Result:
            revenue is missing.
        """

        claim_normalized = cls.normalize_text(claim)
        quote_normalized = cls.normalize_text(quote)

        missing = []

        for metric, aliases in cls.METRIC_GROUPS.items():

            metric_in_claim = any(
                cls._contains_phrase(claim_normalized, alias)
                for alias in aliases
            )

            if not metric_in_claim:
                continue

            metric_in_quote = any(
                cls._contains_phrase(quote_normalized, alias)
                for alias in aliases
            )

            if not metric_in_quote:
                missing.append(metric)

        return missing

    def build_source_registry(self, sources: list[dict]) -> dict:
        """Create source identifiers for retrieved webpages."""

        if not isinstance(sources, list):
            raise TypeError("Sources must be a list.")

        registry = {}
        source_number = 0

        for source in sources:

            if not isinstance(source, dict):
                continue

            url = source.get("url")

            if not isinstance(url, str) or not url.startswith(
                ("http://", "https://")
            ):
                continue

            source_number += 1
            source_id = f"S{source_number}"

            content = source.get("content", "")
            snippet = source.get("snippet", "")

            if not isinstance(content, str):
                content = ""

            if not isinstance(snippet, str):
                snippet = ""

            registry[source_id] = {
                "source_id": source_id,
                "title": source.get("title", ""),
                "url": url,
                "published_date": source.get("published_date"),
                "publication_date_status": source.get(
                    "publication_date_status",
                    "unknown",
                ),
                "read_successfully": (
                    source.get("read_successfully") is True
                ),
                "content": content,
                "snippet": snippet,
            }

        return registry

    def verify_claim(
        self,
        claim: str,
        evidence: list[dict],
        source_registry: dict,
    ) -> dict:
        """Verify quotations and their numerical metric attribution."""

        if not isinstance(claim, str) or not claim.strip():
            return {
                "verified": False,
                "claim": claim,
                "valid_evidence": [],
                "rejected_evidence": [],
                "reason": "Claim is empty or invalid.",
            }

        if not isinstance(evidence, list):
            return {
                "verified": False,
                "claim": claim,
                "valid_evidence": [],
                "rejected_evidence": [],
                "reason": "Evidence must be a list.",
            }

        if not isinstance(source_registry, dict):
            raise TypeError("Source registry must be a dictionary.")

        valid_evidence = []
        rejected_evidence = []

        for item in evidence:

            if not isinstance(item, dict):
                rejected_evidence.append({
                    "reason": "Evidence item must be an object.",
                })
                continue

            source_id = item.get("source_id")
            quote = item.get("quote")

            if not isinstance(source_id, str):
                rejected_evidence.append({
                    "reason": "Missing or invalid source identifier.",
                })
                continue

            source = source_registry.get(source_id)

            if source is None:
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": "Unknown source identifier.",
                })
                continue

            if source.get("read_successfully") is not True:
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": "Source was not successfully read.",
                })
                continue

            content = source.get("content", "")

            if not isinstance(content, str) or not content.strip():
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": "Source contains no extracted webpage text.",
                })
                continue

            if not isinstance(quote, str):
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": "Evidence quotation is invalid.",
                })
                continue

            quote = quote.strip()

            if len(quote) < self.min_quote_chars:
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": (
                        "Evidence quotation is too short. "
                        f"Minimum: {self.min_quote_chars} characters."
                    ),
                })
                continue

            normalized_quote = self.normalize_text(quote)
            normalized_content = self.normalize_text(content)

            if normalized_quote not in normalized_content:
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": (
                        "Quotation could not be found in "
                        "the extracted webpage content."
                    ),
                })
                continue

            # Require the quotation to identify relevant
            # financial or operational metrics in claims.
            missing_metrics = self._missing_claim_metrics(
                claim,
                quote,
            )

            if missing_metrics:
                rejected_evidence.append({
                    "source_id": source_id,
                    "reason": (
                        "Quotation does not identify the metric(s) "
                        "attributed by the claim: "
                        + ", ".join(missing_metrics)
                    ),
                    "missing_metrics": missing_metrics,
                })
                continue

            valid_evidence.append({
                "source_id": source_id,
                "quote": quote,
                "title": source.get("title", ""),
                "url": source.get("url", ""),
                "published_date": source.get("published_date"),
                "publication_date_status": source.get(
                    "publication_date_status",
                    "unknown",
                ),
            })

        verified = len(valid_evidence) > 0

        return {
            "verified": verified,
            "claim": claim.strip(),
            "valid_evidence": valid_evidence,
            "rejected_evidence": rejected_evidence,
            "reason": (
                "At least one quotation passed source matching "
                "and metric attribution checks."
                if verified
                else "No valid supporting source quotation was found."
            ),
        }

    def verify_claims(
        self,
        claims: list[dict],
        source_registry: dict,
    ) -> dict:
        """Verify multiple claims independently."""

        if not isinstance(claims, list):
            raise TypeError("Claims must be a list.")

        results = []

        for item in claims:

            if not isinstance(item, dict):
                results.append({
                    "verified": False,
                    "claim": "",
                    "valid_evidence": [],
                    "rejected_evidence": [],
                    "reason": "Claim entry must be an object.",
                })
                continue

            results.append(
                self.verify_claim(
                    claim=item.get("claim", ""),
                    evidence=item.get("evidence", []),
                    source_registry=source_registry,
                )
            )

        verified_count = sum(
            1
            for result in results
            if result["verified"]
        )

        return {
            "total_claims": len(results),
            "verified_claims": verified_count,
            "unverified_claims": len(results) - verified_count,
            "results": results,
        }