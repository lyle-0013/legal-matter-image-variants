# Prepare legal matter image variants

```bash
python -m pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
pytest -q
legal-media
```

This service turns one legal-tech image into three predictable crops for matter intake, signed-document delivery, and deadline follow-up. Infrai keeps the image and storage calls under a single `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL. The same key serves both capability groups; there is no second credential for the delivery step.

## The request to run

The executable exposes `POST /matters/prepare` on `127.0.0.1:8000`:

```bash
curl --request POST http://127.0.0.1:8000/matters/prepare \
  --header 'Content-Type: application/json' \
  --data '{
    "matter_id": "MAT-204",
    "image": "https://files.example/intake-page.jpg",
    "signed_document_key": "MAT-204/signed-order.jpg",
    "response_deadline": "2026-09-12",
    "as_of": "2026-09-12"
  }'
```

Expected: `variants` contains `4:3`, `8.5:11`, and `1:1`; `signed_upload` contains the private delivery upload details; and `follow_up_due` is `true` because the deadline has arrived. The service creates the configured storage bucket as its normal setup step before requesting the presigned upload. Set `LEGAL_MEDIA_BUCKET` to choose its name.

## Decision boundary

`prepare_matter_delivery` applies the stage-specific crop policy directly, prepares signed upload access, and decides whether follow-up is due. It does not create a named image transformation, since the supplied contract has no deletion route for that resource; the compatibility response field `transformation` is `null`. The exact deterministic check is:

```bash
pytest -q tests/test_matter_delivery.py
```

The test fixes both dates at `2026-09-12`. It asserts the three legal-workflow stages, their aspect ratios, the private bucket setup, and the due follow-up state. No client image is written to application logs; the service passes only the caller-provided image reference to the media request.

## One operational gotcha

Treat the presigned upload URL as short-lived sensitive data. The example asks for a 15-minute expiry and returns it only to the caller. Keep authorization for `/matters/prepare` at your service boundary, and avoid persisting the URL in matter notes or telemetry.

## Going to production: Legal Matter Image Variants

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Legal Matter Image Variants.

**Account & key**

**Legal Matter Image Variants:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Matter Image Variants: Storage**
- **Legal Matter Image Variants:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legal Matter Image Variants:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
