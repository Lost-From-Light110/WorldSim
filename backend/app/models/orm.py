"""SQLAlchemy ORM models for persistent simulations, events, snapshots, and interventions."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SimulationORM(Base):
    __tablename__ = "simulations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)
    current_turn: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    world_specification: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    current_world_state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    simulation_settings: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    aftermath_report: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    events: Mapped[list["SimulationEventORM"]] = relationship(
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="(SimulationEventORM.turn_number, SimulationEventORM.sequence_number)",
    )
    snapshots: Mapped[list["WorldSnapshotORM"]] = relationship(
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="WorldSnapshotORM.turn_number",
    )
    interventions: Mapped[list["InterventionORM"]] = relationship(
        back_populates="simulation",
        cascade="all, delete-orphan",
        order_by="InterventionORM.created_at",
    )


class SimulationEventORM(Base):
    __tablename__ = "simulation_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    simulation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    narration: Mapped[str] = mapped_column(Text, nullable=False)
    involved_entities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    action_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    applied_effects: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    related_events: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    simulation: Mapped["SimulationORM"] = relationship(back_populates="events")


class WorldSnapshotORM(Base):
    __tablename__ = "world_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    simulation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    world_state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    simulation: Mapped["SimulationORM"] = relationship(back_populates="snapshots")


class InterventionORM(Base):
    __tablename__ = "interventions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    simulation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    applied_effects: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    new_rules: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    simulation: Mapped["SimulationORM"] = relationship(back_populates="interventions")
