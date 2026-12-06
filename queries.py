from sqlalchemy import text
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math
from models import db, Ticket


WAITING_LIST = text("""
    SELECT
        t.id,
        t.ticket_number,
        t.user_id,
        t.service_id,
        u.name AS patient_name,
        s.service_name,
        t.status,
        t.reason,
        t.priority_type,
        t.priority_reason,
        t.priority_confirmed,
        t.created_at < now() - (
            SELECT AVG(called_at - created_at)
            FROM tickets
            WHERE called_at IS NOT NULL
        ) AS waiting_long
    FROM tickets AS t
    JOIN users AS u
        ON t.user_id = u.id
    JOIN services AS s
        ON t.service_id = s.id
    WHERE t.status IN ('waiting', 'called')
    ORDER BY t.created_at;
""")

WAITING_LIST_BY_SERVICE = text("""
    SELECT
        t.id,
        t.ticket_number,
        t.user_id,
        t.service_id,
        u.name AS patient_name,
        s.service_name,
        t.status,
        t.reason,
        t.priority_type,
        t.priority_reason,
        t.priority_confirmed,
        t.created_at < now() - (
            SELECT AVG(called_at - created_at)
            FROM tickets
            WHERE called_at IS NOT NULL
        ) AS waiting_long,
        t.created_at
    FROM tickets AS t
    JOIN users AS u
        ON t.user_id = u.id
    JOIN services AS s
        ON t.service_id = s.id
    WHERE t.status IN ('waiting', 'called')
      AND t.service_id = :service_id
    ORDER BY t.created_at;
""")

def call_next(service_id):
    """Call the earliest waiting ticket for the selected service."""
    if service_id is None:
        return None

    try:
        stmt = (
            db.select(Ticket)
            .where(
                Ticket.service_id == service_id,
                Ticket.status == "waiting",
            )
            .order_by(Ticket.created_at.asc(), Ticket.id.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        ticket = db.session.scalars(stmt).first()

        if ticket is None:
            db.session.rollback()
            return None

        ticket.status = "called"
        ticket.called_at = db.func.now()

        db.session.commit()  # releases the row lock
        return ticket

    except Exception:
        db.session.rollback()
        raise

def waiting_list(service_id=None):
    if service_id is None:
        result = db.session.execute(WAITING_LIST)
    else:
        result = db.session.execute(
            WAITING_LIST_BY_SERVICE,
            {"service_id": service_id}
        )

    return result.mappings().all()

POSITION = text("""
    WITH line AS (
        SELECT id,
               ROW_NUMBER() OVER (PARTITION BY service_id ORDER BY created_at, id) AS position,
               COUNT(*)     OVER (PARTITION BY service_id)                         AS in_line
        FROM tickets
        WHERE status = 'waiting'
    )
    SELECT position, in_line FROM line WHERE id = :ticket_id
""")

def queue_position(ticket_id):
    """Return (position, in_line) for a waiting ticket, or (None, None) if it is not waiting."""
    row = db.session.execute(POSITION, {"ticket_id": ticket_id}).first()
    return (row.position, row.in_line) if row else (None, None)

DAILY_SUMMARY = text("""
    WITH daily AS (
        SELECT
            (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
            COUNT(*) AS joined,
            COUNT(*) FILTER (WHERE status = 'served') AS served,
            COUNT(*) FILTER (WHERE status = 'no-show') AS no_show,
            COUNT(*) FILTER (WHERE status = 'left') AS left_queue
        FROM tickets
        GROUP BY 1
    )
    SELECT
        day,
        joined,
        served,
        no_show,
        left_queue,
        ROUND(100.0 * served / joined, 1) AS served_pct
    FROM daily
    ORDER BY day DESC
""")

def estimate_wait(ticket):
    position, in_line = queue_position(ticket.id)

    if position is None:
        return None, None

    people_ahead = position - 1
    estimated_minutes = people_ahead * ticket.service.avg_minutes

    now = datetime.now(ZoneInfo("Asia/Manila"))
    estimated_time = now + timedelta(minutes=estimated_minutes)

    return estimated_minutes, estimated_time

def daily_summary():
    return db.session.execute(DAILY_SUMMARY).mappings().all()

SERVICES_TODAY = text("""
    SELECT
        s.service_name,
        COUNT(t.id) AS tickets,
        AVG(t.called_at - t.created_at) AS avg_wait
    FROM services s
    LEFT JOIN tickets t
        ON t.service_id = s.id
        AND (t.created_at AT TIME ZONE 'Asia/Manila')::date
            = (now() AT TIME ZONE 'Asia/Manila')::date
    GROUP BY s.id, s.service_name
    ORDER BY tickets DESC, s.service_name
""")


def services_today():
    return db.session.execute(SERVICES_TODAY).mappings().all()


def estimate_wait(ticket):

    if ticket.status != "waiting":
        return None, None

    position, in_line = queue_position(ticket.id)

    if position is None:
        return None, None

    avg_minutes = ticket.service.avg_minutes

    timezone = ZoneInfo("Asia/Manila")
    now = datetime.now(timezone)

    active_ticket = db.session.scalars(
        db.select(Ticket)
        .where(
            Ticket.service_id == ticket.service_id,
            Ticket.status == "called"
        )
        .order_by(Ticket.called_at.asc(), Ticket.id.asc())
    ).first()

    remaining_minutes = 0

    if active_ticket and active_ticket.called_at:
        called_time = active_ticket.called_at.astimezone(timezone)

        elapsed_minutes = (
            now - called_time
        ).total_seconds() / 60

        remaining_minutes = max(
            0,
            avg_minutes - elapsed_minutes
        )

    people_ahead = position - 1

    estimated_minutes = math.ceil(
        remaining_minutes + (people_ahead * avg_minutes)
    )

    estimated_serving_time = now + timedelta(
        minutes=estimated_minutes
    )

    return estimated_minutes, estimated_serving_time
