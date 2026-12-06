# KlinikaQ — Week 6 Report

## Title details

- **App name:** KlinikaQ
- **Setting:** A queue-management web app and API for patient joining service queues and staff managing tickets.
- **Full name:** Ivan Jay A. Laguitao
- **Student ID:** 2024-1026
- **Section:** CS3A
- **Date:** December 2, 2026
- **Pull request:** https://github.com/IvanJayLaguitao/CCC181-repository/pull/7

## Plan

KlinikaQ lets a customer join a queue and check their place, while staff can view waiting tickets and call or serve customers. The initial presentation demonstrates the problem and MVP, the customer and staff user flow, the ERD and Reports page, the API through Postman, and one route or query. The plan also includes starting Docker and seeding the database before presenting, with screenshots ready in case the network fails.

See the [initial demo plan](demo-plan.md) and the [API documentation](../api.md).

## Queries

The query plan identifies the following questions and requirements. The SQL text and app screenshots for each query were not included in the supplied notes, so add the exact SQL from your `queries.py`/database files and capture the corresponding app screen before submission.

### Join query — waiting list

- **Requirement:** FR-03 — staff (persona Leo) needs to see who is waiting, including their name and service.
- **Purpose:** An `INNER JOIN` across `tickets`, `users`, and `services` supplies the waiting-list details in one database call.
- **N+1 result:** Before the fix, 3 waiting tickets caused 7 queries: one for tickets, three for users, and three for services. After the fix, the queue required one query, plus one for the service filter dropdown. The row-count check returned 3 rows and the dashboard displayed 3 rows.

**SQL:**    
``` WAITING_LIST = text("""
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
```


![Waiting-list join in the app](screenshots/join-query.png)

### Window function — customer’s place in queue

- **Requirement:** FR-02 — persona Mark wants to know, “What number am I, out of how many?”
- **Purpose:** A window function calculates the customer’s position in the queue.

**SQL:**
```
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
```

![Queue position in the app](screenshots/window-function.png)

### Daily summary report

- **Requirement:** FR-07 — staff needs daily counts of tickets joined, served, and left.
- **Purpose:** An aggregate using `FILTER` in a CTE calculates the daily summary.
- **Correctness check:** With five tickets created today, two served and one leaving, the expected and actual results matched: joined 5, served 2, left 1, served 40.0%.

**SQL:** 
```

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
```

![Daily summary report in the app](screenshots/daily-summary.png)

### Today by service report

- **Requirement:** FR-07 — staff needs counts for every service today, including services with no tickets.
- **Purpose:** A `LEFT JOIN` with `GROUP BY` keeps services with zero tickets in the report.
- **Correctness check:** Expected and actual counts matched: Consultation 4, Dental Services 1, Lab test 0, and Medical certificate 0.

**SQL:** 
```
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
```

![Today by service report in the app](screenshots/today-by-service.png)

### Scalar subquery — longer-than-average wait

- **Requirement:** FR-03 — staff wants to identify who has waited longer than average.
- **Purpose:** A scalar subquery compares a ticket’s wait with the average wait.

**SQL:** 
```
    SELECT AVG(called_at - created_at)
    FROM tickets
    WHERE called_at IS NOT NULL
AS waiting_long
```

![Long-wait query result in the app](screenshots/long-wait.png)

### Persona report

- **Persona:** Staff persona Leo.
- **Requirement:** FR-03 — see waiting customers and their service information.
- **Purpose:** The waiting-list view supports staff in managing the queue. The plan also identifies a ticket-detail query with calculated elapsed waiting time and a report showing current position per service.

**SQL:** 
```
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

```

![Persona report in the app](screenshots/persona-report.png)

## Correctness

The reports were checked against a small dataset that could be counted by hand: five tickets were created today, two were served, and one left the queue.

| Query | Expected | Actual | Match? |
|---|---|---|---|
| Daily summary, today | Joined: 5; served: 2; left: 1; served: 40.0% | Joined: 5; served: 2; left: 1; served: 40.0% | Yes |
| Today by service | Consultation: 4; Dental Services: 1; Lab test: 0; Medical certificate: 0 | Consultation: 4; Dental Services: 1; Lab test: 0; Medical certificate: 0 | Yes |

## Concurrency

Two staff members may click **Call Next** at nearly the same time. The app must prevent both requests from claiming the same waiting ticket.

### Two-terminal test

With `FOR UPDATE`, Terminal 1 locked ticket `1`. Terminal 2 waited for the lock; after Terminal 1 committed, Terminal 2 also returned ticket `1`. This test only selected the row and did not change its status, so the same ticket could be returned after the lock was released.

With `FOR UPDATE SKIP LOCKED`, Terminal 1 locked ticket `1` and Terminal 2 skipped it and selected ticket `2` without waiting.

### Race in KlinikaQ

Two staff members could click **Call Next** for the same service at the same time. The `call_next(service_id)` function uses `with_for_update(skip_locked=True)` to lock the selected ticket, skip tickets locked by another request, set the selected ticket’s status to `called`, record the call time, and commit the transaction. This allows concurrent requests to claim different waiting tickets when another ticket is available. The transaction should remain short and should not wait for user input or slow outside operations while holding the lock.

