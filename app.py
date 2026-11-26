from flask import Flask, render_template, redirect, url_for, abort, request, session
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)
app.secret_key = 'super-secreta-solo-dev'
CONFIG = {
    'host': 'localhost',
    'dbname': 'mediavault',
    'user': 'postgres',
    'password': os.environ.get('MV_DB_PASSWORD', ''), 
}

def get_db():
    return psycopg.connect(**CONFIG, row_factory=dict_row)

from functools import wraps

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))     # sin sesión: a la puerta de entrada
        return view(*args, **kwargs)              # con sesión: la ruta original sigue su curso
    return wrapper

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
    params = [ ___ ]                  # hueco 1: el patrón con comodines
    if tipo != 'all':
        sql += " AND type = %s"
        params.append( ___ )          # hueco 2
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
            "SELECT u.username AS author, r.score, r.body, r.recommends, r.created_at "
            "FROM reviews r JOIN users u ON u.id = r.user_id "
            "WHERE r.media_id = %s "
            "ORDER BY r.created_at DESC",
            (media_id,),
        
        )
        reviews = cur.fetchall()

        # 3) El contador, contado por PostgreSQL
        cur.execute("SELECT COUNT(*) AS total FROM reviews WHERE media_id = %s", (media_id,))
        total = cur.fetchone()['total']

    return render_template('media_detail.html', obra=obra, reviews=reviews, total=total)


@app.route('/media/<int:media_id>/reviews', methods=['POST'])
@login_required
def add_review(media_id):
    score  = request.form.get('score', type=float)
    body   = request.form.get('text', '').strip()
    recommends = 'recommend' in request.form

    if not body or score is None or not (1 <= score <= 10):
        return redirect(url_for('media_detail', media_id=media_id))

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO reviews (__, __, __, __, __) "
            "VALUES (%s, %s, %s, %s, %s)",
            (media_id, _______[ '______' ], score, body, recommends),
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
            pw_hash = generate_password_hash(password)         
            try:
                with get_db() as conn, conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                        (username, pw_hash),
                    )
            except psycopg.errors.UniqueViolation:      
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
        # La comparación mágica: re-hashea lo tipeado y compara sopas
        if user is None or not check_password_hash(user['password_hash'], password):
            error = 'Usuario o contraseña incorrectos.'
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
    return redirect(url_for('catalogo'))   


if __name__ == '__main__':   
    app.run(debug=True)
