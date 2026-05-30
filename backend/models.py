import uuid
from datetime import datetime
from sqlalchemy import String, Float, Integer, Text, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class SlowQuery(Base):
    __tablename__ = "slow_queries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    execution_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    database: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    extra_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_slow_queries_source", "source"),
        Index("idx_slow_queries_timestamp", "timestamp"),
        Index("idx_slow_queries_host", "host"),
    )


class CorrelationGroup(Base):
    __tablename__ = "correlation_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    bottleneck_query_id: Mapped[str] = mapped_column(String(36), nullable=True)
    total_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    correlation_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CorrelationMember(Base):
    __tablename__ = "correlation_members"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    group_id: Mapped[str] = mapped_column(String(36), nullable=False)
    query_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        Index("idx_correlation_members_group", "group_id"),
        Index("idx_correlation_members_query", "query_id"),
    )
