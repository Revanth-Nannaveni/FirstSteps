"""Database tables.

Price masters are append-only: a price change inserts a new version row, so a
costing can always point at the exact price version it used.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Table,
                        UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class VersionedPrice:
    version: Mapped[int] = mapped_column(Integer, default=1)
    effective_from: Mapped[date] = mapped_column(Date, default=date.today)
    note: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# --- Customers and commercial terms -----------------------------------------

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    currency: Mapped[str] = mapped_column(String(3), default="USD")


class CommercialTerms(VersionedPrice, Base):
    __tablename__ = "commercial_terms"
    __table_args__ = (UniqueConstraint("customer_id", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    basis: Mapped[str] = mapped_column(String(10), default="markup")  # markup | margin
    fx_rate: Mapped[float] = mapped_column(Float)
    overhead_pct: Mapped[float] = mapped_column(Float, default=0)
    profit_pct: Mapped[float] = mapped_column(Float, default=0)
    freight_pct: Mapped[float] = mapped_column(Float, default=0)
    commission_pct: Mapped[float] = mapped_column(Float, default=0)
    trade_discount_pct: Mapped[float] = mapped_column(Float, default=0)
    retro_discount_pct: Mapped[float] = mapped_column(Float, default=0)
    admin_pct: Mapped[float] = mapped_column(Float, default=0)
    handling_india_pct: Mapped[float] = mapped_column(Float, default=0)
    overseas_handling_pct: Mapped[float] = mapped_column(Float, default=0)


# --- Users and access -------------------------------------------------------

user_customers = Table(
    "user_customers", Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("customer_id", ForeignKey("customers.id"), primary_key=True),
)


class User(Base):
    """A costing user. Makers save and submit costings, checkers approve and release them,
    admins maintain master data and users. Makers and checkers only see their customers."""
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10), default="maker")  # maker | checker | admin
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    email: Mapped[str | None] = mapped_column(String(120))  # signs in with it; unique, checked when saved
    password_hash: Mapped[str | None] = mapped_column(String(200))  # None: cannot sign in until an admin sets one
    customers: Mapped[list[Customer]] = relationship(secondary=user_customers, order_by="Customer.name")

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)

    @property
    def customer_ids(self) -> list[int]:
        return [c.id for c in self.customers]

    def can_access(self, customer_id: int) -> bool:
        return self.role == "admin" or customer_id in self.customer_ids


class LoginSession(Base):
    """A signed-in browser. Only the token's hash is kept."""
    __tablename__ = "login_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime)


# --- Price masters ----------------------------------------------------------

class YarnPrice(VersionedPrice, Base):
    __tablename__ = "yarn_prices"
    __table_args__ = (UniqueConstraint("code", "season", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(200))
    season: Mapped[str] = mapped_column(String(10))
    price_per_kg: Mapped[float] = mapped_column(Float)


class FabricProcess(VersionedPrice, Base):
    __tablename__ = "fabric_processes"
    __table_args__ = (UniqueConstraint("code", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20))
    short_code: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(100))
    rate_per_kg: Mapped[float] = mapped_column(Float)


class Trim(VersionedPrice, Base):
    __tablename__ = "trims"
    __table_args__ = (UniqueConstraint("code", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40))
    category: Mapped[str] = mapped_column(String(10), default="sewing")  # sewing | packing
    group: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(String(200))
    uom: Mapped[str] = mapped_column(String(20), default="Pcs")
    rate: Mapped[float] = mapped_column(Float)
    wastage_pct: Mapped[float] = mapped_column(Float, default=0)


class CpmRate(VersionedPrice, Base):
    __tablename__ = "cpm_rates"
    __table_args__ = (UniqueConstraint("product_category", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_category: Mapped[str] = mapped_column(String(40))
    efficiency_pct: Mapped[float] = mapped_column(Float)
    cpm: Mapped[float] = mapped_column(Float)


class ShadeRate(VersionedPrice, Base):
    """Fabric treatment rate per kg: bleaching for white, dyeing by shade depth for colours."""
    __tablename__ = "shade_rates"
    __table_args__ = (UniqueConstraint("code", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20))
    treatment: Mapped[str] = mapped_column(String(10))  # bleaching | dyeing
    shade: Mapped[str] = mapped_column(String(20))  # white | light | medium | dark | extra dark
    rate_per_kg: Mapped[float] = mapped_column(Float)


class CurrencyRate(VersionedPrice, Base):
    """INR value of one unit of a currency for a season, used to show cost sheets in other currencies."""
    __tablename__ = "currency_rates"
    __table_args__ = (UniqueConstraint("code", "season", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(3))
    season: Mapped[str] = mapped_column(String(10))
    inr_per_unit: Mapped[float] = mapped_column(Float)


# --- Block master -----------------------------------------------------------

class Block(Base):
    """A garment pattern/construction with its standard BOM and operations.

    Seeded from the client's ERP extract; the attributes are what block identification matches on."""
    __tablename__ = "blocks"
    id: Mapped[int] = mapped_column(primary_key=True)
    block_no: Mapped[str] = mapped_column(String(30), unique=True)
    description: Mapped[str] = mapped_column(String(200))
    product_category: Mapped[str] = mapped_column(String(40), default="")
    collar: Mapped[str] = mapped_column(String(40), default="")
    sleeve: Mapped[str] = mapped_column(String(40), default="")
    placket: Mapped[str] = mapped_column(String(40), default="")
    construction: Mapped[str] = mapped_column(String(60), default="")
    embellishment: Mapped[str] = mapped_column(String(40), default="")
    note: Mapped[str] = mapped_column(String(500), default="")
    components: Mapped[list[BlockComponent]] = relationship(
        order_by="BlockComponent.sequence", cascade="all, delete-orphan")
    images: Mapped[list[BlockImage]] = relationship(order_by="BlockImage.id", cascade="all, delete-orphan")
    operations: Mapped[list[BlockOperation]] = relationship(
        order_by="BlockOperation.sequence", cascade="all, delete-orphan")


class BlockImage(Base):
    """A reference picture of the block, used to recognise it in new designs."""
    __tablename__ = "block_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"))
    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class BlockComponent(Base):
    """A fabric component of the block's BOM (body, sleeve, placket...) with its standard consumption."""
    __tablename__ = "block_components"
    id: Mapped[int] = mapped_column(primary_key=True)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"))
    sequence: Mapped[int] = mapped_column(Integer)
    component: Mapped[str] = mapped_column(String(40))
    fabric: Mapped[str] = mapped_column(String(200), default="")
    consumption_g: Mapped[float] = mapped_column(Float)


class BlockOperation(Base):
    """A manufacturing operation of the block's operations template."""
    __tablename__ = "block_operations"
    id: Mapped[int] = mapped_column(primary_key=True)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"))
    sequence: Mapped[int] = mapped_column(Integer)
    operation: Mapped[str] = mapped_column(String(100))
    standard_minutes: Mapped[float] = mapped_column(Float)
    # Fixed cost for the operation; None = standard minutes x CPM.
    cost: Mapped[float | None] = mapped_column(Float)


class ProcessTemplate(Base):
    """Process route for a fabric type, with the loss % of each step."""
    __tablename__ = "process_templates"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    color_type: Mapped[str] = mapped_column(String(20))
    base_type: Mapped[str] = mapped_column(String(20))
    steps: Mapped[list[ProcessTemplateStep]] = relationship(
        order_by="ProcessTemplateStep.sequence", cascade="all, delete-orphan")


class ProcessTemplateStep(Base):
    __tablename__ = "process_template_steps"
    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("process_templates.id"))
    sequence: Mapped[int] = mapped_column(Integer)
    process_code: Mapped[str] = mapped_column(String(20))
    loss_pct: Mapped[float] = mapped_column(Float)
    charged_on: Mapped[str] = mapped_column(String(6), default="input")


