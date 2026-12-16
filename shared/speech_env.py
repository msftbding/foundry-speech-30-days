"""Load Speech settings from the repo-root .env file and build a SpeechConfig.

Two ways to sign in:
  * Key:      set SPEECH_KEY and SPEECH_REGION.
  * Keyless:  leave SPEECH_KEY empty and set SPEECH_RESOURCE_NAME. The samples then
              use Microsoft Entra ID through `az login` (DefaultAzureCredential).
              This is required when key sign-in is disabled on the resource.

Usage:
    from speech_env import load_settings, speech_config
    settings = load_settings()                 # primary resource
    settings = load_settings(secondary=True)   # secondary resource
    config = speech_config(settings)
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "out"
TOKEN_SCOPE = "https://cognitiveservices.azure.com/.default"


@dataclass(frozen=True)
class SpeechSettings:
    key: str
    region: str
    resource_name: str
    voice: str

    @property
    def keyless(self) -> bool:
        return not self.key

    @property
    def endpoint(self) -> str:
        return f"https://{self.resource_name}.cognitiveservices.azure.com"

    @property
    def label(self) -> str:
        return self.region or self.resource_name


def load_settings(secondary: bool = False) -> SpeechSettings:
    load_dotenv(REPO_ROOT / ".env")
    suffix = "_2" if secondary else ""
    settings = SpeechSettings(
        key=os.getenv(f"SPEECH_KEY{suffix}", "").strip(),
        region=os.getenv(f"SPEECH_REGION{suffix}", "").strip(),
        resource_name=os.getenv(f"SPEECH_RESOURCE_NAME{suffix}", "").strip(),
        voice=os.getenv("SPEECH_VOICE", "en-US-AvaMultilingualNeural").strip(),
    )
    if not ((settings.key and settings.region) or settings.resource_name):
        sys.exit(
            f"Set SPEECH_KEY{suffix} and SPEECH_REGION{suffix}, or SPEECH_RESOURCE_NAME{suffix} "
            "for keyless sign-in. Copy .env.example to .env and fill it in (see Day 1)."
        )
    OUT_DIR.mkdir(exist_ok=True)
    return settings


def credential():
    """Entra ID credential for keyless sign-in (uses `az login` on a developer machine)."""
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()


def speech_config(settings: SpeechSettings):
    import azure.cognitiveservices.speech as speechsdk

    if settings.keyless:
        config = speechsdk.SpeechConfig(token_credential=credential(), endpoint=settings.endpoint)
    else:
        config = speechsdk.SpeechConfig(subscription=settings.key, region=settings.region)
    config.speech_synthesis_voice_name = settings.voice
    return config


def auth_hint(settings: SpeechSettings) -> str:
    if settings.keyless:
        return (
            "Keyless sign-in failed. Run `az login`, and check that you hold the "
            "'Cognitive Services Speech User' role on the resource (Contributor is not enough)."
        )
    return "Check the key and region in .env. If key sign-in is disabled on the resource, use keyless sign-in."
