# Day 1 — Foundations: account, resources, regions, environment

> **Outcome:** go from nothing to a working speech call in under 30 minutes, with the access, regions and budget decisions made once for the next 29 days.

| | |
|---|---|
| Type | Learn and Build |
| Level | Beginner |
| Time | 30 minutes |
| Capability | Platform |
| Industry | All |
| Status | GA |

**Watch:** the video demo at the top of this page (just under 4 minutes)
**Try without code:** [Microsoft Foundry portal](https://ai.azure.com)

---

## Business lane

### The scenario
Speech projects rarely stall on the technology. They stall in week one on questions nobody owned: which subscription pays, which region the audio is processed in, who is allowed to create resources, and whether the features in the pitch need an approval that takes two weeks. Day 1 settles those questions before anyone writes code.

### Before and after

| Without a foundation day | With it |
|---|---|
| Features discovered to be unavailable in the chosen region mid-project | Regions chosen from the feature list up front |
| Keys pasted into code and chat | Keyless sign-in where the organisation requires it, keys in one `.env` file otherwise |
| A week lost to "401" because nobody had a role that can call the service | Data roles requested on day one |
| Voice cloning demo promised, approval not requested | Limited Access application filed on day one |
| First invoice is a surprise | Budget and alert set before the first call |

### What you need in Azure
Four layers, each inside the one above. The names come up in every conversation with IT, so it helps to know what each one decides.

| Layer | What it is | What it decides |
|---|---|---|
| Account | The identity you sign in with | Who you are |
| Subscription | The billing container | Who pays, and who may create things |
| Resource group | A folder for one project's resources | What is cleaned up together |
| Resource | The service itself. For speech, a Foundry resource | Where audio is processed, and which features you get |

If your company already uses Azure, the account and subscription exist. Ask which subscription to use and for a role that can create resources in it. If you are starting alone, a new free account comes with a $200 credit to use within 30 days. The developer lane walks through each step.

### The five decisions

| Decision | What to decide | Who usually owns it |
|---|---|---|
| Subscription | Which Azure subscription pays, and who can create resources in it | Cloud or IT owner |
| Regions | Where audio is processed. No single region has every speech feature, so this program uses two | Architect, with compliance |
| Access model | Keyless sign-in with Microsoft Entra ID wherever policy disables keys, and for anything shared or production; keys only for a personal sandbox | Security |
| Gated features | Whether you need custom voice, personal voice or custom avatar. These need Limited Access approval | Business sponsor |
| Budget | A monthly cap and an alert | Budget owner |

### The number
The free tier (F0) includes **5 audio hours of real-time speech to text and 0.5 million characters of neural text to speech per month** (source: the [Speech pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/speech-services/), read December 2026). That is enough to evaluate the basics at no cost.

The free tier is offered only on the standalone Speech resource, not on the Foundry resource this program uses. It also does not include the features most of this program uses: fast transcription, LLM Speech, batch synthesis, avatar, Voice Live, custom voice and personal voice. Plan on the standard tier (S0), which is pay-as-you-go with no upfront commitment.

### What it costs
Today's sample synthesizes one sentence and transcribes it back, which costs a fraction of a cent on S0. Standard-tier prices vary by feature and change over time, so take them from the [pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/speech-services/) on the day you budget. Day 27 builds a cost model per scenario.

### Trust
- **Residency:** audio is processed in the region of the resource you call. Choose regions that satisfy your data-residency rules.
- **Limited Access:** custom voice, personal voice and custom avatar are available only to approved customers and require recorded consent from the person whose voice or likeness is used. Review takes about 10 business days. Apply at https://aka.ms/customneural.
- **Not gated:** standard and HD voices, standard avatars, Voice Live, LLM Speech and transcription.
- **Sovereign clouds** (Azure Government, Azure in China) do not offer Voice Live, avatar, custom or personal voice, LLM Speech, Live Interpreter or video translation.

### For the field
- **Talk track:** "Before we talk features, let's settle five things in thirty minutes: subscription, regions, access, approvals and budget. Then every demo after this is one command."
- **Discovery questions:**
  1. Where must your audio and transcripts be processed and stored?
  2. Do any of your use cases need a specific person's voice or likeness?
  3. Who approves a new Azure resource or a role assignment today, and how long does it take?
- **If they ask "why is setup more than one API key?":** a single key works for a first test, and today's sample uses one. The extra steps (two regions, sign-in instead of keys, the access application) are what a real deployment needs, and doing them now avoids rework.

---

## Developer lane

### What we are building
Two Foundry resources in two regions, a `.env` file, and a round trip that proves both directions work: text is synthesized to a WAV file, then that file is transcribed back to text. No microphone needed.

```
text ──▶ text to speech ──▶ out/hello.wav ──▶ speech to text ──▶ text
```

### The four layers

| Layer | What it is | In this program |
|---|---|---|
| Account | The identity you sign in with | Your Microsoft, GitHub or work account |
| Subscription | The billing container. Everything you create is charged to one, and many limits are counted per subscription | One |
| Resource group | A folder for related resources. Delete the group to delete everything in it | `rg-speech30` |
| Resource | The service your code calls | Two Foundry resources, in two regions |

Steps 1 and 2 below are needed once. For steps 3 to 5, you can use the portal as described or let the script in *Run it in three steps* do all three.

### Step 1: Register an Azure account
Skip this step if your company already uses Azure, and sign in at https://portal.azure.com with your work account.

1. Open https://azure.microsoft.com/free and choose the free account.
2. Sign in with a Microsoft account or a GitHub account, or create one.
3. Enter a phone number and a credit or debit card. They confirm who you are. Signing up does not charge the card, though a temporary $1 authorization may appear and is then reversed.
4. Open https://portal.azure.com. If you see the portal home page, the account works.

A new account includes a $200 credit to use within 30 days, plus monthly free amounts of some services.

### Step 2: Get a subscription
Signing up creates your first subscription. To see it, search for **Subscriptions** in the portal.

- **On a free account:** when the 30 days end or the credit is used up, move the subscription to pay-as-you-go. If you do not, its services are disabled.
- **At work:** ask which subscription to use, and for the **Contributor** role on it or on a resource group. Contributor can create resources but cannot assign roles, so also ask who can give you the data roles in step 5.

If you have more than one subscription, check which one the command line will use:

```bash
az account show --query name -o tsv
```

### Step 3: Create a resource group
1. In the portal, search for **Resource groups** and select **Create**.
2. Choose the subscription, name the group `rg-speech30`, and pick a region.
3. Select **Review + create**, then **Create**.

The group's region only says where the group's own record is kept. Resources inside it can be in other regions.

### Step 4: Create the Speech resource
Two resource types can run speech. This program uses the first.

| | Foundry resource | Speech resource |
|---|---|---|
| What it is | The current type: speech alongside the other Foundry tools and models | The older type, for speech only |
| Kind | `AIServices` | `SpeechServices` |
| Pricing tiers | S0 (standard) | F0 (free) and S0 |
| Choose it when | Almost always. Voice Live agent mode, bring-your-own-model and the Speech MCP tool need it | You need Speech Studio or the free tier |

1. Open the [Foundry resource form](https://portal.azure.com/#create/Microsoft.CognitiveServicesAIFoundry), or search for **Foundry** in the portal and select **Create**.
2. Fill in the form using the table below.
3. Leave the other settings as they are, select **Review + create**, then **Create**.
4. Repeat with the region `West US 2` for the second resource.

| Field | What to enter |
|---|---|
| Subscription | The one from step 2 |
| Resource group | `rg-speech30` |
| Region | `East US 2` for the first resource. This is where your audio is processed |
| Name | Something unique across Azure. It becomes part of your endpoint address |

### Step 5: Get the connection details
Open the resource and go to **Resource Management > Keys and Endpoint**.

| You will see | What it is for |
|---|---|
| Endpoint | The address your code calls |
| Key 1 and Key 2 | Either one works. Having two lets you replace one without downtime. Treat a key like a password: keep it in `.env`, never in code or chat |
| Location or region | The short name, such as `eastus2`, that goes with the key |

You can also use no key: sign in as yourself with `az login`, with a data role on the resource. Many organisations require this. *Two ways to sign in* below covers both, including the roles to ask for.

### Why two regions
No region has every feature. This program uses:

| Region | Used for |
|---|---|
| `eastus2` (primary) | Voice Live models, HD voices including HD V3, evaluation, SIP |
| `westus2` (secondary) | LLM Speech, MAI-Transcribe, avatar, Live Interpreter, video translation |

Availability changes. Check the [regions page](https://learn.microsoft.com/azure/ai-services/speech-service/regions) before you create resources, and pick different regions if your residency rules require it.

### Run it in three steps

**1. Create the resources.** You need the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) and permission to create resources in a subscription.

```bash
az login
```

```bash
bash days/01-foundations/setup/create-resources.sh
```

The script does steps 3 to 5 for you: it creates one resource group and two Foundry resources (S0), assigns you the speech roles, and writes `.env` if you do not have one. Read it first; it is short.

If you created the resources in the portal, or have existing ones, skip the script and fill in `.env` yourself (see *Two ways to sign in* below).

**2. Install dependencies.**

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

**3. Run the round trip.**

```bash
python days/01-foundations/python/hello_speech.py
```

Expected output:

```
Synthesized 'Hello from Foundry Speech. ...' to out/hello.wav
Recognized: Hello from Foundry Speech. ...
Round trip OK on eastus2 (key sign-in)
```

JavaScript version:

```bash
npm install
```

```bash
node days/01-foundations/javascript/hello_speech.mjs
```

### The code

```python
config = speech_config(settings)  # shared/speech_env.py: key, or keyless through `az login`

# Text to speech, written to a file instead of the speaker
audio_out = speechsdk.audio.AudioOutputConfig(filename=str(wav_path))
synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=audio_out)
result = synthesizer.speak_text_async(TEXT).get()

# Speech to text, read from that file instead of the microphone
audio_in = speechsdk.audio.AudioConfig(filename=str(wav_path))
recognizer = speechsdk.SpeechRecognizer(speech_config=config, audio_config=audio_in)
result = recognizer.recognize_once_async().get()
```

- `SpeechConfig` holds the credentials and defaults. Every Speech SDK sample starts here. The shared helper builds it from `.env` either way: `SpeechConfig(subscription=key, region=region)` with a key, or `SpeechConfig(token_credential=DefaultAzureCredential(), endpoint=...)` without one.
- `AudioOutputConfig` and `AudioConfig` decide where audio goes to and comes from. Swapping the file for the default speaker or microphone is a one-line change.
- `recognize_once_async` returns after the first utterance, which suits a short test. Day 18 covers continuous recognition.
- Always check `result.reason`. A cancelled result carries the real error (wrong key, wrong region, quota) in `cancellation_details`.

### Endpoints you will meet later

| Endpoint | Used by |
|---|---|
| `https://<region>.tts.speech.microsoft.com`, `https://<region>.stt.speech.microsoft.com` | Key + region calls, as today |
| `https://<name>.cognitiveservices.azure.com` | Fast transcription, LLM Speech, batch synthesis, video translation, Entra ID sign-in |
| `https://<name>.services.ai.azure.com` | Voice Live |

`<name>` is the custom subdomain, which the setup script sets to the resource name. It cannot be changed after it is set.

### Two ways to sign in

| | Key | Keyless (Microsoft Entra ID) |
|---|---|---|
| `.env` | `SPEECH_KEY` and `SPEECH_REGION` | `SPEECH_KEY` empty, `SPEECH_RESOURCE_NAME` set |
| You also need | Nothing | `az login`, and a data role on the resource |
| Use it for | A personal sandbox | Company subscriptions, shared resources, production |

Many organisations disable key sign-in by policy. You can check a resource with:

```bash
az cognitiveservices account show --name <name> --resource-group <group> --query properties.disableLocalAuth
```

If that prints `true`, keys will not work and you must sign in keyless. Keyless needs three things:

1. A custom subdomain on the resource (the setup script sets one; it cannot be changed later).
2. A **data role** for you on the resource: **Cognitive Services Speech User** for speech calls, plus **Cognitive Services User** for Voice Live. Owner and Contributor let you manage the resource but not call it, and Contributor cannot assign roles, so you may need to ask the resource owner.
3. `az login` on your machine.

A `401 Authentication error` with keyless sign-in almost always means the data role is missing. See [role-based access control for Speech](https://learn.microsoft.com/azure/ai-services/speech-service/role-based-access-control).

### Guardrails to set today
- **Budget:** in the Azure portal open **Cost Management > Budgets**, scope it to the resource group, and add an alert at 50% and 90%.
- **Limited Access:** if Day 25 (your own voice and face) matters to you, apply now at https://aka.ms/customneural.
- **Clean up:** `az group delete --name rg-speech30` removes everything this program creates.

### Tools you now have

| Tool | Use it for |
|---|---|
| [Foundry portal](https://ai.azure.com) | Playgrounds for speech to text, text to speech, avatar and Voice Live |
| [Speech Studio](https://aka.ms/speechstudio) | Older no-code tools. Needs a standalone Speech resource |
| Speech SDK | Real-time speech in Python, JavaScript, C#, Java, C++, Go, Swift |
| Speech CLI (`spx`) | Quick tests and scripts from the terminal |
| REST APIs | File-based and batch features |

### Variations
- Change `SPEECH_VOICE` in `.env` to `en-GB-SoniaNeural` and run again.
- Run against the secondary region: `python days/01-foundations/python/hello_speech.py --secondary`.
- Change the text to another language. A multilingual voice such as the default will follow it.

### Do it with your agent

```
In this repo, read AGENTS.md and shared/speech_env.py. Write a Python script that
synthesizes a sentence to out/hello.wav with the Azure Speech SDK, transcribes that
file back to text, and prints both. Read the key and region from .env through
shared/speech_env.py. Check result.reason on both calls and print cancellation
details on failure. Do not print the key.
```

### Exercise
Break it on purpose: put a wrong region or resource name in `.env`, run the sample, and read the cancellation details. Knowing what a bad key, a missing role and an unsupported voice look like will save time on every later day.

### Next
- [Day 2 — The speech map](../02-speech-map/README.md)
- Docs: [Speech overview](https://learn.microsoft.com/azure/ai-services/speech-service/overview), [regions](https://learn.microsoft.com/azure/ai-services/speech-service/regions), [quotas and limits](https://learn.microsoft.com/azure/ai-services/speech-service/speech-services-quotas-and-limits)
