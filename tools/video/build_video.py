"""Build a day's video demo from its storyboard.

    python tools/video/build_video.py days/01-foundations
    python tools/video/build_video.py days/01-foundations --silent   # no Azure calls, for layout checks

Reads   days/NN-slug/media/storyboard.json
Writes  days/NN-slug/media/demo.mp4 and poster.jpg

How it works: every beat of the storyboard becomes one still frame (rendered from
tools/video/scene.html with headless Chrome) plus one audio track. The audio is either
narration synthesized with Azure text to speech, or a real output file produced by the
day's sample. Captions are part of the frame. ffmpeg joins the beats.

Requires: ffmpeg, Google Chrome, and (unless --silent) a working .env.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "shared"))

SCENE_HTML = Path(__file__).with_name("scene.html")
CACHE = REPO_ROOT / "out" / "video-cache"
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
]
WIDTH, HEIGHT, FPS = 1920, 1080, 30
PAD = 0.35  # seconds of silence after each beat
VIDEO_ARGS = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS)]
AUDIO_ARGS = ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Command failed: {' '.join(cmd[:4])} ...\n{result.stderr[-1500:]}")
    return result.stdout


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists() or shutil.which(candidate):
            return candidate
    sys.exit("Google Chrome or Chromium is required to render frames.")


def duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip())


def has_video(path: Path) -> bool:
    out = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)])
    return "video" in out


def render_frame(chrome: str, profile: Path, data: dict, png: Path) -> None:
    payload = base64.b64encode(json.dumps(data).encode("utf-8")).decode("ascii")
    run([
        chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
        f"--user-data-dir={profile}", f"--window-size={WIDTH},{HEIGHT}", "--force-device-scale-factor=1",
        "--virtual-time-budget=8000",  # wait for the web fonts before the screenshot
        f"--screenshot={png}", f"{SCENE_HTML.as_uri()}#{payload}",
    ])
    if not png.exists():
        sys.exit(f"Chrome did not write {png}")


def peaks(path: Path, seconds: float, buckets: int = 150) -> list[float]:
    """Peak level per time slice of an audio file, 0 to 1, for the waveform chart in audio scenes."""
    import array

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-t", f"{seconds:.3f}", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if not samples:
        return []
    size = max(1, len(samples) // buckets)
    levels = [max(abs(v) for v in samples[i : i + size]) for i in range(0, size * buckets, size) if samples[i : i + size]]
    top = max(levels) or 1
    return [round(level / top, 3) for level in levels]


class Narrator:
    """Synthesizes narration with Azure text to speech, cached by text and voice."""

    def __init__(self, voice: str | None, silent: bool):
        self.silent = silent
        self.voice = voice
        self.config = None
        CACHE.mkdir(parents=True, exist_ok=True)

    def speak(self, text: str) -> Path:
        if self.silent:
            wav = CACHE / f"silence-{hashlib.sha1(text.encode()).hexdigest()[:12]}.wav"
            if not wav.exists():
                seconds = max(1.5, len(text) / 15)
                run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{seconds:.2f}", str(wav)])
            return wav

        import azure.cognitiveservices.speech as speechsdk
        from speech_env import auth_hint, load_settings, speech_config

        if self.config is None:
            self.settings = load_settings()
            self.config = speech_config(self.settings)
            if self.voice:
                self.config.speech_synthesis_voice_name = self.voice
            self.config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff48Khz16BitMonoPcm
            )
        voice = self.config.speech_synthesis_voice_name
        wav = CACHE / f"say-{hashlib.sha1(f'{voice}|{text}'.encode()).hexdigest()[:16]}.wav"
        if wav.exists():
            return wav
        audio = speechsdk.audio.AudioOutputConfig(filename=str(wav))
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=self.config, audio_config=audio)
        result = synthesizer.speak_text_async(text).get()
        del synthesizer
        if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            wav.unlink(missing_ok=True)
            sys.exit(f"Narration failed: {result.cancellation_details.error_details}\n{auth_hint(self.settings)}")
        return wav


def terminal_lines(scene: dict, silent: bool) -> list[dict]:
    """Terminal scenes show the real captured output of the sample."""
    lines = [{"t": "cmd", "text": scene["command"]}]
    source = REPO_ROOT / scene["output_file"]
    if source.exists():
        text = source.read_text().rstrip("\n").splitlines()
    elif silent:
        text = ["(placeholder: run the sample to capture its real output)"]
    else:
        sys.exit(f"Missing {scene['output_file']}. Run the sample and capture its output first:\n  {scene.get('capture', scene['command'])}")
    ok_prefix = scene.get("ok_prefix")
    for line in text:
        lines.append({"t": "ok" if ok_prefix and line.startswith(ok_prefix) else "out", "text": line})
    return lines


def call_beats(scene: dict, tmp: Path) -> list[dict]:
    """One beat per turn of a recorded call, cut so that every real pause is kept.

    The scene names a recording (call.json next to call.wav, as written by Day 3's agent.py).
    """
    record = REPO_ROOT / scene.pop("recording")
    call = json.loads(record.read_text())
    wav = record.with_suffix(".wav")
    total = duration(wav)
    turns = call["turns"]
    starts = [0.0] + [turn["start"] for turn in turns[1:]] + [total]
    scene["turns"] = turns
    scene["peaks"] = peaks(wav, total, 300)
    scene["seconds"] = round(total, 1)
    beats = []
    for i in range(len(turns)):
        cut = tmp / f"call-{i:02d}.wav"
        run(["ffmpeg", "-y", "-i", str(wav), "-ss", f"{starts[i]:.3f}", "-to", f"{starts[i + 1]:.3f}", str(cut)])
        beats.append({"clip": str(cut), "pad": 0 if i + 1 < len(turns) else PAD, "caption": "",
                      "show": {"shown": i + 1, "from": starts[i] / total, "to": starts[i + 1] / total}})
    return beats


def build(day_dir: Path, silent: bool) -> None:
    media = day_dir / "media"
    board = json.loads((media / "storyboard.json").read_text())
    chrome = find_chrome()
    narrator = Narrator(board.get("narration_voice"), silent)
    base = {
        "section": board["section"],
        "day": board["day"],
        "footer": f"Day {board['day']}, {board['title']}",
        "disclosure": board.get("disclosure", "Narration: AI-generated voice (Foundry Speech)"),
    }

    with tempfile.TemporaryDirectory(prefix="fs30-video-") as tmp_name:
        tmp = Path(tmp_name)
        profile = tmp / "chrome-profile"
        segments: list[Path] = []
        total = 0.0
        index = 0
        for scene in board["scenes"]:
            scene = dict(scene)
            beats = scene.pop("beats", [])
            if scene["type"] == "call":
                beats = beats + call_beats(scene, tmp)
            if scene["type"] == "image":
                scene["image"] = (REPO_ROOT / scene["image"]).as_uri()
            if scene["type"] == "terminal":
                scene["lines"] = terminal_lines(scene, silent)
            for beat in beats:
                index += 1
                data = {**base, **scene, **beat.get("show", {})}
                data["caption"] = beat.get("caption", beat.get("say", ""))
                png = tmp / f"frame-{index:03d}.png"
                segment = tmp / f"seg-{index:03d}.mp4"

                clip = beat.get("clip")
                clip_path = None
                if clip:
                    clip_path = REPO_ROOT / clip
                    if not clip_path.exists():
                        if not silent:
                            sys.exit(f"Missing clip {clip}. Generate the day's demo clips first.")
                        clip_path = narrator.speak(f"placeholder for {clip} " * 4)
                    played = min(duration(clip_path), beat.get("max_seconds", 999))
                    seconds = played + beat.get("pad", PAD)
                    if scene["type"] == "audio":
                        data["peaks"] = peaks(clip_path, played)
                        data["seconds"] = round(played, 1)
                render_frame(chrome, profile, data, png)

                if clip:
                    if has_video(clip_path) and scene["type"] == "video":
                        s = scene["slot"]
                        graph = (
                            f"[1:v]scale={s['w']}:{s['h']}:force_original_aspect_ratio=decrease,"
                            f"pad={s['w']}:{s['h']}:(ow-iw)/2:(oh-ih)/2:color=0xF2F6F9,fps={FPS}[clip];"
                            f"[0:v][clip]overlay={s['x']}:{s['y']}:eof_action=repeat[v];[1:a]apad[a]"
                        )
                        run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-i", str(clip_path),
                             "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", f"{seconds:.3f}",
                             *VIDEO_ARGS, *AUDIO_ARGS, str(segment)])
                    else:
                        run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-i", str(clip_path),
                             "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{seconds:.3f}",
                             "-tune", "stillimage", *VIDEO_ARGS, *AUDIO_ARGS, str(segment)])
                else:
                    wav = narrator.speak(beat["say"])
                    seconds = duration(wav) + PAD + beat.get("hold", 0)
                    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-i", str(wav),
                         "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{seconds:.3f}",
                         "-tune", "stillimage", *VIDEO_ARGS, *AUDIO_ARGS, str(segment)])
                if index == 1:
                    run(["ffmpeg", "-y", "-i", str(png), "-q:v", "3", str(media / "poster.jpg")])
                segments.append(segment)
                total += seconds
                print(f"  beat {index:02d}  {seconds:5.1f}s  {scene['type']:8}  {data['caption'][:60]}")

        listing = tmp / "segments.txt"
        listing.write_text("".join(f"file '{segment}'\n" for segment in segments))
        output = media / ("demo-silent.mp4" if silent else "demo.mp4")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(output)])

    print(f"Wrote {output.relative_to(REPO_ROOT)}  ({duration(output):.1f}s, {index} beats)")
    if total > 95:
        print("Warning: longer than the 90-second target.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a day's video demo from its storyboard.")
    parser.add_argument("day", help="day folder, for example days/01-foundations")
    parser.add_argument("--silent", action="store_true", help="skip Azure calls; use silence and placeholders")
    args = parser.parse_args()
    day_dir = (REPO_ROOT / args.day).resolve()
    if not (day_dir / "media" / "storyboard.json").exists():
        sys.exit(f"No storyboard at {args.day}/media/storyboard.json")
    build(day_dir, args.silent)


if __name__ == "__main__":
    main()
