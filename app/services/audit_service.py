import hashlib
import json
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog

GENESIS_PREVIOUS_HASH = "0" * 64


def compute_payload_hash(payload: Optional[Dict[str, Any]]) -> str:
    canonical = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_block_hash(
    sequence_number: int,
    timestamp_iso: str,
    actor_user_id: Optional[int],
    action: str,
    resource_type: str,
    resource_id: Optional[str],
    payload_hash: str,
    previous_hash: str,
) -> str:
    block_data = {
        "sequence_number": sequence_number,
        "timestamp": timestamp_iso,
        "actor_user_id": actor_user_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "payload_hash": payload_hash,
        "previous_hash": previous_hash,
    }
    canonical = json.dumps(block_data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    actor_user_id: Optional[int],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    last_block = db.query(AuditLog).order_by(AuditLog.sequence_number.desc()).first()
    if last_block is None:
        sequence_number = 1
        previous_hash = GENESIS_PREVIOUS_HASH
    else:
        sequence_number = last_block.sequence_number + 1
        previous_hash = last_block.block_hash

    timestamp = datetime.utcnow()
    payload_hash = compute_payload_hash(payload)
    block_hash = compute_block_hash(
        sequence_number=sequence_number,
        timestamp_iso=timestamp.isoformat(),
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        payload_hash=payload_hash,
        previous_hash=previous_hash,
    )

    entry = AuditLog(
        sequence_number=sequence_number,
        timestamp=timestamp,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        payload_hash=payload_hash,
        previous_hash=previous_hash,
        block_hash=block_hash,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def verify_audit_chain(db: Session) -> Dict[str, Any]:
    blocks = db.query(AuditLog).order_by(AuditLog.sequence_number.asc()).all()
    total_blocks = len(blocks)
    expected_previous_hash = GENESIS_PREVIOUS_HASH

    for index, block in enumerate(blocks):
        expected_seq = index + 1
        if block.sequence_number != expected_seq:
            return {"valid": False, "total_blocks": total_blocks, "broken_at": block.sequence_number}
        if block.previous_hash != expected_previous_hash:
            return {"valid": False, "total_blocks": total_blocks, "broken_at": block.sequence_number}

        recomputed_hash = compute_block_hash(
            sequence_number=block.sequence_number,
            timestamp_iso=block.timestamp.isoformat(),
            actor_user_id=block.actor_user_id,
            action=block.action,
            resource_type=block.resource_type,
            resource_id=block.resource_id,
            payload_hash=block.payload_hash,
            previous_hash=block.previous_hash,
        )
        if block.block_hash != recomputed_hash:
            return {"valid": False, "total_blocks": total_blocks, "broken_at": block.sequence_number}

        expected_previous_hash = block.block_hash

    return {"valid": True, "total_blocks": total_blocks, "broken_at": None}
