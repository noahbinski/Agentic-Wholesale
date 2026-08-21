"""Connector metadata, credential status, and non-mutating connection tests.

Every response here carries metadata about a secret and never a secret. The
environment store is read-only from the UI by design: writing would mean the
application holds a credential the deployment does not know about.
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, SecretStr

from ...connectors.service import get_connector, list_connectors, test_connector
from ...secrets.store import DECLARED_SECRETS, get_secret_store
from ...shared.envelope import Envelope
from ...shared.problems import ValidationProblem
from ..deps import current_principal, envelope

router = APIRouter(prefix="/connections", tags=["connections"])


@router.get("", response_model=Envelope, summary="Every connector and its state")
def connections(request: Request) -> Envelope:
    return envelope(
        request,
        {
            "connectors": list_connectors(),
            "note": (
                "A credential that authenticates is not an approval. Sources remain disabled "
                "and models remain unevaluated until their own records say otherwise."
            ),
        },
    )


@router.get("/secrets", response_model=Envelope, summary="Declared secrets and their status")
def secrets(request: Request) -> Envelope:
    store = get_secret_store()
    return envelope(
        request,
        {
            "secrets": [store.status(ref).to_dict() for ref in DECLARED_SECRETS],
            "backend": store.backend_id,
            "note": (
                "Names and status only. No stored value is ever returned, and there is no "
                "reveal control after a secret is saved."
            ),
        },
    )


@router.post("/{connector_id}/test", response_model=Envelope, summary="Run a non-mutating connection test")
def test(request: Request, connector_id: str) -> Envelope:
    connector = get_connector(connector_id)
    result = test_connector(connector_id)
    return envelope(
        request,
        {"connector": connector.connector_id, "result": result},
        warnings=[
            "A connection test authenticates a credential. It starts no Actor, sends no "
            "message, and writes nothing."
        ],
    )


class PutCredentialBody(BaseModel):
    """Write-only. The value is accepted once and never returned."""

    value: SecretStr = Field(..., min_length=1)
    key: str = "token"


@router.put("/{connector_id}/credential", response_model=Envelope, summary="Store a credential")
def put_credential(request: Request, connector_id: str, body: PutCredentialBody) -> Envelope:
    connector = get_connector(connector_id)
    ref = next((r for r in connector.secret_refs if r.key == body.key), None)
    if ref is None:
        raise ValidationProblem(f"{connector_id} declares no secret named {body.key!r}")
    store = get_secret_store()
    # Raises UnsupportedProblem on the environment store, which is the default.
    # The message names the exact variable to set, so the refusal is actionable.
    metadata = store.put(ref, body.value.get_secret_value(), current_principal().subject)
    return envelope(request, metadata.to_dict())


@router.delete("/{connector_id}/credential", response_model=Envelope, summary="Revoke a credential")
def revoke_credential(request: Request, connector_id: str, key: str = "token") -> Envelope:
    connector = get_connector(connector_id)
    ref = next((r for r in connector.secret_refs if r.key == key), None)
    if ref is None:
        raise ValidationProblem(f"{connector_id} declares no secret named {key!r}")
    metadata = get_secret_store().revoke(ref, current_principal().subject)
    return envelope(request, metadata.to_dict())
