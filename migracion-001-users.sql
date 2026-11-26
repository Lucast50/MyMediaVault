-- Migración 001: tabla de usuarios
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,      -- UNIQUE: el duelo de nombres imposibles
    password_hash TEXT NOT NULL,             -- NUNCA la contraseña en texto claro
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);