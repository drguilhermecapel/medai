# -*- coding: utf-8 -*-
"""Rotas de notificações e assinaturas push."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Notification, PushSubscription, User
from app.routers.auth import get_current_user
from app.schemas import (
    NotificationCreate,
    NotificationResponse,
    PushSubscriptionCreate,
    PushSubscriptionResponse,
    UnreadCountResponse,
)

router = APIRouter(prefix="/notifications", tags=["Notificações"])


def _serialize_notification(n: Notification) -> dict:
    return {
        "id": n.id,
        "title": n.title,
        "message": n.message,
        "notificationType": n.notification_type,
        "priority": n.priority,
        "isRead": n.is_read,
        "createdAt": n.created_at.isoformat() if n.created_at else None,
    }


@router.get("/")
@router.get("", include_in_schema=False)
def list_notifications(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    unread_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista notificações do usuário autenticado."""
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read == False)  # noqa: E712
    items = query.order_by(Notification.created_at.desc()).offset(offset).limit(limit).all()
    return {"notifications": [_serialize_notification(n) for n in items]}


@router.get("/unread-count", response_model=UnreadCountResponse)
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna a contagem de notificações não lidas do usuário."""
    count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)  # noqa: E712
        .count()
    )
    return {"unread_count": count}


@router.post("/", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
def create_notification(
    payload: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cria uma notificação persistente para o usuário autenticado."""
    notif = Notification(
        user_id=current_user.id,
        title=payload.title,
        message=payload.message,
        notification_type=payload.notification_type,
        priority=payload.priority,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return NotificationResponse(
        id=notif.id,
        title=notif.title,
        message=notif.message,
        notificationType=notif.notification_type,
        priority=notif.priority,
        isRead=notif.is_read,
        createdAt=notif.created_at,
    )


@router.post("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Marca uma notificação do usuário como lida."""
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificação não encontrada")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return {"status": "ok", "id": notif.id, "isRead": notif.is_read}


@router.post("/push/subscribe", response_model=PushSubscriptionResponse, status_code=status.HTTP_201_CREATED)
def subscribe_push(
    payload: PushSubscriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Salva ou atualiza uma assinatura Web Push para o usuário autenticado."""
    sub = db.query(PushSubscription).filter(PushSubscription.endpoint == payload.endpoint).first()
    if sub:
        sub.user_id = current_user.id
        sub.p256dh = payload.keys.p256dh
        sub.auth = payload.keys.auth
    else:
        sub = PushSubscription(
            user_id=current_user.id,
            endpoint=payload.endpoint,
            p256dh=payload.keys.p256dh,
            auth=payload.keys.auth,
        )
        db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.get("/push/subscriptions", response_model=List[PushSubscriptionResponse])
def list_push_subscriptions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista assinaturas Web Push do usuário autenticado."""
    return db.query(PushSubscription).filter(PushSubscription.user_id == current_user.id).all()


@router.delete("/push/unsubscribe")
def unsubscribe_push(
    endpoint: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove uma assinatura Web Push do usuário autenticado."""
    sub = (
        db.query(PushSubscription)
        .filter(PushSubscription.endpoint == endpoint, PushSubscription.user_id == current_user.id)
        .first()
    )
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assinatura push não encontrada")
    db.delete(sub)
    db.commit()
    return {"status": "unsubscribed", "endpoint": endpoint}
