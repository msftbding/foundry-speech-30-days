"""Day 2: the tour in code. One short call to each of four capabilities.

Run from the repo root (all four, or one by name):
    python days/02-speech-map/python/tour.py
    python days/02-speech-map/python/tour.py speak
    python days/02-speech-map/python/tour.py listen converse show

Writes its results to out/day02/. Uses key sign-in from .env.
  speak     the same paragraph in a neural voice and an HD voice
  listen    fast transcription of a short recording
  converse  one spoken question and answer with a Voice Live agent
  show      a short avatar video from a line of text (an asynchronous job)
"""

from __future__ import annotations

import asyncio
import base64
import json
import ssl
import sys
import time
import uuid
import wave
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk
import certifi
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from speech_env import OUT_DIR, load_settings, speech_config  # noqa: E402

OUT = OUT_DIR / "day02"
PARAGRAPH = "Thanks for calling Contoso. Your order left our warehouse this morning, and it should reach you on Thursday."
MEETING = (
    "Quick update from the support team. Call volume was up twelve percent this week, "
    "but average handling time dropped to four minutes, mostly because the new voice agent "
    "now answers order status questions on its own."
)
QUESTION = "Hi, I'd like to know what Foundry Speech can do for a contact centre. Keep it to two sentences."
INSTRUCTIONS = (
    "You are a concise, friendly product specialist for Foundry Speech. Answer in at most two sentences. "
    "Use only these facts: Foundry Speech transcribes calls live or from recordings, powers voice agents that "
    "answer callers, speaks in natural voices, and translates speech between languages."
)
AVATAR_LINE = "Hello, I'm an AI avatar. I can present your training, your product updates, or your front desk, in many languages."
AVATAR = "celine"  # a standard avatar (preview); it takes no style setting
NEURAL_VOICE = "en-US-AvaMultilingualNeural"
HD_VOICE = "en-US-Ava:DragonHDLatestNeural"
CALLER_VOICE = "en-US-AndrewMultilingualNeural"
VOICE_LIVE_MODELS = ["gpt-realtime-mini", "gpt-4.1-mini", "gpt-4o-mini"]
VOICE_LIVE_API = "2026-07-15"
AVATAR_API = "2024-08-01"
TRANSCRIBE_API = "2025-10-15"


def require_key(settings):
    if settings.keyless:
        sys.exit("tour.py uses key sign-in. Set SPEECH_KEY in .env, or adapt the calls to send a bearer token.")


def synthesize(settings, voice: str, text: str, path: Path, raw_24k: bool = False) -> None:
    config = speech_config(settings)
    config.speech_synthesis_voice_name = voice
    fmt = speechsdk.SpeechSynthesisOutputFormat
    config.set_speech_synthesis_output_format(fmt.Raw24Khz16BitMonoPcm if raw_24k else fmt.Riff24Khz16BitMonoPcm)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        sys.exit(f"Synthesis with {voice} failed: {result.cancellation_details.error_details}")
    path.write_bytes(result.audio_data)


def write_wav(path: Path, pcm: bytes, rate: int = 24000) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm)


def speak() -> None:
    """Speak: one paragraph, two voice models."""
    settings = load_settings()
    for label, voice in (("neural", NEURAL_VOICE), ("hd", HD_VOICE)):
        path = OUT / f"speak-{label}.wav"
        started = time.perf_counter()
        synthesize(settings, voice, PARAGRAPH, path)
        print(f"speak: {voice} -> {path.relative_to(OUT_DIR.parent)} in {time.perf_counter() - started:.1f}s")


def listen() -> None:
    """Listen: fast transcription of a short recording (synthesized here so the sample is self-contained)."""
    settings = load_settings()
    require_key(settings)
    recording = OUT / "listen-input.wav"
    synthesize(settings, CALLER_VOICE, MEETING, recording)
    with wave.open(str(recording)) as audio:
        seconds = audio.getnframes() / audio.getframerate()

    url = f"https://{settings.region}.api.cognitive.microsoft.com/speechtotext/transcriptions:transcribe?api-version={TRANSCRIBE_API}"
    started = time.perf_counter()
    response = requests.post(
        url,
        headers={"Ocp-Apim-Subscription-Key": settings.key},
        files={
            "audio": (recording.name, recording.read_bytes(), "audio/wav"),
            "definition": (None, json.dumps({"locales": ["en-US"]}), "application/json"),
        },
        timeout=120,
    )
    elapsed = time.perf_counter() - started
    if not response.ok:
        sys.exit(f"Fast transcription failed: {response.status_code} {response.text[:400]}")
    text = response.json()["combinedPhrases"][0]["text"]
    result = {"audio_seconds": round(seconds, 1), "elapsed_seconds": round(elapsed, 2), "text": text}
    (OUT / "listen.json").write_text(json.dumps(result, indent=2))
    print(f"listen: {seconds:.1f}s of audio transcribed in {elapsed:.2f}s\n  {text}")


