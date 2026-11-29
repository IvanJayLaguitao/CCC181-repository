# Week 6 Plan: Queries and API
 
## 1a. The questions my app asks
 
| Question | Who asks | Requirement | Kind of query |
| --- | --- | --- | --- |
| Who is waiting, with their name and service? | Staff (persona: Leo) | FR-03 | JOIN of three tables |
| What number am I, out of how many? | Person waiting (Mark) | FR-02 | Window function |
| How many joined, were served, or left each day? | Staff | FR-07 | Aggregate with FILTER, in a CTE |
| Which services had tickets today, including ones with none? | Staff | FR-07 | LEFT JOIN with GROUP BY |
| Who has waited longer than average? | Staff | FR-03 | Scalar subquery |
| What are the full details of a ticket, including its waiting time? | Staff | FR-03 | JOIN with calculated elapsed time |
| How many tickets are waiting, called, served, or no-show for each service today? | Staff | FR-07 | Conditional aggregation with `GROUP BY` |
| What is the current position of each waiting ticket within its service? | Staff | FR-03 | Window function with `PARTITION BY service_id` |
| Which tickets have been waiting longer than the expected service time? | Staff | FR-03 | Filter using a calculated duration |
| Which services are active and available for joining? | Person joining the queue | FR-01 | `WHERE active = TRUE` |
 
## 1b. Your API endpoints
 
| Method and path | Purpose | Success | Errors | Requirement |
| --- | --- | --- | --- | --- |
| `GET /api/v1/services` | List active services | 200 | | FR-01 |
| `GET /api/v1/tickets?status=waiting` | List tickets, filtered and paged | 200 | 400 | FR-03 |
| `POST /api/v1/tickets` | Join the queue | 201 | 400, 422 | FR-01 |
| `GET /api/v1/tickets/{id}` | One ticket with its position; return full details, including service, status, creation time, and wait duration | 200 | 404 | FR-02, FR-03 |
| `GET /api/v1/tickets/{id}/position` | Return the ticket's current position and estimated wait | 200 | 404, 409 | FR-02 |
| `PATCH /api/v1/tickets/{id}` | Change status (call, serve, no-show, leave) | 200 | 404, 409, 422 | FR-04, FR-05 |
| `DELETE /api/v1/tickets/{id}` | Remove a mistaken ticket | 204 | 404 | FR-06 |
| `GET /api/v1/services/{id}/queue` | List waiting tickets for one service | 200 | 404 | FR-03 |
| `POST /api/v1/services/{id}/call-next` | Call the oldest waiting ticket for a service | 200 | 404, 409 | FR-03 |
| `GET /api/v1/reports/daily` | Return daily counts for joined, served, left, and no-show tickets | 200 | 400 | FR-07 |
 