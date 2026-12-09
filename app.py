import os
import re
import smtplib
import ssl
from email.message import EmailMessage

import psycopg
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# ===== Configuración de conexión: todo por variables de entorno =====
CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'port': os.environ.get('DB_PORT', '5432'),
    'dbname': os.environ.get('DB_NAME', 'mediavault'),
    'user': os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('MV_DB_PASSWORD', ''),
    'sslmode': os.environ.get('DB_SSLMODE', 'disable'),
}

# Debe mantenerse estable entre reinicios para que sigan siendo válidos
# tanto las sesiones como los enlaces de verificación ya enviados.
app.secret_key = os.environ.get('MV_SECRET_KEY', os.urandom(32).hex())

EMAIL_RE = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')
EMAIL_TOKEN_SALT = 'mymediavault-email-verification-v1'
EMAIL_TOKEN_MAX_AGE = 24 * 60 * 60  # 24 horas


def get_db():
    return psycopg.connect(**CONFIG, row_factory=dict_row)


def normalize_email(value):
    """Normaliza el correo y hace una validación básica del formato."""
    email = (value or '').strip().lower()
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return None
    return email


def _token_serializer():
    return URLSafeTimedSerializer(app.secret_key, salt=EMAIL_TOKEN_SALT)


def _verification_url(token):
    path = url_for('verify_email', token=token)
    public_base_url = os.environ.get('MV_PUBLIC_BASE_URL', '').strip().rstrip('/')
    if public_base_url:
        return f'{public_base_url}{path}'
    return url_for('verify_email', token=token, _external=True)


def _send_verification_email(user_id, username, email):
    token = _token_serializer().dumps({
        'user_id': int(user_id),
        'email': email,
    })
    verify_url = _verification_url(token)

    smtp_host = os.environ.get('MV_SMTP_HOST', 'smtp-relay.brevo.com')
    smtp_port = int(os.environ.get('MV_SMTP_PORT', '587'))
    smtp_username = os.environ.get('MV_SMTP_USERNAME')
    smtp_password = os.environ.get('MV_SMTP_PASSWORD')
    sender = os.environ.get('MV_MAIL_FROM')

    if not smtp_username or not smtp_password or not sender:
        # Solo para pruebas locales: no envía correo; imprime un enlace temporal.
        # Esta opción requiere FLASK_DEBUG=1 y MV_EMAIL_DEV_MODE=1.
        if app.debug and os.environ.get('MV_EMAIL_DEV_MODE') == '1':
            app.logger.warning('Enlace de verificación (solo modo local): %s', verify_url)
            return 'dev'
        raise RuntimeError('Falta configurar el servicio SMTP de correo.')

    message = EmailMessage()
    message['Subject'] = 'Verifica tu correo de MyMediaVault'
    message['From'] = sender
    message['To'] = email
    message.set_content(
        f'Hola {username},\n\n'
        'Para verificar tu correo y poder publicar reseñas en MyMediaVault, '
        'abre este enlace:\n\n'
        f'{verify_url}\n\n'
        'El enlace vence en 24 horas. Si no solicitaste esta cuenta, puedes ignorar este mensaje.'
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=25) as smtp:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        smtp.login(smtp_username, smtp_password)
        smtp.send_message(message)

    return 'sent'


