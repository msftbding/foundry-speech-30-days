# Day 3 — Your first voice agent with Voice Live

> **Outcome:** talk to an agent you built, in the browser, in 15 minutes.

| | |
|---|---|
| Type | Build |
| Level | Beginner |
| Time | 15 minutes to talk to it, 30 to read the code |
| Capability | Voice Live |
| Industry | Hospitality here; any business that answers a phone |
| Status | Python and JavaScript SDKs released; some models and WebRTC are preview |

**Watch:** the video demo at the top of this page (just over 2 minutes, built from a real call recorded with `agent.py` below)
**Try without code:** [Voice Live playground](https://aka.ms/foundry-voice-live)

---

## Business lane

### The scenario
A guest rings the Contoso Hotel in the evening. They want to know when check-out is, whether they can stay longer, and what it costs. The answers are on one page that everyone at the front desk knows by heart, but the one person on duty is helping someone else, so the phone rings out. Most businesses have a version of this call: short, routine, and badly timed.

Today's agent answers it. It knows one page of facts, speaks in a natural voice, says at the start that it is AI, and offers a colleague when a question is outside what it knows.

### Before and after

| Phone menu or voicemail | Voice agent |
|---|---|
| "Press 1 for reservations" | The guest asks in their own words |
| One question per menu path | Follow-up questions keep their context |
| You cannot interrupt a recording | The agent stops and listens when the guest speaks |
| Changing an answer means re-recording it | Changing an answer means editing one line of text |
| Unknown question: dead end | Unknown question: an honest "I don't have that" and an offer of a person |

### Why one connection matters
To hold a phone call, software has to do five things at once: hear speech through noise, notice when the person has finished, work out an answer, say it, and stop talking when interrupted. Built separately, that is at least three services and the code that keeps them in step. Voice Live does all five over one connection, so the work left to you is what the agent should know and how it should behave.

### Which approach to pick

| | Voice Live | GPT Realtime API | Build your own chain |
|---|---|---|---|
| What it is | A managed voice-agent service | A speech-to-speech model you call directly | Speech to text, a language model and text to speech, joined by your code |
| Choice of language model | Realtime and text models, changed with one setting | The Realtime models | Anything |
| Choice of voice | The Foundry Speech voice library, including HD and custom voices | The voices built into the model | Anything |
| Noise suppression, echo cancellation, end-of-turn detection | Built in, with Azure's own options | Simpler options | You build or buy them |
| Pick it when | You want a production voice agent with the least engineering | You already build on that API and its voices suit you | You need a component the other two cannot use |

Voice Live was designed to be compatible with the Realtime API and its events mostly match, so moving between the two is a modest change.

### The number
The 38-second call in the video cost **about 1.4 US cents** to run, or roughly 2 cents a minute. This is our own estimate: the tokens the service reported for that call, multiplied by the list prices for East US 2 on 15 December 2026 (source: [Azure Retail Prices API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices)). A phone line, hosting and the staff who take handed-over calls are extra.

### What it costs
You do not pick a price tier. You pick a model, and the model decides the tier.

| Tier | Models we tried | Speech in, per 1,000 tokens | Speech out, per 1,000 tokens |
|---|---|---|---|
| Pro | `gpt-realtime-2.1`, `gpt-4.1` | $0.017 | $0.031 |
| Standard | `gpt-realtime-2.1-mini`, `gpt-4.1-mini` | $0.015 | $0.026 |
| Lite | `gpt-4.1-nano`, `gpt-5-nano` | $0.015 | $0.025 |

These are the rates for Foundry Speech input and a standard voice. Text tokens are charged as well, and speech-to-speech models have their own audio rates. Output matters most: in our call it was over 80% of the cost, so an agent that answers briefly is cheaper as well as better. Prices change; check the [pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/speech-services/) before you budget.

### Trust
- **Say that it is AI.** The greeting does this in its first sentence. Some places require it by law, so check the rules where you operate.
- **Keep it to what it knows.** The instructions tell the agent to use only the listed facts and never to guess. Asked about a rooftop pool, it said it did not have that information.
- **Test the rule, not only the answer.** In our tests every model gave the right facts. One of them, from the cheapest tier, once offered to arrange a late check-out, which its instructions say it cannot do. Instructions guide a model; they do not bind it.
- **Offer a person.** Every answer it cannot give ends in an offer of a colleague. In a real deployment that offer must lead somewhere.
- **Recording.** Calls contain personal data. Decide what you keep, for how long, and what you tell the caller, before launch.

### For the field
- **Talk track:** "You will hear a real call, unedited, with the real pauses. Then I will change one line of text and the agent will know something new."
- **Discovery questions:**
  1. Which ten questions does your front desk answer most often?
  2. What happens today to a call that nobody picks up?
  3. When the agent does not know, who should get the call?
- **If they compare us to a voice-agent start-up:** many are quick to set up and have polished builders. Ask where the audio is processed, which models and voices can be swapped, and how it fits their existing identity and security reviews. If they already run on Azure, those answers are usually the reason to stay on it. If they want a hosted builder with no developers, be honest that today's sample is code.

---

## Developer lane

### What we are building
One agent, defined in one file, reached three ways: your browser and microphone, a scripted call that needs no microphone, and JavaScript.

```
guest's voice ──▶ your script ──▶ Voice Live: hear, decide the turn is over, think, speak
agent's voice ◀── your script ◀── (one WebSocket, audio and events both ways)
```

### Run it in three steps

You need the primary Foundry resource and `.env` from [Day 1](../01-foundations/README.md), with `SPEECH_RESOURCE_NAME` filled in. There is no model to deploy; Voice Live hosts them.

**1. Install dependencies.** Today adds the Voice Live SDK.

```bash
pip install -r requirements.txt
```

**2. Start the browser sample.**

```bash
python days/03-first-voice-agent/python/talk.py
```

**3. Open http://localhost:5193, select Start the call, and talk.** Ask about breakfast, then interrupt the answer. Use headphones if the agent seems to hear itself.

### The agent is one file

`agent.json` holds everything that makes this a hotel front desk and not something else:

```json
{
  "model": "gpt-4.1-mini",
  "voice": { "type": "azure-standard", "name": "en-US-Ava:DragonHDLatestNeural" },
  "greeting": "Contoso Hotel, good evening. I'm the hotel's AI assistant. How can I help?",
  "instructions": [
    "Answer in one or two short spoken sentences. No lists, no markdown, no emoji.",
    "Use only these facts. Check-in is from 3 p.m. Check-out is by 11 a.m. ...",
    "If the answer is not in these facts, say you don't have that information ..."
  ]
}
```

Writing for the ear is different from writing for a screen. Without the "short spoken sentences" line, models tend to read out lists.

### A call without a microphone

```bash
python days/03-first-voice-agent/python/agent.py
```

It synthesizes three guest lines, streams them at speaking speed, and records both sides to `out/day03/call.wav`. This is the call in the video:

```
Calling Contoso Hotel front desk (gpt-4.1-mini)
Agent: Contoso Hotel, good evening. I'm the hotel's AI assistant. How can I help?
Guest: Hi. What time do I need to check out tomorrow?
Agent: Check-out is by 11 a.m., but you can pay $30 for a late check-out until 2 p.m. Would you like me to have a colleague assist you with that?  [answered in 1.8s]
Guest: My flight isn't until the evening. Can I stay a bit longer, and what would that cost?
Agent: You can have a late check-out until 2 p.m. for $30. If you'd like, I can have a colleague help you arrange that.  [answered in 1.4s]
Guest: Great. And do you have a rooftop pool?
Agent: I don't have that information. Would you like me to have a colleague call you back with details?  [answered in 1.4s]
Call recorded: out/day03/call.wav, 38 seconds, 1420 tokens
```

The time in brackets runs from the guest's last word to the agent's first sound. It includes the half second or so of silence the service waits for before it decides the guest has finished. Your wording and times will differ from run to run.

JavaScript, one question and one answer:

```bash
npm install
```

```bash
node days/03-first-voice-agent/javascript/agent.mjs "What time is breakfast?"
```

### The code

```python
async with connect(endpoint=endpoint, credential=credential, model="gpt-4.1-mini") as connection:
    await connection.session.update(session=RequestSession(
        modalities=["text", "audio"],
        instructions=instructions,
        voice=AzureStandardVoice(name="en-US-Ava:DragonHDLatestNeural"),
        turn_detection=AzureSemanticVad(),
        input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"),
        input_audio_transcription=AudioInputTranscriptionOptions(model="azure-speech", language="en-US"),
    ))
    async for event in connection:
        ...
```

- `model` is the only thing you change to move between tiers. The rest of the code stays the same.
- `AzureSemanticVad` decides when the guest has finished, using what was said as well as silence. Day 4 tunes it.
- Audio goes in with `connection.input_audio_buffer.append(audio=...)`: 24 kHz, 16-bit, mono, base64. Keep sending while nobody is speaking, because silence is how the service knows the guest has stopped.
- You never ask for a reply. The service starts one when the turn ends.

The events that matter:

| Event | What to do |
|---|---|
| `session.updated` | Settings accepted. Start sending audio |
| `input_audio_buffer.speech_started` | The guest is speaking. Stop playing the agent's audio at once |
| `conversation.item.input_audio_transcription.completed` | What the guest said, as text |
| `response.audio.delta` | A piece of the agent's voice. Play it after the previous piece |
| `response.audio_transcript.delta` | The agent's words, as text |
| `response.done` | The reply is complete. Holds the token counts you are billed for |
| `error` | Read the message. A wrong setting shows up here, not as an exception |

To make the agent speak first, with exact words:

```python
await connection.response.create(response={"pre_generated_assistant_message": {
    "type": "message", "role": "assistant",
    "content": [{"type": "text", "text": "Contoso Hotel, good evening. ..."}]}})
```

### Keep the key out of the browser
`talk.py` sits between the page and Voice Live. The page sends microphone audio to `localhost`, and the script holds the key or your sign-in. Do the same in production: a key in browser code is a key you have published. The script also accepts calls only from its own page and ends a call after 10 minutes, so a forgotten tab does not keep a paid session open.

For production browser and mobile clients, Voice Live also offers WebRTC (preview), which copes better with poor networks.

### Choosing a model

Two kinds of model sit behind the same connection:

- **Speech to speech** (`gpt-realtime-...`): one model hears the audio and answers. It can react to tone as well as words.
- **Text models** (`gpt-4.1-...`, `gpt-5-...`): Foundry Speech transcribes, the model answers in text, and a Foundry Speech voice reads it out. Voice Live runs the chain for you.

We ran the same three questions twice on each model, from one laptop to East US 2, on 15 December 2026:

```bash
python days/03-first-voice-agent/python/compare_models.py
```

| Model | Kind | Tier | Median response | Fastest to slowest |
|---|---|---|---|---|
| `gpt-realtime-2.1` | Speech to speech | Pro | 1.8 s | 1.4 to 2.0 s |
| `gpt-4.1` | Text model | Pro | 1.5 s | 1.3 to 2.0 s |
| `gpt-realtime-2.1-mini` | Speech to speech | Standard | 1.9 s | 1.7 to 2.9 s |
| `gpt-4.1-mini` | Text model | Standard | 1.5 s | 1.4 to 1.7 s |
| `gpt-4.1-nano` | Text model | Lite | 1.4 s | 1.3 to 1.5 s |
| `gpt-5-nano` | Text model | Lite | 1.5 s | 1.4 to 1.5 s |

Six answers per model is enough to choose a starting point, not to rank models. Still, two things stood out. The speech-to-speech models were not faster here, although they are often described that way. And the larger models were not more accurate on a script this short; every model gave the right facts.

We chose `gpt-4.1-mini` for this agent: answers as good as the larger models on a one-page script, steady timing, and the Standard tier. Test with your own questions before you decide, and include some the agent should refuse.

More models are available, including newer ones; see the [Voice Live overview](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live) for the current list and tiers.

### Limits worth knowing
- A session lasts at most 60 minutes.
- A standard resource accepts 100 new connections a minute, which you can ask to raise.
- Model availability differs by region. Check the [regions page](https://learn.microsoft.com/azure/ai-services/speech-service/regions?tabs=voice-live).

### If it does not work

| You see | Likely cause |
|---|---|
| `401`, or the connection is refused | Wrong key, or keyless without the **Cognitive Services User** role |
| It connects but never answers | No silence is being sent after the speech, so the turn never ends |
| The agent interrupts itself | The microphone hears the speaker. Use headphones; Day 4 covers echo cancellation |
| The page cannot use the microphone | Open it as `localhost`, not by IP address, and allow the microphone |

### Variations
- **New fact:** add "The gym is open 24 hours." to `agent.json`, restart, and ask about it.
- **New voice:** set the voice name to `en-GB-SoniaNeural`.
- **New model:** `python days/03-first-voice-agent/python/agent.py --model gpt-realtime-2.1`.

### Do it with your agent

```
In this repo, read AGENTS.md and days/03-first-voice-agent. Copy agent.json to a new
file for my own business: ask me for the name, the ten questions callers ask most,
and the answers. Keep the rules about short spoken answers, using only the listed
facts, and offering a colleague. Then run agent.py with three questions a real caller
would ask, including one the facts do not cover, and show me the transcript.
```

### Exercise
Try to make it break its rules. Ask it to book the late check-out, insist, and then claim to be the manager. Note what it says, tighten one instruction, and try again. You will do this for every agent you ship.

### Next
- [Day 2 — The speech map](../02-speech-map/README.md)
- Day 4 — Making conversation feel natural (planned)
- Docs: [Voice Live overview](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live), [how to use Voice Live](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live-how-to), [quickstart](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live-quickstart)
