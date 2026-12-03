# 08 · Relational Databases and SQL · Personal Notes

> 🧭 **How to use this note:** Start with the map, then use the contents to jump to one SQL idea at a time. This is the Day 8 database foundation for the TaskForge API; examples follow the `toy_blog` schema you loaded into PostgreSQL.

## 📚 Table of contents

- [60-second map](#60-second-map)
- [Handwritten SQL quick sheet](#handwritten-sql-quick-sheet)
- [1. Relational databases and schemas](#1-relational-databases-and-schemas)
- [2. Keys, relationships, and constraints](#2-keys-relationships-and-constraints)
- [3. The toy blog schema and sample data](#3-the-toy-blog-schema-and-sample-data)
- [4. Reading data with SELECT](#4-reading-data-with-select)
- [5. NULL, aggregates, and grouping](#5-null-aggregates-and-grouping)
- [6. Joins](#6-joins)
- [7. Insert, update, and delete](#7-insert-update-and-delete)
- [8. Constraints, transactions, indexes, normalization](#8-constraints-transactions-indexes-normalization)
- [9. Designing TaskForge tables](#9-designing-taskforge-tables)
- [10. PostgreSQL hands-on workflow](#10-postgresql-hands-on-workflow)
- [11. Expected query results](#11-expected-query-results)
- [Common SQL traps](#common-sql-traps)
- [One-page recall](#one-page-recall)
- [Recall drill](#recall-drill)

### Visual guide

| Mark | Meaning |
|---|---|
| 🧠 **Remember** | A core fact worth recalling |
| ⚠️ **Trap** | Common SQL mistake or destructive behavior |
| 🔁 **Connection** | How concepts relate |
| 🛠️ **Practical** | SQL/psql command or schema example |

---

## 60-second map

```text
Tables store rows and columns
Primary keys identify rows
Foreign keys connect tables
SELECT + JOIN reads related data
Constraints protect correctness
Transactions make changes all-or-nothing
Indexes speed reads but cost storage/write work
```

**Memory sentence:**  
**Store each fact once, connect rows by keys, query with joins, protect changes with constraints and transactions.**

---

## Handwritten SQL quick sheet

> 📝 **Your notebook recap, organized:** These are the ideas visible in your handwritten Day 8 pages. Use this compact section when you want to refresh the exact SQL reminders before revisiting the longer explanations.

### Query shape vs. logical execution

Common PostgreSQL query layout:

```sql
SELECT columns
FROM table
JOIN other_table ON join_condition
WHERE row_condition
GROUP BY grouping_columns
HAVING group_condition
ORDER BY sort_column
LIMIT 10 OFFSET 20;
```

But the database's **logical processing order** is different:

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT / OFFSET
```

🧠 You write `SELECT` first, but the rows come from `FROM` first. This is why `WHERE` filters source rows, while `HAVING` filters groups after aggregation.

### Fast reminders from the page

| Your handwritten reminder | Precise version |
|---|---|
| `'...'` for values | SQL string values use single quotes, e.g. `WHERE name = 'Asha'`. |
| `"..."` for columns/tables | Double quotes delimit identifiers when needed, e.g. `"Order"`; ordinary lowercase names usually need no quotes. |
| `ON DELETE CASCADE` | Deleting a parent also deletes dependent child rows. |
| `ON DELETE RESTRICT` | Prevents deleting a parent while dependent rows exist. |
| `ON DELETE SET NULL` | Keeps child rows and sets their foreign-key column to `NULL`; that FK must allow nulls. |
| 1:N | The “many”/child side stores the foreign key. |
| N:M | Use a join/junction/association table with foreign keys to both sides. |
| `COALESCE(x, 0)` | Return `x` when non-NULL; otherwise return `0`. |
| `LIKE 'FAST%'` | Pattern match; `%` means zero or more characters. |
| `ILIKE '%http%'` | PostgreSQL case-insensitive pattern match; `%` around the word means it may occur anywhere. |
| `= NULL` ✗ | Use `IS NULL` / `IS NOT NULL`; comparisons with NULL produce unknown, not true. |
| `COUNT`, `SUM`, `AVG`, `MIN`, `MAX` | Aggregate functions summarize multiple rows. |
| `GROUP BY` | Collect rows with equal grouping values so aggregates are calculated per group. |
| `WHERE` / `HAVING` | Filter individual rows / filter grouped results. |
| ACID | Atomicity, Consistency, Isolation, Durability. |

### ACID: the transaction mnemonic

| Letter | Your quick note | Keep in mind |
|---|---|---|
| **A — Atomicity** | All or none | A transaction's changes commit together or roll back together. |
| **C — Consistency** | Rules hold | A committed transaction must leave the database satisfying its constraints/invariants. |
| **I — Isolation** | Concurrent work is separated | Transactions should not observe one another's unfinished changes; exact behavior depends on isolation level. |
| **D — Durability** | Commit survives | Once committed, changes persist across failures covered by the database's durability guarantees. |

### TaskForge relationship sketch from your notes

```text
projects (id PK)
   │ 1                         │ 1
   ├────< tasks                └────< tags
   │       id PK                       id PK
   │       project_id FK               project_id FK
   │       title, status               name
   │                                   UNIQUE(project_id, name)
   │
   └─ tasks >──── task_tags ────< tags
               task_id FK
               tag_id FK
               PK(task_id, tag_id)
```

- One project has many tasks and many tags.
- Tasks and tags are many-to-many through `task_tags`.
- The composite key `(task_id, tag_id)` uniquely identifies a task/tag link.
- `UNIQUE (project_id, name)` allows different projects to each have a tag named `bug`, while preventing duplicate `bug` tags within one project.

---

## 1. Relational databases and schemas

A relational database stores data in **tables**:

- **Column:** named attribute with a type.
- **Row:** one record.
- **Schema:** structure of tables, columns, types, and rules.
- **SQL:** language for defining, reading, and changing relational data.
- **PostgreSQL:** a relational database system that implements SQL plus PostgreSQL-specific features.

Example:

```text
authors
 id | name  | email
----+-------+-----------
  1 | Asha  | asha@x.io
  2 | Ravi  | ravi@x.io
```

### Why use a database instead of a JSON file?

A database provides:

- safe concurrent access by multiple programs/users
- integrity rules enforced centrally
- query capability over large datasets without loading everything into application memory
- transactions for groups of changes
- durability after a successful commit

### Common PostgreSQL types

| Type | Use |
|---|---|
| `INTEGER`, `BIGINT` | Whole numbers |
| `TEXT`, `VARCHAR(n)` | Text |
| `BOOLEAN` | True/false |
| `NUMERIC(12, 2)` | Exact decimal arithmetic, appropriate for money |
| `DATE` | Calendar date |
| `TIMESTAMPTZ` | Date/time with time-zone semantics; commonly store/use UTC |
| `UUID` | Unique identifier |
| `JSONB` | JSON-like structured data stored in PostgreSQL; use when appropriate, not as a substitute for relational design |

SQL string literals use **single quotes**: `'Asha'`. Double quotes identify database names, such as `"some_column"`.

### `NULL`

`NULL` means missing/unknown/not supplied. It is not zero and not an empty string. `NOT NULL` prevents a column from having a null value.

---

## 2. Keys, relationships, and constraints

### Primary key (PK)

A primary key uniquely identifies each row. It cannot be duplicated or null.

```sql
id SERIAL PRIMARY KEY
```

PostgreSQL assigns sequential IDs for `SERIAL`; modern generated identity columns are another option. The important idea is that the database generates a unique key.

### Foreign key (FK)

A foreign key references a key in another table and ensures the related row exists:

```text
authors                 posts
id | name               id | author_id | title
1  | Asha               1  | 1         | Intro to HTTP
```

`posts.author_id` references `authors.id`. The **many side** holds the FK in a one-to-many relationship.

### Relationship patterns

#### One-to-many (1:N)

One author has many posts; each post belongs to one author:

```text
authors (one) ──< posts (many)
                    author_id FK
```

#### Many-to-many (N:M)

A post can have many tags, and a tag can belong to many posts. Use a junction/association table:

```text
posts ──< post_tags >── tags
          post_id FK
          tag_id FK
```

The composite primary key `(post_id, tag_id)` uniquely identifies each link and prevents the same tag being attached twice to a post.

#### One-to-one (1:1)

Less common; often implemented with a foreign key that is also `UNIQUE`.

### What happens when a referenced parent is deleted?

| Foreign-key rule | Effect |
|---|---|
| `ON DELETE CASCADE` | Delete dependent child rows too |
| `ON DELETE RESTRICT` | Refuse parent deletion while dependent children exist |
| `ON DELETE SET NULL` | Keep child rows but clear their foreign key |

Choose intentionally. Cascade is convenient but a parent deletion can remove many related rows.

### Other constraints

| Constraint | Purpose |
|---|---|
| `PRIMARY KEY` | Unique, non-null row identity |
| `FOREIGN KEY` | Referenced row must exist |
| `UNIQUE` | No duplicate value/combinations |
| `NOT NULL` | Value is required |
| `DEFAULT` | Value supplied when insert omits the column |
| `CHECK` | Enforce a boolean rule, e.g. `views >= 0` |

The database is the final integrity boundary: it protects data even if a script or application path skips validation.

---

## 3. The toy blog schema and sample data

Your [toy_blog.sql](../../../infra/sql/toy_blog.sql) creates five tables:

```text
authors (id PK, name, email UNIQUE)
  1 ──< posts (id PK, author_id FK, title, views, published)
             1 ──< comments (id PK, post_id FK, body)

posts >──< tags through post_tags
             post_tags(post_id FK, tag_id FK, PK(post_id, tag_id))
```

Schema details:

- `authors.email` is `UNIQUE NOT NULL`.
- Each post references one author; `author_id` is `NOT NULL`.
- Comments reference posts.
- `post_tags` connects posts and tags with a composite primary key.
- The foreign keys use `ON DELETE CASCADE`.

### Toy data to reason about

Authors:

| id | name | email |
|---:|---|---|
| 1 | Asha | asha@x.io |
| 2 | Ravi | ravi@x.io |
| 3 | Meena | meena@x.io |

Posts:

| id | author_id | title | views | published |
|---:|---:|---|---:|---|
| 1 | 1 | Intro to HTTP | 120 | true |
| 2 | 1 | Why Docker | 80 | true |
| 3 | 2 | FastAPI basics | 200 | true |
| 4 | 2 | Draft: SQL notes | 0 | false |

Comments belong to posts 1 and 3. Post 2 and post 4 have no comments. Meena has no posts. These missing relationships are important when comparing `INNER JOIN` and `LEFT JOIN`.

Tags: `python`, `web`, `database`. The links are `(1, web)`, `(2, web)`, `(3, python)`, `(3, web)`, `(4, database)`.

---

## 4. Reading data with SELECT

### Basic query structure

```sql
SELECT title, views
FROM posts
WHERE published = TRUE
ORDER BY views DESC
LIMIT 2;
```

Result: FastAPI basics (200 views), Intro to HTTP (120 views).

| Clause | Job |
|---|---|
| `SELECT` | Which columns/expressions to return |
| `FROM` | Which table(s) to read |
| `WHERE` | Which individual rows to keep |
| `ORDER BY` | Sort results (`ASC` default, `DESC` descending) |
| `LIMIT` | Maximum result rows |
| `OFFSET` | Skip rows, often used with `LIMIT` for pagination |

Useful expressions:

```sql
WHERE views >= 100 AND published = TRUE
WHERE title IN ('Why Docker', 'FastAPI basics')
WHERE views BETWEEN 10 AND 200
WHERE title LIKE 'Fast%'
WHERE title ILIKE '%http%'      -- PostgreSQL case-insensitive matching
SELECT views * 2 AS double_views
SELECT DISTINCT name FROM tags
```

`%` in a `LIKE` pattern means any sequence of characters. `DISTINCT` removes duplicate result rows for the selected expression(s).

---

## 5. NULL, aggregates, and grouping

### Correctly test for NULL

SQL uses three-valued logic: true, false, and unknown. `NULL` is not equal to itself:

```sql
WHERE views = NULL       -- not the correct test; does not match NULL rows
WHERE views IS NULL      -- correct
WHERE views IS NOT NULL  -- correct
```

Use `COALESCE(value, fallback)` to replace null with a fallback:

```sql
COALESCE(SUM(p.views), 0)
```

### Aggregate functions

Aggregates combine multiple rows into one value:

- `COUNT(*)`
- `COUNT(column)`
- `SUM(column)`
- `AVG(column)`
- `MIN(column)`
- `MAX(column)`

`COUNT(*)` counts rows. `COUNT(column)` counts rows where that column is not `NULL`. Most aggregates ignore null values; `SUM` over no non-null values is `NULL`.

### `GROUP BY`

`GROUP BY` gathers rows with the same grouping key and returns one aggregate result per group:

```sql
SELECT author_id, COUNT(*) AS posts, SUM(views) AS total_views
FROM posts
GROUP BY author_id;
```

In PostgreSQL, each selected expression must either be in `GROUP BY` or be aggregated.

### `WHERE` vs `HAVING`

- `WHERE` filters individual rows **before** grouping.
- `HAVING` filters groups **after** aggregation.

```sql
SELECT author_id, COUNT(*) AS post_count
FROM posts
WHERE published = TRUE
GROUP BY author_id
HAVING COUNT(*) > 1;
```

### Logical query-processing order

Although we write `SELECT` first, a useful logical model is:

```text
FROM / JOIN
→ WHERE
→ GROUP BY
→ HAVING
→ SELECT
→ ORDER BY
→ LIMIT / OFFSET
```

This explains why a `SELECT` alias is generally unavailable in `WHERE`: `WHERE` is processed before the selected output alias exists.

---

## 6. Joins

A join combines rows from related tables, commonly using FK = PK.

### INNER JOIN

`JOIN` by itself means `INNER JOIN`: only rows that match on both sides.

```sql
SELECT p.title, a.name
FROM posts AS p
JOIN authors AS a ON a.id = p.author_id;
```

All four posts have an author, so all four appear.

### LEFT JOIN

`LEFT JOIN` keeps **every row from the left table**, with matching right-hand data or `NULL` if none exists:

```sql
SELECT a.name, p.title
FROM authors AS a
LEFT JOIN posts AS p ON p.author_id = a.id;
```

Meena appears with `NULL` for `p.title`, because she has no posts.

### Find rows with no match

```sql
SELECT a.name
FROM authors AS a
LEFT JOIN posts AS p ON p.author_id = a.id
WHERE p.id IS NULL;
```

This returns Meena.

### Count children while keeping parents with zero

```sql
SELECT a.name, COUNT(p.id) AS post_count
FROM authors AS a
LEFT JOIN posts AS p ON p.author_id = a.id
GROUP BY a.id, a.name
ORDER BY a.id;
```

`COUNT(p.id)` gives Asha 2, Ravi 2, Meena 0.

⚠️ `COUNT(*)` would count the preserved Meena-side row from the left join and report 1. Count a non-nullable column from the right/child table when you need zero for no match.

### Many-to-many needs two joins

Find posts with the `web` tag:

```sql
SELECT p.title
FROM posts AS p
JOIN post_tags AS pt ON pt.post_id = p.id
JOIN tags AS t ON t.id = pt.tag_id
WHERE t.name = 'web'
ORDER BY p.id;
```

Follow the relationship path: `posts → post_tags → tags`.

Aggregate tag names onto each post:

```sql
SELECT p.title, STRING_AGG(t.name, ', ' ORDER BY t.name) AS tags
FROM posts AS p
JOIN post_tags AS pt ON pt.post_id = p.id
JOIN tags AS t ON t.id = pt.tag_id
GROUP BY p.id, p.title
ORDER BY p.id;
```

---

## 7. Insert, update, and delete

### INSERT

```sql
INSERT INTO tags (name) VALUES ('devops');
INSERT INTO tags (name) VALUES ('go') RETURNING id, name;
```

`RETURNING` is a PostgreSQL feature that returns inserted/updated/deleted values, useful for retrieving a generated ID.

### UPDATE and DELETE

```sql
UPDATE posts
SET views = views + 10
WHERE id = 1;

DELETE FROM posts
WHERE published = FALSE;
```

⚠️ **An UPDATE or DELETE without `WHERE` affects every row.**

Safer habit:

1. Write a `SELECT ... WHERE ...` using the intended condition.
2. Check that the selected rows are exactly the ones to change.
3. Convert it to `UPDATE` or `DELETE`.
4. Use a transaction when appropriate so the operation can be rolled back before commit.

With `ON DELETE CASCADE`, deleting an author can also delete their posts, comments, and post-tag links. Know the cascade graph before running destructive statements.

---

## 8. Constraints, transactions, indexes, normalization

### Constraints: database-enforced invariants

The application can validate data, but the database must enforce critical rules too:

- `UNIQUE`: duplicate email rejected.
- `NOT NULL`: missing required title rejected.
- `FOREIGN KEY`: non-existent author rejected.
- `CHECK`: negative views rejected.
- `PRIMARY KEY`: duplicate/null row identity rejected.

The database prevents invalid writes regardless of which script or application path attempted them. An application can translate a uniqueness violation into an HTTP `409 Conflict`.

### Transactions and ACID

A transaction groups statements into an all-or-nothing unit:

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;       -- make permanent
-- or ROLLBACK; to undo the uncommitted changes
```

| ACID property | Meaning |
|---|---|
| **Atomicity** | All transaction changes happen, or none do |
| **Consistency** | Constraints/invariants hold before and after |
| **Isolation** | Concurrent transactions are isolated according to the database's isolation level |
| **Durability** | Committed data survives failures covered by the database's durability guarantees |

In SQLAlchemy, `session.commit()` commits a transaction. On failure, the application generally needs to roll back the failed transaction before continuing.

### Indexes

An index is an auxiliary structure that can help PostgreSQL find or sort rows without scanning an entire table.

- **Benefit:** faster lookups/orderings for suitable queries.
- **Cost:** storage, and extra work on inserts/updates/deletes to maintain the index.
- Primary keys and unique constraints create indexes automatically.
- PostgreSQL does **not** automatically index every foreign-key column.
- Add indexes based on query patterns and measured need; more indexes are not always better.

### Normalization: store each fact once

Avoid copying the author's name/email into every post. Store author data in `authors` and reference `authors.id` from `posts.author_id`.

Benefits:

- update a fact once rather than in every related row
- avoid inconsistent copies
- represent an author before they have any posts

Rules of thumb:

1. One value per cell; model many-to-many with a junction table, not a comma-separated list.
2. A column should describe the entity represented by that row.
3. Avoid storing values that can be derived reliably, e.g. a comment count that can be computed with `COUNT`.

---

## 9. Designing TaskForge tables

Day 8's design exercise leads into the next database-backed API:

| Table | Columns |
|---|---|
| `projects` | `id`, `name`, `description`, `created_at`, `updated_at` |
| `tasks` | `id`, `project_id`, `title`, `description`, `status`, `due_date`, timestamps |
| `tags` | `id`, `project_id`, `name` |
| `task_tags` | `task_id`, `tag_id` |

Relationships:

```text
projects (1) ──< tasks (many)
projects (1) ──< tags (many)
tasks    (many) >──< tags (many), through task_tags
```

Design decisions:

- `tasks.project_id` references the project's primary key.
- `tags.project_id` means tags belong to a project.
- `UNIQUE (project_id, name)` makes tag names unique **within a project**, while different projects may reuse the same tag name.
- `task_tags` can use composite primary key `(task_id, tag_id)`; a separate ID is unnecessary if the pair uniquely identifies the relationship.
- `ON DELETE CASCADE` from project to tasks is reasonable if tasks should not exist without their project; select the rule intentionally.
- Restrict status values in the database with a `CHECK`, e.g. `CHECK (status IN ('todo', 'in_progress', 'done'))`, and in Python with an enum such as `StrEnum`. API validation can then return `422` for unsupported values before the DB check.

---

## 10. PostgreSQL hands-on workflow

### Start the database and create a scratch database

```bash
cd ~/backend-journey/infra
docker compose up -d
docker compose ps
docker compose exec db createdb -U dev sqlplay
docker compose exec -T db psql -U dev -d sqlplay < sql/toy_blog.sql
```

`sqlplay` is separate from the `taskforge` database. `-T` disables pseudo-terminal allocation, which is useful when piping a SQL file into `psql`.

### Inspect tables

```bash
docker compose exec db psql -U dev -d sqlplay
```

Within `psql`:

- `\dt` → list tables
- `\d posts` → columns, keys, constraints
- `\l` → databases
- `\q` → quit

SQL statements end with `;`. `psql` meta-commands beginning with `\` generally do not.

### Trigger constraint errors deliberately

```sql
INSERT INTO posts (author_id, title) VALUES (99, 'orphan'); -- FK violation
INSERT INTO authors (name, email) VALUES ('Zed', 'ravi@x.io'); -- UNIQUE
INSERT INTO posts (author_id, title) VALUES (1, NULL); -- NOT NULL
ALTER TABLE posts
  ADD CONSTRAINT views_non_negative CHECK (views >= 0);
UPDATE posts SET views = -5 WHERE id = 1; -- CHECK violation
```

Read the database error: it identifies the table/constraint. The API layer can translate expected constraint failures into meaningful HTTP responses.

### Observe cascade

```sql
SELECT id, title FROM posts;
DELETE FROM authors WHERE name = 'Asha';
SELECT id, title FROM posts;
SELECT id FROM comments;
SELECT * FROM post_tags;
```

Deleting Asha cascades to posts 1 and 2, their comments, and their tag links. The `toy_blog.sql` script starts with `DROP TABLE ... CASCADE`, so rerunning it resets/recreates the toy schema and data.

⚠️ That `DROP TABLE` is intentionally destructive **to the toy tables**. Use it only in the scratch `sqlplay` database, not a database with real data.

### Roll back a mistake

```sql
BEGIN;
UPDATE posts SET views = 0;      -- intentionally missing WHERE
SELECT id, views FROM posts;     -- see the uncommitted changes
ROLLBACK;                        -- discard them
SELECT id, views FROM posts;     -- original values restored
```

Successful transaction:

```sql
BEGIN;
UPDATE posts SET views = views + 10 WHERE id = 1;
COMMIT;
SELECT views FROM posts WHERE id = 1;
```

---

## 11. Expected query results

### Published posts ordered by views

```sql
SELECT title, views
FROM posts
WHERE published = TRUE
ORDER BY views DESC;
```

Returns FastAPI basics (200), Intro to HTTP (120), Why Docker (80).

### Include authors with zero posts

```sql
SELECT a.name, COUNT(p.id) AS posts
FROM authors AS a
LEFT JOIN posts AS p ON p.author_id = a.id
GROUP BY a.id, a.name
ORDER BY a.id;
```

Returns Asha 2, Ravi 2, Meena 0.

### Comments per post

```sql
SELECT p.title, COUNT(c.id) AS comments
FROM posts AS p
JOIN comments AS c ON c.post_id = p.id
GROUP BY p.id, p.title
ORDER BY p.id;
```

Returns Intro to HTTP 2 and FastAPI basics 3. Posts with no comments do not appear because this is an inner join.

### Posts with no comments

```sql
SELECT p.title
FROM posts AS p
LEFT JOIN comments AS c ON c.post_id = p.id
WHERE c.id IS NULL
ORDER BY p.id;
```

Returns Why Docker and Draft: SQL notes.

### Posts written by Ravi

```sql
SELECT p.title
FROM posts AS p
JOIN authors AS a ON a.id = p.author_id
WHERE a.name = 'Ravi'
ORDER BY p.id;
```

Returns FastAPI basics and Draft: SQL notes.

### Most viewed post / comment count

```sql
SELECT title FROM posts ORDER BY views DESC LIMIT 1;
SELECT COUNT(*) FROM comments WHERE post_id = 3;
```

Returns FastAPI basics; comment count is 3.

---

## Common SQL traps

- `column = NULL` is not a null check; use `IS NULL`.
- `WHERE` filters rows; `HAVING` filters grouped results.
- `INNER JOIN` removes unmatched rows; `LEFT JOIN` preserves all left-side rows.
- To count zero children after a `LEFT JOIN`, use `COUNT(child.id)`, not `COUNT(*)`.
- Every selected non-aggregate expression must be grouped in PostgreSQL.
- An `UPDATE`/`DELETE` without a `WHERE` can affect every row.
- A foreign key references a parent key, but it does not automatically mean the FK column is indexed in PostgreSQL.
- Cascades can remove dependent rows transitively.
- SQL strings use single quotes; double quotes are for identifiers.
- A `NULL` is not an empty string or zero.
- Run reset scripts only against the intended scratch database.

---

## One-page recall

| Concept | Recall |
|---|---|
| Table / row / column | Collection / record / typed attribute |
| Schema | Structure and rules of the database |
| Primary key | Unique, non-null row identity |
| Foreign key | Reference to a key in another table |
| 1:N | FK is on the many/child side |
| N:M | Junction table with two FKs |
| `ON DELETE CASCADE` | Deleting parent deletes dependent rows |
| `NULL` | Unknown/absent value; test with `IS NULL` |
| `WHERE` / `HAVING` | Filter rows / filter groups |
| `INNER JOIN` | Only rows with matches |
| `LEFT JOIN` | All left rows, missing right values become NULL |
| `COUNT(child.id)` | Counts matching children; can show zero |
| Transaction | All-or-nothing group; `COMMIT` or `ROLLBACK` |
| Index | Faster eligible reads, extra storage/write maintenance |
| Normalization | Store each fact once, link by keys |
| Safe mutation | Verify a matching SELECT before UPDATE/DELETE |

**Logical query order:** `FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT/OFFSET`.

---

## Recall drill

1. Explain table, row, column, and schema.
2. Distinguish primary and foreign keys.
3. Which side of a 1:N relationship holds the FK?
4. Why does N:M need a junction table?
5. Compare `CASCADE`, `RESTRICT`, and `SET NULL`.
6. Why does `views = NULL` not work?
7. Distinguish `WHERE` and `HAVING`.
8. Explain INNER JOIN vs LEFT JOIN.
9. Why does `COUNT(*)` miscount a parent with zero children after a LEFT JOIN?
10. What does a transaction guarantee? When do you use `ROLLBACK`?
11. What are the benefit and cost of an index?
12. Why store author details once and reference an author ID?
13. What could be deleted by cascading from an author to their posts?
14. Why should you inspect rows with SELECT before changing them?
