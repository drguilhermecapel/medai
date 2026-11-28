from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, User
from app.routers.auth import get_current_user
from app.schemas import AuditChainVerifyResponse, AuditEventCreate, AuditLogResponse
from app.services.audit_service import record_audit_event, verify_audit_chain

router = APIRouter(prefix="/audit", tags=["Auditoria Blockchain"])


@router.get("/chain", response_model=List[AuditLogResponse])
async def get_audit_chain(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(AuditLog)
        .order_by(AuditLog.sequence_number.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("/record", response_model=AuditLogResponse, status_code=201)
async def create_audit_event(
    payload: AuditEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return record_audit_event(
        db,
        current_user.id,
        payload.action,
        payload.resource_type,
        payload.resource_id,
        payload.payload,
    )


@router.get("/verify", response_model=AuditChainVerifyResponse)
async def verify_chain(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return verify_audit_chain(db)
