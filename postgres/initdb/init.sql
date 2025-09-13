CREATE TYPE pair AS (
    email VARCHAR(100),
    nick VARCHAR(20)
);

CREATE TYPE task_status AS ENUM ('ToDo', 'In progress', 'Done', 'Backlog');

CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    descr TEXT,
    executors TEXT[],
    deadline TIMESTAMP,
    progress FLOAT,
    status task_status NOT NULL,
    chat_id VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    username VARCHAR(20) NOT NULL UNIQUE,
    avatar VARCHAR(255),
    tokens TEXT[] NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    friends pair[] DEFAULT ARRAY[]::pair[],
    UNIQUE (email, username)
);

CREATE OR REPLACE FUNCTION notify_task_change() RETURNS trigger AS $$
DECLARE
    payload JSON;
BEGIN
    IF TG_OP = 'DELETE' THEN
        payload = json_build_object(
            'operation', TG_OP,
            'data', json_build_object(
                'id', OLD.id,
                'chat_id', OLD.chat_id,
                'executors', OLD.executors
            )
        );
    ELSE
        payload = json_build_object(
            'operation', TG_OP,
            'data', row_to_json(NEW)
        );
    END IF;
    -- Notify listeners about task changes; payload is a JSON object with 'operation' (INSERT, UPDATE, DELETE) and 'data' (task row or relevant fields for DELETE)
    PERFORM pg_notify('task_changes', payload::text);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER task_change_trigger
AFTER INSERT OR UPDATE OR DELETE ON tasks
FOR EACH ROW EXECUTE FUNCTION notify_task_change();