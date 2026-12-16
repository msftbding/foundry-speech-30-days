// Load Speech settings from the repo-root .env file and build a SpeechConfig.
//
// Two ways to sign in:
//   Key:      set SPEECH_KEY and SPEECH_REGION.
//   Keyless:  leave SPEECH_KEY empty and set SPEECH_RESOURCE_NAME. The samples then use
//             Microsoft Entra ID through `az login` (DefaultAzureCredential). This is
//             required when key sign-in is disabled on the resource.
import { mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import dotenv from "dotenv";
import * as sdk from "microsoft-cognitiveservices-speech-sdk";

export const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
export const OUT_DIR = resolve(REPO_ROOT, "out");

export function loadSettings({ secondary = false } = {}) {
  dotenv.config({ path: resolve(REPO_ROOT, ".env"), quiet: true });
  const suffix = secondary ? "_2" : "";
  const read = (name) => (process.env[`${name}${suffix}`] ?? "").trim();
  const settings = {
    key: read("SPEECH_KEY"),
    region: read("SPEECH_REGION"),
    resourceName: read("SPEECH_RESOURCE_NAME"),
    voice: (process.env.SPEECH_VOICE ?? "en-US-AvaMultilingualNeural").trim(),
  };
  if (!((settings.key && settings.region) || settings.resourceName)) {
    console.error(
      `Set SPEECH_KEY${suffix} and SPEECH_REGION${suffix}, or SPEECH_RESOURCE_NAME${suffix} ` +
        "for keyless sign-in. Copy .env.example to .env and fill it in (see Day 1)."
    );
    process.exit(1);
  }
  settings.keyless = !settings.key;
  settings.endpoint = `https://${settings.resourceName}.cognitiveservices.azure.com`;
  settings.label = settings.region || settings.resourceName;
  mkdirSync(OUT_DIR, { recursive: true });
  return settings;
}

export async function speechConfig(settings) {
  let config;
  if (settings.keyless) {
    const { DefaultAzureCredential } = await import("@azure/identity");
    config = sdk.SpeechConfig.fromEndpoint(new URL(settings.endpoint), new DefaultAzureCredential());
  } else {
    config = sdk.SpeechConfig.fromSubscription(settings.key, settings.region);
  }
  config.speechSynthesisVoiceName = settings.voice;
  return config;
}

export function authHint(settings) {
  return settings.keyless
    ? "Keyless sign-in failed. Run `az login`, and check that you hold the " +
        "'Cognitive Services Speech User' role on the resource (Contributor is not enough)."
    : "Check the key and region in .env. If key sign-in is disabled on the resource, use keyless sign-in.";
}
