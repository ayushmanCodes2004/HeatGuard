import sys
from typing import Mapping

from groq import APIConnectionError, APIStatusError

from app.core.config import Settings, get_settings
from app.core.errors import SearchError
from app.core.profiles import WorkerProfile
from app.llm.groq import create_chat_model
from app.llm.prompts import build_system_prompt
from app.schemas.search import SearchPlan, validate_search_filters


def plan_search(
    query: str,
    coordinates: Mapping[str, float],
    profile: WorkerProfile,
    settings: Settings | None = None,
) -> dict[str, object]:
    settings = settings or get_settings()
    model = create_chat_model(settings)
    try:
        structured_model = model.with_structured_output(
            SearchPlan,
            method="function_calling",
            include_raw=True,
        )
        result = structured_model.invoke(
            [
                ("system", build_system_prompt(profile, settings)),
                (
                    "human",
                    "Search center coordinates (latitude, longitude): "
                    f'{coordinates["latitude"]}, {coordinates["longitude"]}\n'
                    f"Search request: {query}",
                ),
            ]
        )
    except APIStatusError as error:
        print(f"Groq request failed: {error}", file=sys.stderr)
        if error.status_code == 403 and "1010" in str(error.body):
            raise SearchError(
                "Groq denied this request (HTTP 403, code 1010). Confirm the Groq key is active and restart the app. If it is, try without a VPN or proxy or from another network; if the error continues, contact Groq support.",
                502,
            ) from error
        if error.status_code == 401:
            raise SearchError(
                "Groq rejected the API key (HTTP 401). Check that GROQ_API_KEY in Map/.env is valid, then restart the app.",
                502,
            ) from error
        raise SearchError(
            f"Groq could not interpret the search ({error}). Check the Groq API configuration and try again.",
            502,
        ) from error
    except APIConnectionError as error:
        print(f"Groq connection failed: {error}", file=sys.stderr)
        raise SearchError(
            "Could not connect to Groq. Check the internet connection and try again.",
            502,
        ) from error

    if not isinstance(result, dict):
        raise SearchError("Groq did not return valid search filters.")
    parsed = result.get("parsed")
    if parsed is None:
        parse_error = result.get("parsing_error")
        raise SearchError("Groq did not return valid search filters.") from parse_error
    return validate_search_filters(parsed, settings)
