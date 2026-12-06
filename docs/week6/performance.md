

# Week 6: Indexes and `EXPLAIN ANALYZE`

## Query tested

```sql
EXPLAIN ANALYZE
SELECT id
FROM tickets
WHERE service_id = 2
  AND status = 'waiting'
ORDER BY created_at, id;
```

## Before adding indexes

```text
QUERY PLAN
--------------------------------------------------------------------------------------------------------------------------------
 Gather Merge  (cost=5602.65..5941.67 rows=2948 width=12) (actual time=19.921..21.810 rows=4989 loops=1)
   Workers Planned: 1
   Workers Launched: 1
   ->  Sort  (cost=4602.64..4610.01 rows=2948 width=12) (actual time=10.486..10.602 rows=2494 loops=2)
         Sort Key: created_at, id
         Sort Method: quicksort  Memory: 217kB
         Worker 0:  Sort Method: quicksort  Memory: 83kB
         ->  Parallel Seq Scan on tickets  (cost=0.00..4432.75 rows=2948 width=12) (actual time=0.021..9.564 rows=2494 loops=2)
               Filter: ((service_id = 2) AND ((status)::text = 'waiting'::text))
               Rows Removed by Filter: 97508
 Planning Time: 0.309 ms
 Execution Time: 22.353 ms
(12 rows)
```

## After adding indexes

```text
QUERY PLAN
-----------------------------------------------------------------------------------------------------------------------------------
 Incremental Sort  (cost=8.15..8.20 rows=2 width=12) (actual time=0.095..0.110 rows=0 loops=1)
   Sort Key: created_at, id
   Presorted Key: created_at
   Full-sort Groups: 1  Sort Method: quicksort  Average Memory: 25kB  Peak Memory: 25kB
   ->  Index Scan using ix_tickets_waiting on tickets  (cost=0.12..8.14 rows=1 width=12) (actual time=0.002..0.009 rows=0 loops=1)
         Index Cond: (service_id = 2)
 Planning Time: 1.961 ms
 Execution Time: 0.318 ms
(8 rows)
```

## Comparison

Before adding the index, PostgreSQL used a **Parallel Sequential Scan** to check rows in the `tickets` table, then sorted the matching tickets. The execution time was **22.353 ms**, and the plan returned **4,989 rows**.

After adding the index, PostgreSQL used **`ix_tickets_waiting`** to look up waiting tickets for service `2`. The plan used an Incremental Sort and reported an execution time of **0.318 ms**. This run was about **70 times faster** than the first run.

The result counts differ: the first plan returned 4,989 rows, while the second returned 0. Therefore, these timings are evidence that the index was selected and the second query ran quickly, but they are **not a strict same-result performance comparison**. The waiting-ticket data may have changed between runs. For a fair comparison, run both plans against the same unchanged data and confirm that both return the same number of rows.

## Conclusion

The `ix_tickets_waiting` index was used by the query after the index was added. The measured execution time decreased from **22.353 ms** to **0.318 ms**, although the different row counts mean the comparison should be repeated with unchanged data before claiming a definitive speedup.

