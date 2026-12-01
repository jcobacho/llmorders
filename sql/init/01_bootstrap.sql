DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'orders_writer') THEN
        CREATE ROLE orders_writer LOGIN PASSWORD 'orders_writer';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'orders_reader') THEN
        CREATE ROLE orders_reader LOGIN PASSWORD 'orders_reader';
    END IF;
END
$$;

REVOKE ALL ON SCHEMA public FROM PUBLIC;

CREATE SCHEMA IF NOT EXISTS analytics;

DO $$
DECLARE
    db_name text := current_database();
BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO orders_writer', db_name);
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO orders_reader', db_name);
END
$$;

GRANT USAGE ON SCHEMA analytics TO orders_writer;
GRANT USAGE ON SCHEMA analytics TO orders_reader;

GRANT CREATE ON SCHEMA analytics TO orders_writer;

ALTER DEFAULT PRIVILEGES FOR ROLE orders_writer IN SCHEMA analytics
GRANT SELECT ON TABLES TO orders_reader;
