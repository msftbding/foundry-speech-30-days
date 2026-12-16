# Day 2 — The speech map: what Foundry Speech can do

> **Outcome:** in 20 minutes and without code, try the four things speech does (converse, speak, show, listen) and leave with a map of which capability fits which business problem.

| | |
|---|---|
| Type | Learn |
| Level | Beginner |
| Time | 20 minutes |
| Capability | Platform |
| Industry | All |
| Status | GA, with preview items marked |

**Watch:** the video demo at the top of this page (just over a minute and a half, built from the output of `tour.py` below)
**Try without code:** [Voice Live playground](https://aka.ms/foundry-voice-live), [speech to text](https://aka.ms/foundry-speech-to-text), [text to speech](https://aka.ms/foundry-text-to-speech)

---

## Business lane

### The scenario
"Speech" used to mean two things: dictation and a robotic voice. Buyers still arrive with that picture, and so they scope projects too small (a transcription add-on) or shop for five vendors (one for transcription, one for voices, one for avatars, one for dubbing, one for voice agents). Today's map shows that these are one platform with one bill, one security model and one set of regions.

### The map

| You want to | Capability | Typical uses | Day |
|---|---|---|---|
| **Converse**: talk with customers and staff in real time | Voice Live voice agents | Contact centre, in-app assistants, in-car and device assistants, phone lines | 3–7 |
| **Speak**: turn text into natural audio | Neural, HD and MAI voices | IVR prompts, narration, read-aloud, podcasts, assistants | 8–11 |
| **Show**: put a face on it | Video, photo and real-time avatars | Training video, internal comms, concierge, reception | 12–14 |
| **Translate**: cross languages | Speech translation, Live Interpreter, video translation | Multilingual meetings, frontline staff, localising video | 15–17 |
| **Listen**: turn audio into text and insight | Real-time, fast and batch transcription; LLM Speech; pronunciation assessment | Captions, meeting notes, call analytics, searchable archives, language learning | 18–24 |
| **Make it yours** | Custom voice, personal voice, custom avatar (Limited Access) | Brand voice, executive communications, voice-preserving dubbing | 25 |
| **Ship it** | Evaluation, cost, security, containers, agent tools | Going to production | 26–30 |

### Before and after

| Buying speech piece by piece | One platform |
|---|---|
| Separate vendors for transcription, voices, avatars, dubbing and agents | One resource type, one bill |
| A security and privacy review per vendor | One review, with Microsoft Entra ID, private networking and regional processing |
| Glue code between a transcriber, a language model and a voice | Voice Live manages the whole conversation loop |
| Cloud only | Cloud, containers and on-device options |

### The number
Coverage is the figure to remember today: **more than 140 locales for speech to text and more than 500 neural voices for text to speech** (source: [Foundry Speech documentation](https://learn.microsoft.com/azure/ai-services/speech-service/overview), read December 2026). Check the [language support page](https://learn.microsoft.com/azure/ai-services/speech-service/language-support) for the languages your customers speak.

### What it costs
Nothing today: the playgrounds run on the resources from Day 1 and a few minutes of use costs cents. Each later day gives a per-minute or per-hour example for its capability.

### Trust
- Synthetic voices and avatars should be disclosed to the people who hear or see them. Microsoft publishes [disclosure guidance and transparency notes](https://learn.microsoft.com/azure/foundry/responsible-ai/speech-service/) for each capability.
- Batch avatar video carries content credentials (C2PA) that mark it as AI-generated.
- Anything that copies a real person's voice or face is gated and needs their recorded consent (Day 25).

### For the field
- **Talk track:** "Speech is five things now: converse, speak, show, translate and listen. Tell me which one your problem is, and I will show you that one in two minutes."
- **Discovery questions:**
  1. Where do your customers or staff still wait for a human to talk, listen or translate?
  2. What audio or video do you already have that nobody can search or reuse?
  3. Which languages do you serve today, and which would you serve if cost were not the limit?
- **If they compare us to a point vendor** (a voice specialist or an avatar specialist): point vendors often lead on a single feature and a polished studio. The case for a platform is breadth under one security model, regional processing, deployment choices beyond the cloud, and the voice-agent loop managed as one service. Days 3, 13 and 17 show the comparable features directly, so let the demos carry it.

---

## Developer lane

### What we are doing
A no-code tour of four playgrounds in the Foundry portal, then the same tour in code: one script that makes one real call to each capability. The point is to hear and see each capability before spending a day on it.

### The tour (about 15 minutes)

Sign in at https://ai.azure.com with the account from Day 1 and select your project.

**1. Converse: Voice Live playground** (https://aka.ms/foundry-voice-live)
- Pick a sample scenario and a voice, then press Start and talk.
- Interrupt it mid-sentence. Notice that it stops and listens. That is barge-in (Day 4).
- Change the model and notice the difference in speed and style (Day 3 explains the tiers).

**2. Speak: text to speech playground and voice gallery** (https://aka.ms/foundry-text-to-speech)
- Paste a paragraph of your own product copy.
- Compare a standard neural voice with an HD voice on the same text (Days 8–9).
- Try a multilingual voice on text in two languages.

**3. Show: avatar**
- In the portal, open the avatar tool under Speech, choose a standard avatar and have it speak your paragraph (Day 12).
- Avatar is available in a limited set of regions, so use your secondary resource.

**4. Listen: speech to text playground** (https://aka.ms/foundry-speech-to-text)
- Upload a short recording or speak into the microphone.
- Run the same file through real-time, fast transcription and LLM Speech, and compare speed and formatting (Days 18–20).
- LLM Speech needs a supported region; use your secondary resource.

### Ways to build

| Option | Best for | First used |
|---|---|---|
| Portal playgrounds | Exploring, demos, no code | Today |
| Speech SDK | Real-time audio in apps: microphone, speaker, streaming | Day 1 |
| REST APIs | Files and batches: fast transcription, batch synthesis, video translation, batch avatar | Day 12 |
| Voice Live SDK and WebSocket API | Voice agents | Day 3 |
| Speech CLI (`spx`) | Quick tests and scripts | Day 8 |
| Speech MCP server | Giving speech to a Foundry agent as a tool | Day 29 |

### What is retired
Do not start new work on these; older samples and blog posts still mention them.

| Retired | Use instead |
|---|---|
| Speaker recognition | No replacement in Speech |
| Intent recognition (LUIS, `IntentRecognizer`) | A language model after transcription, or Voice Live function calling |
| Custom commands and voice assistants (`DialogServiceConnector`) | Voice Live |
| Multi-device conversation translation (`ConversationTranslator`) | Live Interpreter |
| Speech to text REST v3.0 | REST API version `2025-10-15` |

### The tour in code

`tour.py` makes one call to each of four capabilities and writes the results to `out/day02/`. The video at the top of this page is built from exactly these files.

```bash
python days/02-speech-map/python/tour.py
```

Run one stop at a time by naming it, for example `tour.py speak`.

| Stop | What it calls | What you get | Measured on 14 December 2026 |
|---|---|---|---|
| `speak` | Speech SDK, two voices | The same sentence in a neural voice and an HD voice | 1.6 s and 2.2 s to synthesize |
| `listen` | Fast transcription REST API | The transcript of a 12-second recording | 0.99 s |
| `converse` | Voice Live WebSocket API | A spoken question and the agent's spoken answer | 5.3 s for the whole exchange |
| `show` | Batch avatar REST API | A short video of an avatar speaking one line | 21 s (asynchronous job; can take minutes) |

Things worth noticing:
- `speak` and `converse` use the primary resource; `show` uses the secondary one, because avatar is offered in fewer regions.
- `converse` sends audio and receives audio over one WebSocket. There is no separate transcription, language-model and voice call to stitch together. Day 3 builds on this.
- `show` is a job you submit and poll. Day 12 covers it properly.
- The caller's question and the "recording" are synthesized first, so the script needs no microphone and no sample files.

### List the voices in your region

```bash
python days/02-speech-map/python/list_voices.py
```

```bash
python days/02-speech-map/python/list_voices.py --locale ja-JP
```

Output on 14 December 2026 (counts change over time; the list includes HD and preview voices):

```
eastus2: 1037 voices in 153 locales
Top locales: en-US 137, zh-CN 82, pt-BR 42, it-IT 38, fr-FR 33, ...
```

### The code

```python
synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)
result = synthesizer.get_voices_async(locale).get()
for voice in result.voices:
    print(voice.short_name, voice.locale, voice.gender.name)
```

- `audio_config=None` creates a synthesizer that does not open the speaker, which is what you want for a query.
- `short_name` is the value to put in `SPEECH_VOICE`.
- The list is per region. HD and preview voices appear only where they are offered, which is one reason this program uses two regions.

### Variations
- Add `--secondary` to list voices in your second region and compare the counts.
- Filter for names containing `Multilingual` or `HD`.

### Do it with your agent

```
Using shared/speech_env.py for configuration, write a Python script that lists the
text to speech voices available in my Speech region, groups them by locale, and
prints the ten locales with the most voices. Accept an optional --locale filter.
```

### Exercise
From the tour, write down one capability that surprised you and one business problem it could solve. That pair is your reason to pick a section to start with tomorrow.

### Next
- [Day 1 — Foundations](../01-foundations/README.md)
- [Day 3 — Your first voice agent with Voice Live](../03-first-voice-agent/README.md)
- Docs: [Foundry Speech release notes](https://learn.microsoft.com/azure/ai-services/speech-service/releasenotes), [Voice Live overview](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live)
