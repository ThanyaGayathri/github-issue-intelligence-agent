
BEGIN;

-- Create a dedicated role for the AI agent.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'capstone_reader'
    ) THEN
        CREATE ROLE capstone_reader LOGIN;
    END IF;
END
$$;

ALTER ROLE capstone_reader
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

GRANT CONNECT
ON DATABASE github_capstone_db
TO capstone_reader;

-- Remove direct access to ingestion schemas.
REVOKE ALL ON SCHEMA raw
FROM capstone_reader;

REVOKE ALL ON SCHEMA control
FROM capstone_reader;

-- Allow access to the clean schema.
REVOKE ALL ON SCHEMA clean
FROM capstone_reader;

GRANT USAGE ON SCHEMA clean
TO capstone_reader;

-- Remove any previous direct table privileges.
REVOKE ALL ON ALL TABLES IN SCHEMA clean
FROM capstone_reader;

-- Grant access only to approved views.
GRANT SELECT ON
    clean.issue,
    clean.daily_issue_kpis,
    clean.weekly_issue_kpis,
    clean.issue_kpi_summary
TO capstone_reader;

-- Additional protection.
ALTER ROLE capstone_reader
SET default_transaction_read_only = on;

ALTER ROLE capstone_reader
SET statement_timeout = '10s';

ALTER ROLE capstone_reader
SET search_path = pg_catalog, clean;

ALTER ROLE capstone_reader
SET timezone = 'UTC';

COMMIT;
