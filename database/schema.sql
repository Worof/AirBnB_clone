-- The tables. Safe to run again: whatever exists is left alone.

create table if not exists users (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    email text not null default '',
    password text not null default ''
        check (password = '' or password like 'scrypt$%'),
    first_name text not null default '',
    last_name text not null default '',
    extra jsonb not null default '{}'
);

create table if not exists states (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    extra jsonb not null default '{}'
);

create table if not exists cities (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    state_id uuid references states (id),
    extra jsonb not null default '{}'
);

create table if not exists amenities (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    extra jsonb not null default '{}'
);

create table if not exists places (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    user_id uuid references users (id),
    city_id uuid references cities (id),
    description text not null default '',
    number_rooms integer not null default 0 check (number_rooms >= 0),
    number_bathrooms integer not null default 0 check (number_bathrooms >= 0),
    max_guest integer not null default 0 check (max_guest >= 0),
    price_by_night integer not null default 0 check (price_by_night >= 0),
    latitude double precision not null default 0
        check (latitude between -90 and 90),
    longitude double precision not null default 0
        check (longitude between -180 and 180),
    amenity_ids uuid[] not null default '{}',
    extra jsonb not null default '{}'
);

create table if not exists reviews (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    text text not null default '',
    user_id uuid references users (id),
    place_id uuid references places (id) on delete cascade,
    extra jsonb not null default '{}'
);

create index if not exists cities_state_id_idx on cities (state_id);
create index if not exists places_user_id_idx on places (user_id);
create index if not exists places_city_id_idx on places (city_id);
create index if not exists reviews_user_id_idx on reviews (user_id);
create index if not exists reviews_place_id_idx on reviews (place_id);
