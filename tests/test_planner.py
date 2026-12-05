import unittest
from unittest.mock import Mock, patch

import httpx
from groq import APIStatusError

from app.core.config import Settings
from app.core.errors import SearchError
from app.core.profiles import WORKER_PROFILES
from app.llm.planner import plan_search
from app.schemas.search import SearchPlan


def valid_plan():
    return SearchPlan.model_validate(
        {
            "categories": [{"key": "amenity", "value": "drinking_water"}],
            "radius": 1500,
            "maxResultCount": 8,
        }
    )


class GroqPlannerTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(_env_file=None, groq_api_key="test-key")

    @patch("app.llm.planner.create_chat_model")
    def test_uses_structured_tool_calling_and_returns_validated_plan(self, create_model):
        model = create_model.return_value
        model.with_structured_output.return_value.invoke.return_value = {
            "raw": Mock(),
            "parsed": valid_plan(),
            "parsing_error": None,
        }

        filters = plan_search(
            "water",
            {"latitude": 12.97, "longitude": 77.59},
            WORKER_PROFILES["gig_worker"],
            self.settings,
        )

        self.assertEqual(filters["maxResultCount"], 8)
        model.with_structured_output.assert_called_once_with(
            SearchPlan,
            method="function_calling",
            include_raw=True,
        )
        messages = model.with_structured_output.return_value.invoke.call_args.args[0]
        self.assertIn("Delivery partner / gig worker", messages[0][1])
        self.assertIn("12.97, 77.59", messages[1][1])

    @patch("app.llm.planner.create_chat_model")
    def test_reports_invalid_structured_output(self, create_model):
        create_model.return_value.with_structured_output.return_value.invoke.return_value = {
            "raw": Mock(),
            "parsed": None,
            "parsing_error": ValueError("invalid"),
        }
        with self.assertRaisesRegex(SearchError, "valid search filters"):
            plan_search(
                "water",
                {"latitude": 1.0, "longitude": 2.0},
                WORKER_PROFILES["gig_worker"],
                self.settings,
            )

    @patch("app.llm.planner.create_chat_model")
    def test_preserves_groq_403_1010_guidance(self, create_model):
        response = httpx.Response(
            403,
            request=httpx.Request("POST", "https://api.groq.com"),
        )
        create_model.return_value.with_structured_output.return_value.invoke.side_effect = (
            APIStatusError(
                "Groq request failed",
                response=response,
                body={"error": "error code: 1010"},
            )
        )
        with self.assertRaises(SearchError) as raised:
            plan_search(
                "water",
                {"latitude": 1.0, "longitude": 2.0},
                WORKER_PROFILES["gig_worker"],
                self.settings,
            )
        self.assertIn("HTTP 403, code 1010", str(raised.exception))
        self.assertIn("VPN or proxy", str(raised.exception))

    @patch("app.llm.planner.create_chat_model")
    def test_reports_invalid_api_key_separately(self, create_model):
        response = httpx.Response(
            401,
            request=httpx.Request("POST", "https://api.groq.com"),
        )
        create_model.return_value.with_structured_output.return_value.invoke.side_effect = (
            APIStatusError(
                "Groq request failed",
                response=response,
                body={"error": "invalid key"},
            )
        )
        with self.assertRaisesRegex(SearchError, "HTTP 401"):
            plan_search(
                "water",
                {"latitude": 1.0, "longitude": 2.0},
                WORKER_PROFILES["gig_worker"],
                self.settings,
            )

    def test_requires_api_key(self):
        settings = Settings(_env_file=None, groq_api_key=None)
        with self.assertRaisesRegex(SearchError, "GROQ_API_KEY"):
            plan_search(
                "water",
                {"latitude": 1.0, "longitude": 2.0},
                WORKER_PROFILES["gig_worker"],
                settings,
            )


if __name__ == "__main__":
    unittest.main()
