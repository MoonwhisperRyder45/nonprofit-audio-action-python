from __future__ import annotations

import os
import time
from typing import Literal

import requests
from openai import OpenAI
from pydantic import BaseModel, Field


INFRAI_BASE_URL = "https://api.infrai.cc/v1"


class AudioIntake(BaseModel):
    donor_id: str = Field(min_length=1)
    audio_key: str = Field(min_length=1)
    transcript: str = Field(min_length=1)


class Action(BaseModel):
    kind: Literal["receipt", "volunteer_reminder", "campaign_report"]
    recipient: str
    body: str


class ServiceResult(BaseModel):
    stored_audio_key: str
    action: Action


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: object, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code, self.detail, self.status = code, detail, status


def _key() -> str:
    value = os.environ.get("INFRAI_API_KEY")
    if not value:
        raise RuntimeError("Set INFRAI_API_KEY before running the service")
    return value


def _request(method: str, path: str, body: dict) -> dict:
    headers = {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"}
    for attempt in range(3):
        response = requests.request(method, INFRAI_BASE_URL + path, headers=headers, json=body, timeout=30)
        envelope = response.json()
        if envelope.get("ok"):
            return envelope["data"]
        if response.status_code == 429 and attempt < 2:
            retry_after = response.headers.get("Retry-After")
            time.sleep(float(retry_after) if retry_after else 2**attempt)
            continue
        error = envelope.get("error", {})
        raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
    raise RuntimeError("request retry limit reached")


def ensure_bucket(bucket: str) -> None:
    _request("POST", "/storage/bucket/create", {"name": bucket})


def presign_audio(bucket: str, key: str) -> str:
    data = _request(
        "POST",
        f"/storage/object/presign/{bucket}/{key}",
        {"op": "put", "content_type": "audio/wav", "expires_seconds": 900, "idempotency_key": f"audio:{bucket}:{key}"},
    )
    return data["url"]


def choose_action(transcript: str, recipient: str) -> Action:
    normalized = transcript.lower()
    if "receipt" in normalized or "donation" in normalized:
        return Action(kind="receipt", recipient=recipient, body="Send the donor a receipt.")
    if "volunteer" in normalized or "shift" in normalized:
        return Action(kind="volunteer_reminder", recipient=recipient, body="Send the volunteer a shift reminder.")
    return Action(kind="campaign_report", recipient=recipient, body="Add this note to the campaign report.")


def transcribe_and_act(intake: AudioIntake, bucket: str = "nonprofit-audio") -> ServiceResult:
    ensure_bucket(bucket)
    presign_audio(bucket, intake.audio_key)
    ai = OpenAI(base_url="https://api.infrai.cc/v1", api_key=_key())
    ai.chat.completions.create(
        model="auto",
        messages=[{"role": "user", "content": f"Classify this nonprofit transcript: {intake.transcript}"}],
    )
    return ServiceResult(stored_audio_key=intake.audio_key, action=choose_action(intake.transcript, intake.donor_id))
