

# API Documentation

## Overview

The KlinikaQ API allows clients to view services and tickets, join the queue, update ticket statuses, delete tickets, and call the next waiting ticket.

**Base URL:** `http://127.0.0.1:5000/api/v1`  
**Content type:** `application/json` for requests with a JSON body.

## Endpoint Summary

| Method | Endpoint | Description |
|---|---|---|
| GET | `/services` | List active services |
| GET | `/tickets` | List tickets |
| GET | `/tickets/<ticket_id>` | Get one ticket |
| POST | `/tickets` | Create a ticket |
| PATCH | `/tickets/<ticket_id>` | Change a ticket's status |
| DELETE | `/tickets/<ticket_id>` | Delete a ticket |
| POST | `/services/<service_id>/call-next` | Call the next waiting ticket |

---

## GET `/services`

Returns active services.

### Parameters

None.

### Example Request

```
GET http://127.0.0.1:5000/api/v1/tickets
```


## GET `/tickets`

Returns tickets matching the supplied filters. If `status` is omitted, the API returns `waiting` tickets by default.

### Example Request

```http
GET /api/v1/services
```

### Success Response — `200 OK`

```json
{
    "items": [
        {
            "called_at": null,
            "created_at": "2026-12-01T13:51:55.131359+00:00",
            "id": 1,
            "in_line": 5,
            "position": 1,
            "service": "Consultation & Treatment",
            "service_id": 1,
            "status": "waiting"
        },
        {
            "called_at": null,
            "created_at": "2026-12-01T13:52:15.535247+00:00",
            "id": 2,
            "in_line": 5,
            "position": 2,
            "service": "Consultation & Treatment",
            "service_id": 1,
            "status": "waiting"
        },
        {
            "called_at": null,
            "created_at": "2026-12-01T13:52:28.350441+00:00",
            "id": 3,
            "in_line": 5,
            "position": 3,
            "service": "Consultation & Treatment",
            "service_id": 1,
            "status": "waiting"
        },
        {
            "called_at": null,
            "created_at": "2026-12-01T13:52:39.765864+00:00",
            "id": 4,
            "in_line": 5,
            "position": 4,
            "service": "Consultation & Treatment",
            "service_id": 1,
            "status": "waiting"
        },
        {
            "called_at": null,
            "created_at": "2026-12-01T13:52:59.925896+00:00",
            "id": 5,
            "in_line": 5,
            "position": 5,
            "service": "Consultation & Treatment",
            "service_id": 1,
            "status": "waiting"
        }
    ],
    "limit": 20,
    "offset": 0,
    "total": 5
}
```

### Error Response — `400 Bad Request`

Example request with an unsupported status:

```http
GET /api/v1/tickets?status=invalid
```

```json
{
    "status": 400,
    "title": "Unknown status 'invalid'."
}
```

---

## GET `/tickets/<ticket_id>`

Returns one ticket by ID.

### Path Parameters

| Parameter | Required | Description |
|---|---|---|
| `ticket_id` | Yes | ID of the ticket |

### Example Request

```http
GET /api/v1/tickets/3
```

### Success Response — `200 OK`

```json
{
    "called_at": null,
    "created_at": "2026-12-01T13:52:28.350441+00:00",
    "id": 3,
    "in_line": 5,
    "position": 3,
    "service": "Consultation & Treatment",
    "service_id": 1,
    "status": "waiting"
}
```

### Error Response — `404 Not Found`

```json
{
  "title": "Not Found",
  "status": 404
}
```

---

## POST `/tickets`

Creates a ticket and adds the client to the queue.

### Request Body

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Customer name, up to 80 characters |
| `email` | Yes | Customer email, up to 120 characters |
| `service_id` | Yes | ID of an existing active service |

### Example Request

```http
POST /api/v1/tickets
Content-Type: application/json
```

```json
{
  "name": "Test User 5",
  "email": "test5@msuiit.edu",
  "service_id": 1,
  "reason": "Test",
  "priority_type": "N"
}
```

