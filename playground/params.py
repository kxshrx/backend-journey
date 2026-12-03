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
def task_by_status(status: Status):
    return {"status": status}


@app.get("/items/{item_id}")
def get_item_by_id(item_id: Annotated[int, Path(ge=1)], verbose: bool = False):
    return {"item_id": item_id, "verbose": verbose}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=20)],
    tags: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 40,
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
