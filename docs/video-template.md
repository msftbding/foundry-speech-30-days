# Video demo template

Every day ships with one video, 60–90 seconds, recorded from that day's working sample. A business reader should understand the value with the sound off; a developer should see that it is real.

## Structure

| Time | Beat | On screen |
|---|---|---|
| 0:00–0:05 | Title | Day number, title, and the outcome line from the day page |
| 0:05–0:15 | The problem | One sentence and one picture of how it is done today |
| 0:15–1:05 | The demo | The sample running, uncut where possible. Captions for everything spoken |
| 1:05–1:20 | The result | The number from the business lane, and what it cost to run |
| 1:20–1:30 | Next step | "Read the playbook" and "Run the code" with the day's link |

## Rules

- **Real output only.** Record the sample actually running. Do not speed up responses in a voice-agent demo; if you trim waiting time elsewhere, show a "trimmed" label.
- **Captions always.** Burn in captions for speech, both human and synthesized.
- **Label AI voices and avatars** on screen the first time they appear.
- **Label preview features** as preview.
- **No keys, subscription IDs or personal data** on screen. Use the demo resource names.
- **One idea per video.** If the day has two builds, record the stronger one and mention the other on the page.

## Format

- 1920×1080, 30 fps, MP4 (H.264, AAC).
- Save as `days/NN-slug/media/demo.mp4`, with a poster frame `poster.jpg`.
- Keep raw recordings in `days/NN-slug/media/raw/` (ignored by git).
- Add the shot list as `days/NN-slug/media/shotlist.md` before recording.

## Shot list (copy into each day)

```markdown
# Day NN shot list

Outcome line:
The number:

| # | Beat | What is shown | What is said or captioned | Seconds |
|---|---|---|---|---|
| 1 | Title | | | 5 |
| 2 | Problem | | | 10 |
| 3 | Demo | | | 50 |
| 4 | Result | | | 15 |
| 5 | Next step | | | 10 |

Sample command to record:
Input audio or video used:
```

## Checklist before publishing

- [ ] Under 90 seconds
- [ ] Captions present and correct
- [ ] AI voice or avatar labelled
- [ ] Preview features labelled
- [ ] No secrets or personal data visible
- [ ] Number on screen matches the day page and has a source
- [ ] `site/days.js` updated with the video path
