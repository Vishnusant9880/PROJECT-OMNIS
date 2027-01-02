class ResearchCoverage:
    """Tracks evidence coverage across an executed research plan."""

    @staticmethod
    def _normalise(value):
        if not isinstance(value, str):
            return ""
        return " ".join(value.casefold().split())

    def __init__(self, plan):
        self.goal = plan.get("goal", "")
        self.synthesis_guidance = plan.get("synthesis_guidance", "")

        queries = plan.get("queries", [])
        subquestions = plan.get("subquestions", [])

        if not isinstance(queries, list):
            queries = []

        if not isinstance(subquestions, list):
            subquestions = []

        subquestion_map = {}

        for item in subquestions:
            if isinstance(item, dict):
                query = self._normalise(item.get("query"))
                if query:
                    subquestion_map[query] = item

        if not queries and isinstance(self.goal, str) and self.goal.strip():
            queries = [self.goal.strip()]

        self.entries = []
        self.query_to_id = {}
        self.records = {}
        self.url_to_query_ids = {}

        for index, query in enumerate(queries):
            if not isinstance(query, str) or not query.strip():
                continue

            query = query.strip()
            normalized = self._normalise(query)

            if normalized in self.query_to_id:
                continue

            qid = f"R{len(self.entries) + 1}"
            subquestion = subquestion_map.get(normalized, {})

            is_primary = not bool(subquestion)

            topic = subquestion.get(
                "topic",
                "Overall research objective" if is_primary
                else "Research subtopic"
            )

            purpose = subquestion.get("purpose", "")

            entry = {
                "id": qid,
                "topic": str(topic),
                "query": query,
                "purpose": str(purpose),
                "is_primary": is_primary,
                "is_adaptive": False,
            }

            self.entries.append(entry)
            self.query_to_id[normalized] = qid

            self.records[qid] = {
                "success": False,
                "error": None,
                "source_urls": set(),
                "readable_urls": set(),
            }

    def record_result(self, query, result):
        """Associate returned URLs and read status with their query."""

        normalized_query = self._normalise(query)

        if not normalized_query:
            return

        qid = self.query_to_id.get(normalized_query)

        # Preserve research that Qwen requests outside the original plan.
        if qid is None:
            qid = f"R{len(self.entries) + 1}"

            self.entries.append({
                "id": qid,
                "topic": "Additional adaptive research",
                "query": str(query).strip(),
                "purpose": (
                    "Additional query requested by Qwen during "
                    "autonomous research."
                ),
                "is_primary": False,
                "is_adaptive": True,
            })

            self.query_to_id[normalized_query] = qid

            self.records[qid] = {
                "success": False,
                "error": None,
                "source_urls": set(),
                "readable_urls": set(),
            }

        record = self.records[qid]

        if not isinstance(result, dict) or result.get("success") is not True:
            record["success"] = False

            if isinstance(result, dict):
                record["error"] = result.get(
                    "error",
                    "Research execution failed."
                )

            return

        record["success"] = True

        inner = result.get("result", {})

        if not isinstance(inner, dict):
            return

        sources = inner.get("sources", [])

        if not isinstance(sources, list):
            return

        for source in sources:
            if not isinstance(source, dict):
                continue

            url = source.get("url")

            if not isinstance(url, str):
                continue

            if not url.startswith(("http://", "https://")):
                continue

            record["source_urls"].add(url)

            self.url_to_query_ids.setdefault(url, set()).add(qid)

            if source.get("read_successfully") is True:
                record["readable_urls"].add(url)

    def build_report(
        self,
        source_registry,
        quotation_report=None,
        semantic_report=None,
    ):
        """Calculate conservative topic-level evidence coverage."""
        from urllib.parse import urlparse

        eligible_ids = {entry["id"]: set() for entry in self.entries}
        domain_sets = {entry["id"]: set() for entry in self.entries}

        for source_id, source in source_registry.items():
            if not isinstance(source, dict):
                continue
            url = source.get("url")
            if not isinstance(url, str):
                continue

            host = urlparse(url).hostname
            if host:
                host = host.casefold().rstrip(".")
                if host.startswith("www."):
                    host = host[4:]
            else:
                host = None

            for qid in self.url_to_query_ids.get(url, set()):
                eligible_ids[qid].add(source_id)
                if host:
                    domain_sets[qid].add(host)

        extracted_claims = {entry["id"]: set() for entry in self.entries}
        quotation_verified_claims = {
            entry["id"]: set() for entry in self.entries
        }
        supported_claims = {entry["id"]: set() for entry in self.entries}

        if isinstance(quotation_report, dict):
            quote_results = quotation_report.get("results", [])
        else:
            quote_results = []
        if not isinstance(quote_results, list):
            quote_results = []

        if isinstance(semantic_report, dict):
            semantic_results = semantic_report.get("results", [])
        else:
            semantic_results = []
        if not isinstance(semantic_results, list):
            semantic_results = []

        for index, quote_result in enumerate(quote_results):
            if not isinstance(quote_result, dict):
                continue

            valid_items = quote_result.get("valid_evidence", [])
            rejected_items = quote_result.get("rejected_evidence", [])
            if not isinstance(valid_items, list):
                valid_items = []
            if not isinstance(rejected_items, list):
                rejected_items = []

            all_claim_source_ids = {
                item.get("source_id")
                for item in valid_items + rejected_items
                if isinstance(item, dict)
                and isinstance(item.get("source_id"), str)
            }
            verified_source_ids = {
                item.get("source_id")
                for item in valid_items
                if isinstance(item, dict)
                and isinstance(item.get("source_id"), str)
                and item.get("source_id") in source_registry
            } if quote_result.get("verified") is True else set()

            for source_id in all_claim_source_ids:
                source = source_registry.get(source_id, {})
                if not isinstance(source, dict):
                    continue
                url = source.get("url")
                for qid in self.url_to_query_ids.get(url, set()):
                    extracted_claims[qid].add(index)

            for source_id in verified_source_ids:
                source = source_registry.get(source_id, {})
                if not isinstance(source, dict):
                    continue
                url = source.get("url")
                for qid in self.url_to_query_ids.get(url, set()):
                    quotation_verified_claims[qid].add(index)

            semantic_result = (
                semantic_results[index] if index < len(semantic_results) else {}
            )
            if not isinstance(semantic_result, dict):
                continue
            if semantic_result.get("verdict") != "supported":
                continue

            # Fail closed: semantic support must name its evidence sources,
            # and those sources must have quote-verified evidence for this claim.
            stated_ids = semantic_result.get("evidence_source_ids")
            if not isinstance(stated_ids, list) or not stated_ids:
                continue
            stated_ids = {
                source_id for source_id in stated_ids
                if isinstance(source_id, str)
            }
            attributed_ids = stated_ids.intersection(verified_source_ids)

            for source_id in attributed_ids:
                source = source_registry.get(source_id, {})
                if not isinstance(source, dict):
                    continue
                url = source.get("url")
                for qid in self.url_to_query_ids.get(url, set()):
                    supported_claims[qid].add(index)

        report = []
        for entry in self.entries:
            qid = entry["id"]
            record = self.records[qid]
            retrieved = len(record["source_urls"])
            readable = len(record["readable_urls"])
            eligible = len(eligible_ids[qid])
            extracted = len(extracted_claims[qid])
            quote_verified = len(quotation_verified_claims[qid])
            supported = len(supported_claims[qid])
            distinct_domains = len(domain_sets[qid])

            if not record["success"]:
                status = "Search failed"
            elif retrieved == 0:
                status = "No sources retrieved"
            elif readable == 0:
                status = "No readable webpages"
            elif eligible == 0:
                status = "No eligible sources"
            elif supported > 0:
                status = "Verified evidence found"
            elif extracted > 0:
                status = "No semantically supported claims"
            else:
                status = "No verified claims extracted"

            threshold_met = distinct_domains >= 2 and supported >= 1
            if threshold_met:
                coverage_assessment = "Adequate"
            elif supported > 0:
                coverage_assessment = "Partial"
            else:
                coverage_assessment = "Insufficient"

            report.append({
                **entry,
                "search_success": record["success"],
                "retrieved_sources": retrieved,
                "readable_sources": readable,
                "eligible_sources": eligible,
                "distinct_source_domains": distinct_domains,
                "claims_extracted": extracted,
                "claims_with_verified_quotes": quote_verified,
                "supported_claims": supported,
                "coverage_threshold_met": threshold_met,
                "coverage_assessment": coverage_assessment,
                "status": status,
                "error": record["error"],
            })

        planned = [item for item in report if not item.get("is_adaptive", False)]
        adequate_count = sum(
            1 for item in planned if item["coverage_threshold_met"]
        )
        if not planned or adequate_count == 0:
            overall_assessment = "Insufficient"
        elif adequate_count == len(planned):
            overall_assessment = "Adequate"
        else:
            overall_assessment = "Partial"

        self.last_overall_assessment = overall_assessment
        self.last_planned_topic_count = len(planned)
        self.last_adequate_topic_count = adequate_count
        return report

    @staticmethod
    @staticmethod
    def format_report(report):
        """Format evidence coverage and explicitly limit its interpretation."""
        if not report:
            return ""

        planned = [item for item in report if not item.get("is_adaptive", False)]
        adequate = sum(
            1 for item in planned if item.get("coverage_threshold_met") is True
        )
        if not planned or adequate == 0:
            overall = "INSUFFICIENT"
        elif adequate == len(planned):
            overall = "ADEQUATE"
        else:
            overall = "PARTIAL"

        lines = [
            "",
            "---",
            "",
            "## Research coverage",
            "",
            f"**Overall evidence coverage: {overall}** "
            f"({adequate}/{len(planned)} planned topics met the coverage threshold.)",
            "",
            "Threshold per topic: at least two distinct source hostnames and "
            "at least one semantically supported claim explicitly attributed "
            "to quote-verified evidence.",
            "",
            "| Research topic | Retrieved | Readable | Eligible | Domains | Supported claims | Coverage |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]

        gaps = []
        for item in report:
            topic = str(item.get("topic", "Untitled topic")).replace("|", "\\|")
            assessment = item.get("coverage_assessment", "Insufficient")
            lines.append(
                f"| {topic} "
                f"| {item.get('retrieved_sources', 0)} "
                f"| {item.get('readable_sources', 0)} "
                f"| {item.get('eligible_sources', 0)} "
                f"| {item.get('distinct_source_domains', 0)} "
                f"| {item.get('supported_claims', 0)} "
                f"| {assessment} |"
            )
            if not item.get("is_adaptive", False) and assessment != "Adequate":
                gaps.append(item)

        if gaps:
            lines.extend([
                "",
                "### Evidence gaps",
                "",
                "These planned topics did not meet the coverage threshold:",
                "",
            ])
            for item in gaps:
                lines.append(
                    f"- **{item.get('topic', 'Untitled topic')}**: "
                    f"{item.get('coverage_assessment', 'Insufficient')} "
                    f"({item.get('status', 'No status')}; "
                    f"{item.get('supported_claims', 0)} supported claims, "
                    f"{item.get('distinct_source_domains', 0)} distinct domains)."
                )
        else:
            lines.extend([
                "",
                "All planned topics met the defined coverage threshold. "
                "This is not proof that the research is exhaustive.",
            ])

        lines.extend([
            "",
            "### Interpretation limits",
            "",
            "Distinct hostnames are only a surface-level diversity signal. "
            "They do not establish independent ownership, editorial independence, "
            "representativeness, factual correctness, or consensus. This coverage "
            "report does not determine whether sources agree; see the separate "
            "cross-source conflict analysis for detected comparable forecast differences.",
            "",
            "A source returned by multiple queries may contribute to more than one topic. "
            "Counts are topic-associated, not additive unique-source totals.",
        ])
        return "\n".join(lines)
