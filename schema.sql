-- Reinicio limpio: si las tablas ya existen, se borran y se crean de cero.
-- reviews primero, porque depende de media (foreign key).
DROP TABLE IF EXISTS reviews CASCADE;
DROP TABLE IF EXISTS media CASCADE;

-- Tabla de obras del catálogo
CREATE TABLE media (
    id       SERIAL PRIMARY KEY,       -- id automático: 1, 2, 3...
    title    TEXT NOT NULL,            -- obligatorio: sin título no hay obra
    type     TEXT NOT NULL CHECK (type IN ('libro', 'pelicula', 'videojuego')),
    year     INTEGER,
    creator  TEXT,                     -- autor / director / estudio
    synopsis TEXT,
    image    TEXT,                     -- ruta DENTRO de static/, ej: 'assets/Imagenes/x.jpg'
    score    NUMERIC(3,1) DEFAULT 0    -- puntaje de la comunidad
);

-- Tabla de reseñas: cada reseña pertenece a una obra
CREATE TABLE reviews (
    id         SERIAL PRIMARY KEY,
    media_id   INTEGER NOT NULL REFERENCES media(id) ON DELETE CASCADE,
    author     TEXT NOT NULL,
    score      NUMERIC(3,1) NOT NULL CHECK (score >= 1 AND score <= 10),
    body       TEXT NOT NULL,
    recommends BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT now()   -- la fecha se pone sola
);