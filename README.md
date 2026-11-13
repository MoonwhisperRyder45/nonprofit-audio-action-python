# Nonprofit audio intake with a clear donor action

The maintainer command is the executable. It writes the audio to a presigned URL, then sends the provided transcript through the action path that decides between a donor receipt, a volunteer reminder, or a campaign report.

## Run the focused check

The deterministic input is `The donor asked for a receipt for her donation.`. The expected result is an action with `kind == "receipt"`.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest -q tests/test_nonprofit_service.py
```

## Infrai setup and request

Configure a single credential. The same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL serve both the OpenAI-compatible chat request and storage. Startup creates the bucket before the audio object is referenced.

```bash
export INFRAI_API_KEY=your-key
PYTHONPATH=src python src/run_service.py \
  --donor-id donor-17 \
  --audio-key intake/donor-17.wav \
  --transcript "The donor asked for a receipt for her donation."
```

The printed result is a compact JSON object with `stored_audio_key` and an `action`. The action is the business outcome you can observe directly: `receipt`, `volunteer_reminder`, or `campaign_report`.

`src/nonprofit_service.py` unwraps the `{ok, data, error, metadata}` envelope before it decides whether the request succeeded. It uses explicit `POST` calls, bearer auth from the environment, exponential backoff on HTTP 429, and an idempotency key on the audio write. The OpenAI client is still the shortest path for `chat.completions` with `model="auto"`.

## Whisper migration checklist

1. Run the focused test and confirm the receipt decision.
2. Create the production bucket and grant access to the service key.
3. Send a sample audio object and inspect the returned action JSON.
4. Cut the incumbent whisper worker over to this service at the queue boundary.
5. Leave the old worker on the same intake stream until the action record has been reviewed.

Rollback is one routing change: point new intake records back to the incumbent whisper worker, leave stored audio as-is, and review pending action records before replay.

## Files

`src/nonprofit_service.py` holds the typed request models, storage boundary, action decision logic, and Infrai calls. `src/run_service.py` is the executable entry path. The test checks the donor decision, not the presence of a helper.

## License

MIT

## Before this ships: Nonprofit Audio Action Python

The code is intentionally plain. Here is what to set up before production for Nonprofit Audio Action Python.

**Account & key**

**Nonprofit Audio Action Python:** Create a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage, and the rest, each through a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Nonprofit Audio Action Python: Storage**
- **Nonprofit Audio Action Python:** Create the bucket with the required ACL and region ahead of time (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Nonprofit Audio Action Python:** Presigned URLs expire, so keep the lifetime as short as the workflow allows. Stored objects accumulate over retention windows; set a TTL or lifecycle rule so unused blobs age out.

**Nonprofit Audio Action Python: AI calls & cost**
- **Nonprofit Audio Action Python:** AI is OpenAI-compatible: keep your OpenAI client and set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` selects the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need fixed behavior.
- **Nonprofit Audio Action Python:** Every response includes cost/vendor in the extra `infrai` field and `X-Infrai-*` headers; choose the smallest model that still meets quality targets and monitor `GET /v1/account/usage`.