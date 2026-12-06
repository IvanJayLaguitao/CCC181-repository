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


## Checkpoint 4e: Check the Numbers by Hand

A query that returns plausible numbers is not necessarily correct. To verify the reports, I used a small dataset that I could count manually.

### Test Dataset
I created five tickets today, served two tickets, and let one ticket leave the queue.

### Expected vs. Actual Results

| Query | Expected (by hand) | Actual | Match? |
|---|---|---|---|
| Daily summary, today | Joined: 5, Served: 2, Left: 1, Served: 40.0% | Joined: 5, Served: 2, Left: 1, Served: 40.0% | Yes |
| Today by service | Consultation: 4, Dental Services: 1, Lab test: 0, Medical certificate: 0 | Consultation: 4, Dental Services: 1, Lab test: 0, Medical certificate: 0 | Yes |

### Result
I compared the Reports page with the expected numbers calculated by hand. The results **matched** the expected values.