# 09 · TaskForge, SQLAlchemy, and migrations · Personal Notes

> 🧭 **How to use this note:** Start with the map, then revisit the concept you need. The **Doubt resolved** sections capture questions from building Day 9's TaskForge models.

## 📚 Table of contents

- [60-second map](#60-second-map)
- [1. SQLAlchemy's main pieces](#1-sqlalchemys-main-pieces)
- [2. A Session's life and `expire_on_commit`](#2-a-sessions-life-and-expire_on_commit)
- [3. Models, columns, and relationships](#3-models-columns-and-relationships)
- [4. Why Ruff and Pylance report undefined model names](#4-why-ruff-and-pylance-report-undefined-model-names)
- [5. Defaults and cascades](#5-defaults-and-cascades)
- [6. Alembic migrations](#6-alembic-migrations)
- [7. FastAPI database sessions](#7-fastapi-database-sessions)
- [Common traps](#common-traps)
- [One-page recall](#one-page-recall)
- [Recall drill](#recall-drill)

### Visual guide

| Mark | Meaning |
|---|---|
| 🧠 **Remember** | A core fact worth recalling |
| ❓ **Doubt resolved** | A question that came up while learning |
| ⚠️ **Trap** | An easy-to-make mistake |
| 🔁 **Connection** | How this connects to an earlier topic |
| 🛠️ **In TaskForge** | How the idea appears in the project |

---

## 60-second map

```text
Python model classes
→ SQLAlchemy maps them to tables
→ Session tracks objects and transactions
→ Alembic compares model metadata with the database
→ migration upgrades or downgrades the schema
→ FastAPI provides one Session for a request
```

**Memory sentence:**  
**Models describe tables, a Session does database work, and migrations version schema changes.**

---

## 1. SQLAlchemy's main pieces

| Piece | What it does | Picture |
|---|---|---|
| **Engine** | Holds database connection configuration and manages a pool of connections | The connection manager |
| **Session** | Tracks ORM objects and performs database work within transactions | One work conversation with the database |
| **Model** | A Python class mapped to a database table | A table blueprint |
| **Base** | Collects model table definitions in its metadata | The registry of table blueprints |
| **Alembic** | Applies versioned database schema changes | Database schema version control |

🛠️ In TaskForge, `create_engine()` creates the Engine, `sessionmaker()` creates a Session factory, and the models inherit from `Base`.

### ORM does not mean "no SQL"

The ORM lets Python code work with objects, but SQLAlchemy still issues SQL underneath:

```python
project = Project(name="Demo")
session.add(project)
session.commit()
```

That eventually produces SQL such as `INSERT`. Understanding the SQL remains useful for debugging and checking performance.

---

## 2. A Session's life and `expire_on_commit`

A typical unit of work looks like this:

```python
with SessionLocal() as session:
    project = Project(name="Demo")
    session.add(project)
    session.commit()
```

- `add()` tells the Session to track the object; it does not necessarily write SQL immediately.
- `flush()` sends pending SQL within the current transaction, but does not commit it.
- `commit()` flushes pending changes and commits the transaction.
- `rollback()` abandons uncommitted changes in the current transaction.
- Leaving the `with` block closes the Session.

### ❓ Doubt resolved: what does `expire_on_commit=False` do?

SQLAlchemy's default is `expire_on_commit=True`. After a commit, it marks loaded ORM attributes as expired. It does **not** delete the object or its database row. If you access an expired attribute while the Session is still usable, SQLAlchemy may issue a `SELECT` to load it again.

```python
user = session.get(User, 1)
session.commit()

print(user.name)  # May issue a SELECT with expire_on_commit=True
```

With `expire_on_commit=False`, already-loaded values remain on the Python object after commit:

```python
SessionLocal = sessionmaker(engine, expire_on_commit=False)
```

This can avoid a reload when you need to use those values after committing.

### Important tradeoff: retained values can be stale

`expire_on_commit=False` does **not** keep objects synchronized with the database. If another Session changes a row, this Session's object can still hold the old value.

Use an explicit refresh when you need to reload an object:

```python
session.refresh(user)
```

You can also explicitly expire an object or attribute so SQLAlchemy reloads it on a later access.

| Setting | After commit | Possible tradeoff |
|---|---|---|
| `expire_on_commit=True` | Loaded attributes are expired; access may reload them | Reloads can cause extra queries |
| `expire_on_commit=False` | Loaded values stay on the object | Values may be stale |

⚠️ If an object has expired attributes and its Session is closed, trying to access those attributes can fail because SQLAlchemy has no Session available to reload them.

### Why it is often used with async SQLAlchemy

Ordinary attribute access cannot contain `await`. If reading an expired attribute needs database I/O, that implicit I/O is awkward in async code. Keeping loaded values after commit is therefore commonly useful with `AsyncSession`.

It is still important to plan which data is loaded and to refresh it when freshness matters.

---

## 3. Models, columns, and relationships

A mapped class describes a table:

```python
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
```

- `__tablename__` names the database table.
- `Mapped[...]` describes the Python-side attribute type.
- `mapped_column(...)` defines the database column and its constraints or SQL type.
- `Mapped[str]` is normally non-nullable; `Mapped[str | None]` is normally nullable.

### ❓ Doubt resolved: foreign-key column vs. `relationship()`

These are different things:

```python
project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
project: Mapped["Project"] = relationship()
```

- `project_id` is a real database column that stores a foreign-key value.
- `project` is an ORM convenience for navigating to the related Python object.
- `relationship()` does not create a database column.

### Many-to-many relationships

TaskForge connects tasks and tags through a junction table:

```text
tasks ──< task_tags >── tags
```

The `task_tags` table stores the two foreign keys. Making both columns part of the primary key means the pair identifies each link and prevents a duplicate task/tag link.

---

## 4. Why Ruff and Pylance report undefined model names

A relationship can use a string so SQLAlchemy can resolve a model later:

```python
tasks: Mapped[list["Task"]] = relationship(back_populates="project")
```

SQLAlchemy resolves `"Task"` through its model registry once the models are imported. But Ruff and Pylance also analyze the Python names used in annotations. If `Task` is not imported for static analysis, they may report it as undefined.

### ❓ Doubt resolved: is this only a Ruff problem?

No. In your example, **both Ruff and Pylance** reported undefined names. That makes it a static-analysis issue, not just a Ruff issue. Successful imports and mapper configuration can show that SQLAlchemy resolves the relationships at runtime, while static analysis still needs to know the annotation names.

A common solution is `TYPE_CHECKING` imports:

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.task import Task
```

Static type analyzers treat the guarded imports as available for checking. At normal runtime, `TYPE_CHECKING` is false, so these imports do not introduce runtime import cycles. Keep the relationship references as forward references.

The three mechanisms have separate jobs:

| Mechanism | Job |
|---|---|
| Python imports | Make runtime objects available |
| SQLAlchemy model registry | Resolve mapped model relationships |
| `TYPE_CHECKING` imports | Make names visible to static analysis |

### What about Ruff `I001`?

`I001` means the import block is unsorted or not formatted. It is separate from the undefined-name reports. Ruff can organize imports, for example with `uv run ruff check app/models --fix`.

---

## 5. Defaults and cascades

### Python default vs. database default

| Option | Applied by | Example |
|---|---|---|
| `default=` | SQLAlchemy/Python when inserting | `default=TaskStatus.TODO` |
| `server_default=` | The database when an insert omits the column | `server_default="todo"` or a SQL expression |

A database-side default is useful when inserts can come from sources other than the ORM.

### Two kinds of cascade

| Setting | Operates in | Meaning |
|---|---|---|
| `ForeignKey(..., ondelete="CASCADE")` | Database | Deleting a referenced row deletes dependent rows |
| `relationship(cascade="all, delete-orphan")` | SQLAlchemy ORM | ORM operations can delete related objects; `delete-orphan` also deletes a child removed from its parent collection |

They are related, but they are not the same mechanism. Choose and configure them intentionally.

---

## 6. Alembic migrations

A migration is a versioned script describing a schema change:

- `upgrade()` applies the change.
- `downgrade()` reverses it.
- `alembic_version` records the revision currently applied to the database.
- `head` means the latest migration in the migration history.

### The standard workflow

```text
Change models
→ generate migration
→ read and verify the migration
→ apply it with upgrade
→ commit model and migration changes
```

Alembic's autogenerate feature drafts a migration by comparing model metadata with the database. It is **not a guarantee that the draft is correct**. Read it and check that tables, columns, foreign keys, constraints, and drop order match your design.

🛠️ Before Alembic can detect your tables, the models must be imported so their definitions are registered in `Base.metadata`.

### Useful commands

```bash
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic current
uv run alembic history
```

⚠️ Once using migrations, change the models and create a migration rather than editing the database schema manually.

---

## 7. FastAPI database sessions

A `get_db` dependency can open a Session, yield it to the request handler, and close it when the request is finished:

```python
def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
```

This connects to the generator pattern from Day 4: setup, `yield` the resource, then cleanup. A dependency alias such as `DbSession` lets FastAPI provide that Session to an endpoint.

The practical rule is **one Session per request**. Keep the Session lifecycle clear, and make sure any ORM data needed for a response is available before the Session closes.

---

## Common traps

- **`commit()` does not close the Session.** The Session's context manager handles closing.
- **`add()` does not necessarily issue SQL immediately.** A flush or commit sends pending SQL.
- **Expiration is not deletion.** It marks loaded values for reloading.
- **`expire_on_commit=False` does not mean "always fresh."** It keeps existing loaded values.
- **A relationship is not a foreign-key column.** The FK is stored in the database; the relationship is ORM navigation.
- **Autogenerate is a draft.** Read the migration before applying it.
- **Runtime success does not silence every static diagnostic.** SQLAlchemy resolution and type-checker name resolution are separate.

---

## One-page recall

```text
Engine        → manages database connections
Session       → tracks ORM work and transactions
Model         → Python class mapped to a table
Base.metadata → registered table definitions
add           → track an object
flush         → send pending SQL, without commit
commit        → make the transaction permanent
rollback      → discard uncommitted changes
relationship  → Python navigation, not a database column
migration     → versioned schema change
upgrade       → apply migration
downgrade     → reverse migration
```

**Day 9 memory sentence:**  
**Define tables as models, use a Session for transactions, and let reviewed migrations keep the database schema in step with the code.**

## Recall drill

1. What is the difference between an Engine and a Session?
2. What happens to loaded attributes after commit with `expire_on_commit=True`?
3. What does `expire_on_commit=False` preserve, and what does it not guarantee?
4. How is a foreign-key column different from `relationship()`?
5. Why can SQLAlchemy resolve `"Task"` even when Ruff or Pylance reports an undefined name?
6. What does `TYPE_CHECKING` help with?
7. Why should an autogenerated migration be reviewed?
8. What does `alembic_version` record?
