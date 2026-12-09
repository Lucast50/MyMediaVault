# Cambio: verificación de correo para reseñas

Este paquete es un **parche para integrar** en la copia local de clase de MyMediaVault. No incluye CSS ni cambia el estilo visual.

## Archivos incluidos

- `app.py`: registro con correo, enlaces firmados de 24 horas, reenvío con espera de 60 segundos, edición de correo para cuentas antiguas y bloqueo de reseñas sin correo verificado.
- `templates/base.html`, `register.html`, `login.html`, `media_detail.html`: vistas actualizadas.
- `templates/account_email.html`: formulario nuevo para que una cuenta existente añada/cambie su correo.
- `migracion-003-verificacion-correo.sql`: migración aditiva; no borra usuarios ni reseñas.

## Orden seguro de aplicación

1. Haz una copia local de `app.py` y de las plantillas actuales.
2. En pgAdmin confirma que Query Tool está conectado a la **base local de clase**, puerto 5432, con `SELECT current_database();`. No uses Neon ni Render para este paso.
3. Ejecuta `migracion-003-verificacion-correo.sql` **una sola vez** en esa base. La migración usa `IF NOT EXISTS`, conserva las cuentas existentes con `email = NULL` y deja `email_verified = FALSE`.
4. Sustituye los archivos correspondientes y copia el nuevo `templates/account_email.html` a la carpeta `templates` del proyecto.
5. Reinicia Flask y prueba. Si sale un error, detente y conserva la copia; no ejecutes `schema.sql`, seeds ni migraciones antiguas.

## Prueba local sin proveedor de correo

En Git Bash, desde la carpeta del proyecto:

```bash
FLASK_DEBUG=1 MV_EMAIL_DEV_MODE=1 python app.py
```

Este modo **no envía un correo real**: imprime el enlace temporal en la terminal de Flask. Registra una cuenta, abre ese enlace en el navegador y comprueba que después se habilita la reseña. No compartas capturas de la terminal si muestran el enlace/token.

## Envío real con Brevo

El código usa SMTP y no guarda credenciales en el repositorio. Para envío real hay que configurar en el entorno local (y más adelante, por separado, en Render) estas variables:

- `MV_SMTP_HOST` — normalmente `smtp-relay.brevo.com`
- `MV_SMTP_PORT` — `587`
- `MV_SMTP_USERNAME` — usuario SMTP de Brevo
- `MV_SMTP_PASSWORD` — clave SMTP de Brevo
- `MV_MAIL_FROM` — remitente autorizado en Brevo
- `MV_SECRET_KEY` — clave estable para firmar sesiones y enlaces
- `MV_PUBLIC_BASE_URL` — opcional en local; para despliegue será la URL pública de la aplicación

No escribas esos valores en `app.py`, SQL, capturas ni commits. `MV_EMAIL_DEV_MODE` debe estar desactivado para enviar correo real.

## Comportamiento esperado

- Las cuentas nuevas se crean con `email_verified = FALSE`; se envía un enlace y pueden iniciar sesión/navegar, pero no publicar reseñas hasta verificarlo.
- Los usuarios antiguos se conservan. Pueden iniciar sesión y añadir correo desde `/account/email`; se pide su contraseña actual para confirmar ese cambio.
- El servidor comprueba `email_verified` directamente en PostgreSQL al recibir el POST de reseña; ocultar el formulario no es la única protección.
- Si el correo SMTP no está configurado, la cuenta queda pendiente, no se marca verificada. En modo local de prueba el enlace sale por la terminal.

`itsdangerous` viene con Flask; no hace falta instalar una biblioteca nueva para firmar los enlaces.
