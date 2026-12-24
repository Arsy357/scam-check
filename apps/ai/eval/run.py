"""Measure accuracy on 40 made-up messages: python -m eval.run

The rules are measured alone unless GEMINI_API_KEY is set and --ai is given.
"""

import argparse
import asyncio
import json
from pathlib import Path

from app.analyze import analyze
from app.providers import get_provider
from app.schemas import AnalyzeRequest


async def main(use_ai: bool) -> None:
    provider = get_provider() if use_ai else None
    if use_ai and provider is None:
        raise SystemExit("Set GEMINI_API_KEY first.")
    caught = false_alarms = ai_answers = 0
    messages = json.loads(Path(__file__).with_name("messages.json").read_text())
    for i, item in enumerate(messages):
        request = AnalyzeRequest(request_id=str(i), input={"type": "text", "text": item["text"]})
        result = await analyze(request, provider)
        ai_answers += result.meta.ai_used
        warned = result.risk_level != "low"
        if warned and item["scam"]:
            caught += 1
        elif warned:
            false_alarms += 1
        if warned != item["scam"]:
            print(f"{'MISSED     ' if item['scam'] else 'FALSE ALARM'} {result.risk_score:>3}  {item['text'][:90]}")
        if provider:
            await asyncio.sleep(5)  # stay inside the free rate limit
    scams = sum(m["scam"] for m in messages)
    print(f"\nScams caught:  {caught} of {scams}")
    print(f"False alarms:  {false_alarms} of {len(messages) - scams}")
    print(f"AI answered:   {ai_answers} of {len(messages)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ai", action="store_true")
    asyncio.run(main(parser.parse_args().ai))
