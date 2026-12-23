"""API round trip: masters -> style -> costing revisions, on a throwaway database."""
import json
from pathlib import Path

import pytest
from fastapi import Depends, Header, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, models
from app import db as app_db
from app import seed as seed_module
from app.main import app

HM = next(s for s in json.loads((Path(__file__).parent / "fixtures" / "legacy_samples.json").read_text())
          if s["source"] == "Costing Structure H&M.xlsx")


def user_from_header(x_user: str | None = Header(None), db: Session = Depends(app_db.get_db)) -> models.User:
    """Stands in for the sign-in, so a test can act as any user by naming them; test_auth.py tests the real one."""
    user = db.scalar(select(models.User).filter_by(username=x_user or ""))
    if user is None or not user.active:
        raise HTTPException(401, "not signed in")
    return user


@pytest.fixture()
def client(monkeypatch, tmp_path):
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    session = sessionmaker(test_engine, expire_on_commit=False)
    for module in (app_db, seed_module):
        monkeypatch.setattr(module, "SessionLocal", session)
        monkeypatch.setattr(module, "engine", test_engine)
    monkeypatch.setattr("app.main.engine", test_engine)
    monkeypatch.setattr("app.routers.styles.UPLOAD_DIR", tmp_path)
    seed_module.seed()
    monkeypatch.setitem(app.dependency_overrides, auth.current_user, user_from_header)
    with TestClient(app) as c:
        c.headers["X-User"] = "maker1"  # works on H&M, Next and George
        yield c


def as_user(username: str) -> dict:
    return {"X-User": username}


def _hm_style(client) -> dict:
    hm = next(c for c in client.get("/api/customers").json() if c["code"] == "HM")
    r = client.post("/api/styles", json={"customer_id": hm["id"], "season": "AW-26", "department": "6564",
                                         "phase": "PHASE 1", "pack_description": HM["description"]})
    assert r.status_code == 201
    return r.json()


def _hm_inputs(**overrides) -> dict:
    c = HM["components"]
    total_sam = sum(s["SAM"] for s in HM["sam"])
    inputs = {
        "fabrics": [{"description": f["item"], "consumption_kg": f["amount"], "rate_per_kg": 1} for f in HM["fabrics"]],
        "fabric_wastage_pct": c["fabric_wastage_pct"],
        "trims": [{"description": "Trims & Acc (legacy total)", "consumption": 1, "rate": c["trims"]}],
        "packing": [{"description": "Packing (legacy total)", "consumption": 1, "rate": c["packing"]}],
        "sam": [{"article": "Gift set", "sam": total_sam}],
        "cpm": c["cmt"] / total_sam,
        "testing": c["testing"],
        "quoted_price_fc": HM["quoted_price_fc"],
    }
    return inputs | overrides


def test_style_gets_fsb_reference(client):
    first, second = _hm_style(client), _hm_style(client)
    assert first["fsb_ref"] == "FSB-AW26-0001"
    assert second["fsb_ref"] == "FSB-AW26-0002"


def test_costing_reproduces_legacy_hm_sheet_with_seeded_terms(client):
    style = _hm_style(client)
    r = client.post(f"/api/styles/{style['id']}/costings/preview", json=_hm_inputs())
    assert r.status_code == 200, r.text
    lines = {line["key"]: line["amount"] for line in r.json()["lines"]}
    for key in ("production_cost", "overhead", "profit", "freight", "fob", "landed"):
        assert lines[key] == pytest.approx(HM["expected"][key], abs=0.01), key


def test_saved_revisions_form_price_log(client):
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/costings"
    assert client.post(url, json={"change_reason": "legacy quote", "inputs": _hm_inputs(), "note": "first quote"}).status_code == 201
    assert client.post(url, json={"change_reason": "legacy quote", "inputs": _hm_inputs(quoted_price_fc=5.70), "note": "buyer counter"}).status_code == 201
    log = client.get(url).json()
    assert [c["revision"] for c in log] == [2, 1]
    assert log[0]["landed_fc"] == pytest.approx(5.70)
    assert log[0]["inputs"]["terms_id"] is not None
    assert log[0]["status"] == "draft"
    assert log[0]["created_by"]["username"] == "maker1"


def test_price_change_creates_new_version(client):
    body = {"code": "PPC-12-6", "short_code": "DY", "name": "Dyeing", "rate_per_kg": 95}
    assert client.post("/api/fabric-processes", json=body).status_code == 403  # makers can't change masters
    created = client.post("/api/fabric-processes", json=body, headers=as_user("admin")).json()
    assert created["version"] == 2
    dyeing = [p for p in client.get("/api/fabric-processes").json() if p["code"] == "PPC-12-6"]
    assert [p["rate_per_kg"] for p in dyeing] == [95]
    history = client.get(f"/api/fabric-processes/{created['id']}/history").json()
    assert [h["rate_per_kg"] for h in history] == [95, 90]


