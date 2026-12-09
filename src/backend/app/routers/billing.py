"""Créditos e pagamento pelo Stripe Checkout.

Preços em USD cadastrados no Stripe (um Price por pacote, IDs em SEVENVID_STRIPE_PRICES); com Adaptive Pricing ligado no
painel do Stripe, o Checkout mostra e cobra na moeda local do cliente. O crédito só entra pelo webhook assinado
(checkout.session.completed com pagamento confirmado), uma vez por sessão de checkout.
"""

import json
from typing import Any

import stripe
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..errors import AppError
from ..models import CreditKind, CreditTransaction, User
from ..schemas import CheckoutIn, CheckoutOut
from ..security import current_user
from ..services import add_credits, balance, notify

router = APIRouter(prefix="/billing", tags=["billing"])


def stripe_client() -> stripe.StripeClient:
    if not settings().stripe_secret_key:
        raise AppError("payments_unavailable", 503)
    return stripe.StripeClient(settings().stripe_secret_key)


@router.get("/packages")
async def packages() -> dict[str, Any]:
    cfg = settings()
    return {
        "currency": "usd",
        "packages": [{"credits": n, "available": n in cfg.stripe_prices} for n in cfg.credit_packages],
    }


@router.get("/balance")
async def credit_balance(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    rows = (
        await db.scalars(
            select(CreditTransaction)
            .where(CreditTransaction.user_id == user.id)
            .order_by(CreditTransaction.created_at.desc())
            .limit(50)
        )
    ).all()
    return {
        "credits": await balance(db, user.id),
        "credits_enforced": settings().credits_enforced,
        "transactions": [
            {
                "id": t.id,
                "amount": t.amount,
                "kind": t.kind,
                "description": t.description,
                "video_id": t.video_id,
                "created_at": t.created_at,
            }
            for t in rows
        ],
    }


@router.post("/checkout", response_model=CheckoutOut)
async def checkout(body: CheckoutIn, user: User = Depends(current_user)) -> CheckoutOut:
    cfg = settings()
    if body.package not in cfg.credit_packages:
        raise AppError("invalid_package", 422)
    price = cfg.stripe_prices.get(body.package)
    if not price:
        raise AppError("payments_unavailable", 503)
    session = stripe_client().v1.checkout.sessions.create(
        params={
            "mode": "payment",
            "line_items": [{"price": price, "quantity": 1}],
            "client_reference_id": user.id,
            "customer_email": user.email,
            "metadata": {"user_id": user.id, "credits": str(body.package)},
            "success_url": f"{cfg.frontend_url}/app/credits?checkout=success",
            "cancel_url": f"{cfg.frontend_url}/app/credits?checkout=cancel",
            "locale": "auto",
        }
    )
    return CheckoutOut(url=session.url or "")


@router.post("/webhook", include_in_schema=False)
async def webhook(request: Request, db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    payload = await request.body()
    try:
        stripe.Webhook.construct_event(
            payload, request.headers.get("stripe-signature"), settings().stripe_webhook_secret
        )
    except (ValueError, stripe.SignatureVerificationError) as e:
        raise AppError("invalid_webhook", 400) from e
    event = json.loads(payload)  # assinatura conferida acima; lido como dict simples (StripeObject não tem .get)
    if event["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        obj = event["data"]["object"]
        if obj.get("payment_status") == "paid":
            meta = obj.get("metadata") or {}
            user_id, credits = meta.get("user_id"), int(meta.get("credits") or 0)
            if user_id and credits in settings().credit_packages and await db.get(User, user_id):
                if await add_credits(
                    db, user_id, credits, CreditKind.purchase, f"stripe:{obj['id']}", f"Pacote de {credits} créditos"
                ):
                    notify(db, user_id, "credits_added", credits=credits)
                await db.commit()
    return {"received": True}