def _queue_verification_email(user_id):
    """Envía como máximo un correo por minuto para cada cuenta pendiente."""
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET verification_sent_at = NOW()
            WHERE id = %s
              AND email IS NOT NULL
              AND email_verified = FALSE
              AND (
                    verification_sent_at IS NULL
                    OR verification_sent_at <= NOW() - INTERVAL '60 seconds'
              )
            RETURNING username, email
            """,
            (user_id,),
        )
        user = cur.fetchone()

        if user is None:
            cur.execute(
                'SELECT email, email_verified FROM users WHERE id = %s',
                (user_id,),
            )
            state = cur.fetchone()
        else:
            state = None

    if user is None:
        if state is None:
            return 'missing'
        if state['email_verified']:
            return 'verified'
        if not state['email']:
            return 'no_email'
        return 'cooldown'

    try:
        return _send_verification_email(user_id, user['username'], user['email'])
    except Exception:
        # No se muestra al usuario la clave ni el detalle de configuración SMTP.
        app.logger.exception('No se pudo enviar el correo de verificación.')
        return 'failed'


def _flash_verification_status(status):
    messages = {
        'sent': ('Te enviamos un enlace de verificación. Revisa tu bandeja de entrada y spam.', 'info'),
        'dev': ('Modo local: el enlace de prueba quedó en la terminal donde corre Flask; no se envió un correo.', 'info'),
        'cooldown': ('Hace poco se solicitó un enlace. Espera un minuto antes de volver a pedirlo.', 'warning'),
        'verified': ('Tu correo ya está verificado.', 'success'),
        'no_email': ('Tu cuenta todavía no tiene correo. Añádelo para poder verificarla.', 'warning'),
        'missing': ('No se encontró la cuenta. Inicia sesión nuevamente.', 'warning'),
        'failed': ('La cuenta quedó creada, pero no se pudo enviar el correo. Revisa la configuración SMTP y vuelve a solicitarlo.', 'warning'),
    }
    message, category = messages.get(
        status,
        ('No se pudo procesar la verificación del correo.', 'warning'),
    )
    flash(message, category)


@app.route('/catalogo')
def catalogo():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute('SELECT id, title, type, year, creator, score, image FROM media ORDER BY title')
        media = cur.fetchall()
    return render_template('catalogo.html', media=media)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    tipo = request.args.get('type', 'all')

    sql = 'SELECT id, title, type, year, creator, score, image FROM media WHERE title ILIKE %s'
    params = [f'%{q}%']
    if tipo != 'all':
        sql += ' AND type = %s'
        params.append(tipo)
    sql += ' ORDER BY title'

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        results = cur.fetchall()
    return render_template('search_results.html', results=results, q=q, tipo=tipo)


@app.route('/media/<int:media_id>')
def media_detail(media_id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT id, title, type, year, creator, synopsis, image, score '
            'FROM media WHERE id = %s',
            (media_id,),
        )
        obra = cur.fetchone()
        if obra is None:
            abort(404)

        cur.execute(
            'SELECT author, score, body, recommends, created_at '
            'FROM reviews WHERE media_id = %s ORDER BY created_at DESC',
            (media_id,),
        )
        reviews = cur.fetchall()

        cur.execute('SELECT COUNT(*) AS total FROM reviews WHERE media_id = %s', (media_id,))
        total = cur.fetchone()['total']

    return render_template('media_detail.html', obra=obra, reviews=reviews, total=total)


@app.route('/media/<int:media_id>/reviews', methods=['POST'])
def add_review(media_id):
    user_id = session.get('user_id')
    if user_id is None:
        flash('Inicia sesión para publicar una reseña.', 'warning')
        return redirect(url_for('login'))

    score = request.form.get('score', type=float)
    body = request.form.get('text', '').strip()
    recommends = 'recommend' in request.form

    if not body or len(body) > 500 or score is None or not (1 <= score <= 10):
        flash('Revisa la puntuación y el texto de la reseña.', 'warning')
        return redirect(url_for('media_detail', media_id=media_id))

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT username, email, email_verified FROM users WHERE id = %s',
            (user_id,),
        )
        user = cur.fetchone()

        if user is None:
            session.clear()
            flash('Tu sesión venció. Inicia sesión nuevamente.', 'warning')
            return redirect(url_for('login'))

        # Esta comprobación se hace en PostgreSQL, no se confía en la sesión ni en el HTML.
        if not user['email']:
            session['has_email'] = False
            session['email_verified'] = False
            flash('Añade un correo a tu cuenta antes de publicar una reseña.', 'warning')
            return redirect(url_for('account_email'))

        if not user['email_verified']:
            session['has_email'] = True
            session['email_verified'] = False
            flash('Verifica tu correo antes de publicar una reseña.', 'warning')
            return redirect(url_for('media_detail', media_id=media_id))

        cur.execute(
            """
            INSERT INTO reviews
                (media_id, user_id, author, score, body, recommends)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (media_id, user_id, user['username'], score, body, recommends),
        )

    flash('Tu reseña se publicó correctamente.', 'success')
    return redirect(url_for('media_detail', media_id=media_id))


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    username_value = ''
    email_value = ''

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email_input = request.form.get('email', '').strip()
        email = normalize_email(email_input)
        password = request.form.get('password', '')
        username_value = username
        email_value = email_input

        if not username or not password or not email:
            error = 'Usuario, correo válido y contraseña son obligatorios.'
        elif len(username) > 40:
            error = 'El nombre de usuario no puede superar 40 caracteres.'
        elif len(password) < 4 or len(password) > 128:
            error = 'La contraseña debe tener entre 4 y 128 caracteres.'
        else:
            password_hash = generate_password_hash(password)
            try:
                with get_db() as conn, conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO users (username, password_hash, email, email_verified)
                        VALUES (%s, %s, %s, FALSE)
                        RETURNING id
                        """,
                        (username, password_hash, email),
                    )
                    new_user = cur.fetchone()
            except psycopg.errors.UniqueViolation:
                error = 'Ese nombre de usuario o correo ya está registrado.'
            else:
                _flash_verification_status(_queue_verification_email(new_user['id']))
                return redirect(url_for('login'))

    return render_template(
        'register.html',
        error=error,
        username=username_value,
        email=email_value,
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(
                'SELECT id, username, password_hash, email, email_verified '
                'FROM users WHERE username = %s',
                (username,),
            )
            user = cur.fetchone()

        if user is None or not check_password_hash(user['password_hash'], password):
            error = 'Usuario o contraseña incorrectos.'
        else:
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['has_email'] = bool(user['email'])
            session['email_verified'] = bool(user['email_verified'])

            if not user['email']:
                flash('Puedes navegar, pero añade y verifica un correo antes de publicar reseñas.', 'warning')
            elif not user['email_verified']:
                flash('Puedes navegar, pero verifica tu correo antes de publicar reseñas.', 'warning')
            return redirect(url_for('catalogo'))

    return render_template('login.html', error=error)


@app.route('/account/email', methods=['GET', 'POST'])
def account_email():
    user_id = session.get('user_id')
    if user_id is None:
        return redirect(url_for('login'))

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT email, email_verified, password_hash FROM users WHERE id = %s',
            (user_id,),
        )
        current_user = cur.fetchone()

    if current_user is None:
        session.clear()
        flash('Tu sesión venció. Inicia sesión nuevamente.', 'warning')
        return redirect(url_for('login'))

    error = None
    email_value = current_user['email'] or ''

    if request.method == 'POST':
        email_input = request.form.get('email', '').strip()
        email = normalize_email(email_input)
        current_password = request.form.get('password', '')
        email_value = email_input

        if not email:
            error = 'Escribe un correo válido.'
        elif not current_password:
            error = 'Escribe tu contraseña actual para confirmar el cambio.'
        elif not check_password_hash(current_user['password_hash'], current_password):
            error = 'La contraseña actual no coincide.'
        elif current_user['email'] and current_user['email'].lower() == email:
            if current_user['email_verified']:
                flash('Ese correo ya está verificado.', 'success')
                return redirect(url_for('catalogo'))
            _flash_verification_status(_queue_verification_email(user_id))
            return redirect(url_for('catalogo'))
        else:
            try:
                with get_db() as conn, conn.cursor() as cur:
                    cur.execute(
                        'SELECT id FROM users WHERE lower(email) = lower(%s) AND id <> %s',
                        (email, user_id),
                    )
                    duplicate = cur.fetchone()
                    if duplicate:
                        error = 'Ese correo ya está asociado a otra cuenta.'
                    else:
                        cur.execute(
                            """
                            UPDATE users
                            SET email = %s,
                                email_verified = FALSE,
                                verification_sent_at = NULL
                            WHERE id = %s
                            """,
                            (email, user_id),
                        )
            except psycopg.errors.UniqueViolation:
                error = 'Ese correo ya está asociado a otra cuenta.'

            if error is None:
                session['has_email'] = True
                session['email_verified'] = False
                _flash_verification_status(_queue_verification_email(user_id))
                return redirect(url_for('catalogo'))

    return render_template('account_email.html', error=error, email=email_value)


@app.route('/resend-verification', methods=['POST'])
def resend_verification():
    user_id = session.get('user_id')
    if user_id is None:
        return redirect(url_for('login'))

    status = _queue_verification_email(user_id)
    if status == 'verified':
        session['email_verified'] = True
        session['has_email'] = True
    elif status == 'no_email':
        session['has_email'] = False
        session['email_verified'] = False
        flash('Primero añade un correo a tu cuenta.', 'warning')
        return redirect(url_for('account_email'))

    _flash_verification_status(status)
    return redirect(url_for('catalogo'))


@app.route('/verify-email/<token>')
def verify_email(token):
    try:
        payload = _token_serializer().loads(token, max_age=EMAIL_TOKEN_MAX_AGE)
        user_id = int(payload['user_id'])
        email = normalize_email(payload.get('email'))
        if not email:
            raise ValueError('El enlace no contiene un correo válido.')
    except SignatureExpired:
        flash('El enlace de verificación venció. Inicia sesión y solicita otro.', 'warning')
        return redirect(url_for('login'))
    except (BadSignature, KeyError, TypeError, ValueError):
        flash('El enlace de verificación no es válido.', 'warning')
        return redirect(url_for('login'))

    with get_db() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET email_verified = TRUE,
                verification_sent_at = NULL
            WHERE id = %s AND lower(email) = lower(%s)
            RETURNING id
            """,
            (user_id, email),
        )
        verified_user = cur.fetchone()

    if verified_user is None:
        flash('El correo cambió o el enlace ya no corresponde a esta cuenta.', 'warning')
    else:
        if session.get('user_id') == user_id:
            session['has_email'] = True
            session['email_verified'] = True
        flash('Correo verificado. Ya puedes publicar reseñas.', 'success')

    return redirect(url_for('catalogo'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('catalogo'))


@app.route('/')
def inicio():
    return render_template('index.html')


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    app.run(host='0.0.0.0', port=port, debug=debug)
