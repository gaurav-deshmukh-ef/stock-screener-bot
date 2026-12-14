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
    return _extract_json(raw)


def _extract_json(raw: str) -> dict:
    """Extract JSON from Claude response: bare JSON → strip fences → first{...last} blob."""
    print(f"      _extract_json: len={len(raw)} type={type(raw).__name__} start={repr(raw[:30])}")
    # Pass 1: response is already bare JSON
    try:
        return json.loads(raw.strip())
    except (json.JSONDecodeError, TypeError) as e:
        print(f"      pass1 fail: {e}")
    # Pass 2: strip opening/closing code fences then parse
    stripped = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    stripped = re.sub(r"\s*```\s*$", "", stripped).strip()
    print(f"      pass2 stripped len={len(stripped)} start={repr(stripped[:60])}")
    try:
        return json.loads(stripped)
    except (json.JSONDecodeError, TypeError) as e:
        print(f"      pass2 fail: {e}")
    # Pass 3: find outermost {...} using first { and last }
    fi = raw.find("{")
    ri = raw.rfind("}")
    print(f"      pass3: find_brace={fi} rfind_brace={ri}")
    blob = raw[fi:ri + 1] if fi != -1 and ri > fi else ""
    if blob:
        try:
            return json.loads(blob)
        except (json.JSONDecodeError, TypeError) as e:
            print(f"      pass3 fail: {e} blob_start={repr(blob[:60])}")
    return {}


LONG_PROMPT_TEMPLATE = Path(__file__).with_name("prompts").joinpath("long_prompt.md").read_text()
SWING_PROMPT_TEMPLATE = Path(__file__).with_name("prompts").joinpath("swing_prompt.md").read_text()
DECISION_SYSTEM = "You are a professional equity analyst. Return only the JSON block requested. Never invent data."


def analyse_long(symbol: str, name: str, market: str, fundamental_report: str,
                 technical_summary: str, current_price: float, rsi: float, macd_bullish: bool) -> dict:
    """Generate LONG investment recommendation. Cached externally for ~7 days."""
    prompt = (LONG_PROMPT_TEMPLATE
              .replace("{symbol}", symbol)
              .replace("{name}", name)
              .replace("{market}", market)
              .replace("{fundamental_report}", fundamental_report or "Not available")
              .replace("{technical_summary}", technical_summary or "Not available")
              .replace("{current_price}", str(current_price or "N/A"))
              .replace("{rsi}", str(rsi or "N/A"))
              .replace("{macd_bullish}", "Yes" if macd_bullish else "No"))
    msg = _client.messages.create(
        model=MODEL, max_tokens=800,
        system=DECISION_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(b.text for b in msg.content if b.type == "text").strip()
    print(f"    LONG raw ({len(raw)} chars):\n{raw}")
    result = _extract_json(raw)
    print(f"    LONG _extract_json result: {result}")
    return result


def analyse_swing(symbol: str, name: str, market: str, ohlcv_text: str,
                  technical_summary: str, current_price: float, rsi: float, macd_bullish: bool) -> dict:
    """Generate SWING trading recommendation. Called daily."""
    prompt = (SWING_PROMPT_TEMPLATE
              .replace("{symbol}", symbol)
              .replace("{name}", name)
              .replace("{market}", market)
              .replace("{ohlcv_data}", ohlcv_text or "Not available")
              .replace("{technical_summary}", technical_summary or "Not available")
              .replace("{current_price}", str(current_price or "N/A"))
              .replace("{rsi}", str(rsi or "N/A"))
              .replace("{macd_bullish}", "Yes" if macd_bullish else "No"))
    msg = _client.messages.create(
        model=MODEL, max_tokens=800,
        system=DECISION_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(b.text for b in msg.content if b.type == "text").strip()
    return _extract_json(raw)


def strip_json(report: str) -> str:
    """Report without the trailing machine-readable block (for humans)."""
    return re.sub(r"\n*```json.*?```\s*$", "", report, flags=re.S).strip()
