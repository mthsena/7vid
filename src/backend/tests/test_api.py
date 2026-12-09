"""Contas, sessões, dispositivos, projetos, vídeos, catálogo, painel e idiomas da API."""

import httpx

from conftest import BRIEF, login


async def test_google_login_session_and_signout(client: httpx.AsyncClient):
    assert (await client.get("/api/auth/me")).status_code == 401
    me = await login(client)
    assert me["user"]["email"] == "ana@example.com" and me["credits"] == 0 and me["credits_enforced"] is False
    assert (await client.get("/api/auth/me")).status_code == 200
    assert (await client.post("/api/auth/signout")).status_code == 204
    assert (await client.get("/api/auth/me")).status_code == 401


async def test_bearer_token_for_apps_and_signout_all(client: httpx.AsyncClient):
    r = await client.post(
        "/api/auth/google",
        json={"credential": "google-token-bia@example.com"},
        headers={"X-Device-Id": "app-device-123456789"},
    )
    token = r.headers["x-session-token"]
    client.cookies.clear()
    bearer = {"Authorization": f"Bearer {token}"}
    assert (await client.get("/api/auth/me", headers=bearer)).status_code == 200
    assert (await client.post("/api/auth/signout-all", headers=bearer)).status_code == 204
    assert (await client.get("/api/auth/me", headers=bearer)).status_code == 401


async def test_device_required_and_signup_limit_per_device(client: httpx.AsyncClient):
    r = await client.post("/api/auth/google", json={"credential": "google-token-x@example.com"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "device_required"
    device = "shared-device-0000000001"
    await login(client, "a1@example.com", device)
    await login(client, "a2@example.com", device)
    r = await client.post(
        "/api/auth/google",
        json={"credential": "google-token-a3@example.com"},
        headers={"X-Device-Id": device, "Accept-Language": "en-US,en;q=0.9"},
    )
    assert r.status_code == 429
    assert r.json()["error"] == {
        "code": "device_limit",
        "message": "Too many new accounts from this device or network.",
    }
    await login(client, "a1@example.com", device)  # conta existente continua entrando


async def test_projects_crud(client: httpx.AsyncClient):
    await login(client)
    p = (await client.post("/api/projects", json={"name": "  Canal de café  "})).json()
    assert p["name"] == "Canal de café" and p["video_count"] == 0
    dup = await client.post("/api/projects", json={"name": "Canal de café"}, headers={"Accept-Language": "es"})
    assert dup.status_code == 409 and dup.json()["error"]["message"] == "Ya tienes un proyecto con ese nombre."
    assert (await client.patch(f"/api/projects/{p['id']}", json={"name": "Café"})).json()["name"] == "Café"
    await client.post("/api/videos", json={"project_id": p["id"], "brief": BRIEF})
    assert (await client.get("/api/projects")).json()[0]["video_count"] == 1
    assert (await client.delete(f"/api/projects/{p['id']}")).status_code == 204
    assert (await client.get("/api/projects")).json() == []
    assert (await client.get("/api/videos")).json()["total"] == 0


async def test_users_are_isolated(client: httpx.AsyncClient):
    await login(client, "dono@example.com")
    p = (await client.post("/api/projects", json={"name": "Privado"})).json()
    v = (await client.post("/api/videos", json={"project_id": p["id"], "brief": BRIEF})).json()
    client.cookies.clear()
    await login(client, "outro@example.com")
    assert (await client.get(f"/api/videos/{v['id']}")).status_code == 404
    assert (await client.patch(f"/api/projects/{p['id']}", json={"name": "x"})).status_code == 404
    assert (await client.post("/api/videos", json={"project_id": p["id"], "brief": BRIEF})).status_code == 404


async def test_video_brief_is_validated_by_engine(client: httpx.AsyncClient):
    await login(client)
    p = (await client.post("/api/projects", json={"name": "P"})).json()
    bad = await client.post("/api/videos", json={"project_id": p["id"], "brief": {"theme": "x"}})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "invalid_brief"
    brief = {
        **BRIEF,
        "subtitles": {"preset": "karaoke", "file": False},
        "thumbnail": True,
        "thumbnail_style": {"preset": "boxed"},
        "narration_text": "Café é semente.",
    }
    v = (await client.post("/api/videos", json={"project_id": p["id"], "brief": brief})).json()
    assert v["status"] == "draft" and v["title"] == "Café especial"
    eff = v["effective_brief"]
    assert eff["subtitles"]["animation"] == "karaoke" and eff["subtitles"]["file"] is False
    assert eff["thumbnail_style"]["highlight_style"] == "box" and eff["resolution"] == "full_hd"
    no_dest = {**BRIEF, "subtitles": {"burn_in": False, "file": False}}
    r = await client.patch(f"/api/videos/{v['id']}", json={"brief": no_dest})
    assert r.status_code == 422 and "sem destino" in r.json()["error"]["message"]


async def test_catalog_comes_from_engine(client: httpx.AsyncClient):
    cat = (await client.get("/api/catalog/brief")).json()
    assert cat["brief"]["properties"]["resolution"]["enum"] == ["hd", "full_hd", "2k"]
    assert len(cat["presets"]["subtitles"]) == 6 and len(cat["presets"]["thumbnail"]) == 6
    prev = (await client.post("/api/catalog/brief/preview", json={**BRIEF, "subtitles": {"preset": "word"}})).json()
    assert prev["brief"]["subtitles"]["max_words"] == 1 and "subtitles.max_words (modelo word)" in prev["applied"]


async def test_dashboard_and_list_filters(client: httpx.AsyncClient):
    await login(client)
    p = (await client.post("/api/projects", json={"name": "P"})).json()
    for t in ("Um", "Dois", "Três"):
        await client.post("/api/videos", json={"project_id": p["id"], "title": t, "brief": BRIEF})
    assert (await client.get("/api/videos", params={"q": "do"})).json()["total"] == 1
    page = (await client.get("/api/videos", params={"limit": 2})).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    d = (await client.get("/api/dashboard")).json()
    assert d["totals"] == {"videos": 3, "projects": 1, "credits_spent": 0}
    assert (
        d["by_status"]["draft"] == 3
        and d["daily"][0]["created"] == 3
        and d["by_project"] == [{"project": "P", "videos": 3}]
    )
