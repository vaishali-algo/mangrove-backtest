
/*
 * table: organization
 * purpose: represents a tenant organization, either retail or ria, serving as the root for multi-tenant data isolation.
 * interactions: links to user_tb, membership, api_key, portfolio, account, strategy, order_tb, ledger, marketplace_subscription.
 * constraints: primary key (id), not null on name and ria_flag, default false for ria_flag.
 * foreign keys: none.
 * triggers: set_timestamp updates updated_at on modification.
 */
create table if not exists organization (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    ria_flag boolean not null default false,
    info jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

/*
 * table: user_tb
 * purpose: stores user accounts with authentication details and organizational affiliation.
 * interactions: links to membership, api_key, portfolio, account, chats, order_tb, ledger, position, marketplace_subscription.
 * constraints: primary key (id), not null and unique on email, nullable org_id.
 * foreign keys: org_id references organization(id) on delete set null.
 * triggers: set_timestamp updates updated_at on modification.
 */
create table if not exists user_tb (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    email text not null unique,
    org_id uuid references organization(id) on delete set null,
    idp_id text,
    kyc_status text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    deleted_at timestamptz
);


/*
 * table: strategy
 * purpose: stores user-defined trading strategies with ownership, visibility, and execution metadata.
 * interactions: links to organization, user_tb, marketplace_product, chats.
 * constraints: primary key (id), not null on org_id, user_id, name, visibility.
 * foreign keys: org_id references organization(id) on delete cascade, user_id references user_tb(id) on delete cascade.
 * triggers: set_timestamp updates updated_at on modification.
 */
create table if not exists strategy (
    id uuid primary key default gen_random_uuid(),
    org_id uuid not null references organization(id) on delete cascade,
    user_id uuid not null references user_tb(id) on delete cascade,
    name text not null,
    asset text not null,
    rules jsonb not null,
    metadata jsonb,
    visibility text not null default 'private',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    deleted_at timestamptz
);


/*
 * table: chats
 * purpose: tracks all ai conversation sessions with optional s3 archive reference.
 * interactions: links to organization, user_tb, strategy.
 * constraints: primary key (id), not null on org_id, user_id, provider, session_id, thread_id, check constraint on s3_key consistency.
 * foreign keys: org_id references organization(id) on delete cascade, user_id references user_tb(id) on delete cascade, strategy_id references strategy(id) on delete set null.
 * triggers: set_timestamp updates updated_at on modification.
 */
create table if not exists chats (
    id uuid primary key default gen_random_uuid(),
    org_id uuid not null references organization(id) on delete cascade,
    user_id uuid not null references user_tb(id) on delete cascade,
    strategy_id uuid references strategy(id) on delete set null,
    provider text not null,
    session_id uuid not null,
    thread_id text not null,
    title text,
    s3_key text,
    file_size_bytes bigint check (file_size_bytes > 0),
    checksum text,
    working_context jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
   );


/*
 * table: signals
 * purpose: stores reusable trading signals (rules) in a signal bank for AI Copilot and strategy execution.
 * interactions: referenced by strategy rules.
 * constraints: primary key (id), unique constraint on name, not null on id, name, code.
 * foreign keys: none.
 * triggers: none (created_at is immutable).
 */
create table if not exists signals (
    id uuid primary key default gen_random_uuid(),
    name text not null unique,
    code text not null,
    params jsonb default '{}',
    description text,
    usage_count int not null default 0,
    created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- Seed default organization and user for AI Copilot (ids must match env vars)
-- ---------------------------------------------------------------------------
INSERT INTO organization (id, name, ria_flag)
VALUES ('00000000-0000-0000-0000-000000000001', 'Mangrove Default Org', false)
ON CONFLICT (id) DO UPDATE
SET name = EXCLUDED.name,
    ria_flag = EXCLUDED.ria_flag,
    updated_at = now();

INSERT INTO user_tb (id, name, email, org_id)
VALUES (
    '00000000-0000-0000-0000-000000000002',
    'Mangrove Copilot User',
    'copilot@mangrove.local',
    '00000000-0000-0000-0000-000000000001'
)
ON CONFLICT (id) DO UPDATE
SET name = EXCLUDED.name,
    email = EXCLUDED.email,
    org_id = EXCLUDED.org_id,
    updated_at = now();

