"""Day 1: round trip. Synthesize a sentence to a WAV file, then transcribe it back.

Run from the repo root:
    python days/01-foundations/python/hello_speech.py
    python days/01-foundations/python/hello_speech.py --secondary
"""

import argparse
import sys
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from speech_env import OUT_DIR, auth_hint, load_settings, speech_config  # noqa: E402

TEXT = "Hello from Foundry Speech. This sentence was written, spoken, and heard by one service."


HINT = ""


def explain_cancellation(details) -> str:
    message = f"Cancelled: {details.reason}"
    if details.reason == speechsdk.CancellationReason.Error:
        message += f"\n  {details.error_details}\n  {HINT}"
    return message


def synthesize(config: speechsdk.SpeechConfig, wav_path: Path) -> None:
    audio_out = speechsdk.audio.AudioOutputConfig(filename=str(wav_path))
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=audio_out)
    result = synthesizer.speak_text_async(TEXT).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        sys.exit(explain_cancellation(result.cancellation_details))
    print(f"Synthesized {TEXT!r} to {wav_path.relative_to(OUT_DIR.parent)}")


def recognize(config: speechsdk.SpeechConfig, wav_path: Path) -> str:
    audio_in = speechsdk.audio.AudioConfig(filename=str(wav_path))
    recognizer = speechsdk.SpeechRecognizer(
        speech_config=config, language="en-US", audio_config=audio_in
    )
    result = recognizer.recognize_once_async().get()
    if result.reason == speechsdk.ResultReason.RecognizedSpeech:
        return result.text
    if result.reason == speechsdk.ResultReason.NoMatch:
        sys.exit("No speech could be recognized in the file.")
    sys.exit(explain_cancellation(result.cancellation_details))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--secondary", action="store_true", help="use the secondary resource")
    args = parser.parse_args()

    settings = load_settings(secondary=args.secondary)
    global HINT
    HINT = auth_hint(settings)
    config = speech_config(settings)  # key, or keyless through `az login`

    wav_path = OUT_DIR / "hello.wav"
    synthesize(config, wav_path)
    print(f"Recognized: {recognize(config, wav_path)}")
    print(f"Round trip OK on {settings.label} ({'keyless' if settings.keyless else 'key'} sign-in)")


if __name__ == "__main__":
    main()
