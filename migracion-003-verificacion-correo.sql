-- Migración 003: correo y verificación de usuarios de MyMediaVault.
-- Aplicar solo después de confirmar que Query Tool está conectado a la
-- base LOCAL de clase (puerto 5432). No borra ni modifica reseñas existentes.

BEGIN;

DO $$
BEGIN
    IF to_regclass('public.users') IS NULL THEN
        RAISE EXCEPTION 'No existe public.users; cancelo para evitar modificar otra base/esquema';
    END IF;
END
$$;

-- Se dejan NULL los correos de cuentas antiguas para conservarlas.
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS email TEXT;

-- Las cuentas actuales quedan sin verificar hasta que añadan/verifiquen un correo.
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT FALSE;

-- Ayuda a limitar reenvíos repetidos del enlace.
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS verification_sent_at TIMESTAMPTZ;

-- Permite varios NULL para las cuentas antiguas, pero evita correos duplicados
-- aunque alguien intente registrarlo con distinta combinación de mayúsculas.
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower_unique
    ON public.users (LOWER(email))
    WHERE email IS NOT NULL;

COMMIT;
