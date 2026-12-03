from collections import Counter
from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl

app = FastAPI()
BOOKMARKS: dict[int, dict] = {}
id_counter = count(1)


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


def get_or_404(id: int) -> BookmarkRead:
    bookmark = BOOKMARKS.get(id)
    if bookmark is None:
        raise HTTPException(status_code=404, detail=f"Bookmark {id} not found")
    return bookmark


@app.post("/bookmarks", response_model=BookmarkRead, status_code=201)
def create_bookmark(bookmark: BookmarkCreate):
    if str(bookmark.url) in [bookmark["url"] for bookmark in BOOKMARKS.values()]:
        raise HTTPException(status_code=409, detail="already bookmarked")
    bookmark_id = next(id_counter)
    new_bookmark = {
        "id": bookmark_id,
        "url": str(bookmark.url),
        "title": bookmark.title,
        "tags": bookmark.tags.copy(),
    }
    BOOKMARKS[bookmark_id] = new_bookmark

    return new_bookmark


@app.get("/bookmarks", response_model=list[BookmarkRead], status_code=200)
def list_bookmarks(
    tag: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return [
        BookmarkRead(**bookmark)
        for bookmark in BOOKMARKS.values()
        if (tag is None or tag in bookmark["tags"])
        and (
            q is None
            or q.strip() == ""
            or q.strip().lower() in bookmark["title"].strip().lower()
        )
    ][offset : offset + limit]


@app.get("/bookmarks/stats", status_code=200)
def bookmarks_stats():
    tag_counts = Counter(
        tag for bookmark in BOOKMARKS.values() for tag in set(bookmark["tags"])
    )
    return {"total": len(BOOKMARKS), "tags": dict(tag_counts)}


@app.get("/bookmarks/{bookmark_id}", response_model=BookmarkRead, status_code=200)
def get_bookmark_by_id(bookmark_id: int):
    return get_or_404(bookmark_id)


@app.patch("/bookmarks/{bookmark_id}", response_model=BookmarkRead, status_code=200)
def update_bookmark_by_id(bookmark_id: int, data: BookmarkUpdate):
    bookmark = get_or_404(bookmark_id)
    updates = data.model_dump(exclude_unset=True, exclude_none=True, mode="json")
    bookmark.update(updates)
    return bookmark


@app.delete("/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark_by_id(bookmark_id: int):
    if get_or_404(bookmark_id):
        BOOKMARKS.pop(bookmark_id)


@app.get("/")
def health():
    return {"msg": "healthy from bookmarks"}
