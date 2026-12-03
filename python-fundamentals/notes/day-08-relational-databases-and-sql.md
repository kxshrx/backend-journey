# Day 8: Relational databases and SQL (the thinking-first version)

> Module 2, Day 8 of 30 · about 3.5 hours · written for a **Mac**
> **Everything you need for today is in this file.** Don't look anything else up.
> Save it as `notes/days/day-08.md` in your `backend-journey` repo.

---

## Read this first

**Today is built in two halves, so you can split it between the office and home:**

| Half | Where | What you need |
|---|---|---|
| **A. Learn it** (Parts 1 to 5, and Part 7) | **Office** | Just this file, and a pen and paper (or a notes app). **No Mac, Docker or terminal.** |
| **B. Try it** (Part 6) | **Home** | Your Mac with Docker running (from Day 5) |

You'll *predict* what SQL queries return **on paper first**, then **run them at home** to check yourself. That's the best way to learn SQL: your brain builds the model, then the database confirms it.

**Why a database, and why SQL?** Tomorrow TaskForge gets a real database. To design tables well and to read what SQLAlchemy does for you, you need the ideas below. **You won't write much raw SQL in your backend** (SQLAlchemy writes it), but you'll **design tables** and **read SQL** constantly, so this is a *thinking* day.

This is the trimmed version: **no performance experiments** (they come later, only where needed).

**Stop points and the floor rule.** Every part is complete on its own. **Floor rule (zero-energy day):** Parts 1 and 2 alone count as a day.

---

## How today works

| Part | Time | Where | What |
|---|---|---|---|
| Check-in | 5 min | office | **Recall** 3 things from Day 7 without looking; "today I'm done when…" in `journal.md` |
| **Part 1** | 20 min | office | What a database is: tables, rows, columns, types |
| **Part 2** | 30 min | office | Keys and relationships: one-to-many, many-to-many |
| Break | 5 min | | |
| **Part 3** | 45 min | office | **SQL** from scratch |
| **Part 4** | 25 min | office | Constraints, transactions, indexes, normalization |
| **Part 5** | 25 min | office | **Paper exercises**: predict the results |
| **Part 7** | 15 min | office | Design TaskForge's tables on paper |
| **Part 6** | 60 min | **home** | **Hands-on lab** with PostgreSQL |
| Wrap-up | 10 min | home | Questions, cheat sheet, commit |