def test_fabric_rate_from_template(client):
    template = next(t for t in client.get("/api/process-templates").json() if t["name"] == "SOLID MEDIUM-HEAT SET")
    r = client.post("/api/fabric-rate", json={"yarn_price": 300, "template_id": template["id"],
                                              "rate_overrides": {"PPC-12-4": 28}})
    assert r.status_code == 200, r.text
    data = r.json()
    # Matches the H&M GF-25-99 breakdown: 31.76 + 18.02 + 98.32 + 8.04.
    assert data["process_amount"] == pytest.approx(156.13, abs=0.01)
    assert data["yarn_qty"] == pytest.approx(1.13415, abs=1e-5)


def test_document_upload(client):
    style = _hm_style(client)
    r = client.post(f"/api/styles/{style['id']}/documents", data={"kind": "techpack"},
                    files={"file": ("GULLI 4PCS.pdf", b"%PDF-1.4 test", "application/pdf")})
    assert r.status_code == 201, r.text
    assert client.get(f"/api/styles/{style['id']}/documents").json()[0]["filename"] == "GULLI 4PCS.pdf"


def test_maker_checker_approval(client):
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/costings"
    client.post(url, json={"change_reason": "legacy quote", "inputs": _hm_inputs(), "note": "first quote"})

    # Only a submitted costing can be checked, and only by a checker.
    assert client.patch(f"{url}/1", json={"status": "approved"}).status_code == 409
    assert client.patch(f"{url}/1", json={"status": "submitted"}).json()["status"] == "submitted"
    assert client.patch(f"{url}/1", json={"status": "approved"}).status_code == 403
    rejected = client.patch(f"{url}/1", json={"status": "rejected"}, headers=as_user("checker1"))
    assert rejected.status_code == 422  # a rejection needs a reason
    rejected = client.patch(f"{url}/1", json={"status": "rejected", "note": "recheck SAM"},
                            headers=as_user("checker1")).json()
    assert rejected["status"] == "rejected"
    assert (rejected["reviewed_by"]["username"], rejected["review_note"]) == ("checker1", "recheck SAM")

    # The maker revises; the checker approves and releases.
    client.post(url, json={"change_reason": "legacy quote", "inputs": _hm_inputs(), "note": "SAM rechecked"})
    client.patch(f"{url}/2", json={"status": "submitted"})
    checker = as_user("checker1")
    assert client.patch(f"{url}/2", json={"status": "approved"}, headers=checker).json()["status"] == "approved"
    assert client.patch(f"{url}/2", json={"status": "released"}, headers=checker).json()["status"] == "released"


def test_checker_cannot_approve_own_costing(client):
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/costings"
    checker = as_user("checker1")
    client.post(url, json={"change_reason": "legacy quote", "inputs": _hm_inputs()}, headers=checker)
    client.patch(f"{url}/1", json={"status": "submitted"}, headers=checker)
    assert client.patch(f"{url}/1", json={"status": "approved"}, headers=checker).status_code == 403


def test_users_only_see_their_customers(client):
    hm_style = _hm_style(client)
    codes = {c["code"] for c in client.get("/api/customers").json()}
    assert codes == {"HM", "NXT", "GEO"}

    other = as_user("maker2")  # Primark and Target only
    assert client.get("/api/styles", headers=other).json() == []
    assert client.get(f"/api/styles/{hm_style['id']}", headers=other).status_code == 403
    primark = next(c for c in client.get("/api/customers", headers=other).json() if c["code"] == "PMK")
    hm_id = hm_style["customer_id"]
    assert client.post("/api/styles", json={"customer_id": hm_id, "season": "AW-26", "pack_description": "x"},
                       headers=other).status_code == 403
    assert client.post("/api/styles", json={"customer_id": primark["id"], "season": "AW-26",
                                             "pack_description": "x"}, headers=other).status_code == 201
    assert len(client.get("/api/styles", headers=as_user("admin")).json()) == 2


def test_requests_need_a_known_user(client):
    assert client.get("/api/styles", headers={"X-User": ""}).status_code == 401
    assert client.get("/api/styles", headers=as_user("nobody")).status_code == 401
    assert client.get("/api/me").json()["role"] == "maker"


def test_style_enquiry_flags(client):
    style = _hm_style(client)
    assert (style["costing_enquiry"], style["submission_3d"], style["sample_development"]) == (True, False, False)
    updated = client.patch(f"/api/styles/{style['id']}", json={"submission_3d": True}).json()
    assert (updated["costing_enquiry"], updated["submission_3d"]) == (True, True)


def test_admin_manages_users(client):
    admin = as_user("admin")
    assert client.get("/api/users").status_code == 403
    primark = next(c for c in client.get("/api/customers", headers=admin).json() if c["code"] == "PMK")
    user = client.post("/api/users", json={"username": "maker3", "name": "Maker 3", "role": "maker",
                                            "customer_ids": [primark["id"]]}, headers=admin).json()
    assert user["customer_ids"] == [primark["id"]]
    assert client.get("/api/customers", headers=as_user("maker3")).json()[0]["code"] == "PMK"
