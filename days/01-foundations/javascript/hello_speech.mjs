// Day 1: round trip. Synthesize a sentence to a WAV file, then transcribe it back.
//
// Run from the repo root:
//   node days/01-foundations/javascript/hello_speech.mjs
//   node days/01-foundations/javascript/hello_speech.mjs --secondary
import { readFileSync, writeFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import * as sdk from "microsoft-cognitiveservices-speech-sdk";
import { authHint, loadSettings, OUT_DIR, REPO_ROOT, speechConfig } from "../../../shared/speechEnv.mjs";

const TEXT =
  "Hello from Foundry Speech. This sentence was written, spoken, and heard by one service.";

function synthesize(config, wavPath) {
  return new Promise((resolvePromise, reject) => {
    // No audio output device: the result carries the audio, and we write the file ourselves.
    const synthesizer = new sdk.SpeechSynthesizer(config, null);
    synthesizer.speakTextAsync(
      TEXT,
      (result) => {
        synthesizer.close();
        if (result.reason === sdk.ResultReason.SynthesizingAudioCompleted) {
          writeFileSync(wavPath, Buffer.from(result.audioData));
          resolvePromise();
        } else {
          reject(new Error(`Synthesis failed: ${result.errorDetails}`));
        }
      },
      (error) => {
        synthesizer.close();
        reject(new Error(String(error)));
      }
    );
  });
}

function recognize(config, wavPath) {
  return new Promise((resolvePromise, reject) => {
    const audioIn = sdk.AudioConfig.fromWavFileInput(readFileSync(wavPath));
    config.speechRecognitionLanguage = "en-US";
    const recognizer = new sdk.SpeechRecognizer(config, audioIn);
    recognizer.recognizeOnceAsync(
      (result) => {
        recognizer.close();
        if (result.reason === sdk.ResultReason.RecognizedSpeech) {
          resolvePromise(result.text);
        } else if (result.reason === sdk.ResultReason.NoMatch) {
          reject(new Error("No speech could be recognized in the file."));
        } else {
          const details = sdk.CancellationDetails.fromResult(result);
          reject(new Error(`Cancelled: ${details.errorDetails}`));
        }
      },
      (error) => {
        recognizer.close();
        reject(new Error(String(error)));
      }
    );
  });
}

const settings = loadSettings({ secondary: process.argv.includes("--secondary") });
const config = await speechConfig(settings); // key, or keyless through `az login`
// The JavaScript SDK writes MP3 by default; ask for WAV so the file can be read back.
config.speechSynthesisOutputFormat = sdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm;

const wavPath = resolve(OUT_DIR, "hello.wav");
try {
  await synthesize(config, wavPath);
  console.log(`Synthesized '${TEXT}' to ${relative(REPO_ROOT, wavPath)}`);
  console.log(`Recognized: ${await recognize(config, wavPath)}`);
  console.log(`Round trip OK on ${settings.label} (${settings.keyless ? "keyless" : "key"} sign-in)`);
} catch (error) {
  console.error(`${error.message}\n${authHint(settings)}`);
  process.exit(1);
}
