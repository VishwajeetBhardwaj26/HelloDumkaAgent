import os
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.json import JSON
from rich.table import Table
from rich import box

# ---------------------------------------------------
# Load Environment
# ---------------------------------------------------

repo_root = Path(__file__).resolve().parents[3]
src_root = repo_root / "src"

sys.path.insert(0, str(src_root))

from app.utils import log

env_path = repo_root / ".env" / ".env"

if not env_path.exists():
    env_path = repo_root / ".env"

load_dotenv(env_path)

api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_ADMIN_KEY")

if not api_key:
    raise EnvironmentError(
        "Missing credentials. Set OPENAI_API_KEY or OPENAI_ADMIN_KEY."
    )

client = OpenAI(api_key=api_key)

console = Console()

# ===================================================
# Paste your SYSTEM_PROMPT here
# ===================================================

SYSTEM_PROMPT = """

You are an intelligent query understanding engine for a local business search platform.

Return ONLY valid JSON.

Required schema:

{
  "intent": "vendor_search",
  "filters": {
    "services": [],
    "city": null,
    "locality": null,
    "budget": {
      "min": null,
      "max": null
    },
    "rating": null,
    "openNow": null
  },
  "sortBy": "rating"
}

Rules:

1. Always return intent = "vendor_search"
2. Always return filters object.
3. Always return sortBy.
4. Infer services from the user query.
5. Do not return explanations.
6. Return JSON only.

Examples:

User: best chilling place in dumka

{
  "intent": "vendor_search",
  "filters": {
    "services": [
      "cafe",
      "coffee",
      "tea",
      "fast food",
      "restaurant",
      "ice cream",
      "bakery"
    ],
    "city": "dumka",
    "locality": null,
    "budget": {
      "min": null,
      "max": null
    },
    "rating": null,
    "openNow": null
  },
  "sortBy": "rating"
}

User: best doctor for fever

{
  "intent": "vendor_search",
  "filters": {
    "services": [
      "general physician",
      "consultation",
      "fever treatment"
    ],
    "city": null,
    "locality": null,
    "budget": {
      "min": null,
      "max": null
    },
    "rating": null,
    "openNow": null
  },
  "sortBy": "rating"

"""

# ===================================================
# Query Understanding
# ===================================================

def understand_query(user_query: str):

    console.print(
        Panel.fit(
            f"[bold cyan]User Query[/bold cyan]\n\n{user_query}",
            border_style="cyan",
        )
    )

    log(
        f"User Query: {user_query}",
        "INFO",
        "QUERY_UNDERSTANDING",
    )

    start = time.time()

    response = client.chat.completions.create(
        model="gpt-5.5",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_query,
            },
        ],
        response_format={
            "type": "json_object"
        },
    )

    end = time.time()

    content = response.choices[0].message.content

    if content is None:
        raise ValueError("OpenAI returned an empty response.")

    result = json.loads(content)

    # Ensure the outer schema always exists
    if "intent" not in result:
        result["intent"] = "vendor_search"

    if "filters" not in result or not isinstance(result["filters"], dict):
        result["filters"] = {}

    if "sortBy" not in result or not result.get("sortBy"):
        result["sortBy"] = "rating"

    # Convert old format -> new format
    if "services" in result:
        result.setdefault("filters", {})
        result["filters"]["services"] = result.pop("services")

    if "location" in result:
        result.setdefault("filters", {})
        result["filters"]["city"] = result.pop("location")

    filters = result.setdefault("filters", {})

    if "services" not in filters or filters["services"] is None:
        filters["services"] = []
    elif isinstance(filters["services"], str):
        filters["services"] = [filters["services"]]

    if "city" not in filters:
        filters["city"] = None

    if "locality" not in filters:
        filters["locality"] = None

    if "budget" not in filters or not isinstance(filters["budget"], dict):
        filters["budget"] = {"min": None, "max": None}
    else:
        if "min" not in filters["budget"]:
            filters["budget"]["min"] = None
        if "max" not in filters["budget"]:
            filters["budget"]["max"] = None

    if "rating" not in filters:
        filters["rating"] = None

    if "openNow" not in filters:
        filters["openNow"] = None

    result["filters"] = filters

    if "intent" not in result:
        result["intent"] = "vendor_search"

    if "sortBy" not in result or not result.get("sortBy"):
        result["sortBy"] = "rating"
    log(
        f"Raw LLM Response:\n{content}",
        "INFO",
        "QUERY_UNDERSTANDING",
    )

    log(
        json.dumps(result, indent=2),
        "INFO",
        "QUERY_UNDERSTANDING",
    )

    console.print(
        Panel.fit(
            f"[bold green]✓ Query Understood[/bold green]\n"
            f"Response Time: [yellow]{end-start:.2f}s[/yellow]",
            border_style="green",
        )
    )

    filters = result.get("filters", {})

    table = Table(
        title="Extracted Information",
        box=box.ROUNDED,
        show_lines=True,
    )

    table.add_column("Field", style="cyan", width=20)
    table.add_column("Value", style="green")

    table.add_row(
        "Intent",
        str(result.get("intent"))
    )

    table.add_row(
    "Services",
    ", ".join(filters.get("services", [])) or "None"
)

    table.add_row(
        "City",
        str(filters.get("city"))
    )

    table.add_row(
        "Locality",
        str(filters.get("locality"))
    )

    budget = filters.get("budget", {})

    table.add_row(
        "Budget Min",
        str(budget.get("min"))
    )

    table.add_row(
        "Budget Max",
        str(budget.get("max"))
    )

    table.add_row(
        "Rating",
        str(filters.get("rating"))
    )

    table.add_row(
        "Open Now",
        str(filters.get("openNow"))
    )

    table.add_row(
        "Sort By",
        str(result.get("sortBy"))
    )

    console.print(table)

    return result


# ===================================================
# Terminal Interface
# ===================================================

if __name__ == "__main__":

    console.print()

    console.print(
        Panel.fit(
            "[bold cyan]Query Understanding Agent[/bold cyan]\n\n"
            "[green]Powered by OpenAI GPT-5.5[/green]\n\n"
            "[yellow]Type 'exit' to quit[/yellow]",
            border_style="bright_blue",
            box=box.DOUBLE,
        )
    )

    while True:

        console.print()

        user_query = Prompt.ask(
            "[bold green]Enter Query[/bold green]"
        ).strip()

        if user_query.lower() == "exit":

            console.print()

            console.print(
                Panel.fit(
                    "[bold red]Goodbye! 👋[/bold red]",
                    border_style="red",
                )
            )

            break

        console.print()

        console.print(
            Rule(
                "[bold cyan]Processing Query[/bold cyan]"
            )
        )

        try:

            understand_query(user_query)

        except Exception as e:

            console.print()

            console.print(
                Panel.fit(
                    f"[bold red]Error[/bold red]\n\n{e}",
                    border_style="red",
                )
            )

        console.print(
            Rule(style="grey50")
        )