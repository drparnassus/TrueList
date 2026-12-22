"""Frozen TrueList REST routes. Cleaning stays in the pipeline."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.contracts.api import (
    ClusterDetail,
    ImportCreateResponse,
    ImportDetail,
    ImportListResponse,
    PropertyDetail,
    PropertyListResponse,
    ReviewActionResponse,
    ReviewDecisionRequest,
    ReviewEditRequest,
    ReviewItemListResponse,
    RulePackResponse,
)
from app.db import get_session
from app.services import (
    active_rule_pack_response,
    apply_review_action,
    export_trusted_csv,
    get_cluster,
    get_import,
    get_property,
    list_imports,
    list_properties,
    list_review_items,
    run_import,
)

router = APIRouter(prefix="/api")


@router.post("/imports", response_model=ImportCreateResponse)
async def create_import(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> ImportCreateResponse:
    filename = file.filename or "upload.csv"
    file_bytes = await file.read()
    result = run_import(session, filename, file_bytes)
    if result.status.value == "failed_schema":
        raise HTTPException(status_code=400, detail=result.model_dump(mode="json"))
    return result


@router.get("/imports", response_model=ImportListResponse)
def get_imports(
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> ImportListResponse:
    items, page = list_imports(session, status=status, limit=limit, offset=offset)
    return ImportListResponse(items=items, page=page)


@router.get("/imports/{id}", response_model=ImportDetail)
def get_import_detail(id: UUID, session: Session = Depends(get_session)) -> ImportDetail:
    detail = get_import(session, id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Import not found.")
    return detail


@router.get("/review-items", response_model=ReviewItemListResponse)
def get_review_items(
    status: str | None = None,
    import_id: UUID | None = None,
    kind: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> ReviewItemListResponse:
    items, page = list_review_items(
        session,
        status=status,
        import_id=import_id,
        kind=kind,
        limit=limit,
        offset=offset,
    )
    return ReviewItemListResponse(items=items, page=page)


def _review_action(
    session: Session,
    item_id: UUID,
    action: str,
    actor: str,
    reason: str | None,
    values: dict | None = None,
) -> ReviewActionResponse:
    try:
        result = apply_review_action(
            session,
            item_id,
            action=action,
            actor=actor,
            reason=reason,
            values=values,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Review item not found.")
    return result


@router.post("/review-items/{id}/approve", response_model=ReviewActionResponse)
def approve_review_item(
    id: UUID,
    body: ReviewDecisionRequest | None = None,
    session: Session = Depends(get_session),
) -> ReviewActionResponse:
    payload = body or ReviewDecisionRequest()
    return _review_action(session, id, "approve", payload.actor, payload.reason)


@router.post("/review-items/{id}/reject", response_model=ReviewActionResponse)
def reject_review_item(
    id: UUID,
    body: ReviewDecisionRequest | None = None,
    session: Session = Depends(get_session),
) -> ReviewActionResponse:
    payload = body or ReviewDecisionRequest()
    return _review_action(session, id, "reject", payload.actor, payload.reason)


@router.post("/review-items/{id}/edit", response_model=ReviewActionResponse)
def edit_review_item(
    id: UUID,
    body: ReviewEditRequest,
    session: Session = Depends(get_session),
) -> ReviewActionResponse:
    return _review_action(session, id, "edit", body.actor, body.reason, body.values)


@router.get("/clusters/{id}", response_model=ClusterDetail)
def get_cluster_detail(id: UUID, session: Session = Depends(get_session)) -> ClusterDetail:
    detail = get_cluster(session, id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Cluster not found.")
    return detail


@router.get("/properties", response_model=PropertyListResponse)
def get_properties(
    trusted: bool | None = None,
    city: str | None = None,
    state: str | None = None,
    source: str | None = None,
    status: str | None = None,
    q: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> PropertyListResponse:
    items, page = list_properties(
        session,
        trusted=trusted,
        city=city,
        state=state,
        source=source,
        status=status,
        q=q,
        limit=limit,
        offset=offset,
    )
    return PropertyListResponse(items=items, page=page)


@router.get("/properties/{id}", response_model=PropertyDetail)
def get_property_detail(id: UUID, session: Session = Depends(get_session)) -> PropertyDetail:
    detail = get_property(session, id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Property not found.")
    return detail


@router.get("/exports/properties.csv")
def export_properties(session: Session = Depends(get_session)) -> Response:
    payload = export_trusted_csv(session)
    return Response(
        content=payload,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=properties.csv"},
    )


@router.get("/rules", response_model=RulePackResponse)
def get_rules(session: Session = Depends(get_session)) -> RulePackResponse:
    return active_rule_pack_response(session)
