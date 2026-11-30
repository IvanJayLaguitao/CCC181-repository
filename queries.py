from sqlalchemy import text
from models import db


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
        t.created_at
    FROM tickets AS t
    JOIN users AS u
        ON t.user_id = u.id
    JOIN services AS s
        ON t.service_id = s.id
    WHERE t.status = 'waiting'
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
        t.created_at
    FROM tickets AS t
    JOIN users AS u
        ON t.user_id = u.id
    JOIN services AS s
        ON t.service_id = s.id
    WHERE t.status = 'waiting'
      AND t.service_id = :service_id
    ORDER BY t.created_at;
""")


def waiting_list(service_id=None):
    if service_id is None:
        result = db.session.execute(WAITING_LIST)
    else:
        result = db.session.execute(
            WAITING_LIST_BY_SERVICE,
            {"service_id": service_id}
        )

    return result.mappings().all()