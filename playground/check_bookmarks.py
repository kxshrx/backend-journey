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
