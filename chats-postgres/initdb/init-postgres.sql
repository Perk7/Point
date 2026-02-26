-- Create chats table
CREATE TABLE IF NOT EXISTS chats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255),
    description TEXT,
    avatar VARCHAR(2048),
    admin VARCHAR(255),
    members TEXT[] NOT NULL,
    created_at BIGINT NOT NULL,
    updated_at BIGINT NOT NULL,
    last_updated_message_id UUID,
    CONSTRAINT members_not_empty CHECK (array_length(members, 1) > 0)
);

-- Create messages table
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    sender VARCHAR(255) NOT NULL,
    content TEXT,
    time BIGINT NOT NULL,
    read_by TEXT[] DEFAULT '{}',
    created_at BIGINT NOT NULL,
    updated_at BIGINT NOT NULL,
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

-- Create unread_counts table to store per-user unread message counts per chat
CREATE TABLE IF NOT EXISTS unread_counts (
    chat_id UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    user_email VARCHAR(255) NOT NULL,
    count INT NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, user_email)
);

-- Create chat_planka_links table for strict chat<->planka synchronization
CREATE TABLE IF NOT EXISTS chat_planka_links (
    chat_id UUID PRIMARY KEY REFERENCES chats(id) ON DELETE CASCADE,
    planka_project_id TEXT NOT NULL,
    planka_board_id TEXT NOT NULL,
    last_admin_email VARCHAR(255),
    synced_at BIGINT NOT NULL
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id);
CREATE INDEX IF NOT EXISTS idx_messages_time ON messages(time DESC);
CREATE INDEX IF NOT EXISTS idx_messages_chat_time ON messages(chat_id, time DESC);
CREATE INDEX IF NOT EXISTS idx_chats_members ON chats USING GIN(members);
CREATE INDEX IF NOT EXISTS idx_unread_counts_user ON unread_counts(user_email);
CREATE INDEX IF NOT EXISTS idx_chat_planka_links_project_id ON chat_planka_links(planka_project_id);
CREATE INDEX IF NOT EXISTS idx_chat_planka_links_board_id ON chat_planka_links(planka_board_id);

-- Create LISTEN/NOTIFY trigger for chats
CREATE OR REPLACE FUNCTION notify_chats_changes()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('chats_changes', json_build_object(
        'op', TG_OP,
        'id', COALESCE(NEW.id, OLD.id),
        'chat', row_to_json(COALESCE(NEW, OLD))
    )::text);
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER chats_notify_trigger
AFTER INSERT OR UPDATE OR DELETE ON chats
FOR EACH ROW EXECUTE FUNCTION notify_chats_changes();

-- Create LISTEN/NOTIFY trigger for messages
CREATE OR REPLACE FUNCTION notify_messages_changes()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('messages_changes', json_build_object(
        'op', TG_OP,
        'id', COALESCE(NEW.id, OLD.id),
        'chat_id', COALESCE(NEW.chat_id, OLD.chat_id),
        'message', row_to_json(COALESCE(NEW, OLD))
    )::text);
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER messages_notify_trigger
AFTER INSERT OR UPDATE OR DELETE ON messages
FOR EACH ROW EXECUTE FUNCTION notify_messages_changes();
