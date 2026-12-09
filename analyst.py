"""Step 2b – Run the fundamental-analysis prompt through Claude and parse the score."""
import json
import os
import re
from pathlib import Path

import anthropic

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
PROMPT_TEMPLATE = Path(__file__).with_name("prompts").joinpath("fundamental_prompt.md").read_text()
TECH_PROMPT_TEMPLATE = Path(__file__).with_name("prompts").joinpath("technical_prompt.md").read_text()
SYSTEM = ("You are a meticulous sell-side equity research analyst. You never fabricate "
          "figures: anything not present in, or derivable from, the supplied data is 'NA'.")
TECH_SYSTEM = "You are a professional technical analyst. Return only the JSON block requested."

_client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY


def analyse(company_name: str, symbol: str, screener_text: str) -> tuple[str, dict]:
    prompt = PROMPT_TEMPLATE.format(company_name=company_name, symbol=symbol,
                                    screener_data=screener_text)
    msg = _client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    report = "".join(b.text for b in msg.content if b.type == "text").strip()
    return report, parse_summary(report, symbol)


def parse_summary(report: str, symbol: str) -> dict:
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", report, flags=re.S)
    if blocks:
        try:
            return json.loads(blocks[-1])
        except json.JSONDecodeError:
            pass
    # Fallback: read the star score from the text.
    m = re.search(r"Fundamental Strength Score[^0-9]*([0-9]+(?:\.[0-9])?)\s*/\s*10", report)
    return {"symbol": symbol, "score": float(m.group(1)) if m else 0,
            "suitable_for": "Avoid" if "Avoid" in report[-600:] else "Unknown",
            "checklist_passed": None, "red_flags": ["summary JSON missing"], "one_line": ""}


def analyse_technicals(symbol: str, name: str, ohlcv_text: str) -> dict:
    """Call Claude with OHLCV data; return {trend, support, resistance, pattern, breakout, signal}."""
    prompt = (TECH_PROMPT_TEMPLATE
              .replace("{symbol}", symbol)
              .replace("{name}", name)
              .replace("{ohlcv_data}", ohlcv_text))
    msg = _client.messages.create(
        model=MODEL, max_tokens=600,
        system=TECH_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(b.text for b in msg.content if b.type == "text").strip()
    # Try bare JSON, then ```json block, then first {...} blob
    for text in [raw,
                 (re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.S) or type('', (), {'group': lambda *a: None})()).group(1),
                 (re.search(r"\{.+\}", raw, re.S) or type('', (), {'group': lambda *a: None})()).group(0)]:
        if not text:
            continue
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            continue
    return {}


def strip_json(report: str) -> str:
    """Report without the trailing machine-readable block (for humans)."""
    return re.sub(r"\n*```json.*?```\s*$", "", report, flags=re.S).strip()
