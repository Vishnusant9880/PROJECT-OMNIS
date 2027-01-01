from datetime import date, datetime, timedelta, timezone
import re


class SourceQualityFilter:
    """Filters research sources for freshness and substantive content."""

    FRESHNESS_KEYWORDS = (
        "latest",
        "current",
        "currently",
        "recent",
        "recently",
        "today",
        "this week",
        "this month",
        "this year",
        "as of today",
        "upcoming",
    )

    PLACEHOLDER_CONTENT = {
        "loading",
        "please wait",
        "just a moment",
        "enable javascript",
        "javascript is required",
        "access denied",
        "page not found",
        "403 forbidden",
        "404 not found",
    }

    def __init__(
        self,
        max_age_days: int = 365,
        min_content_chars: int = 500,
        min_content_words: int = 60,
        min_unique_word_ratio: float = 0.25,
    ):
        if (
            not isinstance(max_age_days, int)
            or isinstance(max_age_days, bool)
            or max_age_days < 1
        ):
            raise ValueError(
                "max_age_days must be a positive integer."
            )

        if (
            not isinstance(min_content_chars, int)
            or isinstance(min_content_chars, bool)
            or min_content_chars < 1
        ):
            raise ValueError(
                "min_content_chars must be a positive integer."
            )

        if (
            not isinstance(min_content_words, int)
            or isinstance(min_content_words, bool)
            or min_content_words < 1
        ):
            raise ValueError(
                "min_content_words must be a positive integer."
            )

        if (
            not isinstance(min_unique_word_ratio, (int, float))
            or isinstance(min_unique_word_ratio, bool)
            or not 0 < min_unique_word_ratio <= 1
        ):
            raise ValueError(
                "min_unique_word_ratio must be greater than 0 and at most 1."
            )

        self.max_age_days = max_age_days
        self.min_content_chars = min_content_chars
        self.min_content_words = min_content_words
        self.min_unique_word_ratio = float(min_unique_word_ratio)

    @staticmethod
    def parse_date(value):
        """Parse an ISO publication date."""

        if not isinstance(value, str) or not value.strip():
            return None

        value = value.strip()

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

            return parsed.date()

        except ValueError:
            try:
                return date.fromisoformat(value)

            except ValueError:
                return None

    @classmethod
    def requires_freshness(cls, query: str) -> bool:
        """Determine whether the user expects current information."""

        if not isinstance(query, str):
            return False

        query = query.casefold()

        return any(
            re.search(
                r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
                query,
            )
            for keyword in cls.FRESHNESS_KEYWORDS
        )

    def _check_content_quality(self, content: str) -> tuple[bool, str]:
        """Check that extracted content is substantive and usable."""

        if not isinstance(content, str):
            return False, "Extracted content is not text."

        cleaned = " ".join(content.split())

        if not cleaned:
            return False, "Extracted content is empty."

        if len(cleaned) < self.min_content_chars:
            return (
                False,
                f"Content is too short ({len(cleaned)} characters; "
                f"minimum {self.min_content_chars}).",
            )

        normalized = cleaned.casefold().strip(" .!:-")

        if normalized in self.PLACEHOLDER_CONTENT:
            return False, "Content contains only a placeholder message."

        words = re.findall(r"\b[\w'-]+\b", normalized)

        if len(words) < self.min_content_words:
            return (
                False,
                f"Content has only {len(words)} words; "
                f"minimum {self.min_content_words}.",
            )

        meaningful_words = [
            word for word in words
            if len(word) >= 3
        ]

        if not meaningful_words:
            return False, "Content contains insufficient meaningful text."

        unique_ratio = (
            len(set(meaningful_words)) / len(meaningful_words)
        )

        if unique_ratio < self.min_unique_word_ratio:
            return (
                False,
                f"Content is repetitive "
                f"(unique-word ratio {unique_ratio:.2f}; "
                f"minimum {self.min_unique_word_ratio:.2f}).",
            )

        return True, "Substantive extracted content."

    def _check_source(
        self,
        source: dict,
        as_of_date: date,
        freshness_required: bool,
    ) -> dict:
        """Evaluate an individual source."""

        if not isinstance(source, dict):
            return {
                "accepted": False,
                "reason": "Invalid source record.",
            }

        url = source.get("url")

        if not isinstance(url, str) or not url.startswith(
            ("http://", "https://")
        ):
            return {
                "accepted": False,
                "reason": "Invalid source URL.",
            }

        if source.get("read_successfully") is not True:
            return {
                "accepted": False,
                "reason": "Webpage was not successfully read.",
            }

        content_ok, content_reason = self._check_content_quality(
            source.get("content", "")
        )

        if not content_ok:
            return {
                "accepted": False,
                "reason": content_reason,
            }

        raw_date = source.get("published_date")
        publication_date = self.parse_date(raw_date)

        if raw_date and publication_date is None:
            return {
                "accepted": False,
                "reason": "Invalid publication date.",
            }

        if publication_date == date(1970, 1, 1):
            return {
                "accepted": False,
                "reason": "Unix epoch placeholder date rejected.",
            }

        if publication_date:

            if publication_date > as_of_date + timedelta(days=1):
                return {
                    "accepted": False,
                    "reason": "Publication date is in the future.",
                }

            age_days = (as_of_date - publication_date).days

        else:
            age_days = None

        if freshness_required:

            if publication_date is None:
                return {
                    "accepted": False,
                    "reason": (
                        "Publication date unknown; cannot establish "
                        "that this source is recent."
                    ),
                }

            if age_days > self.max_age_days:
                return {
                    "accepted": False,
                    "reason": (
                        f"Source is {age_days} days old; maximum "
                        f"allowed age is {self.max_age_days} days."
                    ),
                }

        return {
            "accepted": True,
            "reason": (
                "Recent source with substantive content."
                if freshness_required
                else "Source has substantive extracted content."
            ),
            "age_days": age_days,
            "freshness_status": (
                "verified_recent"
                if freshness_required
                else (
                    "dated"
                    if publication_date
                    else "date_unknown"
                )
            ),
        }

    def filter_sources(
        self,
        sources: list[dict],
        query: str,
        as_of_date: str | None = None,
    ) -> dict:
        """Filter sources based on freshness and content quality."""

        if not isinstance(sources, list):
            raise TypeError("Sources must be a list.")

        if as_of_date is not None:

            parsed_as_of = self.parse_date(as_of_date)

            if parsed_as_of is None:
                raise ValueError("Invalid research reference date.")

        else:
            parsed_as_of = datetime.now(
                timezone.utc
            ).date()

        freshness_required = self.requires_freshness(query)

        eligible_sources = []
        excluded_sources = []

        for source in sources:

            result = self._check_source(
                source,
                parsed_as_of,
                freshness_required,
            )

            if result["accepted"]:

                accepted_source = dict(source)

                accepted_source["quality_status"] = (
                    result["freshness_status"]
                )

                accepted_source["quality_reason"] = result["reason"]
                accepted_source["source_age_days"] = result["age_days"]

                eligible_sources.append(accepted_source)

            else:

                excluded_sources.append({
                    "title": (
                        source.get("title", "")
                        if isinstance(source, dict)
                        else ""
                    ),
                    "url": (
                        source.get("url", "")
                        if isinstance(source, dict)
                        else ""
                    ),
                    "reason": result["reason"],
                })

        return {
            "as_of_date": parsed_as_of.isoformat(),
            "freshness_required": freshness_required,
            "maximum_age_days": self.max_age_days,
            "minimum_content_characters": self.min_content_chars,
            "minimum_content_words": self.min_content_words,
            "minimum_unique_word_ratio": self.min_unique_word_ratio,
            "eligible_count": len(eligible_sources),
            "excluded_count": len(excluded_sources),
            "eligible_sources": eligible_sources,
            "excluded_sources": excluded_sources,
        }