"""Day 3: talk to the agent in your browser, with your own microphone.

Run from the repo root, then open http://localhost:5193 :
    python days/03-first-voice-agent/python/talk.py

The browser sends microphone audio to this script, and this script holds the
connection to Voice Live. The key or sign-in stays here and never reaches the page.
"""

from __future__ import annotations

import asyncio
import base64
import sys

from agent import AGENT, DAY, open_session, session_options
from aiohttp import WSMsgType, web
from azure.ai.voicelive.models import ServerEventType
from speech_env import REPO_ROOT, auth_hint, load_settings

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5193
MAX_CALL_SECONDS = 600  # a forgotten tab should not keep a paid session open
SETTINGS = load_settings()


async def page_to_agent(page: web.WebSocketResponse, connection) -> None:
    """Microphone audio: raw 24 kHz 16-bit mono from the page, base64 to the service."""
    async for message in page:
        if message.type == WSMsgType.BINARY:
            await connection.input_audio_buffer.append(audio=base64.b64encode(message.data).decode("ascii"))


async def agent_to_page(connection, page: web.WebSocketResponse) -> None:
    async for event in connection:
        if event.type == ServerEventType.SESSION_UPDATED:
            await page.send_json({"type": "ready"})
            await connection.response.create(response={"pre_generated_assistant_message": {
                "type": "message", "role": "assistant", "content": [{"type": "text", "text": AGENT["greeting"]}]}})
        elif event.type == ServerEventType.RESPONSE_AUDIO_DELTA:
            await page.send_bytes(event.delta)
        elif event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
            await page.send_json({"type": "guest_started"})  # the page stops the agent's audio
        elif event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STOPPED:
            await page.send_json({"type": "guest_stopped", "id": event.item_id})
        elif event.type == ServerEventType.CONVERSATION_ITEM_INPUT_AUDIO_TRANSCRIPTION_COMPLETED:
            await page.send_json({"type": "guest", "id": event.item_id, "text": event.transcript.strip()})
        elif event.type == ServerEventType.RESPONSE_AUDIO_TRANSCRIPT_DELTA:
            await page.send_json({"type": "agent", "id": event.response_id, "delta": event.delta})
        elif event.type == ServerEventType.ERROR:
            raise RuntimeError(event.error.message)


async def call(request: web.Request) -> web.WebSocketResponse:
    # Other websites can reach localhost too, so accept calls from our own page only.
    if request.headers.get("Origin") not in (f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"):
        raise web.HTTPForbidden()
    page = web.WebSocketResponse(heartbeat=20)
    await page.prepare(request)
    tasks = []
    try:
        async with open_session(SETTINGS, AGENT["model"]) as connection:
            await connection.session.update(session=session_options())
            tasks = [asyncio.create_task(page_to_agent(page, connection)),
                     asyncio.create_task(agent_to_page(connection, page))]
            done, _ = await asyncio.wait(tasks, timeout=MAX_CALL_SECONDS, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
            if not done:
                await page.send_json({"type": "ended", "text": "This sample ends calls after 10 minutes."})
    except Exception as error:
        print(f"Call failed: {error}\n{auth_hint(SETTINGS)}", file=sys.stderr)
        if not page.closed:
            await page.send_json({"type": "error", "text": "The call could not continue. See the terminal for the reason."})
    finally:
        for task in tasks:
            task.cancel()
        await page.close()
    return page


async def index(_: web.Request) -> web.FileResponse:
    return web.FileResponse(DAY / "web" / "index.html")


async def stylesheet(_: web.Request) -> web.FileResponse:
    return web.FileResponse(REPO_ROOT / "site" / "styles.css")


async def definition(_: web.Request) -> web.Response:
    return web.json_response({"name": AGENT["name"], "model": AGENT["model"], "voice": AGENT["voice"]["name"]})


def main() -> None:
    app = web.Application()
    app.add_routes([web.get("/", index), web.get("/site.css", stylesheet), web.get("/agent", definition),
                    web.get("/call", call), web.static("/web", DAY / "web"),
                    web.static("/fonts", REPO_ROOT / "site" / "fonts")])
    print(f"Talk to {AGENT['name']} at http://localhost:{PORT}  (Ctrl+C to stop)", flush=True)
    web.run_app(app, host="127.0.0.1", port=PORT, print=None)


if __name__ == "__main__":
    main()
