"""Day 3: a short phone call with a voice agent. No microphone needed.

Run from the repo root:
    python days/03-first-voice-agent/python/agent.py
    python days/03-first-voice-agent/python/agent.py --model gpt-4.1-mini

The agent is defined in agent.json. The guest's lines are synthesized first, then
streamed at normal speaking speed, the way a microphone would send them.
Writes the whole call, with its real pauses, to out/day03/.
"""

from __future__ import annotations

import argparse
import array
import asyncio
import base64
import json
import os
import sys
import time
import wave
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk
import certifi

# Some Python installs (macOS) ship without system certificates; use certifi's.
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

from azure.ai.voicelive.aio import connect  # noqa: E402
from azure.ai.voicelive.models import (  # noqa: E402
    AudioInputTranscriptionOptions,
    AudioNoiseReduction,
    AzureSemanticVad,
    AzureStandardVoice,
    RequestSession,
    ServerEventType,
)
from azure.core.credentials import AzureKeyCredential  # noqa: E402

DAY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DAY.parents[1] / "shared"))
from speech_env import OUT_DIR, auth_hint, load_settings, speech_config  # noqa: E402

OUT = OUT_DIR / "day03"
AGENT = json.loads((DAY / "agent.json").read_text())
GUEST_VOICE = "en-US-AndrewMultilingualNeural"
GUEST_LINES = [
    "Hi. What time do I need to check out tomorrow?",
    "My flight isn't until the evening. Can I stay a bit longer, and what would that cost?",
    "Great. And do you have a rooftop pool?",
]
RATE = 24000  # Voice Live's default: 24 kHz, 16-bit, mono
CHUNK = RATE * 2 // 10  # 100 ms of audio


def synthesize_guest(settings, text: str) -> bytes:
    """One guest line as raw audio, with the silence at both ends trimmed."""
    config = speech_config(settings)
    config.speech_synthesis_voice_name = GUEST_VOICE
    config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm)
    result = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None).speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        sys.exit(f"Synthesis failed: {result.cancellation_details.error_details}\n{auth_hint(settings)}")
    samples = array.array("h", result.audio_data)
    loud = [i for i, s in enumerate(samples) if abs(s) > 300]
    return samples[loud[0]:loud[-1] + 1].tobytes()


def open_session(settings, model: str):
    """Connect to Voice Live with the key from .env, or keyless through `az login`."""
    if not settings.resource_name:
        sys.exit("Set SPEECH_RESOURCE_NAME in .env: Voice Live uses the resource's own endpoint.")
    if settings.keyless:
        from azure.identity.aio import DefaultAzureCredential

        credential = DefaultAzureCredential()
    else:
        credential = AzureKeyCredential(settings.key)
    return connect(endpoint=f"https://{settings.resource_name}.services.ai.azure.com", credential=credential, model=model)


def session_options(voice: str | None = None) -> RequestSession:
    return RequestSession(
        modalities=["text", "audio"],
        instructions="\n".join(AGENT["instructions"]),
        voice=AzureStandardVoice(name=voice or AGENT["voice"]["name"]),
        turn_detection=AzureSemanticVad(),
        input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"),
        input_audio_transcription=AudioInputTranscriptionOptions(model="azure-speech", language="en-US"),
    )


