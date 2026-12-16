"""Day 2: list the text to speech voices available in your region.

Run from the repo root:
    python days/02-speech-map/python/list_voices.py
    python days/02-speech-map/python/list_voices.py --locale ja-JP
    python days/02-speech-map/python/list_voices.py --secondary
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from speech_env import auth_hint, load_settings, speech_config  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--locale", default="", help="only this locale, for example ja-JP")
    parser.add_argument("--secondary", action="store_true", help="use the secondary resource")
    args = parser.parse_args()

    settings = load_settings(secondary=args.secondary)
    config = speech_config(settings)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)

    result = synthesizer.get_voices_async(args.locale).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        sys.exit(f"Could not list voices: {result.error_details}\n{auth_hint(settings)}")

    voices = result.voices
    if args.locale:
        for voice in voices:
            print(f"{voice.short_name:45} {voice.gender.name}")
        print(f"{settings.label}: {len(voices)} voices for {args.locale}")
        return

    by_locale = Counter(voice.locale for voice in voices)
    print(f"{settings.label}: {len(voices)} voices in {len(by_locale)} locales")
    top = ", ".join(f"{locale} {count}" for locale, count in by_locale.most_common(10))
    print(f"Top locales: {top}")


if __name__ == "__main__":
    main()
