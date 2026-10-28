-- Read-only catalog/UTC verification. No password or connection string is required here.
-- One result preserves every check in clients that return only the last statement.
SELECT jsonb_build_object(
  'database', jsonb_build_object(
    'name', current_database(),
    'session_timezone', current_setting('TimeZone'),
    'bytes', pg_database_size(current_database()),
    'max_connections', current_setting('max_connections')
  ),
  'role', (
    SELECT to_jsonb(r)
    FROM (
      SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
             rolreplication, rolbypassrls, rolinherit, rolconfig
      FROM pg_roles WHERE rolname = 'ignition_writer'
    ) AS r
  ),
  'privileges', jsonb_build_object(
    'can_connect', has_database_privilege('ignition_writer', current_database(), 'CONNECT'),
    'schema_usage', has_schema_privilege('ignition_writer', 'ac12', 'USAGE'),
    'schema_create', has_schema_privilege('ignition_writer', 'ac12', 'CREATE'),
    'public_create', has_schema_privilege('ignition_writer', 'public', 'CREATE'),
    'can_assume_postgres', pg_has_role('ignition_writer', 'postgres', 'SET'),
    'temporary_setup_grant_remains', pg_has_role('postgres', 'ignition_writer', 'SET'),
    'anonymous_schema_usage', has_schema_privilege('anon', 'ac12', 'USAGE'),
    'authenticated_schema_usage', has_schema_privilege('authenticated', 'ac12', 'USAGE')
  ),
  'schema', (
    SELECT jsonb_build_object('name', nspname, 'owner', pg_get_userbyid(nspowner), 'acl', nspacl)
    FROM pg_namespace WHERE nspname = 'ac12'
  ),
  'columns', (
    SELECT coalesce(jsonb_agg(to_jsonb(c) ORDER BY c.table_name, c.ordinal_position), '[]'::jsonb)
    FROM (
      SELECT table_name, ordinal_position, column_name, data_type, udt_name
      FROM information_schema.columns WHERE table_schema = 'ac12'
    ) AS c
  ),
  'time_check', jsonb_build_object(
    'known_utc_instant', timestamptz '2026-10-28T00:00:00Z',
    'india_display', timestamptz '2026-10-28T00:00:00Z' AT TIME ZONE 'Asia/Calcutta'
  )
) AS verification;
