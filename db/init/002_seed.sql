-- Dev seed: a local user + the fixed workspace the frontend/agent use in
-- single-user MVP mode (NEXT_PUBLIC_WORKSPACE_ID).
INSERT INTO users (id, email, password_hash, name)
VALUES (
    '00000000-0000-0000-0000-000000000000',
    'dev@localmind.local',
    '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iKTVEFDa', -- "password"
    'Dev User'
) ON CONFLICT DO NOTHING;

INSERT INTO workspaces (id, user_id, name)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    '00000000-0000-0000-0000-000000000000',
    'default'
) ON CONFLICT DO NOTHING;
