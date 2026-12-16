// Day 3: ask the voice agent one question. No microphone needed.
//
// Run from the repo root:
//   node days/03-first-voice-agent/javascript/agent.mjs
//   node days/03-first-voice-agent/javascript/agent.mjs "What time is breakfast?"
//
// Uses the same agent.json as the Python samples. Writes the answer to out/day03/answer.wav.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { relative, resolve } from "node:path";
import { VoiceLiveClient } from "@azure/ai-voicelive";
import { AzureKeyCredential } from "@azure/core-auth";
import * as sdk from "microsoft-cognitiveservices-speech-sdk";
import { authHint, loadSettings, OUT_DIR, REPO_ROOT, speechConfig } from "../../../shared/speechEnv.mjs";

const agent = JSON.parse(readFileSync(new URL("../agent.json", import.meta.url)));
const question = process.argv[2] ?? "Hi. Can I leave my bags with you after I check out?";
const CHUNK = 4800; // 100 ms of 24 kHz, 16-bit, mono audio
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

const settings = loadSettings();
if (!settings.resourceName) {
  console.error("Set SPEECH_RESOURCE_NAME in .env: Voice Live uses the resource's own endpoint.");
  process.exit(1);
}

async function synthesizeGuest(text) {
  const config = await speechConfig(settings);
  config.speechSynthesisVoiceName = "en-US-AndrewMultilingualNeural";
  config.speechSynthesisOutputFormat = sdk.SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm;
  const synthesizer = new sdk.SpeechSynthesizer(config, null);
  try {
    const result = await new Promise((done, fail) => synthesizer.speakTextAsync(text, done, fail));
    if (result.reason !== sdk.ResultReason.SynthesizingAudioCompleted) throw new Error(result.errorDetails);
    return Buffer.from(result.audioData);
  } finally {
    synthesizer.close();
  }
}

function wav(pcm, rate = 24000) {
  const header = Buffer.alloc(44);
  header.write("RIFF", 0); header.writeUInt32LE(36 + pcm.length, 4); header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16); header.writeUInt16LE(1, 20); header.writeUInt16LE(1, 22);
  header.writeUInt32LE(rate, 24); header.writeUInt32LE(rate * 2, 28);
  header.writeUInt16LE(2, 32); header.writeUInt16LE(16, 34);
  header.write("data", 36); header.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([header, pcm]);
}

async function credential() {
  if (!settings.keyless) return new AzureKeyCredential(settings.key);
  const { DefaultAzureCredential } = await import("@azure/identity");
  return new DefaultAzureCredential();
}

let session;
try {
  const guest = await synthesizeGuest(question);
  const client = new VoiceLiveClient(`https://${settings.resourceName}.services.ai.azure.com`, await credential());
  session = client.createSession(agent.model);

  const answer = [];
  let finish, fail, ready;
  const answered = new Promise((done, reject) => { finish = done; fail = reject; });
  const configured = new Promise((done) => { ready = done; });

  session.subscribe({
    onSessionUpdated: async () => ready(),
    onConversationItemInputAudioTranscriptionCompleted: async (event) => console.log(`Guest: ${event.transcript.trim()}`),
    onResponseAudioDelta: async (event) => { answer.push(Buffer.from(event.delta)); },
    onResponseAudioTranscriptDone: async (event) => console.log(`Agent: ${event.transcript.trim()}`),
    onResponseDone: async () => finish(),
    onServerError: async (event) => fail(new Error(event.error.message)),
    onError: async (event) => fail(event.error),
  });
  await session.connect();
  await session.updateSession({
    modalities: ["text", "audio"],
    instructions: agent.instructions.join("\n"),
    voice: agent.voice,
    turnDetection: { type: "azure_semantic_vad" },
    inputAudioNoiseReduction: { type: "azure_deep_noise_suppression" },
    inputAudioTranscription: { model: "azure-speech", language: "en-US" },
  });
  await Promise.race([configured, answered]);

  // The question, then silence, so the service can tell that the guest has finished.
  const audio = Buffer.concat([guest, Buffer.alloc(CHUNK * 20)]);
  for (let offset = 0; offset < audio.length; offset += CHUNK) {
    await session.sendAudio(new Uint8Array(audio.subarray(offset, offset + CHUNK)));
    await sleep(100);
  }
  const timeout = setTimeout(() => fail(new Error("no answer within 30 seconds")), 30000);
  await answered;
  clearTimeout(timeout);
  if (!answer.length) throw new Error("the agent returned no audio");

  mkdirSync(resolve(OUT_DIR, "day03"), { recursive: true });
  const path = resolve(OUT_DIR, "day03", "answer.wav");
  writeFileSync(path, wav(Buffer.concat(answer)));
  console.log(`Saved ${relative(REPO_ROOT, path)} (${agent.model})`);
} catch (error) {
  console.error(`The call failed: ${error.message}\n${authHint(settings)}`);
  process.exitCode = 1;
} finally {
  await session?.dispose();
}
