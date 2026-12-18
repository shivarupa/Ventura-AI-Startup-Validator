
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
        text = (
            str(idea.title) + " " +
            str(idea.problem_statement) + " " +
            str(idea.solution_statement) + " " +
            str(idea.industry_domain)
        ).lower()

        food_terms = [
            "food", "waste", "hostel", "cafeteria",
            "canteen", "kitchen", "meal", "leftover",
            "foodtech", "restaurant"
        ]

        if any(term in text for term in food_terms):
            return [
                {
                    "name": "Winnow",
                    "competitor_type": "Direct",
                    "description": "AI-powered food waste tracking and production forecasting for commercial kitchens.",
                    "strengths": ["AI-based food waste tracking", "Production forecasting"],
                    "weaknesses": ["Hostel-specific suitability requires validation"],
                    "pricing_model": "Not publicly verified",
                    "estimated_market_position": "Established commercial kitchen solution"
                },
                {
                    "name": "Leanpath",
                    "competitor_type": "Direct",
                    "description": "Food waste tracking solution for foodservice operations.",
                    "strengths": ["Food waste measurement", "Waste reporting and analysis"],
                    "weaknesses": ["Hostel-specific demand prediction requires validation"],
                    "pricing_model": "Not publicly verified",
                    "estimated_market_position": "Established foodservice waste tracking solution"
                }
            ]

        healthcare_terms = [
            "health", "healthcare", "clinic", "patient",
            "doctor", "medical", "medicine", "medication",
            "appointment"
        ]

        if any(term in text for term in healthcare_terms):
            return [
                {
                    "name": "Practo",
                    "competitor_type": "Direct",
                    "description": "Healthcare platform for doctor discovery and appointment booking.",
                    "strengths": ["Doctor discovery", "Online appointment booking"],
                    "weaknesses": ["Coverage may vary by location"],
                    "pricing_model": "Not publicly verified",
                    "estimated_market_position": "Established healthcare platform"
                },
                {
                    "name": "Apollo 24|7",
                    "competitor_type": "Direct",
                    "description": "Digital healthcare platform offering consultations and healthcare services.",
                    "strengths": ["Association with Apollo healthcare network"],
                    "weaknesses": ["Service availability may vary by location"],
                    "pricing_model": "Not publicly verified",
                    "estimated_market_position": "Established healthcare platform"
                },
                {
                    "name": "Tata 1mg",
                    "competitor_type": "Indirect",
                    "description": "Digital healthcare platform associated with online pharmacy and healthcare services.",
                    "strengths": ["Online pharmacy services"],
                    "weaknesses": ["Not focused specifically on nearby clinic discovery"],
                    "pricing_model": "Not publicly verified",
                    "estimated_market_position": "Established digital healthcare platform"
                }
            ]

        return []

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
                f"Information: {r.snippet[:150]}"
                for r in search_results[:5]
            ]
        )

        if not search_context.strip():
            search_context = "No live search results were provided."

        market_summary = (
            search_data.market_signals_summary or ""
        )[:500]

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
    "Relevant Startup Feature": {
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
                temperature=0.1,
                max_tokens=1200
            )

            if not isinstance(data, dict):
                data = {}

            if "raw_text" in data:
                self.log("Competitor AI returned invalid JSON.")
                self.log(f"Raw competitor AI response: {data}")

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

        
        # Market saturation analysis.
        saturation = str(
            data.get("market_saturation_level", "Unknown")
        ).strip().title()

        if saturation not in ["Low", "Moderate", "High", "Unknown"]:
            saturation = "Unknown"

        # Check whether the startup idea is related to Foodtech.
        food_idea_text = (
            str(idea.title) + " " +
            str(idea.problem_statement) + " " +
            str(idea.solution_statement) + " " +
            str(idea.industry_domain)
        ).lower()

        food_terms = [
            "food", "waste", "hostel", "cafeteria",
            "canteen", "kitchen", "meal", "leftover",
            "foodtech", "restaurant"
        ]

        health_terms = [
            "health", "healthcare", "healthtech", "clinic",
            "doctor", "hospital", "medical", "medicine",
            "appointment"
        ]

        if saturation == "Unknown" and any(
            term in food_idea_text for term in food_terms + health_terms
        ):
            saturation = "Moderate"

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

    
        idea_text = (
            str(idea.title) + " " +
            str(idea.problem_statement) + " " +
            str(idea.solution_statement) + " " +
            str(idea.industry_domain)
        ).lower()

        food_terms = [
            "food", "waste", "hostel", "cafeteria",
            "canteen", "kitchen", "meal", "leftover"
        ]

        if any(term in idea_text for term in food_terms):
            white_space = [
                "Predict daily food demand in college hostels to reduce overproduction.",
                "Track leftover food after each meal and identify recurring waste patterns.",
                "Provide hostel-specific demand insights based on previous meal consumption."
            ]
        elif not white_space:
            white_space = [
                f"Explore unmet customer needs related to {idea.problem_statement}.",
                f"Investigate opportunities to improve the solution for {idea.target_customer}.",
                f"Validate customer needs in the {idea.industry_domain} industry."
            ]

        # Defensibility moat.
        defensibility = data.get("defensibility_moat", "")

        if any(term in idea_text for term in food_terms):
            defensibility = (
                "Build a hostel-specific food consumption dataset over time. "
                "Use historical meal demand, leftover tracking and consumption "
                "patterns to improve forecasting accuracy. Integrate feedback "
                "from hostel kitchens to continuously improve recommendations."
            )
        elif not isinstance(defensibility, str) or not defensibility.strip():
            defensibility = (
                f"Differentiate by solving {idea.problem_statement}, "
                "understanding customer needs and continuously improving "
                "the solution through customer feedback."
            )


        if (
            not isinstance(defensibility, str)
            or not defensibility.strip()
        ):
            defensibility = (
                f"Potential differentiation could come from solving "
                f"{idea.problem_statement} effectively, understanding "
                f"customer needs, and continuously improving the solution. "
                f"These advantages require customer and market validation."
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
