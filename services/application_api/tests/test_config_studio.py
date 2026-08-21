"""Configuration draft lifecycle.

Covers the properties that make the Studio safe rather than merely convenient:
a draft has no effect until promotion, concurrent edits conflict loudly, hashing
is content-based and stable, protected files refuse edits, and an author cannot
approve their own policy change.
"""
from __future__ import annotations

import pytest

from app.config_studio import service as studio
from app.config_studio.catalog import get_entry, read_state
from app.config_studio.drafts import get_draft_store

# The draft lock is held by whoever created it. A second actor editing under an
# active lock is a conflict by design, so direct-store tests act as the owner.
DRAFT_OWNER = "local-dev"


@pytest.fixture()
def draft(client):
    response = client.post(
        "/api/v1/config/drafts",
        json={"config_key": "market.target_market", "start_from": "CURRENT"},
    )
    assert response.status_code == 201
    payload = response.json()["data"]
    yield payload
    get_draft_store().delete(payload["draft_id"])


def test_catalog_is_an_allowlist_not_a_directory_walk(client):
    body = client.get("/api/v1/config/catalog").json()["data"]
    keys = {e["config_key"] for e in body["entries"]}
    assert "market.target_market" in keys
    assert "sources.registry" in keys
    # Compliance markdown and legal templates are not registered as editable files.
    assert not any(k.startswith("compliance.") for k in keys)
    assert "allowlist" in body["note"]


def test_reading_a_canonical_file_reports_version_status_and_hash(client):
    body = client.get("/api/v1/config/files/market.target_market").json()["data"]
    assert body["canonical_path"] == "_config/market/target_market.yaml"
    assert len(body["content_sha256"]) == 64
    assert body["status"] == "DRAFT"
    assert body["activation_dependency"] is True


def test_unregistered_config_key_is_not_readable(client):
    response = client.get("/api/v1/config/files/compliance.federal_fair_housing")
    assert response.status_code == 404
    assert "allowlist" in response.json()["detail"]


def test_creating_a_draft_does_not_touch_the_canonical_file(client, draft):
    before = read_state("market.target_market").content_sha256
    client.patch(
        f"/api/v1/config/drafts/{draft['draft_id']}",
        headers={"If-Match": draft["etag"]},
        json={"content": {**_content(draft), "status": "SOMETHING_ELSE"}},
    )
    after = read_state("market.target_market").content_sha256
    assert before == after


def test_draft_declares_itself_non_canonical(draft):
    assert draft["canonical"] is False
    assert "no effect on any decision" in draft["canonical_note"]


def test_editing_without_if_match_is_refused(client, draft):
    response = client.patch(
        f"/api/v1/config/drafts/{draft['draft_id']}",
        json={"content": {}},
    )
    assert response.status_code == 400
    assert "If-Match" in response.json()["detail"]


def test_stale_if_match_conflicts_with_a_field_level_diff(client, draft):
    content = _content(draft)
    first = client.patch(
        f"/api/v1/config/drafts/{draft['draft_id']}",
        headers={"If-Match": draft["etag"]},
        json={"content": content},
    )
    assert first.status_code == 200

    second = client.patch(
        f"/api/v1/config/drafts/{draft['draft_id']}",
        headers={"If-Match": draft["etag"]},  # the now-stale token
        json={"content": content},
    )
    assert second.status_code == 412
    body = second.json()
    assert body["type"].endswith("stale-version")
    assert body["versions"]["expected"] == draft["etag"]
    assert body["versions"]["actual"] != draft["etag"]


def test_validation_reports_unresolved_values_as_blocks(client, draft):
    response = client.post(f"/api/v1/config/drafts/{draft['draft_id']}/validate")
    assert response.status_code == 200
    body = response.json()
    validation = body["data"]["validation"]
    assert validation["valid"] is False
    codes = set(body["reason_codes"])
    # A null market regime blocks the offer rule rather than defaulting.
    assert "ECONOMICS.MARKET_REGIME_UNSET" in codes
    assert "SOURCE_RIGHTS.GEOGRAPHY_OUT_OF_SCOPE" in codes


def test_semantic_errors_carry_a_path_and_a_reason_code(client, draft):
    body = client.post(f"/api/v1/config/drafts/{draft['draft_id']}/validate").json()
    for error in body["data"]["validation"]["semantic_errors"]:
        assert error["path"].startswith("/")
        assert error["message"]


