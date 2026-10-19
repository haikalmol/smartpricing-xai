from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_merchant
from app.database import get_db
from app.models import Merchant, Service
from app.recommendation import expire_pending
from app.schemas import ServiceCreate, ServiceHppUpdate, ServiceOut, ServiceUpdate

router = APIRouter(prefix="/services", tags=["services"])


@router.get("", response_model=list[ServiceOut])
def list_services(
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    return (
        db.query(Service)
        .filter(Service.merchant_id == current_merchant.id, Service.is_active.is_(True))
        .all()
    )


@router.post("", response_model=ServiceOut, status_code=201)
def create_service(
    payload: ServiceCreate,
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    service = Service(merchant_id=current_merchant.id, normal_price=payload.listed_price, **payload.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.put("/{service_id}", response_model=ServiceOut)
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    service = db.get(Service, service_id)
    if service is None or service.merchant_id != current_merchant.id or not service.is_active:
        raise HTTPException(status_code=404, detail="Layanan tidak ditemukan")
    # Only prices actually sent are checked, so a name-only edit can never be
    # rejected. Equal to HPP is allowed: an approved suggestion clamped to HPP
    # leaves listed_price == hpp.
    for price in (payload.normal_price, payload.listed_price):
        if price is not None and price < service.hpp:
            raise HTTPException(status_code=422, detail="Harga tidak boleh di bawah HPP")
    if payload.normal_price is not None and payload.normal_price != service.normal_price:
        # Pending suggestion's discount was computed off the old normal price.
        expire_pending(db, service.id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(service, field, value)
    db.commit()
    db.refresh(service)
    return service


@router.put("/{service_id}/hpp", response_model=ServiceOut)
def update_hpp(
    service_id: int,
    payload: ServiceHppUpdate,
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    service = db.get(Service, service_id)
    if service is None or service.merchant_id != current_merchant.id:
        raise HTTPException(status_code=404, detail="Layanan tidak ditemukan")
    service.hpp = payload.hpp
    # A pending suggestion was clamped against the OLD HPP and may now sit
    # below the new floor -- expire it so it can never be approved.
    expire_pending(db, service.id)
    db.commit()
    db.refresh(service)
    return service


@router.delete("/{service_id}", status_code=204)
def delete_service(
    service_id: int,
    current_merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    service = db.get(Service, service_id)
    if service is None or service.merchant_id != current_merchant.id or not service.is_active:
        raise HTTPException(status_code=404, detail="Layanan tidak ditemukan")
    service.is_active = False
    db.commit()
