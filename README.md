# Foundry Speech in 30 Days

Thirty short lessons that show what Azure Speech in Foundry Tools can do, why it matters to a business, and how to build it. Each day has a video demo, a playbook page for decision makers, and runnable code for developers.

Status: in progress. Days 1–3 are written; the rest are listed on the site as planned.

## Who it is for

- **Business decision makers:** read the *Business lane* of each day (scenario, before and after, cost, trust).
- **Developers:** follow the *Developer lane* (run it in three steps, then read the code).
- **Field and partners:** each day ends its business lane with a talk track and discovery questions.

## The 30 days

| Section | Days |
|---|---|
| Foundations | 1–2 |
| Converse: voice agents | 3–7 |
| Speak: text to speech | 8–11 |
| Show: avatar | 12–14 |
| Translate | 15–17 |
| Listen: speech to text | 18–24 |
| Your own voice and face | 25 |
| Ship | 26–30 |

Days stand alone. Do Day 1 first, then start anywhere.

## Quick start

1. Complete [Day 1](days/01-foundations/README.md) to create your Azure resources.
2. Copy `.env.example` to `.env` and fill in the values Day 1 gives you.
3. Install dependencies and run the first sample:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python days/01-foundations/python/hello_speech.py
```

For JavaScript:

```bash
npm install
node days/01-foundations/javascript/hello_speech.mjs
```

Or open the repo in a dev container (`.devcontainer/`), which installs both.

## Browse the gallery

```bash
python3 serve.py
```

Then open http://localhost:5190/site/. The script serves only `site/` and `days/`, so `.env` is never exposed.

## Layout

```
days/NN-slug/     README.md (both lanes), python/, javascript/, media/
days/_template/   copy this to start a new day
docs/             video demo template and recording guide
shared/           helpers used by more than one day
site/             static gallery of the 30 days
```
