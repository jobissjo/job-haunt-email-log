from datetime import datetime
from typing import Optional, Literal
from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class EmailProviderSetting(Base):
    __tablename__ = "email_provider_settings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    provider_type: Mapped[
        Literal["smtp", "sendgrid", "mailgun", "ses"]
    ] = mapped_column(String(20))

    host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    from_email: Mapped[str] = mapped_column(String(255))
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    use_tls: Mapped[bool] = mapped_column(Boolean, default=True)
    use_ssl: Mapped[bool] = mapped_column(Boolean, default=False)
    api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    email_logs: Mapped[list["EmailLog"]] = relationship(
        back_populates="email_provider", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<EmailProviderSetting(name={self.name}, type={self.provider_type})>"


class EmailLog(Base):
    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    template_name: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[dict] = mapped_column(JSON)
    to: Mapped[str] = mapped_column(String(255))
    email_provider_id: Mapped[int] = mapped_column(ForeignKey("email_provider_settings.id"))
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[Literal["sent", "failed"]] = mapped_column(String(20))
    error_message: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    email_provider: Mapped["EmailProviderSetting"] = relationship(back_populates="email_logs")

    def __repr__(self) -> str:
        return f"<EmailLog(subject={self.subject}, status={self.status})>"
