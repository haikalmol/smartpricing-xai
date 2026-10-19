import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Merchant(Base):
    __tablename__ = "merchant"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    business_name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    # Geocoded from `location` via Geoapify (app/geocoding.py) at registration
    # and whenever location changes -- never on every recommendation request,
    # see that module's docstring. Nullable: a location that fails to geocode
    # (typo, ambiguous address) must NOT fall back to a default coordinate --
    # that's the exact bug this replaces. current_recommendation() refuses to
    # run when either is null instead of guessing.
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    # Human-readable area Geoapify resolved `location` to (e.g. "Punge Ujong,
    # Banda Aceh") -- set together with latitude/longitude, never on its own.
    # Threaded into recommendation rationale_text so a merchant can see, and
    # independently check, which real place a suggestion was computed against.
    geocoded_label = Column(String, nullable=True)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    # Soft-delete: mirrors Service.is_active. Deleting an account preserves
    # logged recommendation/approve-reject history (CLAUDE.md non-negotiable
    # for Paper A) instead of cascading a hard delete through it.
    is_active = Column(Boolean, nullable=False, default=True)

    services = relationship("Service", back_populates="merchant")


class Service(Base):
    __tablename__ = "service"

    id = Column(Integer, primary_key=True)
    merchant_id = Column(Integer, ForeignKey("merchant.id"), nullable=False)
    name = Column(String, nullable=False)
    # listed_price = what customers see right now (approving a recommendation
    # changes it). normal_price = the owner's regular price, the base every
    # recommendation discounts from -- never touched by approval, so repeated
    # approvals can't compound the price down toward HPP.
    listed_price = Column(Numeric(12, 2), nullable=False)
    normal_price = Column(Numeric(12, 2), nullable=False)
    hpp = Column(Numeric(12, 2), nullable=False)
    # Soft-delete: recommendation rows reference service_id with no ON DELETE
    # CASCADE, and CLAUDE.md requires every approve/reject decision stay logged
    # for Paper A's adoption metrics -- hard-deleting a service would either
    # violate that FK or destroy that history. Deleting just flips this instead.
    is_active = Column(Boolean, nullable=False, default=True)

    merchant = relationship("Merchant", back_populates="services")
    recommendations = relationship("Recommendation", back_populates="service")


class RecommendationStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    # Set by the server, never by the merchant: a pending recommendation whose
    # suggested_price fell below the service's HPP (HPP raised after it was
    # generated). Expired rows can't be approved -- the HPP floor has to hold
    # at approval time, not only at generation time.
    expired = "expired"


class Recommendation(Base):
    __tablename__ = "recommendation"

    id = Column(Integer, primary_key=True)
    service_id = Column(Integer, ForeignKey("service.id"), nullable=False)
    suggested_price = Column(Numeric(12, 2), nullable=False)
    rationale_text = Column(Text, nullable=False)
    weather_snapshot_json = Column(JSON, nullable=True)
    status = Column(
        Enum(RecommendationStatus, native_enum=False, length=20),
        nullable=False,
        default=RecommendationStatus.pending,
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    responded_at = Column(DateTime(timezone=True), nullable=True)
    # Service.listed_price right before an approval applied suggested_price to
    # it -- NULL for pending/rejected/expired and for approvals logged before
    # v1.0.1, when "Setuju" didn't change the catalogue price yet.
    previous_price = Column(Numeric(12, 2), nullable=True)

    service = relationship("Service", back_populates="recommendations")
