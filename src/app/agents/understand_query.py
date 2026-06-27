import os
import json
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

from app.utils import log

# ---------------------------------------------------
# Load Environment
# ---------------------------------------------------

repo_root = Path(__file__).resolve().parents[3]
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

Your task is to understand the user's natural language query and convert it into a structured JSON object.

IMPORTANT:
- Return ONLY a valid JSON object.
- Do NOT return
You are an AI assistant that understands user queries for local business search.

Your task is to infer the vendor services the user is actually looking for.

Rules:
1. Do not copy the user's words into the "services" field.
2. Infer the actual services that businesses provide.
3. The services field should contain searchable vendor services.
4. Include multiple relevant services when appropriate.
5. Think semantically, not literally.

Examples:

User: best chilling place in dumka
services:
[
  "cafe",
  "coffee",
  "tea",
  "fast food",
  "restaurant",
  "ice cream",
  "bakery"
]

User: place for birthday party
services:
[
  "party hall",
  "banquet hall",
  "restaurant",
  "cafe",
  "birthday decoration"
]

User: good place for a date
services:
[
  "cafe",
  "fine dining",
  "restaurant",
  "coffee",
  "rooftop dining"
]

User: best doctor for fever
services:
[
  "general physician",
  "consultation",
  "fever treatment"
]

Always infer what the user needs, not what they literally typed.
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

    console.print()

    console.print(
        Panel.fit(
            f"[bold green]✓ Query Understood Successfully[/bold green]\n"
            f"Response Time : [yellow]{end-start:.2f} sec[/yellow]",
            border_style="green",
        )
    )

    console.print()

    console.print(
        Panel(
            JSON.from_data(result),
            title="[bold green]Structured JSON[/bold green]",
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
        ", ".join(result.get("services", [])) or "None"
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