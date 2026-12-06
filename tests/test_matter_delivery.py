from datetime import date
from typing import Any

from legal_media_service.matter_delivery import MatterImageRequest, prepare_matter_delivery


class RecordingGateway:
    def __init__(self) -> None:
        self.aspects: list[str] = []
        self.bucket: str | None = None

    def create_transformation(self, matter_id: str) -> dict[str, str]:
        raise AssertionError("The workflow must not create an undeletable named transformation")

    def smart_crop(self, image: str, aspect: str, request_id: str) -> dict[str, str]:
        self.aspects.append(aspect)
        return {"asset": f"{request_id}.jpg"}

    def ensure_bucket(self, bucket: str) -> None:
        self.bucket = bucket

    def presign_delivery(self, bucket: str, key: str, request_id: str) -> dict[str, str]:
        return {"url": f"https://upload.example/{bucket}/{key}"}


def test_due_matter_prepares_each_legal_variant_and_signed_delivery() -> None:
    gateway = RecordingGateway()
    request = MatterImageRequest(
        matter_id="MAT-204",
        image="https://files.example/intake-page.jpg",
        signed_document_key="MAT-204/signed-order.jpg",
        response_deadline=date(2026, 9, 12),
        as_of=date(2026, 9, 12),
    )

    result = prepare_matter_delivery(request, gateway, bucket="private-legal-media")

    assert gateway.bucket == "private-legal-media"
    assert result.transformation is None
    assert gateway.aspects == ["4:3", "8.5:11", "1:1"]
    assert [item.stage.value for item in result.variants] == [
        "matter_intake",
        "signed_document_delivery",
        "deadline_follow_up",
    ]
    assert result.follow_up_due is True
    assert result.signed_upload["url"].endswith("MAT-204/signed-order.jpg")