# --- Styles and costings ----------------------------------------------------

class Style(Base):
    __tablename__ = "styles"
    id: Mapped[int] = mapped_column(primary_key=True)
    fsb_ref: Mapped[str] = mapped_column(String(30), unique=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    department: Mapped[str] = mapped_column(String(60), default="")
    line: Mapped[str] = mapped_column(String(60), default="")
    season: Mapped[str] = mapped_column(String(10))
    phase: Mapped[str] = mapped_column(String(20), default="")
    pack_description: Mapped[str] = mapped_column(String(200))
    # What the enquiry is for; flags only, no workflow behind them.
    costing_enquiry: Mapped[bool] = mapped_column(Boolean, default=True)
    submission_3d: Mapped[bool] = mapped_column(Boolean, default=False)
    sample_development: Mapped[bool] = mapped_column(Boolean, default=False)
    # Inquiry management (SOW use case 7).
    inquiry_date: Mapped[date | None] = mapped_column(Date, default=date.today)
    reference_no: Mapped[str] = mapped_column(String(60), default="")  # customer's own inquiry reference
    inquiry_status: Mapped[str] = mapped_column(String(10), default="draft")  # draft | sent | confirmed | lost
    block_id: Mapped[int | None] = mapped_column(ForeignKey("blocks.id"))
    cloned_from_id: Mapped[int | None] = mapped_column(ForeignKey("styles.id"))
    # Tech pack analysis: pack type and per-garment product data (see app/product_data.py).
    product_data: Mapped[dict | None] = mapped_column(JSON)
    # The latest AI reading and unsaved edits, kept until the product data is saved or the draft discarded:
    # {"product_data": {...}, "read": {customer, pack_description, uncertain, sources} | None, "saved_at": iso}.
    product_draft: Mapped[dict | None] = mapped_column(JSON)
    # The latest AI reading, which runs in the background: {"status": "running" | "done" | "failed",
    # "started_at": iso, "finished_at": iso | None, "error": str}. Its result goes to product_draft.
    reading: Mapped[dict | None] = mapped_column(JSON)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    customer: Mapped[Customer] = relationship()
    block: Mapped[Block | None] = relationship()

    @property
    def missing(self) -> list[str]:
        from .product_data import ProductData, missing_fields
        return missing_fields(ProductData.model_validate(self.product_data or {}))


class AppSetting(Base):
    """Settings the admin changes in the app, by key (e.g. "matching": the similar-product criteria)."""
    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)


class StyleDocument(Base):
    __tablename__ = "style_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    style_id: Mapped[int] = mapped_column(ForeignKey("styles.id"))
    kind: Mapped[str] = mapped_column(String(20))  # design | techpack | measurements | artwork
    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Costing(Base):
    """One costing revision. All revisions of a style together form its price log."""
    __tablename__ = "costings"
    __table_args__ = (UniqueConstraint("style_id", "revision"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    style_id: Mapped[int] = mapped_column(ForeignKey("styles.id"))
    revision: Mapped[int] = mapped_column(Integer)
    # draft -> submitted -> approved | rejected; approved -> released
    status: Mapped[str] = mapped_column(String(20), default="draft")
    note: Mapped[str] = mapped_column(String(500), default="")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    review_note: Mapped[str] = mapped_column(String(500), default="")
    # Why the proposed cost was changed by hand (a revised quoted price).
    change_reason: Mapped[str] = mapped_column(String(500), default="")
    inputs: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    fob: Mapped[float] = mapped_column(Float)
    landed_fc: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_id])
    reviewed_by: Mapped[User | None] = relationship(foreign_keys=[reviewed_by_id])
