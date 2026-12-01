from flask import Blueprint, current_app, request, url_for
from sqlalchemy import func
from werkzeug.exceptions import HTTPException

from models import Service, Ticket, User, db
from queries import queue_position, call_next as call_next_ticket

api = Blueprint("api", __name__, url_prefix="/api/v1")


def problem(status, title, errors=None):
    body = {"title": title, "status": status}
    if errors:
        body["errors"] = errors
    return body, status


@api.errorhandler(HTTPException)
def http_error(e):
    return problem(e.code, e.name)


@api.app_errorhandler(404)
@api.app_errorhandler(405)
def routing_error(e):
    # Use JSON errors for API URLs; preserve normal Flask errors for HTML pages.
    if request.path.startswith(api.url_prefix):
        return problem(e.code, e.name)
    return e


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


def service_json(service):
    return {
        "id": service.id,
        "name": service.service_name,
        "avg_minutes": service.avg_minutes,
    }


def ticket_json(ticket):
    position, in_line = queue_position(ticket.id)

    return {
        "id": ticket.id,
        "status": ticket.status,
        "service_id": ticket.service_id,
        "service": ticket.service.service_name,
        "position": position,
        "in_line": in_line,
        "created_at": ticket.created_at.isoformat(),
        "called_at": (
            ticket.called_at.isoformat() if ticket.called_at else None
        ),
    }

def validate_ticket(data):
    errors = {}

    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        errors["name"] = "Required, up to 80 characters."

    email = data.get("email")
    if (
        not isinstance(email, str)
        or "@" not in email
        or len(email.strip()) > 120
    ):
        errors["email"] = "Enter a valid email address."

    service_id = data.get("service_id")
    if not isinstance(service_id, int) or isinstance(service_id, bool):
        errors["service_id"] = "Required integer."
    else:
        service = db.session.get(Service, service_id)
        if service is None or not service.active:
            errors["service_id"] = "No such service."

    return errors


@api.post("/tickets")
def create_ticket():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    errors = validate_ticket(data)
    if errors:
        return problem(422, "Invalid ticket.", errors)

    email = data["email"].strip().lower()
    user = db.session.scalar(
        db.select(User).filter_by(email=email)
    )

    if user is None:
        user = User(
            name=data["name"].strip(),
            email=email,
        )
        db.session.add(user)

    ticket = Ticket(
        user=user,
        service_id=data["service_id"],
        reason=data["reason"].strip(),
        priority_type=data["priority_type"]
    )

    db.session.add(ticket)
    db.session.commit()

    return (
        ticket_json(ticket),
        201,
        {"Location": url_for("api.get_ticket", ticket_id=ticket.id)},
    )

@api.get("/services")
def list_services():
    stmt = (
        db.select(Service)
        .filter_by(active=True)
        .order_by(Service.service_name)
    )
    return [service_json(service) for service in db.session.scalars(stmt)]


STATUSES = {"waiting", "called", "served", "no-show", "left"}


@api.get("/tickets")
def list_tickets():
    status = request.args.get("status", "waiting")

    if status not in STATUSES:
        return problem(400, f"Unknown status '{status}'.")

    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)
    offset = max(request.args.get("offset", 0, type=int), 0)

    base = db.select(Ticket).filter_by(status=status)

    service_id = request.args.get("service_id", type=int)
    if service_id:
        base = base.filter_by(service_id=service_id)

    total = db.session.scalar(
        db.select(func.count()).select_from(base.subquery())
    )

    items = db.session.scalars(
        base.order_by(Ticket.created_at, Ticket.id)
        .limit(limit)
        .offset(offset)
    ).all()

    return {
        "items": [ticket_json(ticket) for ticket in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@api.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    return ticket_json(ticket)


NEXT = {
    "waiting": {"called", "left"},
    "called": {"served", "no-show", "waiting"},
}


@api.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "status" not in data:
        return problem(422, "Invalid change.", {"status": "Required."})

    new_status = data["status"]

    if not isinstance(new_status, str) or new_status not in STATUSES:
        return problem(
            422,
            "Invalid change.",
            {"status": f"Must be one of {sorted(STATUSES)}."},
        )

    if new_status not in NEXT.get(ticket.status, set()):
        return problem(409, f"Cannot go from {ticket.status} to {new_status}.")

    ticket.status = new_status

    if new_status == "called":
        ticket.called_at = func.now()

    db.session.commit()
    return ticket_json(ticket)


@api.delete("/tickets/<int:ticket_id>")
def delete_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    db.session.delete(ticket)
    db.session.commit()
    return "", 204


@api.post("/services/<int:service_id>/call-next")
def api_call_next(service_id):
    db.get_or_404(Service, service_id)

    ticket = call_next_ticket(service_id)
    if ticket is None:
        return problem(409, "No one is waiting for this service.")

    return ticket_json(ticket)