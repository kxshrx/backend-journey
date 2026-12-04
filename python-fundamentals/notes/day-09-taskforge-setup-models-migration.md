# Day 9: TaskForge begins: project setup, SQLAlchemy models, your first migration

> Module 2, Day 9 of 30 · about 3.75 hours including breaks · written for a **Mac**
> **Everything you need for today is in this file.** Don't look anything else up.
> Save it as `notes/days/day-09.md` in your `backend-journey` repo.
> **Before you start:** open **Docker Desktop**, then `cd ~/backend-journey/infra && docker compose up -d` so PostgreSQL is running.

---

## Read this first

**Today the project you'll grow for the next three weeks is born: TaskForge.** By tonight:
- the project is set up with a clean folder layout,
- your four tables from Day 8 (`projects`, `tasks`, `tags`, `task_tags`) exist in PostgreSQL, **created from Python code**, not by typing SQL by hand,
- a `/api/v1/health` endpoint proves the app can talk to the database,
- a script proves your models behave.

You've met every idea before:

| You'll use | You learned it |
|---|---|
| Tables, primary and foreign keys, `ON DELETE CASCADE`, N:M junction tables | Day 8 (and the TaskForge design from Part 7) |
| `get_db` with `yield` (the session opens and closes) | Day 4: generators |
| Classes and inheritance (`class Project(Base)`) | Day 3 |
| `Depends`, FastAPI endpoints | Day 7 |
| Postgres running in Docker, `psql` | Day 5 |

**What's new today:** the **ORM** (SQLAlchemy) that turns Python classes into tables, and **Alembic** migrations that keep your database in step with your code.

**Two stop points, so you can split the day:**
- **Stop point 1:** after Part 3 (project, settings, database module). You'll have a working connection.
- **Stop point 2:** after Part 5 (tables created by a migration).

**Floor rule (zero-energy day):** Parts 1 and 2 count as a day.

---

## How today works

| Part | Time | What |
|---|---|---|
| Check-in | 5 min | **Recall** 3 things from last time without looking; "today I'm done when…" in `journal.md` |
| **Part 1** | 35 min | The ideas: ORM, Engine, Session, relationships, migrations |
| **Part 2** | 30 min | Create the TaskForge project |
| Break | 5 min | Walk, water |
| **Part 3** | 25 min | Settings and the database module |
| **Part 4** | 40 min | The models (your four tables as Python classes) |
| Break | 10 min | Eat something |
| **Part 5** | 40 min | Alembic: your first migration |
| **Part 6** | 25 min | Health endpoint, a play script, the check script |
| Wrap-up | 10 min | Questions, cheat sheet, commit |

**Stuck?** 5 minutes → write `TODO` in your journal and move on · 20 minutes → ask an AI for a *hint* using the prompt in `01-fastapi-start-here.md`. **The solutions are at the bottom**: read one only after 20 minutes of trying, then close the file and retype it.

---

# Part 1 · The ideas (35 min)