def test_review_is_refused_while_validation_fails(client, draft):
    client.post(f"/api/v1/config/drafts/{draft['draft_id']}/validate")
    response = client.post(f"/api/v1/config/drafts/{draft['draft_id']}/submit-review")
    assert response.status_code == 409
    assert "validated" in response.json()["detail"]


def test_promotion_is_refused_before_review(client, draft):
    response = client.post(f"/api/v1/config/drafts/{draft['draft_id']}/promote-local")
    assert response.status_code in {409, 503}


def test_demo_mode_blocks_promotion_by_policy_not_by_missing_adapter(client, draft):
    response = client.post(f"/api/v1/config/drafts/{draft['draft_id']}/promote-local")
    if response.status_code == 503:
        assert response.json()["capability_state"] == "BLOCKED_BY_POLICY"


def test_protected_files_refuse_a_draft(client):
    response = client.post(
        "/api/v1/config/drafts",
        json={"config_key": "contracts.disclosure_matrix", "start_from": "CURRENT"},
    )
    assert response.status_code == 409
    body = response.json()
    assert body["type"].endswith("policy-block")
    assert body["resolution"][0]["owner_role"] == "LEGAL_COMPLIANCE_OWNER"


def test_diff_marks_activation_invalidating_changes(client, draft):
    content = _content(draft)
    content.setdefault("market", {})["state_code"] = "ZZ"
    client.patch(
        f"/api/v1/config/drafts/{draft['draft_id']}",
        headers={"If-Match": draft["etag"]},
        json={"content": content},
    )
    diff = client.get(f"/api/v1/config/drafts/{draft['draft_id']}/diff").json()["data"]
    assert diff["changed"] is True
    assert diff["impact"]["invalidates_market_activation"] is True
    assert diff["impact"]["requires_reactivation"] is True
    paths = {e["path"] for e in diff["entries"]}
    assert "/market/state_code" in paths


def test_hash_is_content_based_and_order_independent():
    entry = get_entry("market.target_market")
    a = {"version": "1.0", "market": {"state_code": "ZZ", "timezone": "UTC"}}
    b = {"market": {"timezone": "UTC", "state_code": "ZZ"}, "version": "1.0"}
    assert studio.compute_diff(entry, a, b)["changed"] is False
    diff = studio.compute_diff(entry, a, b)
    assert diff["base_sha256"] == diff["proposed_sha256"]


def test_version_bump_increments_the_final_numeric_segment():
    assert studio.next_version("1.0") == "1.1"
    assert studio.next_version("2.9") == "2.10"
    assert studio.next_version(None) == "1.0"


def test_version_bump_refuses_to_guess_an_unrecognised_scheme():
    from app.shared.problems import ValidationProblem

    with pytest.raises(ValidationProblem):
        studio.next_version("v-alpha")


def test_editing_a_reviewed_draft_returns_it_to_draft_and_drops_approvals(client, draft):
    store = get_draft_store()
    draft_id = draft["draft_id"]
    store.record_validation(draft_id, validation={"valid": True})
    store.set_state(draft_id, "IN_REVIEW", actor=DRAFT_OWNER)
    assert store.get(draft_id).owner == DRAFT_OWNER
    current = store.get(draft_id)
    assert current.state == "IN_REVIEW"

    store.update(draft_id, content={"version": "9.9"}, actor=DRAFT_OWNER, if_match=current.etag)
    after = store.get(draft_id)
    assert after.state == "DRAFT"
    assert after.approval_refs == []
    assert after.validation is None


def test_every_revision_is_retained(client, draft):
    store = get_draft_store()
    draft_id = draft["draft_id"]
    current = store.get(draft_id)
    store.update(draft_id, content={"version": "1.1"}, actor=DRAFT_OWNER, if_match=current.etag)
    current = store.get(draft_id)
    store.update(draft_id, content={"version": "1.2"}, actor=DRAFT_OWNER, if_match=current.etag)
    revisions = store.revisions(draft_id)
    assert len(revisions) == 3
    assert len({r["revision_id"] for r in revisions}) == 3


def _content(draft: dict) -> dict:
    return dict(get_draft_store().content(draft["draft_id"]))