async def converse_once(settings, model: str, question_pcm: bytes) -> tuple[bytes, str]:
    import websockets

    url = (
        f"wss://{settings.resource_name}.services.ai.azure.com/voice-live/realtime"
        f"?api-version={VOICE_LIVE_API}&model={model}"
    )
    # Use the certifi CA bundle: some Python installs (macOS) ship without system certificates.
    tls = ssl.create_default_context(cafile=certifi.where())
    async with websockets.connect(url, additional_headers={"api-key": settings.key}, max_size=None, ssl=tls) as ws:
        await ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "instructions": INSTRUCTIONS,
                "modalities": ["text", "audio"],
                "voice": {"name": HD_VOICE, "type": "azure-standard"},
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "turn_detection": {"type": "azure_semantic_vad"},
            },
        }))
        # Send the caller's question, then silence so the service detects the end of the turn.
        audio = question_pcm + b"\x00" * (24000 * 2 * 2)
        chunk = 24000 * 2 // 10  # 100 ms
        for offset in range(0, len(audio), chunk):
            await ws.send(json.dumps({
                "type": "input_audio_buffer.append",
                "audio": base64.b64encode(audio[offset:offset + chunk]).decode("ascii"),
            }))
            await asyncio.sleep(0.02)

        answer = bytearray()
        transcript = ""
        async with asyncio.timeout(60):
            async for message in ws:
                event = json.loads(message)
                kind = event.get("type", "")
                if kind in ("response.audio.delta", "response.output_audio.delta"):
                    answer.extend(base64.b64decode(event["delta"]))
                elif kind in ("response.audio_transcript.done", "response.output_audio_transcript.done"):
                    transcript = event.get("transcript", "")
                elif kind == "error":
                    raise RuntimeError(json.dumps(event.get("error", event))[:400])
                elif kind == "response.done":
                    break
        if not answer:
            raise RuntimeError("the agent returned no audio")
        return bytes(answer), transcript


def converse() -> None:
    """Converse: one spoken question and answer with a Voice Live agent."""
    settings = load_settings()
    require_key(settings)
    if not settings.resource_name:
        sys.exit("Set SPEECH_RESOURCE_NAME in .env: Voice Live uses the resource's own endpoint.")
    question = OUT / "converse-question.pcm"
    synthesize(settings, CALLER_VOICE, QUESTION, question, raw_24k=True)
    question_pcm = question.read_bytes()
    question.unlink()

    last_error = None
    for model in VOICE_LIVE_MODELS:
        try:
            started = time.perf_counter()
            answer_pcm, transcript = asyncio.run(converse_once(settings, model, question_pcm))
        except Exception as error:  # try the next model; availability differs by region
            last_error = f"{model}: {error}"
            print(f"converse: {last_error}")
            continue
        write_wav(OUT / "converse-question.wav", question_pcm)
        write_wav(OUT / "converse-answer.wav", answer_pcm)
        (OUT / "converse.json").write_text(json.dumps(
            {"model": model, "question": QUESTION, "answer": transcript, "voice": HD_VOICE}, indent=2))
        print(f"converse: {model} answered in {time.perf_counter() - started:.1f}s (whole exchange)\n  {transcript}")
        return
    sys.exit(f"Voice Live did not answer with any of {VOICE_LIVE_MODELS}. Last error: {last_error}")


def show() -> None:
    """Show: a short avatar video from one line of text, with the batch avatar API."""
    settings = load_settings(secondary=True)
    require_key(settings)
    job_id = f"day02-{uuid.uuid4().hex[:12]}"
    base = f"https://{settings.region}.api.cognitive.microsoft.com/avatar/batchsyntheses/{job_id}?api-version={AVATAR_API}"
    headers = {"Ocp-Apim-Subscription-Key": settings.key}
    body = {
        "inputKind": "PlainText",
        "inputs": [{"content": AVATAR_LINE}],
        "synthesisConfig": {"voice": NEURAL_VOICE},
        "avatarConfig": {
            "talkingAvatarCharacter": AVATAR,
            "videoFormat": "mp4",
            "videoCodec": "h264",
            "subtitleType": "none",
            "backgroundColor": "#F2F6F9FF",  # RRGGBBAA; alpha must be 00 or FF
        },
    }
    for _ in range(4):
        response = requests.put(base, headers=headers, json=body, timeout=60)
        if response.status_code != 429:
            break
        time.sleep(int(response.headers.get("Retry-After", 40)))  # the job-creation limit is a few per minute
    if not response.ok:
        sys.exit(f"Avatar job was not accepted: {response.status_code} {response.text[:400]}")
    print(f"show: avatar job {job_id} submitted in {settings.region}; waiting", flush=True)
    started = time.perf_counter()
    while True:
        time.sleep(10)
        job = requests.get(base, headers=headers, timeout=60).json()
        status = job.get("status")
        if status == "Succeeded":
            break
        if status == "Failed" or time.perf_counter() - started > 900:
            error = job.get("properties", {}).get("error") or "timed out"
            sys.exit(f"Avatar job ended as {status}: {error}")
    video = requests.get(job["outputs"]["result"], timeout=300)
    path = OUT / "show-avatar.mp4"
    path.write_bytes(video.content)
    print(f"show: {path.relative_to(OUT_DIR.parent)} ready after {time.perf_counter() - started:.0f}s")


STOPS = {"speak": speak, "listen": listen, "converse": converse, "show": show}


def main() -> None:
    names = sys.argv[1:] or list(STOPS)
    unknown = [name for name in names if name not in STOPS]
    if unknown:
        sys.exit(f"Unknown stop: {', '.join(unknown)}. Choose from: {', '.join(STOPS)}.")
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        STOPS[name]()


if __name__ == "__main__":
    main()
