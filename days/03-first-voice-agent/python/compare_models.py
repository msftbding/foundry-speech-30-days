"""Day 3: the same call on models from each price tier, to compare response time.

Run from the repo root:
    python days/03-first-voice-agent/python/compare_models.py
    python days/03-first-voice-agent/python/compare_models.py gpt-4.1-mini gpt-5-nano
    python days/03-first-voice-agent/python/compare_models.py --voice en-US-AvaMultilingualNeural

Response time runs from the guest's last word to the agent's first audio, so it
includes the pause the service waits for to be sure the guest has finished.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics

from agent import AGENT, GUEST_LINES, OUT, run_call, synthesize_guest
from speech_env import load_settings

MODELS = {  # model: price tier, from the Voice Live documentation, December 2026
    "gpt-realtime-2.1": "Pro",
    "gpt-4.1": "Pro",
    "gpt-realtime-2.1-mini": "Standard",
    "gpt-4.1-mini": "Standard",
    "gpt-4.1-nano": "Lite",
    "gpt-5-nano": "Lite",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare Voice Live models on the same scripted call.")
    parser.add_argument("models", nargs="*", default=list(MODELS))
    parser.add_argument("--voice", default=AGENT["voice"]["name"])
    parser.add_argument("--calls", type=int, default=2, help="calls per model; each call has three questions")
    args = parser.parse_args()
    settings = load_settings()
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [(text, synthesize_guest(settings, text)) for text in GUEST_LINES]

    print(f"Voice: {args.voice}, region: {settings.label}")
    print(f"{'model':24}{'tier':10}{'median':>8}{'fastest':>9}{'slowest':>9}")
    results = []
    for model in args.models:
        times, answers, usage = [], [], []
        for _ in range(args.calls):
            try:
                call = asyncio.run(run_call(settings, model, lines, voice=args.voice, quiet=True))
            except Exception as error:  # a model may not be offered in this region
                print(f"{model:24}{MODELS.get(model, '?'):10}{'':4}{f"stopped: {error}"[:80]}")
                break
            times += [t["response_seconds"] for t in call.turns if "response_seconds" in t]
            answers.append([t["text"] for t in call.turns if t["who"] == "agent"][1:])
            usage.append(call.usage)
        if times:
            print(f"{model:24}{MODELS.get(model, '?'):10}{statistics.median(times):7.2f}s{min(times):8.2f}s{max(times):8.2f}s", flush=True)
            results.append({"model": model, "tier": MODELS.get(model), "voice": args.voice,
                            "median": round(statistics.median(times), 2), "times": times,
                            "answers": answers, "usage": usage})
    label = args.voice.replace(":", "-")
    (OUT / f"compare-{label}.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
