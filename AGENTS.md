# Notes for coding agents

- Each day lives in `days/NN-slug/` and follows `days/_template/README.md`. Keep both lanes (Business, Developer) on every day.
- Samples read configuration from the repo-root `.env` through `shared/`. Never hard-code keys, and never ask the user to paste a key into chat.
- Samples must run without a microphone unless the day says otherwise: use audio files in `shared/audio/` or synthesize the input first.
- Write generated audio and video to `out/` (ignored by git).
- Call the product "Foundry Speech", not "Azure Speech". Leave API values such as `azure-speech` and `azure-standard` as they are. Use current names: "Microsoft Foundry", "Foundry resource", "custom voice". Do not use speaker recognition, intent recognition or custom commands; they are retired.
- Mark preview features as preview on the day page and in `site/days.js`.
- When a day is added or its status changes, update `site/days.js`.
