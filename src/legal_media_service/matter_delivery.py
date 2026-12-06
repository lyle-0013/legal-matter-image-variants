from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Any


class MatterStage(StrEnum):
    INTAKE = "matter_intake"
    SIGNED_DELIVERY = "signed_document_delivery"
    DEADLINE_FOLLOW_UP = "deadline_follow_up"


@dataclass(frozen=True)
class VariantSpec:
    stage: MatterStage
    aspect: str


LEGAL_VARIANTS = (
    VariantSpec(stage=MatterStage.INTAKE, aspect="4:3"),
    VariantSpec(stage=MatterStage.SIGNED_DELIVERY, aspect="8.5:11"),
    VariantSpec(stage=MatterStage.DEADLINE_FOLLOW_UP, aspect="1:1"),
)


@dataclass
class MatterImageRequest:
    matter_id: str
    image: str
    signed_document_key: str
    response_deadline: date
    as_of: date = field(default_factory=date.today)

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", self.matter_id):
            raise ValueError("matter_id must contain only letters, numbers, underscores, or hyphens")
        if not self.image:
            raise ValueError("image must not be empty")
        if not self.signed_document_key:
            raise ValueError("signed_document_key must not be empty")


@dataclass
class PreparedVariant:
    stage: MatterStage
    aspect: str
    crop: Any


@dataclass
class MatterDeliveryResult:
    matter_id: str
    transformation: Any
    variants: list[PreparedVariant]
    signed_upload: Any
    follow_up_due: bool


def prepare_matter_delivery(
    request: MatterImageRequest,
    gateway: Any,
    *,
    bucket: str,
) -> MatterDeliveryResult:
    gateway.ensure_bucket(bucket)
    variants = [
        PreparedVariant(
            stage=spec.stage,
            aspect=spec.aspect,
            crop=gateway.smart_crop(
                request.image,
                spec.aspect,
                f"crop:{request.matter_id}:{spec.stage.value}",
            ),
        )
        for spec in LEGAL_VARIANTS
    ]
    upload = gateway.presign_delivery(
        bucket,
        request.signed_document_key,
        f"delivery:{request.matter_id}",
    )
    return MatterDeliveryResult(
        matter_id=request.matter_id,
        transformation=None,
        variants=variants,
        signed_upload=upload,
        follow_up_due=request.response_deadline <= request.as_of,
    )
