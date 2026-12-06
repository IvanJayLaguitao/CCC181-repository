
# Concurrency: Call Next Safely

## Goal

Two staff members may click **Call Next** at nearly the same time. The app must prevent both staff members from calling the same waiting ticket.

## 1. Test with `FOR UPDATE`

I opened two psql terminals and ran the same query in both.

### Terminal 1

```sql
klinikaq=# BEGIN;
klinikaq=*# SELECT id
FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1
FOR UPDATE;
```

Output:

```text
 id
----
  1
(1 row)
```

Terminal 1 locked ticket `1`.

### Terminal 2

While Terminal 1 was still holding the lock, I ran the same query in Terminal 2:

```sql
klinikaq=# BEGIN;
klinikaq=*# SELECT id
FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1
FOR UPDATE;
```

Terminal 2 waited because Terminal 1 had locked the selected row.

### Commit

I ran this in Terminal 1:

```sql
klinikaq=*# COMMIT;
```

After Terminal 1 committed, Terminal 2 continued and returned ticket `1`:

```text
 id
----
  1
(1 row)
```

I then ran `COMMIT;` in Terminal 2.

```sql
klinikaq=*# COMMIT;
```

**Result:** `FOR UPDATE` makes the second transaction wait for the locked row. Since this test only selected the ticket and did not change its status, Terminal 2 could still return ticket `1` after the lock was released.

## 2. Test with `FOR UPDATE SKIP LOCKED`

I repeated the test using `FOR UPDATE SKIP LOCKED`.

### Terminal 1

```sql
klinikaq=# BEGIN;
klinikaq=*# SELECT id
FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Output:

```text
 id
----
  1
(1 row)
```

Terminal 1 locked ticket `1`.

### Terminal 2

While Terminal 1 was still holding the lock, I ran:

```sql
klinikaq=# BEGIN;
klinikaq=*# SELECT id
FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Output:

```text
 id
----
  2
(1 row)
```

Terminal 2 skipped locked ticket `1` and selected ticket `2` without waiting.

I committed both transactions:

```sql
klinikaq=*# COMMIT;
```

**Result:** `SKIP LOCKED` allows the second transaction to skip a row locked by another transaction and select a different available ticket.

## 3. How KlinikaQ prevents the race

In KlinikaQ, two staff members could click **Call Next** at the same time. Without concurrency protection, both requests might select the same waiting ticket.

The `call_next(service_id)` function uses `with_for_update(skip_locked=True)` to lock the selected ticket and skip tickets another request has locked. It then changes the ticket status to `called`, records the call time, and commits the transaction.

This means concurrent staff requests can claim different waiting tickets for the selected service, as long as another waiting ticket is available.

The transaction should stay short: select and update the ticket, then commit. The app should not wait for user input or perform slow outside operations while holding the lock.
