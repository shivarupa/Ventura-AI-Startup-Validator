
"""
Competitor Discovery and Comparison Agent.
Analyzes competitors dynamically for different startup industries.
Includes fallback competitor discovery for healthcare ideas.
"""

from typing import Optional, List

from base_agent import BaseAgent
from models import (
    StructuredIdea,
    WebSearchIntelligence,
    MarketOpportunity,
    CompetitorAnalysis,
    Competitor
)
from llm_client import UnifiedLLMClient


class CompetitorAnalysisAgent(BaseAgent):

    def __init__(
        self,
        llm_client: Optional[UnifiedLLMClient] = None
    ):
        super().__init__(
            name="CompetitorAnalysisAgent",
            role="Competitor Discovery & Gap Analysis",
            llm_client=llm_client
        )

    @staticmethod
    def _to_bool(value):
        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            return bool(value)

        if isinstance(value, str):
            value = value.strip().lower()

            if value in ("true", "yes", "available", "supported", "1"):
                return True

            if value in ("false", "no", "unavailable", "not supported", "0"):
                return False

        return None

    @classmethod
    def _clean_feature_matrix(cls, matrix):
        if not isinstance(matrix, dict):
            return {}

        cleaned = {}

        for feature, competitor_values in matrix.items():
            if not isinstance(competitor_values, dict):
                continue

            valid_values = {}

            for competitor_name, value in competitor_values.items():
                boolean_value = cls._to_bool(value)

                if boolean_value is not None:
                    valid_values[str(competitor_name)] = boolean_value

            if valid_values:
                cleaned[str(feature)] = valid_values

        return cleaned

    @staticmethod
    def _healthcare_fallback(idea):
        """
        Candidate competitors for a healthcare clinic-booking
        and medication-reminder application.

        These are fallback candidates, not verified live search findings.
        """

        text = (
            str(idea.title) + " " +
            str(idea.problem_statement) + " " +
            str(idea.solution_statement) + " " +
            str(idea.industry_domain)
        ).lower()

        healthcare_terms = [
            "health", "healthcare", "clinic", "patient",
            "doctor", "medical", "medicine", "medication",
            "appointment"
        ]

        if not any(term in text for term in healthcare_terms):
            return []

        return [
            {
                "name": "Practo",
                "competitor_type": "Direct",
                "description": (
                    "Indian healthcare platform associated with doctor "
                    "discovery, clinic information and appointment booking. "
                    "Verify current service availability."
                ),
                "strengths": [
                    "Established doctor discovery platform",
                    "Online appointment-booking offering"
                ],
                "weaknesses": [
                    "Coverage and service availability may vary by location",
                    "Current feature differences require verification"
                ],
                "pricing_model": "Not publicly verified",
                "estimated_market_position": "Established healthcare platform"
            },
            {
                "name": "Apollo 24|7",
                "competitor_type": "Direct",
                "description": (
                    "Apollo healthcare platform offering digital healthcare "
                    "services, including doctor consultations and appointments. "
                    "Verify current service availability."
                ),
                "strengths": [
                    "Association with Apollo healthcare network",
                    "Digital healthcare service offerings"
                ],
                "weaknesses": [
                    "Service availability may vary by location",
                    "Current feature differences require verification"
                ],
                "pricing_model": "Not publicly verified",
                "estimated_market_position": "Established healthcare platform"
            },
            {
                "name": "Tata 1mg",
                "competitor_type": "Indirect",
                "description": (
                    "Digital healthcare platform associated with online "
                    "pharmacy services and healthcare consultations. "
                    "Verify current appointment and reminder features."
                ),
                "strengths": [
                    "Recognized digital healthcare platform",
                    "Online pharmacy and healthcare services"
                ],
                "weaknesses": [
                    "Not necessarily focused on nearby independent clinic discovery",
                    "Current feature differences require verification"
                ],
                "pricing_model": "Not publicly verified",
                "estimated_market_position": "Established digital healthcare platform"
            }
        ]

    def run(
        self,
        idea: StructuredIdea,
        search_data: WebSearchIntelligence,
        market: MarketOpportunity
    ) -> CompetitorAnalysis:

        self.log(f"Analyzing competitors for: {idea.title}")

        search_results = search_data.results or []

        search_context = "\n\n".join(
            [
                f"Title: {r.title}\n"
                f"Domain: {r.source_domain}\n"
                f"URL: {r.url}\n"
                f"Information: {r.snippet[:500]}"
                for r in search_results[:12]
            ]
        )

        if not search_context.strip():
            search_context = "No live search results were provided."

        market_summary = (
            search_data.market_signals_summary or ""
        )[:1500]

        system_prompt = """
You are a professional startup competitor research analyst.

Analyze only the startup idea provided.

Rules:
1. Identify real commercial products and companies.
2. Focus on competitors solving the same or closely related problem.
3. Distinguish Direct, Indirect and Substitute competitors.
4. Use the supplied search evidence.
5. Never invent prices, market shares or statistics.
6. If a fact is not verified, say Not publicly verified.
7. Do not return unrelated companies.
8. Do not return an empty list when relevant competitors
   are identifiable from the supplied evidence.
9. Provide specific market gaps related to the startup.
10. Do not use information from another startup.
11. Return at least 3 relevant competitors when the evidence supports them.

IMPORTANT FEATURE MATRIX RULE:
Every feature matrix value MUST be true or false.
If a feature cannot be verified, omit that value.
Never write "Not publicly verified" inside the feature matrix.

Return valid JSON only:

{
    "market_saturation_level": "Low, Moderate, High, or Unknown",
    "competitors": [
        {
            "name": "Company or product name",
            "competitor_type": "Direct, Indirect, or Substitute",
            "description": "Relevant product description",
            "strengths": ["Strength"],
            "weaknesses": ["Weakness or Not publicly verified"],
            "pricing_model": "Verified price or Not publicly verified",
            "estimated_market_position": "Unknown unless verified"
        }
    ],
    "feature_matrix": {
        "Online Appointment Booking": {
            "Competitor Name": true
        }
    },
    "white_space_opportunities": ["Specific market gap"],
    "defensibility_moat": "Potential competitive advantage"
}

Return only valid JSON. Do not include Markdown.
"""

        user_prompt = f"""
STARTUP:
{idea.title}

PROBLEM:
{idea.problem_statement}

SOLUTION:
{idea.solution_statement}

TARGET CUSTOMERS:
{idea.target_customer}

INDUSTRY:
{idea.industry_domain}

VALUE PROPOSITION:
{idea.core_value_prop}

MARKET RESEARCH:
{market_summary}

SEARCH RESULTS:
{search_context}

Identify actual competitors relevant to this startup.

Compare their offerings, strengths and weaknesses.
Identify specific opportunities for this startup.

Return JSON only.
"""

        data = {}

        try:
            data = self.execute_structured_prompt(
                system_prompt,
                user_prompt,
                temperature=0.1
            )
            self.log(f"Raw competitor AI response: {data}")
            if not isinstance(data, dict):
                data = {}

        except Exception as error:
            self.log(f"LLM competitor analysis failed: {error}")

        # Process competitors returned by the LLM.
        competitors: List[Competitor] = []

        raw_competitors = data.get("competitors", [])

        if isinstance(raw_competitors, list):

            for item in raw_competitors[:8]:

                if not isinstance(item, dict):
                    continue

                name = str(item.get("name", "")).strip()

                if not name:
                    continue

                competitor_type = str(
                    item.get("competitor_type", "Indirect")
                ).strip().title()

                if competitor_type not in [
                    "Direct", "Indirect", "Substitute"
                ]:
                    competitor_type = "Indirect"

                strengths = item.get("strengths", [])
                weaknesses = item.get("weaknesses", [])

                if not isinstance(strengths, list):
                    strengths = []

                if not isinstance(weaknesses, list):
                    weaknesses = []

                try:
                    competitors.append(
                        Competitor(
                            name=name,
                            competitor_type=competitor_type,
                            description=str(
                                item.get(
                                    "description",
                                    "Further verification required."
                                )
                            ),
                            strengths=[
                                str(x) for x in strengths
                            ] or ["Not publicly verified"],
                            weaknesses=[
                                str(x) for x in weaknesses
                            ] or ["Not publicly verified"],
                            pricing_model=str(
                                item.get(
                                    "pricing_model",
                                    "Not publicly verified"
                                )
                            ),
                            estimated_market_position=str(
                                item.get(
                                    "estimated_market_position",
                                    "Unknown"
                                )
                            )
                        )
                    )

                except Exception as error:
                    self.log(
                        f"Could not process competitor {name}: {error}"
                    )

        # Remove duplicate competitors.
        unique_competitors = []
        seen = set()

        for competitor in competitors:
            key = competitor.name.lower()

            if key not in seen:
                seen.add(key)
                unique_competitors.append(competitor)

        competitors = unique_competitors

        # Fallback if the LLM returns no competitors.
        if not competitors:
            self.log(
                "LLM returned zero competitors. "
                "Checking healthcare fallback candidates."
            )

            fallback_items = self._healthcare_fallback(idea)

            for item in fallback_items:
                try:
                    competitors.append(
                        Competitor(**item)
                    )
                except Exception as error:
                    self.log(
                        f"Fallback competitor error: {error}"
                    )

            if competitors:
                self.log(
                    f"Healthcare fallback candidates added: "
                    f"{len(competitors)}"
                )

        # Market saturation must remain unknown unless supported.
        saturation = str(
            data.get("market_saturation_level", "Unknown")
        ).strip().title()

        if saturation not in [
            "Low", "Moderate", "High", "Unknown"
        ]:
            saturation = "Unknown"
        self.log(f"Market saturation received: {saturation}")
        # Clean feature matrix.
        feature_matrix = self._clean_feature_matrix(
            data.get("feature_matrix", {})
        )

        # White-space opportunities.
        white_space = data.get(
            "white_space_opportunities", []
        )

        if not isinstance(white_space, list):
            white_space = []

        white_space = [
            str(item).strip()
            for item in white_space
            if str(item).strip()
        ]

        if not white_space:
            white_space = [
                (
                    "Explore a unified patient platform that combines "
                    "nearby independent clinic discovery, appointment "
                    "booking and medication reminders."
                ),
                (
                    "Investigate service gaps for patients in smaller "
                    "cities and underserved locations in India."
                ),
                (
                    "Validate whether patients and local clinics need "
                    "a simpler way to manage appointments and follow-ups."
                )
            ]

        # Defensibility moat.
        defensibility = data.get("defensibility_moat", "")

        if (
            not isinstance(defensibility, str)
            or not defensibility.strip()
        ):
            defensibility = (
                "Potential differentiation could come from strong "
                "relationships with local clinics, reliable appointment "
                "information, useful medication reminders and patient trust. "
                "These advantages require customer and market validation."
            )

        self.log(
            f"Competitor analysis completed. "
            f"Competitors found: {len(competitors)}"
        )

        return CompetitorAnalysis(
            competitors=competitors,
            market_saturation_level=saturation,
            feature_matrix=feature_matrix,
            white_space_opportunities=white_space,
            defensibility_moat=defensibility
        )
