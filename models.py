from datetime import date, datetime, time

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Time,
    UniqueConstraint,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    role: Mapped[str] = mapped_column(String(20), default="student", server_default="student")
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="user")

    __table_args__ = (
        CheckConstraint("role IN ('student', 'faculty', 'staff')", name="ck_users_role"),
    )


class Service(db.Model):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    service_name: Mapped[str] = mapped_column(String(80), unique=True)
    avg_minutes: Mapped[int] = mapped_column(default=10, server_default="10")
    active: Mapped[bool] = mapped_column(default=True, server_default=true())

    tickets: Mapped[list["Ticket"]] = relationship(back_populates="service")

    schedules: Mapped[list["ServiceSchedule"]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("avg_minutes > 0", name="ck_services_avg_minutes"),
    )

class ServiceSchedule(db.Model):
    __tablename__ = "service_schedules"

    id: Mapped[int] = mapped_column(primary_key=True)

    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Monday = 0, Tuesday = 1, ..., Sunday = 6
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)

    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    
    is_available: Mapped[bool] = mapped_column(
        default=True,
        server_default=true(),
        nullable=False,
    )

    service: Mapped["Service"] = relationship(back_populates="schedules")

    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "day_of_week",
            name="uq_service_schedule_day",
        ),
        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6",
            name="ck_schedule_day_of_week",
        ),
        CheckConstraint(
            "start_time < end_time",
            name="ck_schedule_time_range",
        ),
    )

class DailyTicketCounter(db.Model):
    __tablename__ = "daily_ticket_counters"

    queue_date: Mapped[date] = mapped_column(Date, primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


 
class Ticket(db.Model):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    priority_type: Mapped[str] = mapped_column(String(1), default="N", server_default="N")
    priority_reason: Mapped[str | None] = mapped_column(String(50))

    priority_confirmed: Mapped[bool] = mapped_column(default=False, server_default="false")

    ticket_number: Mapped[int] = mapped_column()    
    reason: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="waiting", server_default="waiting")
    remind_ahead: Mapped[int] = mapped_column(default=3, server_default="3")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="RESTRICT"))
    user: Mapped["User"] = relationship(back_populates="tickets")
    service: Mapped["Service"] = relationship(back_populates="tickets")
    served_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )   

    __table_args__ = (
        CheckConstraint("status IN ('waiting', 'called', 'served', 'no-show', 'left')", name="ck_tickets_status"),
        CheckConstraint("priority_type IN ('N', 'P')", name="ck_tickets_priority_type"),
        CheckConstraint
        (
            "(priority_type = 'P' AND priority_reason IN ('PWD', 'Senior citizen', 'Pregnant', 'Others')) OR "
            "(priority_type = 'N' AND priority_reason IS NULL)",
            name="ck_tickets_priority_reason"
        ),
        Index(
            "ix_tickets_waiting",
            "service_id",
            "created_at",
            postgresql_where=text("status = 'waiting'"),
        ),
        Index("ix_tickets_created_at", "created_at"),
    )