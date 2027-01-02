import json
import re
from datetime import datetime


class ResearchPlanner:
    """Uses the local reasoning model to decompose research objectives."""

    def __init__(self, provider, max_subquestions=4):
        if not isinstance(max_subquestions, int) or max_subquestions < 1:
            raise ValueError("max_subquestions must be a positive integer.")

        self.provider = provider
        self.max_subquestions = max_subquestions

    @staticmethod
    def _clean_query(value):
        if not isinstance(value, str):
            return None

        value = re.sub(r"\s+", " ", value).strip()

        if len(value) < 5 or len(value) > 400:
            return None

        return value

    @staticmethod
    def _extract_json(response):
        if not isinstance(response, str):
            return None

        text = response.strip()

        # Remove optional Markdown code fences.
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

        start = text.find("{")
        end = text.rfind("}")

        if start < 0 or end <= start:
            return None

        try:
            result = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None

        return result if isinstance(result, dict) else None

    @staticmethod
    def _fallback(question, reason):
        return {
            "goal": question,
            "subquestions": [],
            "queries": [question],
            "synthesis_guidance": (
                "Answer the original research objective using "
                "verified evidence. Identify uncertainty."
            ),
            "planning_status": "fallback",
            "planning_reason": reason,
        }

    def plan(self, question):
        """Generate and validate a multi-query research plan."""

        question = self._clean_query(question)

        if question is None:
            raise ValueError("Research question must be 5-400 characters.")

        current_date = datetime.now().strftime("%Y-%m-%d")

        system_prompt = """
You are the research planning component of OMNIS.

Your task is to decompose a user's research objective into focused,
independent internet research queries.

Do not answer the user's question.
Do not invent facts, statistics, sources or URLs.
Only produce a research plan.

For broad or complex objectives, identify the most important
research dimensions, such as:
- Background and definitions
- Historical data and current state
- Market or technical developments
- Quantitative evidence
- Forecasts and projections
- Risks, limitations and conflicting views

For narrow questions, do not create unnecessary subquestions.

Return ONLY valid JSON using this exact structure:

{
  "research_goal": "The main objective",
  "subquestions": [
    {
      "topic": "Research dimension",
      "query": "A focused search-engine-ready query",
      "purpose": "Why this information is needed"
    }
  ],
  "synthesis_guidance": "How the findings should be combined"
}

Rules:
1. Create at most four subquestions.
2. Make every query independently understandable.
3. Avoid duplicate or nearly identical queries.
4. Preserve the user's requested timeframe.
5. Do not turn forecasts into established facts.
6. Prefer queries that can retrieve factual evidence.
7. Use the supplied current date when relevant.
8. Do not add answers or explanatory text outside JSON.
"""

        user_prompt = (
            f"Current date: {current_date}\n\n"
            f"Research objective:\n{question}"
        )

        try:
            response = self.provider.chat([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
        except Exception as error:
            print(f"[OMNIS] Research planning failed: {error}")
            print("[OMNIS] Falling back to the original research query.")
            return self._fallback(question, "model_error")

        parsed = self._extract_json(response)

        if parsed is None:
            print("[OMNIS] Planner returned invalid JSON.")
            print("[OMNIS] Falling back to the original research query.")
            return self._fallback(question, "invalid_model_output")

        goal = parsed.get("research_goal")
        if not isinstance(goal, str) or not goal.strip():
            goal = question
        else:
            goal = goal.strip()[:500]

        raw_subquestions = parsed.get("subquestions", [])

        if not isinstance(raw_subquestions, list):
            raw_subquestions = []

        subquestions = []
        queries = [question]
        seen = {question.casefold()}

        for item in raw_subquestions:
            if len(subquestions) >= self.max_subquestions:
                break

            if isinstance(item, str):
                item = {"query": item}

            if not isinstance(item, dict):
                continue

            query = self._clean_query(item.get("query"))

            if query is None:
                continue

            normalized = query.casefold()

            if normalized in seen:
                continue

            seen.add(normalized)

            topic = item.get("topic", "")
            purpose = item.get("purpose", "")

            if not isinstance(topic, str):
                topic = ""

            if not isinstance(purpose, str):
                purpose = ""

            subquestions.append({
                "topic": topic.strip()[:200],
                "query": query,
                "purpose": purpose.strip()[:400],
            })

            queries.append(query)

        if not subquestions:
            print(
                "[OMNIS] Planner generated no valid subquestions. "
                "Using the original query."
            )
            return self._fallback(question, "no_valid_subquestions")

        guidance = parsed.get("synthesis_guidance", "")

        if not isinstance(guidance, str):
            guidance = ""

        return {
            "goal": goal,
            "subquestions": subquestions,
            "queries": queries,
            "synthesis_guidance": guidance.strip()[:1000],
            "planning_status": "planned",
            "planning_reason": None,
        }