## Performance

The tested query was:

```sql
EXPLAIN ANALYZE
SELECT id
FROM tickets
WHERE service_id = 2
  AND status = 'waiting'
ORDER BY created_at, id;
```

### Before adding indexes

```text
Gather Merge  (cost=5602.65..5941.67 rows=2948 width=12) (actual time=19.921..21.810 rows=4989 loops=1)
  Workers Planned: 1
  Workers Launched: 1
  -> Sort  (cost=4602.64..4610.01 rows=2948 width=12) (actual time=10.486..10.602 rows=2494 loops=2)
       Sort Key: created_at, id
       Sort Method: quicksort  Memory: 217kB
       Worker 0: Sort Method: quicksort  Memory: 83kB
       -> Parallel Seq Scan on tickets (cost=0.00..4432.75 rows=2948 width=12) (actual time=0.021..9.564 rows=2494 loops=2)
            Filter: ((service_id = 2) AND ((status)::text = 'waiting'::text))
            Rows Removed by Filter: 97508
Planning Time: 0.309 ms
Execution Time: 22.353 ms
```

### After adding indexes

```text
Incremental Sort (cost=8.15..8.20 rows=2 width=12) (actual time=0.095..0.110 rows=0 loops=1)
  Sort Key: created_at, id
  Presorted Key: created_at
  Full-sort Groups: 1  Sort Method: quicksort  Average Memory: 25kB  Peak Memory: 25kB
  -> Index Scan using ix_tickets_waiting on tickets (cost=0.12..8.14 rows=1 width=12) (actual time=0.002..0.009 rows=0 loops=1)
       Index Cond: (service_id = 2)
Planning Time: 1.961 ms
Execution Time: 0.318 ms
```

The plan changed from a parallel sequential scan followed by a sort to an index scan using `ix_tickets_waiting` and an incremental sort. The reported execution time decreased from **22.353 ms** to **0.318 ms** (about 70 times faster in these runs).

**Important limitation:** The first plan returned 4,989 rows and the second returned 0. These are not a strict same-result performance comparison; the waiting-ticket data may have changed between runs. Repeat both plans against unchanged data and verify matching row counts before claiming a definitive speedup.

## API

The planned API endpoints are listed below. Confirm that these paths match the routes in the current code before submission.

| Method | Endpoint | Purpose | Success | Errors | Requirement |
|---|---|---|---|---|---|
| GET | `/api/v1/services` | List active services | 200 | — | FR-01 |
| GET | `/api/v1/tickets?status=waiting` | List filtered and paged tickets | 200 | 400 | FR-03 |
| POST | `/api/v1/tickets` | Join the queue | 201 | 400, 422 | FR-01 |
| GET | `/api/v1/tickets/{id}` | Get ticket details and position/wait duration | 200 | 404 | FR-02, FR-03 |
| GET | `/api/v1/tickets/{id}/position` | Get current position and estimated wait | 200 | 404, 409 | FR-02 |
| PATCH | `/api/v1/tickets/{id}` | Change ticket status | 200 | 404, 409, 422 | FR-04, FR-05 |
| DELETE | `/api/v1/tickets/{id}` | Remove a mistaken ticket | 204 | 404 | FR-06 |
| GET | `/api/v1/services/{id}/queue` | List waiting tickets for a service | 200 | 404 | FR-03 |
| POST | `/api/v1/services/{id}/call-next` | Call the oldest waiting ticket for a service | 200 | 404, 409 | FR-03 |
| GET | `/api/v1/reports/daily` | Get daily ticket counts | 200 | 400 | FR-07 |

## 1. API success

![Successful API response in Postman](screenshots/api-success.png)

## 2. API error

![Error API response in Postman](screenshots/api-error.png)



## Tests

The Postman collection includes requests for listing services, creating and reading tickets, changing ticket status, deleting a ticket, and expected failure cases (including `404`, `409`, and `422`). Add a screenshot of the Collection Runner showing the actual test results.

![Postman Collection Runner results](screenshots/postman-runner.png)

## Reflection

The hardest part of this activity for me was API testing using Postman. I often encountered errors while testing my endpoints, such as 404 Not Found and 500 Internal Server Error. Sometimes, I thought my API was already working, but when I tested it, I discovered missing routes, incorrect responses, or serialization problems. These errors made the testing process challenging because I had to go back to my code, identify the cause, and fix it before testing again. Although it was frustrating, it helped me understand how APIs work and how important it is to test each endpoint properly.

Before the Flutter app starts using the API, I would improve API error handling and response consistency. I want to make sure that every endpoint returns clear and consistent JSON responses, especially when something goes wrong. This would make it easier for the Flutter app to understand the API responses, display appropriate messages to users, and handle errors without unexpected problems.

## Declaration

I used **ChatGPT** to help organize and draft this report from my project notes and assignment requirements. I will verify the content against my implementation and add the missing SQL, screenshots, and personal/project details. 