import os

from flask import Flask, render_template, redirect, url_for, abort, request, session
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)          # crea "tu aplicación"; __name__ le dice dónde buscar templates/static

# ===== Configuración de conexión: todo por variables de entorno =====
# En tu máquina (sin variables extra): localhost / mediavault / postgres, igual que siempre.
# En la nube (Render + Neon): las seis variables apuntan allá. Un código, dos mundos.
CONFIG = {
    'host':     os.environ.get('DB_HOST', 'localhost'),
    'port':     os.environ.get('DB_PORT', '5432'),
    'dbname':   os.environ.get('DB_NAME', 'mediavault'),
    'user':     os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('MV_DB_PASSWORD', ''),
    'sslmode':  os.environ.get('DB_SSLMODE', 'disable'),   # Neon exige require; tu local, disable
}

# La clave que firma las sesiones también vive fuera del código.
# Si nadie la setea, se genera una aleatoria por arranque (las sesiones no sobreviven
# al reinicio del servidor, pero tampoco hay ningún secreto publicado en el repo).
# En tu máquina: creá la variable MV_SECRET_KEY con un texto tuyo para conservar
# la sesión entre reinicios del servidor de desarrollo.
app.secret_key = os.environ.get('MV_SECRET_KEY', os.urandom(16).hex())


def get_db():
    return psycopg.connect(**CONFIG, row_factory=dict_row)


@app.route('/catalogo')
def catalogo():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title, type, year, creator, score, image FROM media ORDER BY title")
        media = cur.fetchall()          # las filas llegan como lista de dicts
    return render_template('catalogo.html', media=media)


@app.route('/search')
def search():
    q    = request.args.get('q', '').strip()
    tipo = request.args.get('type', 'all')

    sql    = "SELECT id, title, type, year, creator, score, image FROM media WHERE title ILIKE %s"
    params = [f'%{q}%']                 # el patrón con comodines viaja como VALOR, nunca como SQL
    if tipo != 'all':
        sql += " AND type = %s"
        params.append(tipo)
    sql += " ORDER BY title"

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        results = cur.fetchall()
    return render_template('search_results.html', results=results, q=q, tipo=tipo)


@app.route('/media/<int:media_id>')
def media_detail(media_id):
    with get_db() as conn, conn.cursor() as cur:
        # 1) La obra: UNA fila por id (fetchone → dict o None)
        cur.execute(
            "SELECT id, title, type, year, creator, synopsis, image, score "
            "FROM media WHERE id = %s",
            (media_id,),
        )
        obra = cur.fetchone()
        if obra is None:
            abort(404)

        # 2) Sus reseñas, más nuevas primero
        cur.execute(
            "SELECT author, score, body, recommends, created_at "
            "FROM reviews WHERE media_id = %s "
            "ORDER BY created_at DESC",
            (media_id,),
        )
        reviews = cur.fetchall()

        # 3) El contador, contado por PostgreSQL
        cur.execute("SELECT COUNT(*) AS total FROM reviews WHERE media_id = %s", (media_id,))
        total = cur.fetchone()['total']

    return render_template('media_detail.html', obra=obra, reviews=reviews, total=total)


@app.route('/media/<int:media_id>/reviews', methods=['POST'])
def add_review(media_id):
    user_id = session.get('user_id')
    if user_id is None:
        return redirect(url_for('login'))

    score = request.form.get('score', type=float)
    body = request.form.get('text', '').strip()
    recommends = 'recommend' in request.form

    if not body or len(body) > 500 or score is None or not (1 <= score <= 10):
        return redirect(url_for('media_detail', media_id=media_id))

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT username FROM users WHERE id = %s",
            (user_id,),
        )
        user = cur.fetchone()

        if user is None:
            session.clear()
            return redirect(url_for('login'))

        cur.execute(
            """
            INSERT INTO reviews
                (media_id, user_id, author, score, body, recommends)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (media_id, user_id, user['username'], score, body, recommends),
        )

    return redirect(url_for('media_detail', media_id=media_id))


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            error = 'Usuario y contraseña son obligatorios.'
        else:
            pw_hash = generate_password_hash(password)   # hash de una vía: nunca se guarda la cruda
            try:
                with get_db() as conn, conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                        (username, pw_hash),
                    )
            except psycopg.errors.UniqueViolation:       # el UNIQUE devolviendo el golpe
                error = 'Ese nombre de usuario ya existe.'
            else:
                return redirect(url_for('catalogo'))
    return render_template('register.html', error=error)


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash FROM users WHERE username = %s",
                (username,),
            )
            user = cur.fetchone()              # el dict del usuario, o None si no existe
        # Re-hashea lo tipeado y compara sopas: nadie "descifra" nada
        if user is None or not check_password_hash(user['password_hash'], password):
            error = 'Usuario o contraseña incorrectos.'   # genérico a propósito: no revela cuál falló
        else:
            session['user_id']  = user['id']       # la sesión nace acá
            session['username'] = user['username']
            return redirect(url_for('catalogo'))
    return render_template('login.html', error=error)


@app.route('/logout')
def logout():
    session.clear()                            # la identidad se olvida
    return redirect(url_for('catalogo'))


@app.route('/')
def inicio():
    return render_template('index.html')     # "/" te manda a /catalogo


if __name__ == '__main__':   # ← la puerta: UNA sola vez, SIEMPRE última
    port  = int(os.environ.get('PORT', '5000'))        # Render inyecta su PORT; vos, 5000
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'  # debug SOLO donde vos lo prendas
    app.run(host='0.0.0.0', port=port, debug=debug)
