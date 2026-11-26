# MyMediaVault 📚

Sistema web dinámico de catálogo de **libros, películas y videojuegos** con reseñas de
usuarios, autenticación y búsqueda avanzada. Proyecto final del Diplomado de
Programación Full Stack con Inteligencia Artificial — **UNEWEB, Instituto de
Comunicación Web**.

## Qué hace

- Catálogo de obras servido desde PostgreSQL, con filtros por tipo y orden alfabético.
- Ficha de detalle por obra con reseñas de la comunidad y contador SQL.
- Publicación de reseñas autenticadas (INSERT parametrizado + patrón Post/Redirect/Get).
- Registro e inicio de sesión con contraseñas hasheadas y sesión firmada por cookie.
- Búsqueda insensible a mayúsculas (`ILIKE`) con filtro opcional por tipo.

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | HTML5, CSS3 y JavaScript vanilla (sin frameworks) |
| Backend | Python 3 + Flask |
| Base de datos | PostgreSQL 18 (driver psycopg 3) |
| Seguridad | werkzeug.security (hash scrypt/pbkdf2), sesiones firmadas |

## Cómo correrlo en tu máquina

Requisitos: Python 3, PostgreSQL y Git.

```bash
# 1. Entorno virtual y dependencias
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install flask "psycopg[binary]"

# 2. Base de datos (con psql en el PATH)
createdb -U postgres mediavault
psql -U postgres -d mediavault -f schema.sql
psql -U postgres -d mediavault -f seed.sql
psql -U postgres -d mediavault -f migracion-001-users.sql

# 3. Secreto de base de datos por variable de entorno
set "MV_DB_PASSWORD=tu_clave_de_postgres"

# 4. Servidor
python app.py
# → http://127.0.0.1:5000
```

> ⚠️ Por seguridad, la contraseña de PostgreSQL **no vive en el código**: se lee de la
> variable de entorno `MV_DB_PASSWORD`.

## Estructura

```
MediaVault-backend/
├── app.py                  # rutas Flask (catálogo, detalle, reseñas, search, auth)
├── schema.sql              # tablas media, reviews, users
├── seed.sql                # 9 obras y 18 reseñas de prueba
├── migracion-001-users.sql # tabla users sobre base viva
├── templates/              # base, catalogo, media_detail, search_results, register, login
├── static/                 # css, js y portadas
└── docs/                   # bitácora UNEWEB y documentación del proyecto
```

## Estado del proyecto

- ✅ Fase 1: frontend estático y modal de reseñas.
- ✅ Fase 2: lectura y escritura contra PostgreSQL, búsqueda real.
- ✅ Fase 3 (parcial): registro, login y sesión.
- 🔄 En curso: reseñas firmadas con `user_id` (migración 002).
- 📋 Backlog: email verificado, auto-login, mensajes flash, CRUD completo de reseñas.

## Autor

Lucas Turbay — Proyecto tutoriado por el Prof. Omar (etapa inicial) y el Prof. Arístides
(actual), UNEWEB. Defensa del proyecto final: febrero de 2027.
