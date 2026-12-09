BEGIN;

DO $$
BEGIN
    IF to_regclass('public.users') IS NULL THEN
        RAISE EXCEPTION 'No existe public.users; cancelo para evitar modificar otra base/esquema';
    END IF;
END
$$;

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS email TEXT;

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS verification_sent_at TIMESTAMPTZ;

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower_unique
    ON public.users (LOWER(email))
    WHERE email IS NOT NULL;

COMMIT;