### 1.1 What an ORM is, and why we use one
An **ORM (object-relational mapper)** translates between **Python objects** and **database rows**:
```
Python class  Project            ↔  table  projects
Python object Project(name="x")  ↔  a row in that table
project.tasks                    ↔  "the rows in tasks whose project_id is this project's id"
```
You write Python; **SQLAlchemy writes the SQL** (INSERT, SELECT, JOIN…). Benefits: less repetitive code, fewer typos, and your table definitions live in your code. The cost: you must still understand what SQL it produces (that's why Day 8 mattered). While developing, you'll set `SQL_ECHO=true` so every generated query is printed, and you'll be able to read it.

### 1.2 The SQLAlchemy 2.0 vocabulary
| Word | What it is | One-line picture |
|---|---|---|
| **Engine** | the connection manager: holds the database URL and a **pool** of connections | the phone line to the database |
| **Session** | a **workspace** for one unit of work. It tracks objects you've added or changed and talks to the database inside a **transaction** | one conversation with the database |
| **Model** | a Python class that represents a table | the blueprint of a table |
| **Base** | the parent class all models inherit from (it collects every table's definition) | the family tree root |
| **`select()`** | builds a query | `select(Project).where(Project.id == 5)` |

### 1.3 The life of a session (this explains lots of "why didn't it save?" bugs)
```python
with SessionLocal() as session:             # 1. open a session (one "conversation")
    project = Project(name="Demo")          # 2. build a normal Python object. NOTHING is in the database yet
    session.add(project)                    # 3. tell the session about it ("pending")
    session.commit()                        # 4. send INSERT, then COMMIT: now it's permanent
    print(project.id)                       # 5. the database assigned an id; the object now has it
# leaving the `with` block closes the session
```
- **`add`** only queues the object. **`flush`** sends the SQL without committing. **`commit`** flushes **and** makes it permanent (Day 8: `COMMIT`). **`rollback`** throws away everything since the last commit.
- Reading: `session.get(Project, 5)` (by primary key) or `session.scalars(select(Project).where(...)).all()` / `.one()` / `.first()`.
- **One session per request**: your `get_db` dependency (Day 4's generator!) opens a session, hands it to your endpoint, and closes it afterwards, even if the endpoint crashes.
- We create sessions with **`expire_on_commit=False`**: by default SQLAlchemy "forgets" every loaded value on commit and re-queries on next access. We switch that off so objects stay usable after `commit()`.

### 1.4 Models and `Mapped`
```python
class Project(Base):                                    # inherits from Base (Day 3: inheritance!)
    __tablename__ = "projects"                          # the table's name

    id: Mapped[int] = mapped_column(primary_key=True)   # an integer primary key
    name: Mapped[str] = mapped_column(String(100))      # NOT NULL text, max 100
    description: Mapped[str | None] = mapped_column(Text)   # `| None` means the column allows NULL
```
- **`Mapped[...]`** declares the Python type of the attribute (and drives `NOT NULL` vs `NULL`: `Mapped[str]` = required, `Mapped[str | None]` = optional).
- **`mapped_column(...)`** adds database details: the SQL type (`String(100)`, `Text`), `primary_key`, `ForeignKey(...)`, defaults…
- **`default=`** is applied **by Python** when inserting. **`server_default=`** is applied **by the database** (for example `func.now()`).

### 1.5 Relationships: two different things to keep apart
- The **foreign key column** (`project_id`) is a **database** fact: the table column that points to another table.
- A **`relationship()`** is a **Python convenience**: it lets you write `project.tasks` or `task.project` instead of doing the join yourself. It doesn't create any column.
```python
class Project(Base):
    tasks: Mapped[list["Task"]] = relationship(back_populates="project", cascade="all, delete-orphan")

class Task(Base):
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    project: Mapped["Project"] = relationship(back_populates="tasks")
```
- **`back_populates`** links the two sides so that `project.tasks.append(task)` also sets `task.project`.
- **Two kinds of cascade, both used here:**
  - `ForeignKey(..., ondelete="CASCADE")` = the **database** deletes child rows (Day 8).
  - `cascade="all, delete-orphan"` on the relationship = **SQLAlchemy** deletes the child objects when you `session.delete(project)`, and also when a task is removed from `project.tasks`.
- Many-to-many uses **`secondary=`** with the junction table: `relationship(secondary=task_tags, ...)`.
- Strings like `"Task"` in `Mapped[list["Task"]]` let a class refer to one defined later or in another file.

### 1.6 Migrations: version control for your database
Your **code** changes constantly, and the **database structure** has to change with it, on your laptop, in the test database, and in production, in a repeatable way. You *can't* tell a teammate "run these ten SQL commands by hand". The answer is **migrations**:
- A **migration** is a small **versioned script** with two functions: **`upgrade()`** (apply the change) and **`downgrade()`** (undo it).
- **Alembic** is the migration tool for SQLAlchemy. It stores the current version in a table called **`alembic_version`**.
- **Autogenerate:** Alembic compares **your models** to **the actual database** and drafts the migration for the difference. It's a **draft**: you **must read it**, and sometimes edit it. (Day 16 gives you a case where the draft needs hand-editing.)
- Typical loop: **change a model → generate a migration → read it → upgrade the database → commit both to Git.** You never change tables by hand.

```
 models (Python)  ──compare──▶  database  ──▶  Alembic drafts a migration (versions/xxxx.py)
                                                    │ you read it, then:  alembic upgrade head
                                                    ▼
                                         database now matches the models
```

### Part 1 done when
- [ ] You can explain Engine, Session and Model in one sentence each
- [ ] You can say what `add`, `commit` and `rollback` do
- [ ] You can explain what a migration is and why autogenerate output must be read

---

# Part 2 · Create the TaskForge project (30 min)

### 2.1 Check the database is up
```bash
cd ~/backend-journey/infra
docker compose up -d
docker compose ps
```
`db` should be running (Day 5). If you did Day 5's step, the `taskforge` and `taskforge_test` databases already exist. Check:
```bash
docker compose exec db psql -U dev -l
```
You should see `taskforge` in the list. (If not: `docker compose exec db createdb -U dev taskforge`.)

### 2.2 Make the project
```bash
cd ~/backend-journey
uv init --python 3.12 taskforge
cd taskforge
uv add "fastapi[standard]" sqlalchemy alembic "psycopg[binary]" pydantic-settings
uv add --dev pytest httpx ruff pytest-cov
rm main.py
```
(`uv init` made a sample `main.py` in the project root. We don't need it: our app lives in `app/`.)

### 2.3 The folder layout
Create these folders and empty files (you'll fill them over the coming days):
```bash
mkdir -p app/models app/schemas app/routers app/services scripts tests
touch app/__init__.py app/models/__init__.py app/schemas/__init__.py app/routers/__init__.py app/services/__init__.py
```
The layout:
```
taskforge/
├── .env                    your local settings (NOT committed)
├── .env.example            the same, without secrets (committed)
├── alembic.ini             created by Alembic (Part 5)
├── migrations/             created by Alembic (Part 5)
├── app/
│   ├── __init__.py
│   ├── main.py             the FastAPI app
│   ├── config.py           settings from .env
│   ├── db.py               engine, session, Base, get_db
│   ├── models/             database tables (SQLAlchemy)         ← today
│   ├── schemas/            request/response shapes (Pydantic)   ← Day 10
│   ├── routers/            HTTP layer (thin)                    ← Day 10
│   └── services/           business logic + queries             ← Day 10
├── scripts/                small helper scripts
└── tests/
```
**The rule that keeps it tidy:** imports flow **downwards**: `routers → services → models`. Models never import routers.

### 2.4 The `.env` files
Create **`.env`** (your real local settings):
```
DATABASE_URL=postgresql+psycopg://dev:dev@localhost:5432/taskforge
SQL_ECHO=true
```
and **`.env.example`** (a template to commit; no secrets):
```
DATABASE_URL=postgresql+psycopg://dev:dev@localhost:5432/taskforge
SQL_ECHO=false
```
**Reading the URL** (Day 1 in action): `postgresql+psycopg` = which database and which Python driver · `dev:dev` = user:password · `localhost:5432` = host:port (your Docker container's mapped port) · `/taskforge` = which database.
**Your root `.gitignore` already ignores `.env`** (from Day 1). Confirm with `git status` that `.env` isn't listed as a new file.

### 2.5 Commit
```bash
cd ~/backend-journey
git add .
git commit -m "day 9: taskforge project skeleton"
```

### Part 2 done when
- [ ] `docker compose ps` shows the database running
- [ ] The `taskforge/` folder has the layout above
- [ ] `.env` exists and `git status` does not show it

---

# Part 3 · Settings and the database module (25 min)

### 3.1 `app/config.py`: settings from `.env`
```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    sql_echo: bool = False


settings = Settings()
```
**What this does:** `Settings` is a Pydantic model (Day 7!) that **reads its fields from the environment**, and from the `.env` file. `DATABASE_URL` in `.env` fills `database_url`. Real environment variables **override** `.env`. Because it's Pydantic, values are **validated and converted** (`SQL_ECHO=true` becomes the Python `True`), and the app **fails to start with a clear error** if `DATABASE_URL` is missing. **Why not hard-code it?** Secrets and addresses differ per machine, and must never be committed (Day 3: settings from the environment).

### 3.2 `app/db.py`: engine, session, Base, `get_db`
```python
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, echo=settings.sql_echo)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


DbSession = Annotated[Session, Depends(get_db)]
```
Read it line by line:
- `create_engine(...)`: the **Engine** (connection pool). `echo=True` prints every SQL statement.
- `sessionmaker(engine, ...)`: a **factory**: calling `SessionLocal()` gives you a new Session.
- `class Base(DeclarativeBase)`: the root all models inherit from.
- `get_db`: **your Day 4 generator.** Set-up (open session) → `yield session` (the endpoint uses it) → clean-up (the `with` block closes it, even after an error).
- `DbSession = Annotated[Session, Depends(get_db)]`: a **shortcut type**. Writing `db: DbSession` in an endpoint means "FastAPI, call `get_db`, and give me the session." (`Depends` is **dependency injection**: FastAPI *injects* what the function needs. You'll study it properly on Day 14.)

### 3.3 Test the connection
From the `taskforge` folder:
```bash
uv run python -c "from app.config import settings; print(settings.database_url)"
uv run python -c "from sqlalchemy import text; from app.db import engine; print(engine.connect().execute(text('select 1')).scalar())"
```
- **Expect:** the URL, then `1`. (With `SQL_ECHO=true` you'll also see the SQL printed.)
- **If it fails:** see the table below.

| Error | Cause and fix |
|---|---|
| `connection refused` | The database isn't running: `cd ../infra && docker compose up -d` |
| `password authentication failed` / `database "taskforge" does not exist` | Check `.env` against Day 5's compose file (`dev`/`dev`, database `taskforge`) |
| `No module named 'app'` | Run from the `taskforge` folder, with `uv run` |
| `ValidationError … database_url Field required` | `.env` is missing, or you're not in the `taskforge` folder |

### Part 3 done when (**stop point 1**)
- [ ] `select 1` returned `1`
- [ ] You can explain what `get_db` does and what `DbSession` means

---

# Part 4 · The models (40 min)

### 4.1 What to build
Your four tables from Day 8 Part 7, as Python classes. **Look at the design first** (the same one you drew on paper):

| Table | Columns | Notes |
|---|---|---|
| `projects` | `id` (PK), `name` (string 100), `description` (text, optional), `created_at`, `updated_at` | |
| `tasks` | `id` (PK), `project_id` (FK → projects, **cascade**), `title` (string 200), `description` (text, optional), `status`, `due_date` (date, optional), `created_at`, `updated_at` | `status` is one of `todo` / `in_progress` / `done`, default `todo` |
| `tags` | `id` (PK), `project_id` (FK → projects, **cascade**), `name` (string 50) | **unique** on `(project_id, name)` |
| `task_tags` | `task_id` (FK → tasks, cascade), `tag_id` (FK → tags, cascade) | **primary key is the pair**; this is the junction table (no model class needed) |

### 4.2 The pattern: type `Project` yourself first
`app/models/project.py`:
```python
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    tasks: Mapped[list["Task"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    tags: Mapped[list["Tag"]] = relationship(back_populates="project", cascade="all, delete-orphan")
```
Notes:
- `DateTime(timezone=True)` stores a **timestamp with time zone** (always store UTC: Day 8).
- `server_default=func.now()`: **the database** fills `created_at` when the row is inserted. `onupdate=func.now()` refreshes `updated_at` on every update.
- The two `relationship` lines are only Python conveniences. No column is created for them.

### 4.3 Now write `Task`, `Tag` and `task_tags` yourself
Use `Project` as your pattern, and these hints. **Don't read the solution yet.**

**`app/models/task.py`** should contain:
1. A **`TaskStatus`** enum: `class TaskStatus(StrEnum)` with `TODO = "todo"`, `IN_PROGRESS = "in_progress"`, `DONE = "done"` (Day 1: `StrEnum`).
2. The **`task_tags`** table (a plain `Table`, not a class), because it holds only two foreign keys:
```python
from sqlalchemy import Column, ForeignKey, Table

task_tags = Table(
    "task_tags",
    Base.metadata,
    Column("task_id", ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)
```
(Two columns both marked `primary_key=True` make a **composite primary key**: the pair.)
3. The **`Task`** class:
   - `project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))`
   - `status` stored as text, defaulting to `todo`. The type to use:
   ```python
   from sqlalchemy import Enum

   status: Mapped[TaskStatus] = mapped_column(
       Enum(TaskStatus, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
       default=TaskStatus.TODO,
       server_default=TaskStatus.TODO.value,
   )
   ```
   (`native_enum=False` stores the value as plain `VARCHAR(20)` instead of a special Postgres ENUM type, which avoids migration headaches. `values_callable` makes it store `"todo"` rather than `"TODO"`.)
   - `due_date: Mapped[date | None] = mapped_column(Date)` (import `date` from `datetime`, `Date` from `sqlalchemy`)
   - the relationships: `project: Mapped["Project"] = relationship(back_populates="tasks")` and `tags: Mapped[list["Tag"]] = relationship(secondary=task_tags, back_populates="tasks")`

**`app/models/tag.py`** should contain `Tag`:
- `project_id` (FK with cascade) and `name: Mapped[str] = mapped_column(String(50))`
- the unique rule, written inside the class: `__table_args__ = (UniqueConstraint("project_id", "name"),)`
- relationships: `project` (back_populates `"tags"`) and `tasks` (`secondary=task_tags`, back_populates `"tags"`). Import `task_tags` from `app.models.task`.

**`app/models/__init__.py`** must import everything, so that all tables get registered (Alembic only sees models that have been imported):
```python
from app.models.project import Project
from app.models.tag import Tag
from app.models.task import Task, TaskStatus, task_tags

__all__ = ["Project", "Tag", "Task", "TaskStatus", "task_tags"]
```

### 4.4 Check the models load
```bash
uv run python -c "from app.models import Project, Task, Tag; print(Project.__table__.columns.keys(), Task.__table__.columns.keys())"
```
**Expect** two lists of column names. If you get an error about a relationship that can't find `"Task"` or `"Tag"`, make sure `app/models/__init__.py` imports all the models.

### Part 4 done when
- [ ] The command above prints the column lists
- [ ] You can explain the difference between `project_id` (a column) and `project` (a relationship)
- [ ] You can explain `default` vs `server_default`, and what makes `task_tags` primary key a *pair*

---

# Part 5 · Alembic: your first migration (40 min)

### 5.1 Set up Alembic
From the `taskforge` folder:
```bash
uv run alembic init migrations
```
This creates `alembic.ini` and a `migrations/` folder (with `env.py`, `script.py.mako` and an empty `versions/`).

### 5.2 Point Alembic at your models and settings
Open `migrations/env.py` and **replace its whole contents** with this. (It's Alembic's standard file plus three changes: it reads the URL from your settings, imports your models, and uses `Base.metadata` as the target.)
```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.models  # noqa: F401  (registers the tables on Base.metadata)
from app.config import settings
from app.db import Base

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```
The three key lines: `import app.models` (so Alembic knows your tables), `config.set_main_option("sqlalchemy.url", settings.database_url)` (the database address), and `target_metadata = Base.metadata` (the "what the database *should* look like").

### 5.3 Generate the migration
```bash
uv run alembic revision --autogenerate -m "create projects tasks tags"
```
**Expect** lines like `Detected added table 'projects'` for all four tables, then `Generating …/migrations/versions/<id>_create_projects_tasks_tags.py ... done`.
**If it says "Detected" nothing:** your models weren't imported. Check `app/models/__init__.py` and the `import app.models` line in `env.py`.

### 5.4 READ the migration (never skip this)
Open the new file in `migrations/versions/`. This is what you should find (the ids and dates differ; on Postgres the `server_default`s look like `sa.text('now()')`):
```python
revision = '274df4fff099'          # this migration's id
down_revision = None               # the migration before it (none: this is the first)

def upgrade() -> None:
    op.create_table('projects',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('tags',
        ...
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id', 'name')
    )
    op.create_table('tasks',
        ...
        sa.Column('status', sa.Enum('todo', 'in_progress', 'done', name='taskstatus', native_enum=False, length=20), server_default='todo', nullable=False),
        ...
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_table('task_tags',
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('task_id', 'tag_id')
    )

def downgrade() -> None:
    op.drop_table('task_tags')
    op.drop_table('tasks')
    op.drop_table('tags')
    op.drop_table('projects')
```
**Read it as a checklist against your design** (write a tick next to each):
- [ ] Four `create_table` calls
- [ ] Every foreign key has `ondelete='CASCADE'`
- [ ] `tags` has the **unique constraint** on `('project_id', 'name')`
- [ ] `task_tags` has a **composite primary key** `('task_id', 'tag_id')`
- [ ] `status` is a plain `VARCHAR`-style enum with default `'todo'`
- [ ] `downgrade()` drops the tables **in reverse order** (`task_tags` first), because tables that reference others must go before the tables they point at

### 5.5 Apply it
```bash
uv run alembic upgrade head
uv run alembic current
```
- `upgrade head` = "go to the **latest** migration". **Expect** `Running upgrade -> <id>, create projects tasks tags`.
- `current` shows the revision the database is at (with `(head)`).
**Look at the result in Postgres:**
```bash
cd ../infra
docker compose exec db psql -U dev -d taskforge -c "\dt"
docker compose exec db psql -U dev -d taskforge -c "\d tasks"
docker compose exec db psql -U dev -d taskforge -c "select * from alembic_version;"
```
- **Expect** five tables: your four plus **`alembic_version`**, which holds one row: the current revision id.
- In `\d tasks`, find: the `status` column with default `'todo'`, the **foreign key** `… REFERENCES projects(id) ON DELETE CASCADE`, and the primary key. Everything you designed on Day 8, created by code.

### 5.6 Prove you can go back and forward
From `taskforge/`:
```bash
uv run alembic downgrade -1        # undo the last migration: the four tables disappear
uv run alembic upgrade head        # re-apply it
uv run alembic history             # the list of migrations
```
- After `downgrade -1`, run `\dt` again (only `alembic_version` is left); after `upgrade head` the tables are back.
- ⚠️ **From now on, never edit tables by hand.** If a model changes, you generate a new migration.

### 5.6 Commit
```bash
cd ~/backend-journey
git add .
git commit -m "day 9: models and first alembic migration"
```

### If something goes wrong
| Problem | Fix |
|---|---|
| Autogenerate produced an **empty** migration | The models weren't imported: check `app/models/__init__.py` and `env.py` |
| `Can't locate revision` / `Target database is not up to date` | The database and the migration files disagree. Run `uv run alembic current` and `history`. During this learning phase, the clean reset is: drop the tables (`downgrade base`), delete the file in `versions/`, and generate again |
| `connection refused` | Postgres isn't running: `cd ../infra && docker compose up -d` |
| `ModuleNotFoundError: app` inside Alembic | Run Alembic from the `taskforge` folder with `uv run`; `alembic.ini` has `prepend_sys_path = .` which makes the project importable |
| `relation "projects" already exists` | The tables were created before (by hand or an earlier try). Easiest fix while learning: `docker compose exec db psql -U dev -d taskforge -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"` and run `upgrade head` again |

### Part 5 done when (**stop point 2**)
- [ ] `\dt` shows `projects`, `tasks`, `tags`, `task_tags` and `alembic_version`
- [ ] You did a `downgrade -1` and an `upgrade head` successfully
- [ ] You can explain `upgrade`, `downgrade`, `head` and what's in `alembic_version`

---

# Part 6 · Health endpoint, a play script, and the check (25 min)

### 6.1 The health endpoint
`app/main.py`:
```python
from fastapi import FastAPI
from sqlalchemy import text

from app.db import DbSession

app = FastAPI(title="TaskForge")


@app.get("/api/v1/health")
def health(db: DbSession):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
```
Run it (from `taskforge/`):
```bash
uv run fastapi dev app/main.py
```
In another tab: `curl http://localhost:8000/api/v1/health` → `{"status":"ok"}`. Watch the **server terminal**: with `SQL_ECHO=true` you'll see `SELECT 1` printed, the SQL for that request. Open `/docs` too.
- **Think about it:** `db: DbSession` made FastAPI call `get_db` (open session), pass it in, and close it after the response. That's the Day 4 generator, doing its job.
- A health endpoint is standard practice: monitoring tools and deploy scripts call it to check "is the app alive and can it reach its database?"

### 6.2 A play script: use the models for real
`scripts/play.py` (type it; run with `uv run python -m scripts.play` from `taskforge/`):
```python
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Project, Tag, Task

with SessionLocal() as session:
    project = Project(name="Demo", description="first project")
    project.tasks.append(Task(title="Write models"))
    session.add(project)
    session.commit()
    print("ids:", project.id, project.tasks[0].id, "status:", project.tasks[0].status)

    found = session.scalars(select(Project).where(Project.name == "Demo")).one()
    print(found.name, [t.title for t in found.tasks])

    session.delete(found)
    session.commit()
    print("projects left:", len(session.scalars(select(Project)).all()))
```
**Expect** something like `ids: 1 1 status: todo`, then `Demo ['Write models']`, then `projects left: 0`. **Read the SQL echo** in the output: you'll see the `INSERT INTO projects…`, `INSERT INTO tasks…`, `SELECT … FROM projects WHERE …`, and the `DELETE`s. Match each to the Python line that caused it. *(Notice you never set `status`: the default `todo` was applied, and the cascade removed the task when the project went.)*
- (`-m scripts.play` runs the script **as part of the project**, so that `import app…` works. Day 3: `python -m`.)

### 6.3 The check script
`scripts/check_day9.py` (type it; run with `uv run python -m scripts.check_day9`):
```python
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal, engine
from app.models import Project, Tag, Task, TaskStatus, task_tags

# ---- 1. the tables exist, with the right shape ----
insp = inspect(engine)
tables = set(insp.get_table_names())
assert {"projects", "tasks", "tags", "task_tags", "alembic_version"} <= tables, tables

task_cols = {c["name"] for c in insp.get_columns("tasks")}
assert {"id", "project_id", "title", "description", "status", "due_date", "created_at", "updated_at"} <= task_cols

assert {fk["referred_table"] for fk in insp.get_foreign_keys("tasks")} == {"projects"}
assert {fk["referred_table"] for fk in insp.get_foreign_keys("tags")} == {"projects"}
assert {fk["referred_table"] for fk in insp.get_foreign_keys("task_tags")} == {"tasks", "tags"}
assert ("project_id", "name") in [tuple(u["column_names"]) for u in insp.get_unique_constraints("tags")]
assert set(insp.get_pk_constraint("task_tags")["constrained_columns"]) == {"task_id", "tag_id"}

# ---- 2. the models behave ----
with SessionLocal() as s:
    project = Project(name="check-day9")
    task = Task(title="a task")
    tag = Tag(name="bug")
    project.tasks.append(task)
    project.tags.append(tag)
    task.tags.append(tag)
    s.add(project)
    s.commit()
    project_id, task_id = project.id, task.id

    assert task.status == TaskStatus.TODO                      # the default status
    assert [t.name for t in task.tags] == ["bug"]              # many-to-many works

    s.add(Tag(project_id=project_id, name="bug"))              # same name, same project
    try:
        s.commit()
        raise AssertionError("duplicate tag name in one project was allowed")
    except IntegrityError:
        s.rollback()

    s.delete(s.get(Project, project_id))                       # deleting the project...
    s.commit()
    remaining_tasks = s.scalar(select(func.count()).select_from(Task).where(Task.project_id == project_id))
    remaining_links = s.scalar(select(func.count()).select_from(task_tags).where(task_tags.c.task_id == task_id))
    assert remaining_tasks == 0 and remaining_links == 0       # ...removed its tasks and tag links
print("DAY 9: ALL CHECKS PASSED")
```
- **If it prints the last line**, your tables are shaped correctly **and** the models, relationships, unique rule and cascade all work.
- If you see an `AssertionError`, the line number tells you which rule is wrong: fix **your model or migration** (never the asserts). If you change a model after migrating, you need a **new migration** (generate it, read it, upgrade), or for today's reset, see the troubleshooting table.
- (With `SQL_ECHO=true` the output is noisy. Set `SQL_ECHO=false` in `.env` if you want it quiet.)

### 6.4 Commit
```bash
cd ~/backend-journey
git add .
git commit -m "day 9: health endpoint and check scripts"
git push
```

### Part 6 done when
- [ ] `/api/v1/health` returns ok
- [ ] `play.py` ran and you can match each SQL line to a line of Python
- [ ] `DAY 9: ALL CHECKS PASSED` prints
- [ ] Committed and pushed

---

## Wrap-up (10 min)

**1. Explain without notes** (aloud, or 1 to 2 lines each)
1. What is an ORM? Why do we still need to understand SQL?
2. Engine vs Session vs Model: one sentence each.
3. What do `add`, `commit` and `rollback` do? Why one session per request?
4. Foreign key column vs `relationship()`: what's the difference?
5. What's the difference between `ondelete="CASCADE"` and `cascade="all, delete-orphan"`?
6. What is a migration? What are `upgrade()` and `downgrade()`? What is `alembic_version`?
7. Why must you *read* an autogenerated migration?
8. What does `db: DbSession` do in an endpoint?

**2. Cheat sheet:** one line per question in `notes/00-python-cheatsheet.md` or a new `notes/sqlalchemy.md` (your own words + the smallest example).

**3. Journal** (`journal.md`): `Did: … / Confused me: … / Tomorrow starts with: …`

**Tomorrow (Day 10):** **Projects CRUD**: Pydantic schemas (`ProjectCreate`, `ProjectUpdate`, `ProjectRead`), a service layer with all the database queries, a thin router, and the five endpoints. It's Day 7's Bookmarks API again, but on a real database. Tell me **"Day 10 please"** and anything that confused you today.

### Day 9 done when
- [ ] The four tables exist in Postgres, created by a migration
- [ ] `DAY 9: ALL CHECKS PASSED`
- [ ] Cheat sheet lines, journal and commits done

---

# Quick reference (keep this)

```bash
# from ~/backend-journey/taskforge
uv run alembic revision --autogenerate -m "message"   # draft a migration  (then READ it)
uv run alembic upgrade head                            # apply all migrations
uv run alembic downgrade -1                            # undo the last one
uv run alembic current                                 # which revision the DB is at
uv run alembic history                                 # list migrations
uv run fastapi dev app/main.py                         # run the app
uv run python -m scripts.play                          # run a script as part of the project
# from ~/backend-journey/infra
docker compose up -d
docker compose exec db psql -U dev -d taskforge        # then \dt  \d table  \q
```
```python
session.add(obj); session.commit(); session.rollback()
session.get(Project, 5)                                 # by primary key
session.scalars(select(Project).where(Project.name == "x")).all() / .one() / .first()
session.delete(obj)
```
**Rules:** one session per request (`get_db`) · `Mapped[str]` = NOT NULL, `Mapped[str | None]` = nullable · `server_default` (database) vs `default` (Python) · FK column ≠ `relationship()` · import every model in `app/models/__init__.py` · generate → **read** → upgrade → commit · never change tables by hand.

---

# Solutions (open only after 20 minutes of trying one file)

Read one, close it, **retype it from memory**.

### `app/models/task.py`
```python
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, String, Table, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


task_tags = Table(
    "task_tags",
    Base.metadata,
    Column("task_id", ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
        default=TaskStatus.TODO,
        server_default=TaskStatus.TODO.value,
    )
    due_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="tasks")
    tags: Mapped[list["Tag"]] = relationship(secondary=task_tags, back_populates="tasks")
```

### `app/models/tag.py`
```python
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.task import task_tags


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("project_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))

    project: Mapped["Project"] = relationship(back_populates="tags")
    tasks: Mapped[list["Task"]] = relationship(secondary=task_tags, back_populates="tags")
```

### `app/models/__init__.py`
```python
from app.models.project import Project
from app.models.tag import Tag
from app.models.task import Task, TaskStatus, task_tags

__all__ = ["Project", "Tag", "Task", "TaskStatus", "task_tags"]
```
(`app/models/project.py`, `app/config.py`, `app/db.py` and `app/main.py` are given in full in the parts above.)
