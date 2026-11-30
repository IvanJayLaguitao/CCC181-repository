# Week 6 Queries

## Checkpoint 2: The Join Query (N+1 Fix)

### The Problem Before the Fix
In Week 4, the Staff Dashboard loaded tickets with `db.select(Ticket).where(...)`. 
For every ticket in the list, the Jinja template accessed `t.user.name` and `t.service.service_name`. SQLAlchemy lazy-loaded these relationships, meaning it sent a **separate query for the user and the service for every single ticket**. This is the **N+1 problem**.

**Test:** With 3 waiting tickets, the `SQLALCHEMY_ECHO=1` output showed:
- 1 query to get the tickets
- 3 queries to get the users
- 3 queries to get the services
- **Total: 7 queries for one page load**

### The Fix
I created `queries.py` with a `WAITING_LIST` query using `text()` and named parameters. It performs an `INNER JOIN` on `users` and `services` in one single database call.

### After the Fix
**Test:** With the same 3 waiting tickets, the `SQLALCHEMY_ECHO=1` output shows:
- **Total: 1 query for the queue** (plus 1 for the service filter dropdown)

### Row Count Check
To make sure the JOIN did not accidentally duplicate or drop rows:
- Query: `SELECT count(*) FROM tickets WHERE status IN ('waiting', 'called');`
- Result: **3 rows**
- Rows displayed on dashboard: **3 rows**
- **Match?** Yes.