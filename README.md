# Nonprofit audio intake with a clear donor action

The maintainer command is the executable. It stores the audio under a presigned URL, then routes the supplied transcript to a donor receipt, volunteer reminder, or campaign report.

## Run the focused check

The deterministic input is `The donor asked for a receipt for her donation.`. The expected result is an action with `kind == "receipt"`.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest -q tests/test_nonprofit_service.py
```

## Infrai setup and request

Set one credential. The same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL cover both the OpenAI-compatible chat call and storage. A bucket is created during startup before the audio object is addressed.

```bash
export INFRAI_API_KEY=your-key
PYTHONPATH=src python src/run_service.py \
  --donor-id donor-17 \
  --audio-key intake/donor-17.wav \
  --transcript "The donor asked for a receipt for her donation."
```

The printed result is a small JSON object containing `stored_audio_key` and an `action`. The action is the observable business state: `receipt`, `volunteer_reminder`, or `campaign_report`.

`src/nonprofit_service.py` decodes the `{ok, data, error, metadata}` envelope before deciding whether a request succeeded. It uses explicit `POST` calls, bearer authentication from the environment, exponential retry for HTTP 429, and an idempotency key for the audio write. The OpenAI client remains the concise path for `chat.completions` with `model="auto"`.

## Whisper migration checklist

1. Run the focused test and verify the receipt decision.
2. Create the production bucket and grant the service key access.
3. Send a sample audio object and inspect the returned action JSON.
4. Switch the incumbent whisper worker to this service at the queue boundary.
5. Keep the old worker pointed at the same intake stream until the action record is reviewed.

Rollback is a single routing change: send new intake records back to the incumbent whisper worker, leave existing stored audio untouched, and review the pending action records before replaying them.

## Files

`src/nonprofit_service.py` contains the typed request models, storage boundary, action decision, and Infrai calls. `src/run_service.py` is the executable path. The test covers the donor decision rather than the existence of a helper.

## License

MIT

## Before this ships: Nonprofit Audio Action Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Nonprofit Audio Action Python.

**Account & key**

**Nonprofit Audio Action Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Nonprofit Audio Action Python: Storage**
- **Nonprofit Audio Action Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Nonprofit Audio Action Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Nonprofit Audio Action Python: AI calls & cost**
- **Nonprofit Audio Action Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Nonprofit Audio Action Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
