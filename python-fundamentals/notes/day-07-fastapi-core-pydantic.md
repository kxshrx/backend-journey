# Day 7: FastAPI core + Pydantic: build your first real API

> Module 2, Day 7 of 30 · about 3.5 hours including breaks · written for a **Mac**
> **Everything you need for today is in this file.** Don't look anything else up.
> Save it as `notes/days/day-07.md` in your `backend-journey` repo.

---

## Read this first

This is where the plan turns from *learning pieces* into **building**. By tonight you'll have written a small but real API: create, list, filter, read, update and delete **bookmarks**, with validation and proper status codes, and a script that **proves** it works.

You already know every ingredient:

| You'll use | You learned it |
|---|---|
| HTTP methods, status codes, JSON, query/path/body | Days 1 to 2 |
| Functions, dicts, comprehensions, classes, errors | Days 3 to 5 |
| `@app.get` (a decorator), `BaseModel` (inheritance), type hints | They finally have a job today |
| Your first server running with `fastapi dev` | Day 5 |

**There's no database today** on purpose. The data lives in a Python dict, so you can focus on FastAPI itself. (From Day 9 the same API gets a real database.)

**Stop points and the floor rule.** Every part is complete on its own. If you only have an hour, do **Parts 1 and 2** (you'll see FastAPI validating things for you). That counts as Day 7.

---

## How today works

| Part | Time | What |
|---|---|---|
| Check-in | 5 min | **Recall** 3 things from last time without looking; "today I'm done when…" in `journal.md` |
| **Part 1** | 25 min | How a request lives inside FastAPI |
| **Part 2** | 35 min | Parameters: path, query, headers, with validation |
| Break | 5 min | Walk, water |
| **Part 3** | 40 min | **Pydantic**: models, validation, input vs output |
| **Part 4** | 20 min | Responses, status codes and errors |
| Break | 10 min | Eat something |
| **Part 5** | 60 min | **Build:** the Bookmarks API |
| Wrap-up | 10 min | Questions, cheat sheet, commit |

**How the labs and checks work**
- Code goes in `~/backend-journey/playground/` (the folder from Day 5, with FastAPI installed). Run servers from there: `uv run fastapi dev <file>.py`. Open a **second Terminal tab** (`Cmd+T`) for `curl`.
- The Part 5 check is a script that prints `ALL CHECKS PASSED` when your API is right. If you see an `AssertionError`, the line number tells you which behaviour is wrong: fix **your API**, never the asserts.
- **Stuck?** 5 minutes → write `TODO` in your journal and move on · 20 minutes → ask an AI for a *hint* using the prompt in `01-fastapi-start-here.md` · The **solution is at the bottom**: read it only after 20 minutes of trying one endpoint, then close the file and retype it.

---

# Part 1 · How a request lives inside FastAPI (25 min)

### 1.1 The journey of one request
```
 curl / browser / Bruno
        │  HTTP request:  GET /bookmarks?limit=5
        ▼
 ┌───────────────────────────────┐
 │ uvicorn  (listens on port 8000)│   ← the "server program": speaks HTTP, hands requests on
 └───────────────┬───────────────┘
                 ▼
 ┌───────────────────────────────┐
 │ FastAPI                        │
 │  1. ROUTING   find the function registered for  GET + /bookmarks
 │  2. READ      pull values out of the path, query, headers, body
 │  3. VALIDATE  check them against your type hints  (Pydantic does this)
 │  4. CALL      run YOUR function with clean, typed values
 │  5. SERIALISE turn what you returned into JSON  (and filter it with response_model)
 └───────────────┬───────────────┘
                 ▼
        HTTP response:  200 + JSON
```
**Where do errors come from?** Each step has its own failure, and you already know the status codes:

| Step | What went wrong | Status |
|---|---|---|
| Routing | no function for that path | **404** |
| Routing | the path exists, but not for that method | **405** |
| Validate | missing or invalid input | **422** |
| Call | your code raised `HTTPException` | whatever you chose (e.g. **404**) |
| Call | your code crashed with some other error | **500** |

### 1.2 What FastAPI builds for you
From your functions and type hints FastAPI automatically produces:
- the **validation** (no `if not isinstance(...)` code by you),
- the **OpenAPI description** at `/openapi.json`, and
- the **interactive docs** at `/docs`.

**uvicorn** is an *ASGI server*: ASGI is just the agreed way for a Python web server program and a Python web framework to talk to each other. You never touch it directly. You run `fastapi dev`, which starts uvicorn for you (with auto-reload).

### 1.3 `def` or `async def`? Always `def`, for now
You'll see `async def` in examples online. **For now write plain `def`.** FastAPI runs `def` endpoints in a pool of worker threads, so slow or blocking code inside them is fine. The exact rule for `async def` comes in lesson A2 (Day 21). Until then: `def`.

### Lab 1: Look at what FastAPI built (5 min)
Start your Day 5 server: `cd ~/backend-journey/playground && uv run fastapi dev hello.py`. Then:
- [ ] Open `http://localhost:8000/openapi.json`. Find the `"paths"` section and spot `/add` and `/items`. Find `"components"` → `"schemas"` → `Item`: that's your `BaseModel` described as data.
- [ ] Open `http://localhost:8000/docs`. Expand `POST /items` and look at the **example request body**: FastAPI generated it from your `Item` class.
- [ ] `curl -i http://localhost:8000/nothing-here` → **404**. `curl -i -X DELETE http://localhost:8000/add` → **405** (check the `allow:` header).
`Ctrl+C` to stop it.

**Part 1 done when**
- [ ] You can name the 5 steps FastAPI performs, and which status code each failure gives
- [ ] You can say why you write `def`, not `async def`, for now

---

# Part 2 · Parameters: path, query, headers, with validation (35 min)

### 2.1 The one rule: where does each function parameter come from?
FastAPI looks at your function's parameters and decides **where in the request to find each one**:

| If the parameter… | …it comes from the |
|---|---|
| has the same name as something in `{curly braces}` in the URL | **path** |
| is a simple type (`int`, `str`, `float`, `bool`, an enum) and *not* in the path | **query string** |
| is a Pydantic model (a `BaseModel` class) | **JSON body** |
| is wrapped in `Header()` | an **HTTP header** |
| is wrapped in `Cookie()` | a **cookie** |

A parameter with **no default** is **required**; one with a **default** is **optional**. `str | None = None` means "optional, and `None` if missing".

### 2.2 Path parameters
```python
@app.get("/items/{item_id}")
def get_item(item_id: int):
    return {"id": item_id}
```
- `/items/5` → `5`. `/items/abc` → **422**: FastAPI tried to convert `"abc"` to `int` and couldn't.
- **Enums** restrict the allowed values:
```python
from enum import StrEnum

class Status(StrEnum):
    todo = "todo"
    doing = "doing"
    done = "done"

@app.get("/tasks/{status}")
def tasks_by_status(status: Status):
    return {"status": status}
```
`/tasks/done` works; `/tasks/nope` gives a 422 saying *Input should be 'todo', 'doing' or 'done'*.

### 2.3 Query parameters
```python
@app.get("/items/{item_id}")
def get_item(item_id: int, verbose: bool = False):
    ...
```
- `?verbose=true` → `True`. Booleans also accept `1`, `0`, `yes`, `no`, `on`, `off`. `?verbose=maybe` → **422**.
- No `?verbose` → the default `False`.

### 2.4 Adding rules: `Path`, `Query`, and `Annotated`
You can attach **constraints** to a parameter with `Annotated[type, Path(...)]` or `Annotated[type, Query(...)]`:
```python
from typing import Annotated
from fastapi import Path, Query

@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Path(ge=1)], verbose: bool = False):
    ...

@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=20)],
    tags: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    return {"q": q, "tags": tags, "limit": limit}
```
- `ge=1` means "greater than or equal to 1"; `le=50` "less than or equal to 50"; `gt`/`lt` are strict.
- `min_length` / `max_length` limit string size.
- A **list** in the query: `?tags=a&tags=b` becomes `["a", "b"]` (that's what `Query()` is needed for).
- `Annotated[int, Query(...)] = 10` reads as: "an `int`, validated by this rule, defaulting to 10."

### 2.5 Headers
```python
from fastapi import Header

@app.get("/whoami")
def whoami(user_agent: Annotated[str | None, Header()] = None):
    return {"user_agent": user_agent}
```
FastAPI turns `user_agent` into the header name `User-Agent` (underscores become hyphens). You'll use `Header()` and `Cookie()` for authentication later.

### 2.6 Route order matters
FastAPI checks routes **top to bottom** and uses the first match. If you write `GET /bookmarks/{bookmark_id}` *above* `GET /bookmarks/stats`, then `/bookmarks/stats` is captured by `{bookmark_id}`, which then fails to turn `"stats"` into an `int` (a 422!). **Put fixed paths before parameterised paths.** You'll meet this in Part 5.

### Lab 2: Parameters in action (20 min)
Create `playground/params.py` (type it) and run `uv run fastapi dev params.py`:
```python
from enum import StrEnum
from typing import Annotated

from fastapi import FastAPI, Header, Path, Query
from pydantic import BaseModel

app = FastAPI()


class Status(StrEnum):
    todo = "todo"
    doing = "doing"
    done = "done"


@app.get("/tasks/{status}")
def tasks_by_status(status: Status):
    return {"status": status}


@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Path(ge=1)], verbose: bool = False):
    return {"id": item_id, "verbose": verbose}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=20)],
    tags: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    return {"q": q, "tags": tags, "limit": limit}


@app.get("/whoami")
def whoami(user_agent: Annotated[str | None, Header()] = None):
    return {"user_agent": user_agent}


class UserIn(BaseModel):
    name: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(user: UserIn):
    return {"id": 1, "name": user.name, "password": user.password}
```
**Predict each result first** (write it down), then try it in the browser or with `curl -i "…"` (quote any URL containing `?` or `&`). Answers are in the table right after.
1. `GET /tasks/done` and `GET /tasks/nope`
2. `GET /items/5?verbose=yes` and `GET /items/5?verbose=maybe`
3. `GET /items/0` and `GET /items/abc`
4. `GET /search?q=ab&tags=a&tags=b&limit=5`
5. `GET /search?q=a` and `GET /search` and `GET /search?q=ab&limit=51`
6. `curl -H "User-Agent: demo/1.0" http://localhost:8000/whoami`
7. `curl -i -X POST http://localhost:8000/users -H "Content-Type: application/json" -d '{"name":"asha","password":"secret"}'`: look hard at the **response**.

| # | Result |
|---|---|
| 1 | `{"status":"done"}`; then **422** (not one of todo/doing/done) |
| 2 | `{"id":5,"verbose":true}`; then **422** |
| 3 | **422** (violates `ge=1`); **422** (not an integer) |
| 4 | `{"q":"ab","tags":["a","b"],"limit":5}` |
| 5 | **422** (too short); **422** (`q` is required); **422** (`limit` above 50) |
| 6 | `{"user_agent":"demo/1.0"}` |
| 7 | **201** and `{"id":1,"name":"asha"}`. **The password is gone from the response**: `response_model=UserOut` filtered it out. (You'll see why that matters in Part 3.) |

Also open `/docs` and try the same calls from there.

**Quick check: where does each parameter come from?** For this signature:
```python
@app.put("/projects/{project_id}")
def update(project_id: int, notify: bool, payload: ProjectUpdate, x_token: Annotated[str, Header()]):
    ...
```
Write down the source of each, then check: `project_id` = **path**; `notify` = **query** (required, no default); `payload` = **JSON body** (it's a model); `x_token` = **header** named `X-Token`.

**Part 2 done when**
- [ ] You can say how FastAPI decides path vs query vs body vs header
- [ ] You predicted at least 5 of the 7 lab results correctly (re-read 2.2 to 2.5 for the rest)
- [ ] You can explain why `/bookmarks/stats` must come before `/bookmarks/{id}`

---

# Part 3 · Pydantic: models, validation, input vs output (40 min)

### 3.1 What Pydantic is
**Pydantic** is the library FastAPI uses for the body. You describe the **shape of your data** as a class that inherits from `BaseModel` (Day 3: *"Item is a BaseModel with extras"*). Pydantic then:
- **validates** incoming data against it,
- **converts** it where sensible (`"10"` → `10.0`), and
- **converts it back** to plain Python/JSON when you need it.

```python
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float
```

### 3.2 Constraints and defaults with `Field`
```python
from pydantic import BaseModel, Field, HttpUrl

class Item(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: float = Field(gt=0)
    url: HttpUrl | None = None                       # optional; if given it must be a valid http(s) URL
    tags: list[str] = Field(default_factory=list)    # a NEW list per object (never `= []`)
```
- `Field(...)` takes the same kind of rules as `Query`: `min_length`, `max_length`, `ge`, `gt`, `le`, `lt`, `pattern`.
- Types you'll use: `str`, `int`, `float`, `bool`, `list[str]`, `dict[str, int]`, other models (nesting), `datetime`/`date`, enums, `HttpUrl`.
- A field **without** a default is required.

### 3.3 Custom checks with a validator
```python
from pydantic import field_validator

class Item(BaseModel):
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return sorted({t.strip().lower() for t in value if t.strip()})
```
This runs **after** the basic type checks and can fix or reject the value (raise `ValueError` to reject). Here `[" Python ", "api", "python", ""]` becomes `["api", "python"]`. (Yes, that's a decorator and a classmethod: Days 3 and 4.)

### 3.4 Using models directly in Python, no server needed
Create `playground/d7_pydantic.py` and run it with `uv run python d7_pydantic.py`:
```python
from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: float = Field(gt=0)
    url: HttpUrl | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return sorted({t.strip().lower() for t in value if t.strip()})


ok = Item(name="pen", price="10", tags=[" Python ", "api", "python"])   # note: price is a STRING
print(ok)
print(ok.model_dump())
print(ok.model_dump(exclude_unset=True))      # only the fields you actually provided

try:
    Item(name="", price=-1, url="nope")
except ValidationError as err:
    for problem in err.errors():
        print(problem["loc"], problem["msg"])

print(Item.model_validate({"name": "x", "price": 2}).price)    # build a model from a dict
```
**Notice:**
- `price="10"` (a string) became `10.0`: Pydantic **converts** where it can.
- The invalid call raises `ValidationError` listing **every** problem: the field (`loc`), and a readable message. This is exactly the information FastAPI puts in a 422 response.
- `.model_dump()` gives a plain dict. `.model_dump(exclude_unset=True)` leaves out fields that weren't provided. (This is how PATCH will work in Part 5.)
- `.model_validate(dict)` builds a model from a dict.
- `.model_dump(mode="json")` makes everything JSON-friendly (for instance a `HttpUrl` becomes a plain string).

### 3.5 The most important design habit: separate models for input and output
Never use a single model for everything. Make a model for **each direction**:

| Model | Used for | Contains |
|---|---|---|
| `BookmarkCreate` | the **body of POST** (what the client may send) | `url`, `title`, `tags`. **No `id`**: the server decides that |
| `BookmarkUpdate` | the **body of PATCH** | the same fields, **all optional** |
| `BookmarkRead` | the **response** | `id` + the fields. The **only** thing you promise to return |

Why this matters (you saw it with `UserIn`/`UserOut` in Lab 2):
- **Clients must not set things they shouldn't** (`id`, `created_at`, `role`, `is_admin`). If the input model doesn't have the field, it can't be sent. (This is called *mass assignment*, and you'll meet it as a security bug in Module 3.)
- **Responses must not leak secrets.** `response_model=UserOut` guarantees a password can never appear, even if your function accidentally returns it.

### 3.6 Three kinds of "model": three different jobs
It will be confusing later if you mix these up, so file this away:
- **Pydantic `BaseModel`** (today): the **shape of data at the API boundary** (what comes in and goes out).
- **SQLAlchemy model** (Day 9): the **shape of a database table**.
- **`@dataclass`** (Day 3): a plain container, used when neither of the above is needed.

**Part 3 done when**
- [ ] You ran `d7_pydantic.py` and can say what each printed line shows
- [ ] You can explain why we make `Create`, `Update` and `Read` models instead of one
- [ ] You can say what `exclude_unset=True` does

---

# Part 4 · Responses, status codes and errors (20 min)

### 4.1 Choosing the status code
```python
@app.post("/bookmarks", status_code=201)       # created
@app.delete("/bookmarks/{id}", status_code=204) # no content
```
Defaults: `200` for everything. You set it in the decorator. From Day 2: `201` for creating, `204` for a successful delete (and **no body**), `200` otherwise.

### 4.2 Returning data
Return a dict, a list, or a model instance; FastAPI turns it into JSON. **`response_model`** declares the shape you promise and **filters** the output to it:
```python
@app.get("/bookmarks", response_model=list[BookmarkRead])
```
(A list of `BookmarkRead`.)

### 4.3 Raising errors: `HTTPException`
```python
from fastapi import HTTPException

raise HTTPException(status_code=404, detail="Bookmark 99 not found")
```
This stops your function immediately (Day 3: the hot potato!) and FastAPI replies with that status and the body `{"detail": "Bookmark 99 not found"}`. A neat habit is a small helper:
```python
def get_or_404(bookmark_id: int) -> dict:
    bookmark = BOOKMARKS.get(bookmark_id)
    if bookmark is None:
        raise HTTPException(status_code=404, detail=f"Bookmark {bookmark_id} not found")
    return bookmark
```
(Reused by `GET`, `PATCH` and `DELETE`. Write it once.)

### 4.4 Reading a 422 response
Send `GET /items/abc` to your `params.py` server and read the response body. It looks like this:
```json
{"detail": [
  {"type": "int_parsing",
   "loc": ["path", "item_id"],
   "msg": "Input should be a valid integer, unable to parse string as an integer",
   "input": "abc"}
]}
```
- `loc`: **where** (`path`, `query`, `header` or `body`) and **which field**.
- `msg`: a human-readable reason. `input`: what the client sent.
- (The exact wording can differ a little between versions.) On Day 11 you'll make *all* your errors share one consistent shape.

### Lab 3: Try the errors (5 min)
With your `params.py` server running:
- [ ] `curl -i http://localhost:8000/items/abc` → read the `loc`, `msg`, `input`
- [ ] `curl -i -X POST http://localhost:8000/users -H "Content-Type: application/json" -d '{"name":"asha"}'` → **422** with `loc: ["body", "password"]` and "Field required"
- [ ] Send the same request **without** the `Content-Type` header. What changes? (FastAPI can't treat the body as JSON, so you'll get a 422 about the body.)

**Part 4 done when**
- [ ] You can pick the status code for create/read/update/delete
- [ ] You can read a 422 and say which field is wrong and why
- [ ] You can explain what `HTTPException` does

---

# Part 5 · Build: the Bookmarks API (60 min)

### 5.1 What you're building
A bookmark manager, **in memory** (a dict). Create `playground/bookmarks.py`.

**Models**
| Model | Fields |
|---|---|
| `BookmarkCreate` | `url`: valid http(s) URL (`HttpUrl`) · `title`: string 1 to 100 chars · `tags`: list of strings, default empty |
| `BookmarkUpdate` | same three fields, **all optional** (`None` by default); `title` still 1 to 100 chars when given |
| `BookmarkRead` | `id: int` · `url: str` · `title: str` · `tags: list[str]` |

**Storage:** a module-level dict `BOOKMARKS: dict[int, dict] = {}` (id → bookmark dict). New ids start at **1** and go up by one. *(Hint: `itertools.count(1)` and `next(...)`, or a counter variable.)*

**Endpoints**
| Method + path | Behaviour | Success |
|---|---|---|
| `POST /bookmarks` | create from `BookmarkCreate`; store `url` as a plain string (`str(payload.url)`) | **201** + the bookmark |
| `GET /bookmarks` | list in id order. Optional query params: `tag` (keep bookmarks containing that exact tag), `q` (case-insensitive "contains" match on the title), `limit` (default 10, between 1 and 100), `offset` (default 0, at least 0) | 200 |
| `GET /bookmarks/stats` | `{"total": <count>, "tags": {<tag>: <how many bookmarks have it>}}` | 200 |
| `GET /bookmarks/{bookmark_id}` | one bookmark; unknown id → **404** with `detail` `"Bookmark {id} not found"` | 200 |
| `PATCH /bookmarks/{bookmark_id}` | change **only the fields provided**; unknown id → 404; an empty body `{}` changes nothing | 200 + the bookmark |
| `DELETE /bookmarks/{bookmark_id}` | remove it; unknown id → 404 | **204**, no body |

**Rules:** use `response_model` on the endpoints that return bookmarks · put `/bookmarks/stats` **above** `/bookmarks/{bookmark_id}` · write one `get_or_404` helper.

### 5.2 Work in this order (and test each step in `/docs` as you go)
1. The three models, then `POST /bookmarks` and `GET /bookmarks/{id}` with `get_or_404`. Create two bookmarks in `/docs`. Try invalid ones (bad URL, empty title).
2. `GET /bookmarks` (plain list), then add `tag`, `q`, `limit`, `offset` one at a time.
3. `GET /bookmarks/stats`. Prove it works (and see the bug) by temporarily putting it *below* `/{bookmark_id}`.
4. `PATCH`. *(Hints: `payload.model_dump(exclude_unset=True, mode="json")` gives only the provided fields; drop keys whose value is `None`; then `bookmark.update(changes)`.)*
5. `DELETE` with `status_code=204`.

Also add the requests to your **Bruno** collection (a folder called `bookmarks`): a create, a list, a get, a patch and a delete. Seeing them there is a nice record of progress.

### 5.3 The check script
Create `playground/check_bookmarks.py` (type it) and run it with `uv run python check_bookmarks.py` from `playground/` (**stop your dev server first**, or leave it, since the script doesn't need it). It runs your API in-process, with no server. If you see a deprecation warning about `httpx`, ignore it.
```python
from fastapi.testclient import TestClient

from bookmarks import app

client = TestClient(app)

# create
r = client.post("/bookmarks", json={"url": "https://example.com/a", "title": "Example", "tags": ["python", "api"]})
assert r.status_code == 201
assert r.json() == {"id": 1, "url": "https://example.com/a", "title": "Example", "tags": ["python", "api"]}
r = client.post("/bookmarks", json={"url": "https://example.org/b", "title": "Docs", "tags": ["python"]})
assert r.status_code == 201 and r.json()["id"] == 2
r = client.post("/bookmarks", json={"url": "https://example.net/c", "title": "Other thing"})
assert r.status_code == 201 and r.json()["tags"] == [] and r.json()["id"] == 3

# validation
assert client.post("/bookmarks", json={"url": "not a url", "title": "x"}).status_code == 422
assert client.post("/bookmarks", json={"url": "https://example.com", "title": ""}).status_code == 422
assert client.post("/bookmarks", json={"url": "https://example.com", "title": "x" * 101}).status_code == 422
assert client.post("/bookmarks", json={"title": "no url"}).status_code == 422

# list and filters
r = client.get("/bookmarks")
assert r.status_code == 200 and [b["id"] for b in r.json()] == [1, 2, 3]
assert [b["id"] for b in client.get("/bookmarks?tag=python").json()] == [1, 2]
assert [b["id"] for b in client.get("/bookmarks?q=DOCS").json()] == [2]
assert [b["id"] for b in client.get("/bookmarks?limit=1&offset=1").json()] == [2]
assert client.get("/bookmarks?limit=0").status_code == 422
assert client.get("/bookmarks?limit=101").status_code == 422
assert client.get("/bookmarks?offset=-1").status_code == 422

# stats must work even though /bookmarks/{id} exists
r = client.get("/bookmarks/stats")
assert r.status_code == 200 and r.json() == {"total": 3, "tags": {"python": 2, "api": 1}}

# get one
assert client.get("/bookmarks/2").json()["title"] == "Docs"
r = client.get("/bookmarks/99")
assert r.status_code == 404 and r.json() == {"detail": "Bookmark 99 not found"}
assert client.get("/bookmarks/abc").status_code == 422

# patch
r = client.patch("/bookmarks/1", json={"title": "Renamed"})
assert r.status_code == 200 and r.json()["title"] == "Renamed" and r.json()["tags"] == ["python", "api"]
r = client.patch("/bookmarks/1", json={})
assert r.status_code == 200 and r.json()["title"] == "Renamed"
assert client.patch("/bookmarks/99", json={"title": "x"}).status_code == 404
assert client.patch("/bookmarks/1", json={"title": ""}).status_code == 422

# delete
assert client.delete("/bookmarks/3").status_code == 204
assert client.delete("/bookmarks/3").status_code == 404
assert client.get("/bookmarks/3").status_code == 404
print("BOOKMARKS API: ALL CHECKS PASSED")
```
The script **expects a fresh start** (the first bookmark must get id 1), so it must run in a new process. That's automatic each time you run it.

### Part 5 done when
- [ ] `BOOKMARKS API: ALL CHECKS PASSED` prints
- [ ] You tried the API by hand in `/docs` and Bruno at least once
- [ ] Every function has type hints; routers/endpoints are short; there's one `get_or_404` helper
- [ ] Committed

*(If you're out of steam: get through step 2 and check what passes. The rest can spill into the next day. Mark it `TODO`.)*

---

## Wrap-up (10 min)

**1. Explain without notes** (aloud, or 1 to 2 lines each)
1. What are the 5 steps FastAPI performs on a request, and which status code does each failure give?
2. How does FastAPI decide whether a parameter is path, query, body or header?
3. What does Pydantic do for you? Name three things.
4. Why separate `Create`, `Update` and `Read` models? What does `response_model` guarantee?
5. What does `model_dump(exclude_unset=True)` do, and why is it perfect for PATCH?
6. Why must `/bookmarks/stats` be defined before `/bookmarks/{bookmark_id}`?
7. What does `raise HTTPException(404, ...)` do to your function?
8. Why `def`, not `async def`, for now?

**2. Cheat sheet:** one line per question in `notes/00-python-cheatsheet.md` (your own words, smallest example).

**3. Journal** (`journal.md`): `Did: … / Confused me: … / Tomorrow starts with: …`

**4. Commit and push** (VS Code Source Control: message, **Commit**, **Sync/Push**), or:
```bash
cd ~/backend-journey
git add .
git commit -m "day 7: fastapi core, pydantic, bookmarks api"
git push
```

**Next (Day 8):** relational databases and SQL (trimmed): how tables, keys and joins work, practised in the Postgres you started on Day 5. It's a *thinking-and-typing-SQL* day with no FastAPI. Tell me **"Day 8 please"** and anything that confused you today.

### Day 7 done when
- [ ] Lab 2 predictions checked, `d7_pydantic.py` run
- [ ] `BOOKMARKS API: ALL CHECKS PASSED`
- [ ] Cheat sheet lines, journal and commit done

---

# Quick reference (keep this)

```python
from typing import Annotated
from fastapi import FastAPI, Header, HTTPException, Path, Query
from pydantic import BaseModel, Field, HttpUrl, field_validator

app = FastAPI()

class Create(BaseModel):                       # input model
    title: str = Field(min_length=1, max_length=100)
    tags: list[str] = Field(default_factory=list)

class Read(BaseModel):                         # output model
    id: int
    title: str

@app.get("/things/{thing_id}", response_model=Read)           # path param + output model
def get_thing(thing_id: Annotated[int, Path(ge=1)],            # constrained path param
              q: str | None = None,                            # optional query param
              limit: Annotated[int, Query(ge=1, le=100)] = 10,  # constrained query param
              token: Annotated[str | None, Header()] = None):   # header X-Token → `token`
    raise HTTPException(status_code=404, detail="not found")

@app.post("/things", status_code=201, response_model=Read)    # body = a model parameter
def create_thing(payload: Create): ...

@app.delete("/things/{thing_id}", status_code=204)            # 204 = no body
def delete_thing(thing_id: int): ...
```
**Where parameters come from:** in `{}` → path · simple type → query · `BaseModel` → body · `Header()`/`Cookie()` → header/cookie.
**Pydantic:** `model_dump()` (dict) · `model_dump(exclude_unset=True)` (only provided fields) · `model_dump(mode="json")` (JSON-friendly) · `Model.model_validate(dict)` (build from dict).
**Status:** 201 create · 204 delete · 404 not found · 405 wrong method · 422 invalid input.
**Rules:** `def` not `async def` (for now) · fixed paths before `{param}` paths · separate Create/Update/Read models · one `get_or_404` helper.

**Commands (Mac):** `uv run fastapi dev file.py` · `uv run python check_bookmarks.py` · `curl -i "http://localhost:8000/..."` · `Cmd+T` new Terminal tab

---

# Solution: the Bookmarks API (open only after 20 minutes of trying one endpoint)

Read one endpoint, close the file, **retype it from memory**.
```python
from collections import Counter
from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl

app = FastAPI(title="Bookmarks API")


class BookmarkCreate(BaseModel):
    url: HttpUrl
    title: str = Field(min_length=1, max_length=100)
    tags: list[str] = Field(default_factory=list)


class BookmarkUpdate(BaseModel):
    url: HttpUrl | None = None
    title: str | None = Field(default=None, min_length=1, max_length=100)
    tags: list[str] | None = None


class BookmarkRead(BaseModel):
    id: int
    url: str
    title: str
    tags: list[str]


BOOKMARKS: dict[int, dict] = {}
_ids = count(1)


def get_or_404(bookmark_id: int) -> dict:
    bookmark = BOOKMARKS.get(bookmark_id)
    if bookmark is None:
        raise HTTPException(status_code=404, detail=f"Bookmark {bookmark_id} not found")
    return bookmark


@app.post("/bookmarks", status_code=201, response_model=BookmarkRead)
def create_bookmark(payload: BookmarkCreate):
    bookmark_id = next(_ids)
    bookmark = {
        "id": bookmark_id,
        "url": str(payload.url),
        "title": payload.title,
        "tags": payload.tags,
    }
    BOOKMARKS[bookmark_id] = bookmark
    return bookmark


@app.get("/bookmarks", response_model=list[BookmarkRead])
def list_bookmarks(
    tag: str | None = None,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items = list(BOOKMARKS.values())
    if tag is not None:
        items = [b for b in items if tag in b["tags"]]
    if q is not None:
        items = [b for b in items if q.lower() in b["title"].lower()]
    return items[offset: offset + limit]


@app.get("/bookmarks/stats")                 # fixed path: must come BEFORE /bookmarks/{bookmark_id}
def bookmark_stats():
    tags = Counter(tag for b in BOOKMARKS.values() for tag in b["tags"])
    return {"total": len(BOOKMARKS), "tags": dict(tags)}


@app.get("/bookmarks/{bookmark_id}", response_model=BookmarkRead)
def get_bookmark(bookmark_id: int):
    return get_or_404(bookmark_id)


@app.patch("/bookmarks/{bookmark_id}", response_model=BookmarkRead)
def update_bookmark(bookmark_id: int, payload: BookmarkUpdate):
    bookmark = get_or_404(bookmark_id)
    changes = payload.model_dump(exclude_unset=True, mode="json")
    changes = {key: value for key, value in changes.items() if value is not None}
    bookmark.update(changes)
    return bookmark


@app.delete("/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark(bookmark_id: int):
    get_or_404(bookmark_id)
    del BOOKMARKS[bookmark_id]
```
**Why `changes = {k: v … if v is not None}`?** If a client sends `{"title": null}`, Pydantic accepts it (the field allows `None`), and without this filter you'd store `None` as the title and break the response. Dropping `None` values means "null = don't change".
