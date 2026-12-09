CREATE TABLE media (
    id       SERIAL PRIMARY KEY,
    title    TEXT NOT NULL,
    type     TEXT NOT NULL CHECK (type IN ('libro', 'pelicula', 'videojuego')),
    year     INTEGER,
    creator  TEXT,
    synopsis TEXT,
    image    TEXT,
    score    NUMERIC(3,1) DEFAULT 0
);

CREATE TABLE reviews (
    id         SERIAL PRIMARY KEY,
    media_id   INTEGER NOT NULL REFERENCES media(id) ON DELETE CASCADE,
    author     TEXT NOT NULL,
    score      NUMERIC(3,1) NOT NULL CHECK (score >= 1 AND score <= 10),
    body       TEXT NOT NULL,
    recommends BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

