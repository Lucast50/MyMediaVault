import os
import psycopg

# Misma filosofía que app.py: todo por variables de entorno.
# Se ejecuta desde la RAÍZ del proyecto (abre los .sql por nombre pelado)
# y con el venv activado (usa psycopg).
CONFIG = {
    'host':     os.environ.get('DB_HOST', 'localhost'),
    'port':     os.environ.get('DB_PORT', '5432'),
    'dbname':   os.environ.get('DB_NAME', 'mediavault'),
    'user':     os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('MV_DB_PASSWORD', ''),
    'sslmode':  os.environ.get('DB_SSLMODE', 'disable'),
}

ARCHIVOS = ['schema.sql', 'seed.sql', 'migracion-001-users.sql']
# Cuando cerremos el 3-a, se agrega 'migracion-002-firmas.sql' a esta lista.

with psycopg.connect(**CONFIG) as conn:      # el with hace commit solo al salir sin error
    for nombre in ARCHIVOS:
        with open(nombre, encoding='utf-8') as f:
            conn.execute(f.read())
        print('OK:', nombre)
print('Base inicializada completa.')
