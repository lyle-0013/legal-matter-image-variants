from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.infrai.cc/v1/",
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=30.0,
            transport=transport,
        )
        self._sleep = sleep

    def close(self) -> None:
        self._http.close()

    def post(self, path: str, body: dict[str, Any]) -> Any:
        for attempt in range(4):
            response = self._http.request(method="POST", url=path, json=body)
            envelope = self._decode(response)
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                self._sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "INFRAI_REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data")
        raise RuntimeError("retry loop ended unexpectedly")

    @staticmethod
    def _decode(response: httpx.Response) -> dict[str, Any]:
        try:
            envelope = response.json()
        except ValueError:
            response.raise_for_status()
            raise RuntimeError("Infrai returned a non-JSON response")
        if not isinstance(envelope, dict):
            raise RuntimeError("Infrai returned an invalid response envelope")
        return envelope

    def create_transformation(self, matter_id: str) -> Any:
        return self.post(
            "image/transformation/create",
            {
                "name": f"legal-matter-{matter_id}",
                "transform": {"operation": "smart_crop"},
                "idempotency_key": f"transform:{matter_id}",
            },
        )

    def smart_crop(self, image: str, aspect: str, request_id: str) -> Any:
        return self.post(
            "image/smart_crop",
            {"image": image, "aspect": aspect, "idempotency_key": request_id},
        )

    def ensure_bucket(self, bucket: str) -> Any:
        try:
            return self.post(
                "storage/bucket/create",
                {"name": bucket, "idempotency_key": f"bucket:{bucket}"},
            )
        except InfraiError as exc:
            if exc.code.endswith("_EXISTS"):
                return {"name": bucket}
            raise

    def presign_delivery(self, bucket: str, key: str, request_id: str) -> Any:
        safe_bucket = quote(bucket, safe="")
        safe_key = quote(key, safe="")
        return self.post(
            f"storage/object/presign/{safe_bucket}/{safe_key}",
            {
                "op": "put",
                "expires_seconds": 900,
                "content_type": "image/jpeg",
                "idempotency_key": request_id,
            },
        )
