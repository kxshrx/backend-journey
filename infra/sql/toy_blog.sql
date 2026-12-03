DROP TABLE IF EXISTS post_tags,
comments,
tags,
posts,
authors CASCADE;

CREATE TABLE
    authors (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE
    );

CREATE TABLE
    posts (
        id SERIAL PRIMARY KEY,
        author_id INTEGER NOT NULL REFERENCES authors (id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        views INTEGER NOT NULL DEFAULT 0,
        published BOOLEAN NOT NULL DEFAULT FALSE
    );

CREATE TABLE
    comments (
        id SERIAL PRIMARY KEY,
        post_id INTEGER NOT NULL REFERENCES posts (id) ON DELETE CASCADE,
        body TEXT NOT NULL
    );

CREATE TABLE
    tags (id SERIAL PRIMARY KEY, name TEXT NOT NULL UNIQUE);

CREATE TABLE
    post_tags (
        post_id INTEGER NOT NULL REFERENCES posts (id) ON DELETE CASCADE,
        tag_id INTEGER NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
        PRIMARY KEY (post_id, tag_id)
    );

INSERT INTO
    authors (name, email)
VALUES
    ('Asha', 'asha@x.io'),
    ('Ravi', 'ravi@x.io'),
    ('Meena', 'meena@x.io');

INSERT INTO
    posts (author_id, title, views, published)
VALUES
    (1, 'Intro to HTTP', 120, TRUE),
    (1, 'Why Docker', 80, TRUE),
    (2, 'FastAPI basics', 200, TRUE),
    (2, 'Draft: SQL notes', 0, FALSE);

INSERT INTO
    comments (post_id, body)
VALUES
    (1, 'Great!'),
    (1, 'Thanks'),
    (3, 'Helpful'),
    (3, 'More please'),
    (3, '+1');

INSERT INTO
    tags (name)
VALUES
    ('python'),
    ('web'),
    ('database');

INSERT INTO
    post_tags (post_id, tag_id)
VALUES
    (1, 2),
    (2, 2),
    (3, 1),
    (3, 2),
    (4, 3);