(Part 7 is listed after Part 6 in the file but happens at the office. It's short, and it needs the ideas from Parts 1 to 4.)

**Stuck?** 5 minutes → write `TODO` and move on · 20 minutes → ask an AI for a *hint* using the prompt in `01-fastapi-start-here.md`. All answers are at the bottom: read them only **after** you've made your own prediction.

---

# Part 1 · What a database is (20 min)

### 1.1 Tables, rows, columns
A **relational database** stores data in **tables**. A table is like a spreadsheet with strict rules:
- Each **column** has a **name** and a **type** (every value in it must fit that type).
- Each **row** is one record (one author, one post).

```
authors
 id | name  | email
----+-------+-----------
  1 | Asha  | asha@x.io
  2 | Ravi  | ravi@x.io
  3 | Meena | meena@x.io
```
The **schema** is the full description of your tables: names, columns, types and rules. **SQL** (Structured Query Language) is the language you use to define tables and to read and change their data. **PostgreSQL** (the one in your Docker) is a database that understands SQL.

### 1.2 Why not just a JSON file or Excel?
A database gives you things files don't:
- **Safe sharing:** many users and programs read and write at the same time without corrupting each other.
- **Integrity rules:** the database *refuses* bad data (a post whose author doesn't exist).
- **Fast queries** over millions of rows, without loading everything into memory.
- **Transactions:** a group of changes that either **all** happen or **none** do (Part 4).
- **Durability:** once it says "saved", it survives a crash.

### 1.2 The types you'll use
| Type | Holds | Example |
|---|---|---|
| `INTEGER`, `BIGINT` | whole numbers | `42` |
| `TEXT` (or `VARCHAR(100)`) | text | `'hello'` |
| `BOOLEAN` | true/false | `TRUE` |
| `NUMERIC(12, 2)` | exact decimals (**use for money**) | `1234.50` |
| `DATE` | a calendar date | `'2026-12-21'` |
| `TIMESTAMPTZ` | a date and time **with time zone** (store UTC) | `'2026-12-21 10:00+00'` |
| `UUID` | a random unique id | |
| `JSONB` | JSON data (use sparingly) | |

Two details:
- **Strings in SQL use single quotes**: `'Asha'`. Double quotes are for *names* of tables and columns.
- **`NULL`** means "no value / unknown". It is **not** zero and **not** an empty string. A column can be declared `NOT NULL` to forbid it.

### 1.3 Auto-numbered ids
`id SERIAL PRIMARY KEY` makes Postgres hand out `1, 2, 3, …` automatically. (SQLAlchemy will create the modern equivalent for you; the idea is identical.)

### Part 1 done when
- [ ] You can explain table / row / column / schema, and what `NULL` means
- [ ] You can name three things a database gives you that a JSON file doesn't

---

# Part 2 · Keys and relationships (30 min)

### 2.1 Primary key
A **primary key (PK)** is the column (or columns) that **uniquely identifies each row**. It's never `NULL` and never repeated. `authors.id` is the PK of `authors`. Everything else points at a row *by its primary key*.

### 2.2 Foreign key
A **foreign key (FK)** is a column whose values must **match the primary key of a row in another table**. It's how tables connect:
```
authors                        posts
 id | name                      id | author_id | title
----+------                    ----+-----------+----------------
  1 | Asha        ◀────────────  1 |     1     | Intro to HTTP
  2 | Ravi        ◀────────────  3 |     2     | FastAPI basics
                                 (posts.author_id must be an existing authors.id)
```
The database **enforces** it: you can't create a post whose `author_id` doesn't exist, and (by default) you can't delete an author who still has posts.

### 2.3 What happens when the parent row is deleted? (`ON DELETE`)
When you declare a foreign key you choose the rule:
| Rule | Meaning |
|---|---|
| `ON DELETE CASCADE` | delete the children too (delete a project → its tasks go) |
| `ON DELETE RESTRICT` (default-ish) | **refuse** to delete a parent that still has children |
| `ON DELETE SET NULL` | keep the children, set their FK to `NULL` |

`CASCADE` is convenient but dangerous: one delete can remove a lot. Choose deliberately.

### 2.3 Relationships
**One-to-many (1:N)** is the most common. *One* author has *many* posts; *one* project has *many* tasks. The **"many" side holds the foreign key** (`posts.author_id`).

**Many-to-many (N:M).** A post can have *many* tags, and a tag can be on *many* posts. A single column can't hold that, so you add a **junction table** (also called a join table or association table) with **two foreign keys**:
```
posts            post_tags                tags
 id | title       post_id | tag_id         id | name
----+-------      --------+--------       ----+--------
  3 | FastAPI      3     |   1     ───▶    1 | python
                   3     |   2     ───▶    2 | web
```
Post 3 has tags 1 and 2. The junction table's **primary key is the pair** `(post_id, tag_id)`, which also stops the same tag being attached twice.

**One-to-one (1:1)** is rare (a user and their profile). You'd use a foreign key that is also `UNIQUE`.

### 2.4 Other column rules
- **`UNIQUE`:** no two rows may have the same value (e.g. `email`).
- **`NOT NULL`:** a value is required.
- **`DEFAULT`:** the value used when you don't supply one.
- **`CHECK`:** a custom rule, e.g. `CHECK (views >= 0)`.

### 2.5 The toy database you'll use all day
**Memorise the shape, not the data.** (This is the same schema you'll create at home in Part 6.)

```
authors  (id PK, name, email UNIQUE)
   │ 1
   │
   ▼ many
posts    (id PK, author_id FK→authors, title, views, published)
   │ 1                              │ 1
   ▼ many                           ▼ many
comments (id PK, post_id FK→posts, body)     post_tags (post_id FK→posts, tag_id FK→tags, PK(post_id, tag_id))
                                                              ▲ many
                                                              │ 1
                                                         tags (id PK, name UNIQUE)
```
**The data** (keep this page handy for Part 5):

`authors`
| id | name | email |
|---|---|---|
| 1 | Asha | asha@x.io |
| 2 | Ravi | ravi@x.io |
| 3 | Meena | meena@x.io |

`posts`
| id | author_id | title | views | published |
|---|---|---|---|---|
| 1 | 1 | Intro to HTTP | 120 | TRUE |
| 2 | 1 | Why Docker | 80 | TRUE |
| 3 | 2 | FastAPI basics | 200 | TRUE |
| 4 | 2 | Draft: SQL notes | 0 | FALSE |

`comments`
| id | post_id | body |
|---|---|---|
| 1 | 1 | Great! |
| 2 | 1 | Thanks |
| 3 | 3 | Helpful |
| 4 | 3 | More please |
| 5 | 3 | +1 |

`tags`
| id | name |
|---|---|
| 1 | python |
| 2 | web |
| 3 | database |

`post_tags` (post_id, tag_id): (1, 2), (2, 2), (3, 1), (3, 2), (4, 3)

Notice: **Meena (author 3) has no posts**, **post 2 and post 4 have no comments**. Those gaps matter for joins.

### Part 2 done when
- [ ] You can explain primary key vs foreign key, and which side of a 1:N holds the FK
- [ ] You can explain why many-to-many needs a junction table
- [ ] You can say what `ON DELETE CASCADE` does and why it's risky

---

# Part 3 · SQL from scratch (45 min)

All examples use the toy data above, and the results shown are what you'll get.

### 3.1 Reading rows: `SELECT`
```sql
SELECT title, views
FROM posts
WHERE published = TRUE
ORDER BY views DESC
LIMIT 2;
```
| title | views |
|---|---|
| FastAPI basics | 200 |
| Intro to HTTP | 120 |

- `SELECT` which columns (`*` = all) · `FROM` which table · `WHERE` which rows · `ORDER BY` the order (`DESC` = biggest first) · `LIMIT` how many rows (with `OFFSET n` to skip: that's **pagination**).
- Comparisons: `=`, `<>` (not equal), `<`, `>`, `<=`, `>=`. Combine with `AND`, `OR`, `NOT`. Also: `IN ('a', 'b')`, `BETWEEN 1 AND 10`, `LIKE 'Fast%'` (`%` = any characters), and `ILIKE` for **case-insensitive** matching (Postgres): `WHERE title ILIKE '%http%'`.
- `DISTINCT` removes duplicate rows: `SELECT DISTINCT name FROM tags`.
- Name a result column with `AS`: `SELECT views * 2 AS double_views`.

### 3.2 `NULL` is special
`NULL` means "unknown", so it is **never equal to anything, not even itself**:
```sql
SELECT * FROM posts WHERE views = NULL;      -- returns NOTHING, ever
SELECT * FROM posts WHERE views IS NULL;     -- the correct way (IS NULL / IS NOT NULL)
```
`COALESCE(x, 0)` gives `x`, or `0` if `x` is `NULL`.

### 3.3 Counting and summing: aggregates and `GROUP BY`
**Aggregate functions** collapse many rows into one value: `COUNT(*)`, `SUM(col)`, `AVG(col)`, `MIN(col)`, `MAX(col)`.
```sql
SELECT COUNT(*) FROM posts;                                   -- 4
SELECT ROUND(AVG(views), 1) FROM posts WHERE published = TRUE; -- 133.3
```
`COUNT(*)` counts rows. `COUNT(col)` counts rows where `col` is **not NULL**. Aggregates ignore `NULL` values.

**`GROUP BY`** forms **groups** of rows that share a value, and gives you **one result row per group**:
```sql
SELECT author_id, COUNT(*) AS posts, SUM(views) AS total_views
FROM posts
GROUP BY author_id;
```
| author_id | posts | total_views |
|---|---|---|
| 1 | 2 | 200 |
| 2 | 2 | 200 |

**The rule in Postgres:** every column in the `SELECT` must either be in the `GROUP BY` **or** be wrapped in an aggregate.

**`HAVING`** filters **groups** (after grouping); **`WHERE`** filters **rows** (before grouping):
```sql
SELECT author_id, COUNT(*) FROM posts GROUP BY author_id HAVING COUNT(*) > 1;
```

### 3.4 How a query is processed (the mental model)
You *write*: `SELECT … FROM … WHERE … GROUP BY … HAVING … ORDER BY … LIMIT`.
The database *runs* them in this order:
```
FROM (+ JOINs)  →  WHERE  →  GROUP BY  →  HAVING  →  SELECT  →  ORDER BY  →  LIMIT
 get the rows      filter    make groups   filter     compute     sort        trim
                   rows                    groups     columns
```
This explains why you can't use a `SELECT` alias inside `WHERE` (the alias doesn't exist yet when `WHERE` runs).

### 3.5 `JOIN`: combining tables
A join lines up rows from two tables using a condition (usually *FK = PK*).

**`INNER JOIN`** (just `JOIN`): only rows that have a match on **both** sides.
```sql
SELECT p.title, a.name
FROM posts p
JOIN authors a ON a.id = p.author_id;
```
(`p` and `a` are short **aliases** for the tables.)
| title | name |
|---|---|
| Intro to HTTP | Asha |
| Why Docker | Asha |
| FastAPI basics | Ravi |
| Draft: SQL notes | Ravi |

**`LEFT JOIN`**: **every row from the left table**, plus the matching right row **or `NULL` if there is none**.
```sql
SELECT a.name, p.title
FROM authors a
LEFT JOIN posts p ON p.author_id = a.id;
```
| name | title |
|---|---|
| Asha | Intro to HTTP |
| Asha | Why Docker |
| Ravi | FastAPI basics |
| Ravi | Draft: SQL notes |
| **Meena** | **NULL** *(no posts, but kept)* |

**"Find the ones with nothing"** is a classic: LEFT JOIN, then keep the rows where the right side is `NULL`:
```sql
SELECT a.name
FROM authors a
LEFT JOIN posts p ON p.author_id = a.id
WHERE p.id IS NULL;          -- Meena
```
**Counting with a LEFT JOIN** (include zeros): count a column from the *right* table:
```sql
SELECT a.name, COUNT(p.id) AS posts
FROM authors a
LEFT JOIN posts p ON p.author_id = a.id
GROUP BY a.id, a.name
ORDER BY a.id;
```
| name | posts |
|---|---|
| Asha | 2 |
| Ravi | 2 |
| Meena | 0 |

(`COUNT(p.id)` counts only non-NULL ids, so Meena gets 0. `COUNT(*)` would wrongly give her 1.)

### 3.6 Many-to-many queries (two joins)
Posts tagged `web`:
```sql
SELECT p.title
FROM posts p
JOIN post_tags pt ON pt.post_id = p.id
JOIN tags t       ON t.id = pt.tag_id
WHERE t.name = 'web'
ORDER BY p.id;
```
→ Intro to HTTP, Why Docker, FastAPI basics. (You walk **posts → post_tags → tags**, following the foreign keys.)

Tags of each post on one line (Postgres `STRING_AGG`):
```sql
SELECT p.title, STRING_AGG(t.name, ', ' ORDER BY t.name) AS tags
FROM posts p
JOIN post_tags pt ON pt.post_id = p.id
JOIN tags t       ON t.id = pt.tag_id
GROUP BY p.id, p.title
ORDER BY p.id;
```
→ `FastAPI basics | python, web`, and so on.

### 3.7 Changing data: `INSERT`, `UPDATE`, `DELETE`
```sql
INSERT INTO tags (name) VALUES ('devops');                  -- add a row
INSERT INTO tags (name) VALUES ('go') RETURNING id, name;   -- add it and get the new row back (Postgres)
UPDATE posts SET views = views + 10 WHERE id = 1;           -- change rows
DELETE FROM posts WHERE published = FALSE;                  -- remove rows
```
**The golden rule: `UPDATE` and `DELETE` without a `WHERE` hit EVERY row.** `UPDATE posts SET views = 0;` zeroes the whole table. Habit: first write it as a `SELECT … WHERE …` to *see* which rows it would touch, and only then change `SELECT` into `UPDATE`/`DELETE`. (And in real work, do it inside a **transaction** you can roll back: Part 4.)

### 3.8 Where this appears in your backend
You'll write Python like `select(Project).where(Project.id == 5)`, and SQLAlchemy **generates** the SQL above. In your dev logs (`SQL_ECHO=true`) you'll *read* that SQL. Understanding `JOIN`, `WHERE` and `GROUP BY` is what lets you tell whether the ORM is doing something sensible.

### Part 3 done when
- [ ] You can explain `WHERE` vs `HAVING`, and what `GROUP BY` does
- [ ] You can explain INNER JOIN vs LEFT JOIN, and write "find authors with no posts"
- [ ] You can explain why `= NULL` never matches, and why `UPDATE` without `WHERE` is dangerous

---

# Part 4 · Constraints, transactions, indexes, normalization (25 min)

### 4.1 Constraints: the database as the last line of defence
Your Python code (Pydantic) validates input. The **database enforces its own rules too**, as a safety net against bugs, scripts and mistakes:
- `NOT NULL`, `UNIQUE`, `PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, `DEFAULT`.
- When you break one, the database raises an **error** and the change is refused. Your app must handle these (for example, a `UNIQUE` violation is where your **409 Conflict** comes from).

### 4.2 Transactions and ACID
A **transaction** groups several changes into **one all-or-nothing unit**:
```sql
BEGIN;                                              -- start
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;                                             -- make it permanent  (or ROLLBACK; to undo everything)
```
If the server crashes after the first `UPDATE`, you don't lose 100 into thin air: **nothing** is applied. The famous **ACID** properties in plain words:
| | Meaning |
|---|---|
| **A**tomicity | all of it happens, or none of it |
| **C**onsistency | the rules (constraints) always hold after a transaction |
| **I**solation | concurrent transactions don't see each other's half-finished work |
| **D**urability | once committed, it survives a crash |

In SQLAlchemy, `session.commit()` is exactly `COMMIT`, and an error means `ROLLBACK`. That's why you saw `try/finally` and `yield` for the session on Day 4.

### 4.3 Indexes (the idea only)
An **index** is like the index at the back of a book: instead of reading every page to find "TCP", you look it up and jump to the page. A database index lets it find rows by a column without scanning the whole table.
- **Benefit:** much faster lookups and sorting on that column (matters when tables are big).
- **Cost:** extra storage, and slightly slower writes (the index must be updated).
- Primary keys and `UNIQUE` columns get an index automatically. **Postgres does *not* automatically index foreign key columns**; you add those yourself when needed.
- You'll add indexes in Module 4, **only where they're needed**. Nothing to do today.

### 4.4 Normalization: "store each fact once"
**Bad design:** a `posts` table that copies the author's name and email into **every post**:
| id | title | author_name | author_email |
|---|---|---|---|
| 1 | Intro | Asha | asha@x.io |
| 2 | Docker | Asha | asha@x.io |

Problems: if Asha changes her email you must fix every post (miss one and the data disagrees); and you can't store an author who has no posts yet.
**Good design:** put each fact in **one place**, and **reference it by ID** (`posts.author_id` → `authors.id`). That's **normalization**. In three rules of thumb:
1. One value per cell (no comma-separated lists in a column: use a junction table).
2. Every column describes **the thing the row is about** (author details live in `authors`).
3. Don't store what you can **compute** (a post's comment count: compute it with `COUNT`).

### Part 4 done when
- [ ] You can explain what a transaction guarantees, using the bank-transfer example
- [ ] You can explain what an index is and its cost
- [ ] You can explain why we don't copy the author's name into every post

---

# Part 5 · Paper exercises: predict, don't run (25 min)

Use the toy data from Part 2.5. **Write your answer for each on paper first.** Answers are at the bottom.

### A. What does each query return?
1.
```sql
SELECT title, views FROM posts WHERE published = TRUE ORDER BY views DESC;
```
2.
```sql
SELECT a.name, COUNT(p.id) AS posts
FROM authors a LEFT JOIN posts p ON p.author_id = a.id
GROUP BY a.id, a.name ORDER BY a.id;
```
3.
```sql
SELECT a.name, COALESCE(SUM(p.views), 0) AS total_views
FROM authors a LEFT JOIN posts p ON p.author_id = a.id
GROUP BY a.id, a.name ORDER BY a.id;
```
4.
```sql
SELECT p.title, COUNT(c.id) AS comments
FROM posts p JOIN comments c ON c.post_id = p.id
GROUP BY p.id, p.title ORDER BY p.id;
```
5.
```sql
SELECT p.title FROM posts p
LEFT JOIN comments c ON c.post_id = p.id
WHERE c.id IS NULL ORDER BY p.id;
```
6.
```sql
SELECT a.name, COUNT(*) AS posts
FROM authors a JOIN posts p ON p.author_id = a.id
GROUP BY a.id, a.name HAVING COUNT(*) > 1 ORDER BY a.id;
```
7. How many rows does this return? Why?
```sql
SELECT * FROM posts WHERE views = NULL;
```
8. After this runs, which rows are left in `posts`, `comments` and `post_tags`? (Assume the foreign keys use `ON DELETE CASCADE`.)
```sql
DELETE FROM authors WHERE name = 'Asha';
```

### B. Write the SQL
9. The titles of all posts written by Ravi.
10. The title of the post with the most views.
11. How many comments post 3 has.
12. The **distinct** tag names used on Ravi's posts.
13. Delete all unpublished posts. *(Which other rows disappear because of the cascade?)*
14. Add 10 views to post 1.

*Hints for 12: you need `tags`, `post_tags`, `posts` and `authors`, so that's a chain of joins.*

### Part 5 done when
- [ ] You wrote all 14 answers before looking
- [ ] You checked them against the answers and re-read the part of this file for each miss

---

# Part 7 · Design TaskForge's tables on paper (15 min)

(Do this at the office after Part 4. It's the thinking behind tomorrow's build.)

TaskForge is the API you'll build for the next three weeks: a project and task manager. Here are the **Week 1 tables** and their columns:

| Table | Columns |
|---|---|
| `projects` | id, name, description, created_at, updated_at |
| `tasks` | id, **project_id**, title, description, status (`todo`/`in_progress`/`done`), due_date, created_at, updated_at |
| `tags` | id, **project_id**, name |
| `task_tags` | **task_id**, **tag_id** |

On paper:
1. Draw one box per table. Mark each **primary key** and each **foreign key** (an arrow from the FK to the table it points at).
2. Label each relationship: is it **1:N** or **N:M**?
3. Decide **what should happen to tasks when their project is deleted** (`CASCADE`, `RESTRICT` or `SET NULL`) and write one sentence why.
4. `tags` has a `project_id`. Why? And what rule should stop two tags in the **same** project from having the same name?
5. Why does `task_tags` have **no `id` column**? What is its primary key?
6. `status` has only three allowed values. Name two ways to enforce that, one in the database and one in Python.

Answers are at the bottom.

---

# Part 6 · Hands-on lab at home (60 min)

Now run everything on a real PostgreSQL and compare with your paper answers.

### 6.1 Make sure Postgres is running
```bash
cd ~/backend-journey/infra
docker compose up -d
docker compose ps
```
(Docker Desktop must be open. `ps` should show `db` as running.)

### 6.2 Create a practice database and load the toy data
Create `infra/sql/toy_blog.sql` (type or paste; it's setup data). The `DROP` line at the top lets you **reset everything** by re-running the file:
```sql
DROP TABLE IF EXISTS post_tags, comments, tags, posts, authors CASCADE;

CREATE TABLE authors (
    id    SERIAL PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE posts (
    id        SERIAL PRIMARY KEY,
    author_id INTEGER NOT NULL REFERENCES authors(id) ON DELETE CASCADE,
    title     TEXT NOT NULL,
    views     INTEGER NOT NULL DEFAULT 0,
    published BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE comments (
    id      SERIAL PRIMARY KEY,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    body    TEXT NOT NULL
);

CREATE TABLE tags (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE post_tags (
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);

INSERT INTO authors (name, email) VALUES
    ('Asha', 'asha@x.io'), ('Ravi', 'ravi@x.io'), ('Meena', 'meena@x.io');

INSERT INTO posts (author_id, title, views, published) VALUES
    (1, 'Intro to HTTP', 120, TRUE),
    (1, 'Why Docker', 80, TRUE),
    (2, 'FastAPI basics', 200, TRUE),
    (2, 'Draft: SQL notes', 0, FALSE);

INSERT INTO comments (post_id, body) VALUES
    (1, 'Great!'), (1, 'Thanks'), (3, 'Helpful'), (3, 'More please'), (3, '+1');

INSERT INTO tags (name) VALUES ('python'), ('web'), ('database');

INSERT INTO post_tags (post_id, tag_id) VALUES (1, 2), (2, 2), (3, 1), (3, 2), (4, 3);
```
Then, from the `infra` folder:
```bash
docker compose exec db createdb -U dev sqlplay
docker compose exec -T db psql -U dev -d sqlplay < sql/toy_blog.sql
```
- The first command makes a database called `sqlplay` (a scratch one, separate from `taskforge`).
- The second feeds your file into `psql`. **Expect** lines like `CREATE TABLE` and `INSERT 0 3`.

### 6.3 Open the SQL prompt
```bash
docker compose exec db psql -U dev -d sqlplay
```
Useful commands inside (they start with a backslash and need no `;`): `\dt` (list tables) · `\d posts` (describe a table: columns, keys, constraints) · `\q` (quit). SQL statements end with `;`.
- [ ] Run `\dt` and `\d posts`. Find the foreign key and the `ON DELETE CASCADE` in the description.

### 6.4 Check your predictions
Run each query from **Part 5A** (type it in `psql`), and compare with what you predicted. Then write and run your own answers for **Part 5B**. For every mismatch, find *why* (that's the learning).

### 6.5 Break things on purpose (and read the errors)
Run each; **read the error**; note which constraint it violated.
```sql
INSERT INTO posts (author_id, title) VALUES (99, 'orphan');          -- foreign key violation
INSERT INTO authors (name, email) VALUES ('Zed', 'ravi@x.io');        -- unique violation
INSERT INTO posts (author_id, title) VALUES (1, NULL);                -- not-null violation
ALTER TABLE posts ADD CONSTRAINT views_non_negative CHECK (views >= 0);
UPDATE posts SET views = -5 WHERE id = 1;                             -- check violation
```
- **Notice:** each error names the table and the constraint. When the "duplicate email" error reaches your FastAPI app later, that's what you'll turn into a **409**.

### 6.6 Cascade in action
```sql
SELECT id, title FROM posts;
DELETE FROM authors WHERE name = 'Asha';
SELECT id, title FROM posts;           -- posts 1 and 2 are gone
SELECT id FROM comments;               -- comments on post 1 are gone
SELECT * FROM post_tags;               -- tag links for posts 1 and 2 are gone
```
**Reset** the toy data any time by running the loader again (outside `psql`):
`docker compose exec -T db psql -U dev -d sqlplay < sql/toy_blog.sql`

### 6.7 Transactions: undo a disaster safely
```sql
BEGIN;
UPDATE posts SET views = 0;            -- the "forgot the WHERE" disaster
SELECT id, views FROM posts;           -- everything is 0 (inside the transaction)
ROLLBACK;                              -- undo!
SELECT id, views FROM posts;           -- back to normal
```
Then a successful one:
```sql
BEGIN;
UPDATE posts SET views = views + 10 WHERE id = 1;
COMMIT;
SELECT views FROM posts WHERE id = 1;  -- 130 (permanent)
```

### 6.8 A few more
```sql
INSERT INTO tags (name) VALUES ('devops') RETURNING id, name;    -- you get the new id back
SELECT title FROM posts WHERE title ILIKE '%http%';              -- case-insensitive search
SELECT p.title, STRING_AGG(t.name, ', ' ORDER BY t.name) AS tags
FROM posts p JOIN post_tags pt ON pt.post_id = p.id JOIN tags t ON t.id = pt.tag_id
GROUP BY p.id, p.title ORDER BY p.id;
```
Quit with `\q`.

### Part 6 done when
- [ ] The toy database loads and `\dt` shows 5 tables
- [ ] You ran the Part 5A queries and understood every difference from your predictions
- [ ] You triggered the 4 constraint errors, a cascade, and a rollback

*(If you're out of time at home: do 6.1 to 6.4. The rest can go on the Day 12 buffer or a slow evening.)*

---

## Wrap-up (10 min)

**1. Explain without notes** (aloud, or 1 to 2 lines each)
1. Table, row, column, schema: what is each?
2. Primary key vs foreign key. Which side of a one-to-many holds the foreign key?
3. How do you model many-to-many, and what is the junction table's primary key?
4. `WHERE` vs `HAVING`: what's the difference?
5. INNER JOIN vs LEFT JOIN. How do you find "authors with no posts"?
6. Why does `WHERE x = NULL` return nothing? What do you write instead?
7. What does a transaction guarantee? What are `COMMIT` and `ROLLBACK`?
8. What is an index, and what does it cost?

**2. Cheat sheet:** one line per question in `notes/00-python-cheatsheet.md` (or a new `notes/sql.md`): your own words plus the smallest example.

**3. Journal** (`journal.md`): `Did: … / Confused me: … / Tomorrow starts with: …`

**4. Commit and push** (VS Code Source Control: message, **Commit**, **Sync/Push**), or:
```bash
cd ~/backend-journey
git add .
git commit -m "day 8: sql and relational databases"
git push
```

**Tomorrow (Day 9):** the TaskForge build begins: a project skeleton, **SQLAlchemy** models for the tables you designed in Part 7, and your first **Alembic migration** (the tool that creates and changes tables from code). It uses what you learned today, so Part 7 is the best preparation. **Docker must be running.** Tell me **"Day 9 please"** and anything that confused you today.

### Day 8 done when
- [ ] Parts 1 to 5 and 7 done (on paper), checked against the answers
- [ ] Part 6 done at home (or the first four steps, with the rest on the buffer day)
- [ ] Cheat sheet lines, journal and commit done

---

# Quick reference (keep this)

```sql
-- read
SELECT col1, col2 FROM t WHERE cond ORDER BY col DESC LIMIT 10 OFFSET 20;
SELECT DISTINCT col FROM t;
-- aggregates
SELECT g, COUNT(*), SUM(x), AVG(x), MIN(x), MAX(x) FROM t GROUP BY g HAVING COUNT(*) > 1;
-- joins
SELECT ... FROM a JOIN b ON b.a_id = a.id;            -- only matches
SELECT ... FROM a LEFT JOIN b ON b.a_id = a.id;       -- all of a, NULL where no b
... WHERE b.id IS NULL;                               -- rows of a with NO match in b
-- change
INSERT INTO t (c1, c2) VALUES (1, 'x') RETURNING id;
UPDATE t SET c = c + 1 WHERE id = 5;                  -- ALWAYS a WHERE
DELETE FROM t WHERE id = 5;                           -- ALWAYS a WHERE
-- transaction
BEGIN; ... COMMIT;   -- or ROLLBACK;
```
**Rules:** PK = unique row id · FK = points at another table's PK · the "many" side holds the FK · N:M needs a junction table · `NULL` needs `IS NULL` · `WHERE` filters rows, `HAVING` filters groups · LEFT JOIN keeps unmatched left rows · every `SELECT` column is in `GROUP BY` or an aggregate · never `UPDATE`/`DELETE` without `WHERE`.
**Order a query runs:** FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT.
**psql:** `\dt` tables · `\d table` describe · `\l` databases · `\q` quit · `docker compose exec db psql -U dev -d sqlplay`

---

# Answers

### Part 5A: what each query returns
1. | title | views |
   |---|---|
   | FastAPI basics | 200 |
   | Intro to HTTP | 120 |
   | Why Docker | 80 |
2. | name | posts |
   |---|---|
   | Asha | 2 |
   | Ravi | 2 |
   | Meena | 0 |
3. | name | total_views |
   |---|---|
   | Asha | 200 |
   | Ravi | 200 |
   | Meena | 0 |
   (Meena's `SUM` is `NULL`; `COALESCE` turns it into 0.)
4. | title | comments |
   |---|---|
   | Intro to HTTP | 2 |
   | FastAPI basics | 3 |
   (Posts with no comments don't appear: it's an inner join.)
5. `Why Docker` and `Draft: SQL notes` (the posts with no comments).
6. | name | posts |
   |---|---|
   | Asha | 2 |
   | Ravi | 2 |
   (Meena isn't there: inner join, and 0 posts anyway.)
7. **0 rows.** `views = NULL` is never true (`NULL` is "unknown"). Use `IS NULL`. (And no post has a `NULL` views value anyway.)
8. After deleting Asha, `CASCADE` removes her posts (1 and 2), their comments, and their tag links. Left: **posts** 3 and 4; **comments** 3, 4, 5; **post_tags** (3,1), (3,2), (4,3).

### Part 5B: the SQL
9.
```sql
SELECT p.title FROM posts p JOIN authors a ON a.id = p.author_id WHERE a.name = 'Ravi' ORDER BY p.id;
```
→ FastAPI basics, Draft: SQL notes
10.
```sql
SELECT title FROM posts ORDER BY views DESC LIMIT 1;
```
→ FastAPI basics
11.
```sql
SELECT COUNT(*) FROM comments WHERE post_id = 3;
```
→ 3
12.
```sql
SELECT DISTINCT t.name
FROM tags t
JOIN post_tags pt ON pt.tag_id = t.id
JOIN posts p      ON p.id = pt.post_id
JOIN authors a    ON a.id = p.author_id
WHERE a.name = 'Ravi'
ORDER BY t.name;
```
→ database, python, web
13.
```sql
DELETE FROM posts WHERE published = FALSE;
```
Post 4 is deleted, and with it (through `CASCADE`) its tag link `(4, 3)` and any comments on it.
14.
```sql
UPDATE posts SET views = views + 10 WHERE id = 1;
```

### Part 7: TaskForge tables
1–2. **Relationships:** `projects` **1:N** `tasks` (FK `tasks.project_id`) · `projects` **1:N** `tags` (FK `tags.project_id`) · `tasks` **N:M** `tags` via `task_tags` (FKs `task_id` and `tag_id`).
```
projects (id PK)
   │ 1                      │ 1
   ▼ many                   ▼ many
tasks (id PK, project_id FK)      tags (id PK, project_id FK, UNIQUE(project_id, name))
   │ 1                              │ 1
   ▼ many                           ▼ many
          task_tags (task_id FK, tag_id FK, PK(task_id, tag_id))
```
3. **`ON DELETE CASCADE`.** Tasks don't make sense without their project, so deleting a project should delete its tasks (and, through them, their tag links).
4. Tags belong **to a project** (each project has its own set of tags). The rule is a **composite unique constraint** `UNIQUE (project_id, name)`: names must be unique *within* a project, but two projects may both have a "bug" tag.
5. Its primary key is the **pair** `(task_id, tag_id)`: that already identifies each link uniquely (and prevents attaching the same tag twice), so a separate `id` isn't needed.
6. **In the database:** a `CHECK (status IN ('todo','in_progress','done'))` constraint. **In Python:** a `StrEnum` (and in Pydantic a field typed with that enum, so FastAPI returns a 422 for anything else).
