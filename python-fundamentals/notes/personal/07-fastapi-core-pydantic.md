# 07 · FastAPI Core, Pydantic, and Bookmarks API · Personal Notes

> 🧭 **How to use this note:** Start with the map. This keeps the developer detail while making each concept easy to revisit separately. Pay special attention to the **Doubt resolved** callouts: they capture the route, query, filter, and pagination questions that came up while building Bookmarks.

## 📚 Table of contents

- [60-second map](#60-second-map)
- [1. What happens to a FastAPI request](#1-what-happens-to-a-fastapi-request)
- [2. Where endpoint parameters come from](#2-where-endpoint-parameters-come-from)
- [3. Query parameters and validation](#3-query-parameters-and-validation)
- [4. Route matching and route order](#4-route-matching-and-route-order)
- [5. Pydantic models and validation](#5-pydantic-models-and-validation)
- [6. Input models vs output models](#6-input-models-vs-output-models)
- [7. Responses, status codes, and errors](#7-responses-status-codes-and-errors)
- [8. The Bookmarks API design](#8-the-bookmarks-api-design)
- [9. Filtering and pagination: the important sequence](#9-filtering-and-pagination-the-important-sequence)
- [10. PATCH semantics and safe updates](#10-patch-semantics-and-safe-updates)
- [11. What your implementation and tests demonstrate](#11-what-your-implementation-and-tests-demonstrate)
- [Most important doubts, resolved](#most-important-doubts-resolved)
- [One-page recall](#one-page-recall)
- [Recall drill](#recall-drill)

### Visual guide

| Mark | Meaning |
|---|---|
| 🧠 **Remember** | A core fact worth recalling |
| ❓ **Doubt resolved** | A question you asked, with the key distinction |
| ⚠️ **Trap** | An easy-to-make mistake |
| 🔁 **Connection** | Link to an earlier networking/Python concept |
| 🛠️ **In your code** | What your implementation or tests demonstrate |

---

## 60-second map

```text
HTTP request
→ Uvicorn receives it
→ FastAPI matches method + path
→ FastAPI extracts and validates parameters/body
→ your endpoint function runs
→ response_model shapes returned data
→ HTTP response + status code goes back
```

- **Path:** identifies the resource or route, e.g. `/bookmarks/7`.
- **Query:** changes how a collection is retrieved, e.g. `/bookmarks?tag=python`.
- **Pydantic:** validates and converts data at the API boundary.
- **Endpoint function:** implements the requested behavior.
- **`response_model`:** declares and filters the outgoing shape.

**Memory sentence:**  
**Route first, parse parameters, validate data, run code, shape response.**

---

## 1. What happens to a FastAPI request

### The request lifecycle

1. **Uvicorn** listens for HTTP and passes the request to the app through ASGI.
2. **Routing** matches the HTTP method and URL path to an endpoint.
3. **Extraction** reads path, query, headers, cookies, and body.
4. **Validation/conversion** checks the extracted values against type hints and Pydantic models.
5. **Endpoint execution** calls your Python function with validated values.
6. **Serialization** converts the result to JSON and applies `response_model`.
7. **Response** includes the selected status code, headers, and body (if any).

### Where errors happen

| Stage | Example | Typical status |
|---|---|---:|
| Routing | No route for `/nope` | `404` |
| Routing | Path exists, method not registered | `405` |
| Validation | Missing/invalid path, query, or body field | `422` |
| Your endpoint | You raise `HTTPException(404, ...)` | The chosen status |
| Your endpoint | Unhandled programming/runtime error | `500` |

FastAPI generates input validation, `/openapi.json`, and `/docs` from your routes, annotations, and Pydantic models.

### `def` vs `async def`

For this learning stage, use ordinary `def` endpoints. FastAPI runs synchronous endpoints in a worker thread pool. Use `async def` when the endpoint is designed around async, non-blocking operations and the relevant libraries support it; do not make a blocking function `async` just for style.

---

## 2. Where endpoint parameters come from

FastAPI infers the source from the route and annotation:

| Parameter form | Source |
|---|---|
| Name appears inside `{...}` in route path | Path parameter |
| Simple type (`int`, `str`, `bool`, enum) not in path | Query parameter |
| Pydantic `BaseModel` parameter | Request body |
| `Header()` | HTTP header |
| `Cookie()` | Cookie |

Example:

```python
@app.put("/projects/{project_id}")
def update(
    project_id: int,
    notify: bool,
    payload: ProjectUpdate,
    x_token: Annotated[str, Header()],
):
    ...
```

- `project_id` comes from the path.
- `notify` is a required query parameter because it is a simple type and has no default.
- `payload` is parsed from the body because it is a Pydantic model.
- `x_token` comes from the `X-Token` header.

A parameter with no default is required. `str | None = None` means it is optional and becomes `None` when omitted.

---

## 3. Query parameters and validation

### `Annotated`, `Query`, and `Path`

`Annotated` attaches FastAPI metadata to a Python type:

```python
from typing import Annotated
from fastapi import Path, Query

item_id: Annotated[int, Path(ge=1)]
limit: Annotated[int, Query(ge=1, le=50)] = 10
```

- `ge=1`: greater than or equal to 1
- `gt=1`: strictly greater than 1
- `le=50`: less than or equal to 50
- `lt=50`: strictly less than 50
- Strings can use `min_length` and `max_length`.

The annotation continues to be `int`; `Path(...)` or `Query(...)` supplies validation and API metadata.

### Repeated query parameters

```text
GET /search?tags=python&tags=api
```

With `tags: Annotated[list[str] | None, Query()] = None`, FastAPI parses repeated values into `["python", "api"]`.

### Boolean and enum parameters

FastAPI parses common boolean spellings such as `true`, `false`, `1`, `0`, `yes`, `no`, `on`, and `off`. An invalid spelling yields `422`.

An enum constrains accepted values:

```python
from enum import StrEnum

class Status(StrEnum):
    todo = "todo"
    doing = "doing"
    done = "done"
```

`/tasks/done` is valid; `/tasks/nope` fails validation.

---

## 4. Route matching and route order

FastAPI checks registered routes in order. A fixed route should appear before a route with a path parameter that could consume the same path:

```python
@app.get("/bookmarks/stats")
def bookmarks_stats():
    ...


@app.get("/bookmarks/{bookmark_id}")
def get_bookmark(bookmark_id: int):
    ...
```

If `/{bookmark_id}` is checked first, `"stats"` can be interpreted as the value for `bookmark_id`; converting it to `int` then causes a `422`, instead of reaching the stats endpoint.

⚠️ **Rule:** register specific/static routes before broad/parameterized routes when they overlap.

---

## 5. Pydantic models and validation

Pydantic `BaseModel` describes the shape of data at the API boundary. It can:

- validate values
- convert compatible inputs (e.g. `"10"` to a number)
- produce normal Python structures or JSON-compatible values

```python
from pydantic import BaseModel, Field, HttpUrl

class Item(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: float = Field(gt=0)
    url: HttpUrl | None = None
    tags: list[str] = Field(default_factory=list)
```

- A field with no default is required.
- `HttpUrl` validates a URL.
- `Field` adds constraints.
- `default_factory=list` creates a fresh list per model instance.

### Custom field validator

```python
from pydantic import field_validator

class Item(BaseModel):
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return sorted({tag.strip().lower() for tag in value if tag.strip()})
```

This validator strips surrounding whitespace, lowercases, removes blank tags, deduplicates, and sorts. It runs after basic type parsing; raise `ValueError` to reject a value.

🛠️ In your current [d7_pydantic.py](../../../playground/d7_pydantic.py), `clean_tags` strips, lowercases, removes blanks, and sorts, but does **not** deduplicate because it builds a list rather than a set. Use `{...}` inside `sorted(...)` if uniqueness is intended.

### Useful Pydantic methods

```python
item.model_dump()
item.model_dump(exclude_unset=True)
item.model_dump(mode="json")
Item.model_validate({"name": "pen", "price": "10"})
```

- `model_dump()` → Python dictionary of model values.
- `exclude_unset=True` → only fields explicitly supplied when constructing the model.
- `mode="json"` → JSON-friendly representations, e.g. `HttpUrl` as a string.
- `model_validate(dict)` → validate/build a model from a Python mapping.

Invalid model data raises Pydantic `ValidationError`. FastAPI turns endpoint input validation failures into a `422` response with a field location and explanation.

---

## 6. Input models vs output models

Use models for each direction instead of one model for every operation:

| Model | Used for | Typical fields |
|---|---|---|
| `BookmarkCreate` | POST request body | `url`, `title`, `tags`; no server-generated ID |
| `BookmarkUpdate` | PATCH request body | Updatable fields, each optional |
| `BookmarkRead` | API response | `id` and public bookmark fields |

### Why separate them?

- Clients should not choose server-owned values such as `id`, `role`, or `created_at`.
- A response should not accidentally reveal private fields such as passwords.
- Create, update, and read operations have different required/optional fields.

`response_model=UserOut` filters output. Even if your endpoint returns a dictionary with a `password`, FastAPI serializes only the fields declared in `UserOut`.

### Three different “model” concepts

- **Pydantic model:** API input/output shape.
- **SQLAlchemy model:** database table mapping (Day 9).
- **Dataclass:** general Python data container.

They may describe related data, but they serve different boundaries and purposes.

---

## 7. Responses, status codes, and errors

### Response model

```python
@app.get("/bookmarks", response_model=list[BookmarkRead])
def list_bookmarks():
    ...
```

This declares a list response shape and filters/converts the returned values accordingly. Functions can return dicts, lists, or Pydantic instances.

### Status code choices

- `200`: successful read or update with content.
- `201`: resource created.
- `204`: successful operation with no response body, commonly deletion.
- `404`: requested resource not found.
- `409`: conflict, such as a duplicate when uniqueness is enforced.
- `422`: invalid input or failed validation.

### `HTTPException`

```python
raise HTTPException(
    status_code=404,
    detail=f"Bookmark {bookmark_id} not found",
)
```

Raising it immediately stops the endpoint's normal flow. FastAPI returns the chosen status and a JSON body such as:

```json
{"detail": "Bookmark 99 not found"}
```

An exact-string test includes punctuation. `"not found"` and `"not found."` are different values.

A `get_or_404` helper centralizes the lookup and makes GET, PATCH, and DELETE behavior consistent.

### Reading a `422`

Validation response entries commonly include:

- `loc`: where the problem is (`path`, `query`, `header`, or `body`) and which field
- `msg`: human-readable explanation
- `input`: the supplied value

The exact wording can vary by version. Use the location and field to identify which input failed.

---

## 8. The Bookmarks API design

### In-memory storage

```python
BOOKMARKS: dict[int, dict] = {}
id_counter = count(1)
```

The dictionary maps each integer ID to a bookmark record. `itertools.count(1)` supplies sequential IDs. This is **temporary in-memory storage**: data disappears when the process restarts. A later database replaces it.

### Models

```python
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
```

Create requires valid URL/title; tags default to an empty list. Update makes fields optional. Read contains the server-generated ID and fields the API returns.

### Endpoint map

| Method + path | Purpose | Success |
|---|---|---:|
| `POST /bookmarks` | Create bookmark | `201` |
| `GET /bookmarks` | List/filter/page bookmarks | `200` |
| `GET /bookmarks/stats` | Aggregate bookmark/tag counts | `200` |
| `GET /bookmarks/{bookmark_id}` | Get one bookmark | `200` |
| `PATCH /bookmarks/{bookmark_id}` | Update supplied fields | `200` |
| `DELETE /bookmarks/{bookmark_id}` | Delete one bookmark | `204`, no body |

`GET /bookmarks?tag=python` and `GET /bookmarks?q=docs` are the **same route/endpoint** (`GET /bookmarks`) with different query values. The query modifies how the collection is retrieved; it does not define another endpoint.

---

## 9. Filtering and pagination: the important sequence

### Query parameters in your list endpoint

```python
@app.get("/bookmarks", response_model=list[BookmarkRead])
def list_bookmarks(
    tag: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    ...
```

- `tag`: optional exact tag match.
- `q`: optional title substring search.
- `limit`: between 1 and 100; defaults to 10.
- `offset`: zero or greater; defaults to 0.

Because `limit` and `offset` always have defaults, they are plain `int`, not `int | None`.

### One route, different query behavior

| Request | Meaning |
|---|---|
| `GET /bookmarks` | List with defaults |
| `GET /bookmarks?tag=python` | Filter by tag |
| `GET /bookmarks?q=docs` | Search title |
| `GET /bookmarks?limit=5` | Return at most five |
| `GET /bookmarks?limit=5&offset=10` | Skip ten, return up to five |
| `GET /bookmarks?tag=python&limit=5` | Filter first, then paginate matching results |

### `Query()` vs `Path()`

> ❓ **Why is `tag` a `Query()` and not a `Path()`?**  
> `/bookmarks?tag=python` puts `tag` after `?`, so it is a query parameter. A path parameter appears within the route, e.g. `/bookmarks/{bookmark_id}`.

Correct optional parameter:

```python
tag: Annotated[str | None, Query()] = None
```

`Path()` is for values embedded in the URL path, and the route must declare the matching `{name}` placeholder.

### Why use `tag is None or ...`?

```python
tag is None or tag in bookmark["tags"]
```

`or` short-circuits:

| Input | First condition | Second condition | Include? |
|---|---:|---|---:|
| No `tag` (`None`) | True | Not evaluated | Yes; no tag filter |
| `tag="python"` | False | Check membership | Only if tag is present |

So bookmarks without `"python"` do **not** pass when the user requested `tag=python`. The first side is only a bypass when no filter was requested.

For clarity, an equivalent explicit style is:

```python
items = list(BOOKMARKS.values())
if tag is not None:
    items = [item for item in items if tag in item["tags"]]
```

### Filter, then paginate

The correct order:

1. Start with all records.
2. Apply tag filter.
3. Apply title search.
4. Apply offset and limit.

```python
items = [item for item in BOOKMARKS.values() if matches_filters(item)]
return items[offset : offset + limit]
```

**Why?** Pagination is over the matching result set. If you slice first, then filter, you can return fewer than `limit` even though later records match.

For `offset=5` and `limit=10`, the slice is `[5:15]`: skip five, take the next ten. Python list slices stop safely at the end.

---

## 10. PATCH semantics and safe updates

PATCH means partial update: change fields included by the client and leave all others unchanged.

```python
updates = data.model_dump(
    exclude_unset=True,
    exclude_none=True,
    mode="json",
)
bookmark.update(updates)
```

- `exclude_unset=True`: include only fields explicitly sent in the request.
- `exclude_none=True`: omit explicit `null` values too.
- `mode="json"`: convert values such as `HttpUrl` to JSON-compatible values.
- `dict.update(...)`: overwrite only the supplied keys.

### Distinguish missing, `null`, and a value

| PATCH input | With `exclude_unset=True, exclude_none=True` |
|---|---|
| `{}` | No fields update |
| `{"title": "New"}` | Title changes |
| `{"title": null}` | `title` omitted from updates; existing value remains |
| `{"tags": []}` | Tags become an empty list (empty list is a real supplied value) |

`exclude_unset` and `exclude_none` do different work. If the API needs explicit `null` to mean “clear this field,” do not discard `None`; define and implement that behavior intentionally.

### Copy mutable input when useful

Your create code stores `bookmark.tags.copy()`. That avoids keeping the same list object as the input model and reduces accidental shared mutation.

---

## 11. What your implementation and tests demonstrate

Your implementation is in [bookmarks.py](../../../playground/bookmarks.py), the tests are in [check_bookmarks.py](../../../playground/check_bookmarks.py), and parameter/Pydantic examples are in [params.py](../../../playground/params.py) and [d7_pydantic.py](../../../playground/d7_pydantic.py).

### Implementation observations

- `get_or_404` looks up the ID and raises `HTTPException(404, ...)` when absent.
- Create converts `HttpUrl` to a string before storing and copies tags.
- List filters in a comprehension, then slices with `[offset : offset + limit]`.
- Search trims surrounding whitespace and compares lowercased titles.
- A whitespace-only `q` matches every title because the implementation treats `q.strip() == ""` as no search filter.
- Stats uses `Counter`; converting it with `dict(...)` creates a normal mapping for the response.
- The fixed `/bookmarks/stats` path is registered before `/bookmarks/{bookmark_id}`.
- PATCH uses `model_dump(exclude_unset=True, exclude_none=True, mode="json")`.
- DELETE returns `204`; repeated deletion returns `404`.

🛠️ The pasted example included a duplicate-URL check, but the current `playground/bookmarks.py` does not. The current model also has no unique constraint in the in-memory dictionary. Add duplicate handling only if that is part of the intended behavior; if added, test it explicitly and keep URL normalization in mind.

The helper annotation says `get_or_404(...) -> BookmarkRead`, while the function returns the stored dictionary. FastAPI can serialize it correctly, but for static type clarity either annotate it as the actual dictionary shape or return a `BookmarkRead` instance consistently.

### Tests as executable examples

Your test script verifies:

- create status and response shape
- default `tags=[]`
- invalid URL/title/missing fields → `422`
- list/filter/case-insensitive search
- pagination and bounds (`limit=1`, negative offset, over-limit)
- fixed route `/bookmarks/stats`
- missing ID → `404`; non-integer path → `422`
- partial update and empty PATCH
- deleting once → `204`; deleting again → `404`

The test expects the exact error text `{"detail": "Bookmark 99 not found"}`. If the implementation adds a period, the assertion must also include it; string comparisons are exact.

---

## Most important doubts, resolved

1. **Is `GET /bookmarks?tag=python` a different endpoint from `GET /bookmarks`?** No. It is the same method/path with a query parameter that changes the collection result.
2. **Should `tag` use `Path()`?** No. It appears after `?`, so use `Query()`. `Path()` is for placeholders such as `/bookmarks/{bookmark_id}`.
3. **What does `tag is None or tag in bookmark["tags"]` mean?** No filter when `tag is None`; otherwise require membership. With `tag="python"`, bookmarks lacking python fail the condition.
4. **Why doesn’t the `or` include everything?** Because `tag is None` is false when a tag is supplied, so Python evaluates the second condition.
5. **When should filtering happen relative to pagination?** Filter first, then slice. Pagination applies to the matched collection.
6. **What does `limit=None` do in a list slice?** `items[:None]` is equivalent to taking through the end. But if there is a default limit, use a non-nullable `int` type, e.g. `limit: int = 10`.
7. **What does `offset` do?** It skips that many matching items before returning the requested page.
8. **Why constrain `limit` and `offset`?** `Query(ge=1, le=100)` prevents zero/oversized limits; `Query(ge=0)` rejects negative offsets with `422`.
9. **Why did the 404 assertion fail?** The actual `detail` string had different punctuation from the expected string. The status/endpoint can be correct while an exact body assertion fails.
10. **Why must `/bookmarks/stats` be defined before `/{bookmark_id}`?** A parameterized route can capture `"stats"` and then fail integer conversion.
11. **Does an empty PATCH clear fields?** No. With `exclude_unset=True`, `{}` produces no updates.
12. **What is `exclude_none=True` doing?** It treats explicit `null` like “do not update,” while preserving values like `[]` and `""` (the latter may fail validation).
13. **Why use separate Create/Update/Read models?** Different trust and shape boundaries: client input, partial changes, and public output.

---

## One-page recall

| Concept | Recall |
|---|---|
| Request flow | Route → extract → validate → call → serialize |
| Path parameter | Value in `{placeholder}` |
| Query parameter | Value after `?`; filters/configures collection retrieval |
| `Query()` | Query validation/metadata |
| `Path()` | Path validation/metadata |
| Pydantic | Validates/converts boundary data |
| `response_model` | Declares and filters response shape |
| `404` / `405` / `422` | No path / wrong method / invalid input |
| Static route order | Fixed path before overlapping `{param}` route |
| Create/Update/Read | Separate models for each direction |
| `exclude_unset` | Only fields explicitly supplied |
| `exclude_none` | Discard supplied nulls |
| Optional filter | `filter is None or item_matches_filter` |
| Pagination | Filter first, then `[offset:offset + limit]` |
| `204` | Success with no response body |

---

## Recall drill

1. Say the FastAPI request lifecycle in order.
2. In an endpoint signature, identify path, query, body, and header parameters.
3. Why is `tag` in `/bookmarks?tag=python` a query parameter?
4. Explain the `or` filter using both cases: `tag is None` and `tag="python"`.
5. Why filter before applying offset/limit?
6. What do `ge`, `le`, `exclude_unset`, and `exclude_none` mean?
7. Why is `/bookmarks/stats` above `/{bookmark_id}`?
8. Why can a correct `404` still fail a test assertion?
9. What do the Create, Update, and Read models protect or express?
10. What does an empty PATCH do in your implementation?
