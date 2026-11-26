-- 1) Columna nueva, todavía nullable: las filas viejas aún no tienen dueño
ALTER TABLE reviews ADD COLUMN user_id INTEGER REFERENCES users(id);

-- 2) Los autores del seed se convierten en usuarios.
--    Hash '!' = contraseña imposible: nadie podrá loguearse como Julio Cesar.
INSERT INTO users (username, password_hash)
SELECT DISTINCT author, '!' FROM reviews
ON CONFLICT (username) DO NOTHING;

-- 3) Cada reseña hereda el user_id de su autor
UPDATE reviews r
SET user_id = u.id
FROM users u
WHERE u.username = r.author;

-- 4) Con todas firmadas, la columna se vuelve obligatoria...
ALTER TABLE reviews ALTER COLUMN user_id SET NOT NULL;
-- ...y la vieja se jubila
ALTER TABLE reviews DROP COLUMN author;