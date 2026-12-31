# chatbot/services.py
import json
import logging
import os

from openai import APIConnectionError, APIStatusError, OpenAI, RateLimitError
from rest_framework.exceptions import PermissionDenied

from .schemas import TOOLS
from .tools import get_employee, search_employees, update_employee

logger = logging.getLogger(__name__)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

# Tool name -> (function, takes_request)
TOOL_MAP = {
    "get_employee": (get_employee, True),
    "search_employees": (search_employees, True),
    "update_employee": (update_employee, True),
}

MAX_ROUNDS = 5


def _dispatch_tool(tool_call, request) -> dict:
    """Execute a single tool call and return a JSON-serializable result dict."""
    try:
        args = json.loads(tool_call.function.arguments)
    except (json.JSONDecodeError, TypeError):
        return {
            "error": "invalid_arguments",
            "message": "The tool arguments were not valid JSON.",
        }

    entry = TOOL_MAP.get(tool_call.function.name)
    if not entry:
        return {
            "error": "unknown_tool",
            "requested": tool_call.function.name,
            "available": list(TOOL_MAP.keys()),
        }

    func, takes_request = entry
    try:
        if takes_request:
            return func(request, **args)
        return func(**args)
    except PermissionDenied as exc:
        return {"error": str(exc.detail)}
    except TypeError as exc:
        # Usually wrong/missing arguments from the model
        logger.warning("Tool %s bad args: %s", tool_call.function.name, exc)
        return {"error": f"Invalid arguments for '{tool_call.function.name}': {exc}"}
    except Exception:
        logger.exception("Tool %s failed", tool_call.function.name)
        return {"error": "Something went wrong while running the tool. Please try again."}


def chat_with_tools(user_message: str, request) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are an HR assistant for an employee management system. "
                "Use the provided tools to look up, search, or update employees. "
                "Never invent employee data. "
                "If a name is ambiguous, ask the user to confirm the employee_code. "
                "If a tool returns an error, tell the user clearly what went wrong "
                "and what they can do next."
            ),
        },
        {"role": "user", "content": user_message},
    ]

    for _ in range(MAX_ROUNDS):
        try:
            response = client.chat.completions.create(
                model=os.getenv("OPENROUTER_MODEL"),
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )
        except APIConnectionError:
            logger.exception("OpenRouter connection error")
            return "The service is temporarily unavailable. Please try again later."
        except RateLimitError:
            logger.warning("OpenRouter rate limit hit")
            return "Too many requests right now. Please try again in a moment."
        except APIStatusError as exc:
            logger.exception("OpenRouter API error status=%s", exc.status_code)
            return "Something went wrong while contacting the assistant service."
        except Exception:
            logger.exception("Unexpected OpenRouter error")
            return "Something went wrong. Please try again."

        msg = response.choices[0].message

        # Final answer — no more tool calls
        if not msg.tool_calls:
            return msg.content or "I don't have a response for that."

        messages.append(msg)

        for tool_call in msg.tool_calls:
            result = _dispatch_tool(tool_call, request)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, default=str),
                }
            )

    return "That request needed too many steps. Please try breaking it into smaller questions."