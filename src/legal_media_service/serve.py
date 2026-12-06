from __future__ import annotations

import os

import uvicorn
from fastapi import FastAPI, HTTPException

from .infrai_client import InfraiClient, InfraiError
from .matter_delivery import MatterDeliveryResult, MatterImageRequest, prepare_matter_delivery

app = FastAPI(title="Legal matter image variants")


@app.post("/matters/prepare", response_model=MatterDeliveryResult)
def prepare(request: MatterImageRequest) -> MatterDeliveryResult:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="INFRAI_API_KEY is required")
    client = InfraiClient(api_key)
    try:
        return prepare_matter_delivery(
            request,
            client,
            bucket=os.environ.get("LEGAL_MEDIA_BUCKET", "legal-matter-delivery"),
        )
    except InfraiError as exc:
        caller_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=caller_status, detail=exc.detail) from exc
    finally:
        client.close()


def main() -> None:
    uvicorn.run("legal_media_service.serve:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()

