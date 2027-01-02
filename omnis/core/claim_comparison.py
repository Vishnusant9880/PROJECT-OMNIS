"""Conservative comparison of independently sourced market forecasts.

This module does not decide which forecast is correct. It only identifies
materially divergent forecasts when metric, year, scope, currency and source
independence can be established from the supplied evidence.
"""

import re
from itertools import combinations
from urllib.parse import urlparse


class ClaimConflictDetector:
    """Find candidate disagreements between comparable published forecasts."""

    # Relative difference is measured against the larger absolute value.
    # This is a screening threshold, not a statistical confidence interval.
    RELATIVE_DIVERGENCE_THRESHOLD = 0.10
    MAX_DISPLAYED_UNRESOLVED = 8

    SCALE_FACTORS = {
        "": 1.0,
        "thousand": 1e3,
        "k": 1e3,
        "million": 1e6,
        "mn": 1e6,
        "m": 1e6,
        "billion": 1e9,
        "bn": 1e9,
        "b": 1e9,
        "trillion": 1e12,
        "tn": 1e12,
        "t": 1e12,
    }

    # Dollar and yen symbols are intentionally kept distinct from ISO codes.
    # A bare "$" is not silently assumed to be USD.
    CURRENCY_PATTERNS = [
        (re.compile(r"US\$", re.I), "USD"),
        (re.compile(r"\bUSD\b", re.I), "USD"),
        (re.compile(r"\bEUR\b|€", re.I), "EUR"),
        (re.compile(r"\bGBP\b|£", re.I), "GBP"),
        (re.compile(r"\bCNY\b|\bRMB\b", re.I), "CNY"),
        (re.compile(r"\bJPY\b", re.I), "JPY"),
        (re.compile(r"\bINR\b|₹", re.I), "INR"),
        (re.compile(r"\$", re.I), "dollar_symbol"),
        (re.compile(r"¥", re.I), "yen_yuan_symbol"),
    ]

    AMOUNT_RE = re.compile(
        r"(?P<prefix>US\$|USD|EUR|GBP|CNY|RMB|JPY|INR|[$€£¥])?\s*"
        r"(?P<number>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
        r"\s*(?P<scale>trillion|tn|t|billion|bn|b|million|mn|m|thousand|k)?"
        r"\s*(?P<suffix>USD|EUR|GBP|CNY|RMB|JPY|INR)?"
        r"\s*(?P<plus>\+)?",
        re.I,
    )

    METRIC_PATTERNS = [
        ("dram_revenue", re.compile(
            r"\bDRAM\b.{0,55}\b(?:revenue|sales|market\s+size)\b|"
            r"\b(?:revenue|sales|market\s+size)\b.{0,55}\bDRAM\b", re.I)),
        ("nand_revenue", re.compile(
            r"\bNAND\b.{0,55}\b(?:revenue|sales|market\s+size)\b|"
            r"\b(?:revenue|sales|market\s+size)\b.{0,55}\bNAND\b", re.I)),
        ("hbm_revenue", re.compile(
            r"\bHBM\b.{0,55}\b(?:revenue|sales|market\s+size)\b|"
            r"\b(?:revenue|sales|market\s+size)\b.{0,55}\bHBM\b", re.I)),
        ("semiconductor_revenue", re.compile(
            r"\b(?:semiconductor|chip)\b.{0,55}\b(?:revenue|sales|market\s+size)\b|"
            r"\b(?:revenue|sales|market\s+size)\b.{0,55}\b(?:semiconductor|chip)\b", re.I)),
        ("memory_revenue", re.compile(
            r"\bmemory\b.{0,45}\b(?:revenue|sales)\b|"
            r"\b(?:revenue|sales)\b.{0,45}\bmemory\b", re.I)),
        ("memory_market_size", re.compile(
            r"\bmemory\b.{0,45}\bmarket\s+size\b|"
            r"\bmarket\s+size\b.{0,45}\bmemory\b", re.I)),
    ]

    SCOPE_PATTERNS = [
        ("global", re.compile(r"\bglobal(?:ly)?\b|\bworldwide\b|\bworld market\b", re.I)),
        ("north_america", re.compile(r"\bNorth America\b", re.I)),
        ("united_states", re.compile(r"\bUnited States\b|\bU\.S\. market\b", re.I)),
        ("china", re.compile(r"\bChina(?:'s)?\b", re.I)),
        ("europe", re.compile(r"\bEurope(?:an)?\b", re.I)),
        ("asia_pacific", re.compile(r"\bAsia[- ]Pacific\b", re.I)),
        ("india", re.compile(r"\bIndia(?:'s)?\b", re.I)),
        ("japan", re.compile(r"\bJapan(?:ese)?\b", re.I)),
        ("south_korea", re.compile(r"\bSouth Korea\b|\bKorean market\b", re.I)),
    ]

    @staticmethod
    def _domain(url):
        if not isinstance(url, str) or not url.strip():
            return ""
        try:
            host = (urlparse(url).hostname or "").casefold().strip(".")
        except ValueError:
            return ""
        if host.startswith("www."):
            host = host[4:]
        return host

    @staticmethod
    def _unique_match(patterns, text):
        matches = [name for name, pattern in patterns if pattern.search(text)]
        matches = list(dict.fromkeys(matches))
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            return None
        return None

    @classmethod
    def _metric(cls, text):
        matches = [name for name, pattern in cls.METRIC_PATTERNS if pattern.search(text)]
        # Specific component metrics take precedence over generic semiconductor
        # or memory wording only when there is a single specific match.
        matches = list(dict.fromkeys(matches))
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            specific = [m for m in matches if m in {"dram_revenue", "nand_revenue", "hbm_revenue"}]
            if len(specific) == 1:
                return specific[0]
            return None
        return None

    @classmethod
    def _currency(cls, text):
        matches = [code for pattern, code in cls.CURRENCY_PATTERNS if pattern.search(text)]
        matches = list(dict.fromkeys(matches))
        return matches[0] if len(matches) == 1 else None

    @classmethod
    def _amount(cls, text):
        matches = []
        for match in cls.AMOUNT_RE.finditer(text):
            prefix = match.group("prefix") or ""
            suffix = match.group("suffix") or ""
            currency_token = prefix or suffix
            if not currency_token:
                continue

            token = currency_token.casefold()
            currency_map = {
                "us$": "USD", "usd": "USD", "eur": "EUR", "€": "EUR",
                "gbp": "GBP", "£": "GBP", "cny": "CNY", "rmb": "CNY",
                "jpy": "JPY", "inr": "INR", "₹": "INR",
                "$": "dollar_symbol", "¥": "yen_yuan_symbol",
            }
            currency = currency_map.get(token)
            if currency is None:
                continue

            number_text = match.group("number").replace(",", "")
            scale = (match.group("scale") or "").casefold()
            value = float(number_text) * cls.SCALE_FACTORS[scale]
            before = text[max(0, match.start() - 24):match.start()].casefold()
            lower_bound = bool(match.group("plus")) or bool(
                re.search(r"\b(?:over|above|more than|at least|exceed(?:s|ed)?)\s*$", before)
            )
            matches.append({
                "value": value,
                "currency": currency,
                "lower_bound": lower_bound,
                "display": match.group(0).strip(),
            })

        # Claim wording may repeat the same number in its supporting quote.
        unique = {}
        for item in matches:
            key = (item["value"], item["currency"], item["lower_bound"])
            unique[key] = item
        return list(unique.values())

    @classmethod
    def _parse_record(cls, item, source_registry):
        claim = item.get("claim", "")
        evidence_items = item.get("evidence", [])
        if not isinstance(claim, str) or not isinstance(evidence_items, list):
            return []

        metric = cls._metric(claim)
        years = sorted(set(re.findall(r"\b20\d{2}\b", claim)))
        year = years[0] if len(years) == 1 else None
        amounts = cls._amount(claim)

        records = []
        for evidence in evidence_items:
            if not isinstance(evidence, dict):
                continue
            source_id = evidence.get("source_id")
            source = source_registry.get(source_id, {})
            if not isinstance(source, dict):
                continue

            title = source.get("title") or "Source"
            url = source.get("url", "")
            domain = cls._domain(url)
            quote = evidence.get("quote", "")
            context = " ".join(str(part) for part in (claim, quote, title) if part)
            scope = cls._unique_match(cls.SCOPE_PATTERNS, context)
            source_amounts = amounts or cls._amount(quote)

            if not source_amounts:
                amount = None
            elif len(source_amounts) == 1:
                amount = source_amounts[0]
            else:
                amount = None

            reasons = []
            if metric is None:
                reasons.append("market metric is missing or ambiguous")
            if year is None:
                reasons.append("forecast year is missing or ambiguous")
            if scope is None:
                reasons.append("geographic market scope is missing or ambiguous")
            if amount is None:
                reasons.append("one unambiguous monetary amount was not identified")
            if amount is not None and amount.get("currency") is None:
                reasons.append("currency could not be normalised")
            if not domain:
                reasons.append("source domain is unavailable for provenance checks")

            records.append({
                "claim": claim,
                "source_id": source_id or "unknown",
                "title": title,
                "url": url,
                "domain": domain,
                "metric": metric,
                "year": year,
                "scope": scope,
                "amount": amount,
                "reasons": reasons,
            })

        return records

    @classmethod
    def analyze(cls, supported_claims, source_registry):
        """Return comparable forecast pairs and conservative unresolved cases."""
        if not isinstance(supported_claims, list) or not isinstance(source_registry, dict):
            return {"records": [], "comparisons": [], "unresolved": [], "candidate_count": 0}

        records = []
        for item in supported_claims:
            if not isinstance(item, dict) or item.get("claim_type") != "forecast":
                continue
            records.extend(cls._parse_record(item, source_registry))

        # Deduplicate repeated claims/evidence for the same article.
        deduped = {}
        for record in records:
            amount = record.get("amount") or {}
            key = (
                record["source_id"], record["metric"], record["year"],
                record["scope"], amount.get("currency"), amount.get("value"),
                amount.get("lower_bound"),
            )
            deduped[key] = record
        records = list(deduped.values())

        comparisons = []
        unresolved = []
        groups = {}
        for record in records:
            if record["metric"] and record["year"]:
                groups.setdefault((record["metric"], record["year"]), []).append(record)
            if record["reasons"]:
                unresolved.append(record)

        for (metric, year), group in groups.items():
            for left, right in combinations(group, 2):
                # A second URL on the same publisher domain is not treated as
                # independent corroboration or disagreement.
                if not left["domain"] or not right["domain"] or left["domain"] == right["domain"]:
                    unresolved.append({
                        **left,
                        "reasons": ["pair is not independent: both claims come from the same publisher domain"],
                    })
                    continue

                mismatch = []
                for field, label in (
                    ("scope", "geographic scope differs or is unknown"),
                ):
                    if not left.get(field) or not right.get(field) or left[field] != right[field]:
                        mismatch.append(label)

                left_amount = left.get("amount")
                right_amount = right.get("amount")
                if left_amount is None or right_amount is None:
                    mismatch.append("monetary amount is missing or ambiguous")
                elif left_amount.get("currency") != right_amount.get("currency"):
                    mismatch.append("currency differs or is symbol-only and not safely matchable")

                if mismatch:
                    comparisons.append({
                        "status": "incomparable",
                        "metric": metric,
                        "year": year,
                        "left": left,
                        "right": right,
                        "reasons": list(dict.fromkeys(mismatch)),
                    })
                    continue

                a = left_amount["value"]
                b = right_amount["value"]
                a_bound = left_amount["lower_bound"]
                b_bound = right_amount["lower_bound"]

                if a_bound and not b_bound and a > b * (1 + cls.RELATIVE_DIVERGENCE_THRESHOLD):
                    status = "divergent"
                    relative_difference = (a - b) / max(abs(a), abs(b))
                elif b_bound and not a_bound and b > a * (1 + cls.RELATIVE_DIVERGENCE_THRESHOLD):
                    status = "divergent"
                    relative_difference = (b - a) / max(abs(a), abs(b))
                elif a_bound or b_bound:
                    status = "indeterminate_bounds"
                    relative_difference = None
                else:
                    relative_difference = abs(a - b) / max(abs(a), abs(b), 1.0)
                    status = (
                        "divergent"
                        if relative_difference > cls.RELATIVE_DIVERGENCE_THRESHOLD
                        else "aligned_within_tolerance"
                    )

                comparisons.append({
                    "status": status,
                    "metric": metric,
                    "year": year,
                    "scope": left["scope"],
                    "currency": left_amount["currency"],
                    "left": left,
                    "right": right,
                    "relative_difference": relative_difference,
                    "threshold": cls.RELATIVE_DIVERGENCE_THRESHOLD,
                })

        # Preserve deterministic order for repeatable reports and tests.
        comparisons.sort(key=lambda row: (
            row["metric"], row["year"], row["status"],
            row["left"]["domain"], row["right"]["domain"],
        ))
        unresolved_unique = {}
        for row in unresolved:
            key = (row.get("source_id"), row.get("claim"), tuple(row.get("reasons", [])))
            unresolved_unique[key] = row

        return {
            "records": records,
            "candidate_count": len(records),
            "comparisons": comparisons,
            "unresolved": list(unresolved_unique.values()),
            "divergent_count": sum(row["status"] == "divergent" for row in comparisons),
            "comparable_pair_count": sum(
                row["status"] in {"divergent", "aligned_within_tolerance", "indeterminate_bounds"}
                for row in comparisons
            ),
        }

    @staticmethod
    def _format_amount(record):
        amount = record.get("amount")
        if not amount:
            return "amount unavailable"
        value = amount["value"]
        if value >= 1e12:
            value_text = f"{value / 1e12:.4g} trillion"
        elif value >= 1e9:
            value_text = f"{value / 1e9:.4g} billion"
        elif value >= 1e6:
            value_text = f"{value / 1e6:.4g} million"
        else:
            value_text = f"{value:,.4g}"
        currency = amount["currency"]
        prefix = "$" if currency == "dollar_symbol" else f"{currency} "
        bound = "at least " if amount.get("lower_bound") else ""
        return f"{bound}{prefix}{value_text}"

    @classmethod
    def format_report(cls, report):
        """Format comparison findings without asserting which forecast is true."""
        if not isinstance(report, dict):
            report = {"candidate_count": 0, "comparisons": [], "unresolved": []}

        lines = [
            "## Cross-source forecast comparison",
            "",
            "OMNIS compares forecasts only when the metric, forecast year, "
            "geographic scope and currency are sufficiently clear. Publisher "
            "domains must also be distinct.",
            "",
        ]

        comparisons = report.get("comparisons", [])
        divergent = [row for row in comparisons if row.get("status") == "divergent"]
        aligned = [row for row in comparisons if row.get("status") == "aligned_within_tolerance"]
        incomparable = [row for row in comparisons if row.get("status") == "incomparable"]
        indeterminate = [row for row in comparisons if row.get("status") == "indeterminate_bounds"]

        lines.append(f"- Forecast evidence records examined: {report.get('candidate_count', 0)}")
        lines.append(f"- Comparable independent pairs: {len(divergent) + len(aligned) + len(indeterminate)}")
        lines.append(f"- Materially divergent pairs: {len(divergent)}")
        lines.append(f"- Incomparable pairs: {len(incomparable)}")
        lines.append("")

        if divergent:
            lines.extend(["### Materially divergent forecasts", ""])
            for row in divergent:
                left, right = row["left"], row["right"]
                pct = row.get("relative_difference")
                pct_text = f"{pct:.1%}" if pct is not None else "not quantifiable"
                lines.append(
                    f"- **{row['metric'].replace('_', ' ').title()} ({row['year']}, "
                    f"{row['scope']})**: {left['title']} reports "
                    f"{cls._format_amount(left)}; {right['title']} reports "
                    f"{cls._format_amount(right)}. Difference relative to the "
                    f"larger value: {pct_text}."
                )
            lines.append("")
            lines.append(
                "These are differences between published forecasts, not proof "
                "that either forecast is correct or incorrect. OMNIS does not "
                "select a winner based on this comparison alone."
            )
            lines.append("")

        if aligned:
            lines.extend(["### Forecasts within the comparison tolerance", ""])
            for row in aligned:
                left, right = row["left"], row["right"]
                lines.append(
                    f"- {row['metric'].replace('_', ' ').title()} ({row['year']}, "
                    f"{row['scope']}): {left['title']} ({cls._format_amount(left)}) "
                    f"and {right['title']} ({cls._format_amount(right)}) are within "
                    f"the {cls.RELATIVE_DIVERGENCE_THRESHOLD:.0%} screening tolerance."
                )
            lines.append("")
            lines.append(
                "Alignment within this tolerance is not proof of consensus, "
                "independence of underlying data, or forecast accuracy."
            )
            lines.append("")

        if incomparable:
            lines.extend(["### Forecast pairs not directly comparable", ""])
            for row in incomparable[:cls.MAX_DISPLAYED_UNRESOLVED]:
                left, right = row["left"], row["right"]
                reasons = "; ".join(row.get("reasons", []))
                lines.append(
                    f"- {left['title']} vs. {right['title']} "
                    f"({row['metric']}, {row['year']}): {reasons}."
                )
            lines.append("")

        unresolved = report.get("unresolved", [])
        if unresolved:
            lines.append(
                f"- Additional forecast records not assessed: {len(unresolved)} "
                "because one or more comparison fields or independent provenance "
                "could not be established."
            )
            lines.append("")

        if not divergent and not aligned:
            lines.append(
                "Insufficient comparable independent forecast pairs were available "
                "to assess disagreement. This is not evidence that no conflicting "
                "forecasts exist."
            )
            lines.append("")

        lines.append(
            "Comparison method: deterministic field matching with a "
            f"{cls.RELATIVE_DIVERGENCE_THRESHOLD:.0%} relative-difference screening "
            "threshold. This threshold is a triage heuristic, not a statistical "
            "test or an assessment of source reliability."
        )
        lines.append("")
        return lines