### Success Response — `201 Created`

**Location header:** `/api/v1/tickets/57`

```json
{
    "called_at": null,
    "created_at": "2026-12-01T13:52:59.925896+00:00",
    "id": 5,
    "in_line": 5,
    "position": 5,
    "service": "Consultation & Treatment",
    "service_id": 1,
    "status": "waiting"
}
```

### Error Response — `422 Unprocessable Entity`

Example request with a service ID that does not exist or is inactive:

```json
{
  "name": "Test User 6",
  "email": "test6@msuiit.edu",
  "service_id": 99999,
  "reason": "Test",
  "priority_type": "N"
}
```

```json
{
    "errors": {
        "service_id": "No such service."
    },
    "status": 422,
    "title": "Invalid ticket."
}
```

### Error Response — `400 Bad Request`

Returned when the request body is not a JSON object.

```json
{
  "title": "Body must be a JSON object.",
  "status": 400
}
```

---

## PATCH `/tickets/<ticket_id>`

Changes a ticket's status.

### Path Parameters

| Parameter | Required | Description |
|---|---|---|
| `ticket_id` | Yes | ID of the ticket |

### Request Body

```json
{
  "status": "called"
}
```

### Allowed Status Changes

| Current Status | Allowed New Statuses |
|---|---|
| `waiting` | `called`, `left` |
| `called` | `served`, `no-show`, `waiting` |

### Example Request

```http
PATCH /api/v1/tickets/57
```

```json
{
  "status": "called"
}
```

### Success Response — `200 OK`

```json
{
    "called_at": "2026-12-01T14:04:03.548684+00:00",
    "created_at": "2026-12-01T13:51:55.131359+00:00",
    "id": 1,
    "in_line": null,
    "position": null,
    "service": "Consultation & Treatment",
    "service_id": 1,
    "status": "called"
}
```

### Error Response — `409 Conflict`

Example: trying to change a `waiting` ticket directly to `served`.

```json
{
  "title": "Cannot go from waiting to served.",
  "status": 409
}
```

### Error Response — `422 Unprocessable Entity`

Returned when the `status` field is missing or not one of the supported statuses.

```json
PATCH api/v1/tickets/2
{"status": ""}
```


```json
{
    "errors": {
        "status": "Must be one of ['called', 'left', 'no-show', 'served', 'waiting']."
    },
    "status": 422,
    "title": "Invalid change."
}
```

---

## DELETE `/tickets/<ticket_id>`

Deletes a ticket.

### Path Parameters

| Parameter | Required | Description |
|---|---|---|
| `ticket_id` | Yes | ID of the ticket |

### Example Request

```http
DELETE /api/v1/tickets/57
```

### Success Response — `204 No Content`

The response body is empty.

### Error Response — `404 Not Found`

Returned if the ticket does not exist, including when trying to delete the same ticket again.

```json
{
  "title": "Not Found",
  "status": 404
}
```

---

## POST `/services/<service_id>/call-next`

Calls the next waiting ticket for a service.

### Path Parameters

| Parameter | Required | Description |
|---|---|---|
| `service_id` | Yes | ID of the service |

### Example Request

```http
POST /api/v1/services/1/call-next
```

### Success Response — `200 OK`

```json
{
    "called_at": "2026-12-01T14:40:54.585269+00:00",
    "created_at": "2026-12-01T14:39:55.468250+00:00",
    "id": 1,
    "in_line": null,
    "position": null,
    "service": "Consultation & Treatment",
    "service_id": 1,
    "status": "called"
}
```

### Error Response — `409 Conflict`

Returned when no waiting ticket exists for that service.

```json
{
  "title": "No one is waiting for this service.",
  "status": 409
}
```

### Error Response — `404 Not Found`

Returned when the service ID does not exist.

```json
{
  "title": "Not Found",
  "status": 404
}
```

---


