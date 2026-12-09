"""Créditos e Stripe: pacotes, checkout sem chave, webhook assinado e idempotente."""

import hashlib
import hmac
import json
import time

import httpx

from conftest import login


def signed(payload: dict, secret: str = "whsec_test") -> tuple[bytes, str]:
    body = json.dumps(payload).encode()
    t = str(int(time.time()))
    sig = hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()
    return body, f"t={t},v1={sig}"


def completed(user_id: str, credits: int, session_id: str = "cs_test_1", status: str = "paid") -> dict:
    return {
        "id": "evt_1",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": session_id,
                "object": "checkout.session",
                "payment_status": status,
                "metadata": {"user_id": user_id, "credits": str(credits)},
            }
        },
    }


async def test_packages_and_checkout_without_stripe(client: httpx.AsyncClient):
    pk = (await client.get("/api/billing/packages")).json()
    assert pk["currency"] == "usd" and [p["credits"] for p in pk["packages"]] == [5000, 10000, 20000]
    await login(client)
    assert (await client.post("/api/billing/checkout", json={"package": 1234})).status_code == 422
    assert (await client.post("/api/billing/checkout", json={"package": 5000})).status_code == 503


async def test_webhook_credits_once(client: httpx.AsyncClient):
    me = await login(client)
    uid = me["user"]["id"]
    body, sig = signed(completed(uid, 10000))
    for _ in range(2):  # o Stripe pode reenviar o mesmo evento
        r = await client.post("/api/billing/webhook", content=body, headers={"Stripe-Signature": sig})
        assert r.status_code == 200
    bal = (await client.get("/api/billing/balance")).json()
    assert bal["credits"] == 10000 and len(bal["transactions"]) == 1
    assert [n["kind"] for n in (await client.get("/api/notifications")).json()] == ["credits_added"]


async def test_webhook_rejects_bad_signature_and_unpaid(client: httpx.AsyncClient):
    me = await login(client)
    body, _ = signed(completed(me["user"]["id"], 5000))
    _, wrong = signed(completed(me["user"]["id"], 5000), "whsec_other")
    assert (
        await client.post("/api/billing/webhook", content=body, headers={"Stripe-Signature": wrong})
    ).status_code == 400
    body, sig = signed(completed(me["user"]["id"], 5000, "cs_2", status="unpaid"))
    await client.post("/api/billing/webhook", content=body, headers={"Stripe-Signature": sig})
    body, sig = signed(completed(me["user"]["id"], 777, "cs_3"))  # pacote fora da lista
    await client.post("/api/billing/webhook", content=body, headers={"Stripe-Signature": sig})
    assert (await client.get("/api/billing/balance")).json()["credits"] == 0