class Call:
    """Plays the guest, listens to the agent, and records both on one real-time track."""

    def __init__(self, connection):
        self.connection = connection
        self.started = time.perf_counter()
        self.track = bytearray()
        self.to_say = b""              # guest audio waiting to be sent
        self.guest_at = None           # where the guest's next piece of audio goes on the track
        self.guest_stopped = None      # when the guest's last word was sent
        self.agent_started = None      # when the first audio of this reply arrived
        self.agent_until = 0.0         # when the reply finishes playing
        self.replied = asyncio.Event()
        self.ready = asyncio.Event()
        self.turns: list[dict] = []
        self.said: list[str] = []      # the agent's words in this reply
        self.heard: list[str] = []     # what the service understood from the guest
        self.restarts = 0              # replies dropped because the guest kept talking
        self.usage: list[dict] = []

    def now(self) -> float:
        return time.perf_counter() - self.started

    def record(self, at: float, audio: bytes) -> None:
        start = round(at * RATE) * 2
        if len(self.track) < start + len(audio):
            self.track.extend(b"\x00" * (start + len(audio) - len(self.track)))
        self.track[start:start + len(audio)] = audio

    async def microphone(self) -> None:
        """Send 100 ms every 100 ms: the guest's voice when there is some, silence otherwise."""
        due = time.perf_counter()
        while True:
            chunk, self.to_say = self.to_say[:CHUNK], self.to_say[CHUNK:]
            if chunk:
                # Lay the pieces end to end. Placing each one by the clock leaves clicks between them.
                if self.guest_at is None:
                    self.guest_at = self.now()
                self.record(self.guest_at, chunk)
                self.guest_at += len(chunk) / 2 / RATE
                self.guest_stopped = self.guest_at
            await self.connection.input_audio_buffer.append(
                audio=base64.b64encode(chunk.ljust(CHUNK, b"\x00")).decode("ascii"))
            due += 0.1
            await asyncio.sleep(max(0, due - time.perf_counter()))

    async def listen(self) -> None:
        """The event loop: everything the service tells us arrives here."""
        async for event in self.connection:
            if event.type == ServerEventType.SESSION_UPDATED:
                self.ready.set()
            elif event.type == ServerEventType.RESPONSE_AUDIO_DELTA:
                if self.agent_started is None:
                    self.agent_started = self.agent_until = self.now()
                at = max(self.now(), self.agent_until)
                self.record(at, event.delta)
                self.agent_until = at + len(event.delta) / 2 / RATE
            elif event.type == ServerEventType.CONVERSATION_ITEM_INPUT_AUDIO_TRANSCRIPTION_COMPLETED:
                self.heard.append(event.transcript.strip())
            elif event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
                # The guest is talking: whatever the agent had left to say is not played.
                if self.agent_until > self.now():
                    self.agent_until = self.now()
                    del self.track[round(self.agent_until * RATE) * 2:]
            elif event.type == ServerEventType.RESPONSE_AUDIO_TRANSCRIPT_DONE:
                self.said.append(event.transcript.strip())
            elif event.type == ServerEventType.RESPONSE_DONE:
                if event.response.usage:
                    self.usage.append(event.response.usage.as_dict())
                if event.response.status == "cancelled":
                    # The guest had only paused. The agent will answer the full question next.
                    self.restarts += 1
                    self.said, self.agent_started = [], None
                else:
                    self.replied.set()
            elif event.type == ServerEventType.ERROR:
                raise RuntimeError(event.error.message)

    async def reply(self) -> dict:
        """Wait until the agent has answered and the answer has finished playing."""
        await asyncio.wait_for(self.replied.wait(), timeout=40)
        if self.agent_started is None:
            raise RuntimeError("the agent returned no audio")
        turn = {"who": "agent", "text": " ".join(self.said),
                "start": round(self.agent_started, 3), "end": round(self.agent_until, 3)}
        if self.guest_stopped is not None:
            guest = self.turns[-1]
            guest["start"] = round(self.guest_stopped - guest["end"] + guest["start"], 3)
            guest["end"] = round(self.guest_stopped, 3)
            turn["response_seconds"] = round(self.agent_started - self.guest_stopped, 2)
        self.turns.append(turn)
        await asyncio.sleep(max(0, self.agent_until - self.now()) + 0.6)
        return turn

    async def ask(self, text: str, audio: bytes) -> dict:
        self.replied.clear()
        self.said, self.agent_started = [], None
        start = self.now()
        self.turns.append({"who": "guest", "text": text, "start": round(start, 3),
                           "end": round(start + len(audio) / 2 / RATE, 3)})
        self.guest_at = None
        self.to_say = audio
        return await self.reply()

    async def greet(self, text: str) -> dict:
        """Have the agent speak first, with exactly these words."""
        self.replied.clear()
        await self.connection.response.create(response={"pre_generated_assistant_message": {
            "type": "message", "role": "assistant", "content": [{"type": "text", "text": text}]}})
        return await self.reply()


async def run_call(settings, model: str, lines: list[tuple[str, bytes]], voice: str | None = None,
                   quiet: bool = False) -> Call:
    say = (lambda line: None) if quiet else print
    async with open_session(settings, model) as connection:
        await connection.session.update(session=session_options(voice))
        call = Call(connection)
        listener = asyncio.create_task(call.listen())
        microphone = None

        async def script():
            nonlocal microphone
            await call.ready.wait()
            call.started = time.perf_counter()
            microphone = asyncio.create_task(call.microphone())
            turn = await call.greet(AGENT["greeting"])
            say(f"Agent: {turn['text']}")
            for text, audio in lines:
                say(f"Guest: {text}")
                turn = await call.ask(text, audio)
                say(f"Agent: {turn['text']}  [answered in {turn['response_seconds']:.1f}s]")

        scripted = asyncio.create_task(script())
        try:
            # If the listener stops first, the session failed: surface its error.
            done, _ = await asyncio.wait({scripted, listener}, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
            if scripted not in done:
                raise RuntimeError("the service closed the session early")
        finally:
            for task in (scripted, listener, microphone):
                if task:
                    task.cancel()
        return call


def main() -> None:
    parser = argparse.ArgumentParser(description="A scripted call with the Day 3 voice agent.")
    parser.add_argument("--model", default=AGENT["model"])
    args = parser.parse_args()
    settings = load_settings()
    OUT.mkdir(parents=True, exist_ok=True)

    lines = [(text, synthesize_guest(settings, text)) for text in GUEST_LINES]
    print(f"Calling {AGENT['name']} ({args.model})")
    try:
        call = asyncio.run(run_call(settings, args.model, lines))
    except Exception as error:
        sys.exit(f"The call failed: {error}\n{auth_hint(settings)}")

    with wave.open(str(OUT / "call.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(call.track))
    (OUT / "call.json").write_text(json.dumps(
        {"model": args.model, "voice": AGENT["voice"]["name"], "seconds": round(len(call.track) / 2 / RATE, 1),
         "turns": call.turns, "heard": call.heard,
         "restarts": call.restarts, "usage": call.usage}, indent=2))
    tokens = sum(u.get("total_tokens", 0) for u in call.usage)
    print(f"Call recorded: out/day03/call.wav, {len(call.track) / 2 / RATE:.0f} seconds, {tokens} tokens")


if __name__ == "__main__":
    main()
