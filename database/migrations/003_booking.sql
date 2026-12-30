-- Accounts, bookings, photos, favourites and moderation.

create extension if not exists btree_gist;

alter table users
    add column role text not null default 'member'
        check (role in ('member', 'admin')),
    -- Set for demo accounts, which are deleted after this moment.
    add column expires_at timestamptz;
create unique index users_email_key on users (lower(email)) where email <> '';
create index users_expires_at_idx on users (expires_at)
    where expires_at is not null;

alter table places
    add column kind text not null default 'Apartment',
    add column cleaning_fee integer not null default 0
        check (cleaning_fee >= 0),
    add column status text not null default 'published'
        check (status in ('pending', 'published', 'paused', 'rejected')),
    -- The name of a drawing in public/art, for the demo listings.
    add column art text;
create index places_status_idx on places (status);

create table bookings (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    place_id uuid not null references places (id) on delete cascade,
    user_id uuid not null references users (id) on delete cascade,
    check_in date not null,
    check_out date not null,
    guests integer not null check (guests > 0),
    -- Copied from the place, so a later price change doesn't touch them.
    price_by_night integer not null check (price_by_night >= 0),
    cleaning_fee integer not null check (cleaning_fee >= 0),
    status text not null default 'confirmed'
        check (status in ('confirmed', 'cancelled')),
    check (check_out > check_in),
    -- The database itself refuses two bookings for the same night.
    constraint bookings_no_overlap exclude using gist (
        place_id with =, daterange(check_in, check_out) with &&
    ) where (status = 'confirmed')
);
create index bookings_user_id_idx on bookings (user_id, check_in);

alter table reviews
    add column rating smallint check (rating between 1 and 5),
    -- Written for the demo, and always labelled that way on the site.
    add column is_sample boolean not null default false,
    add column booking_id uuid unique references bookings (id)
        on delete set null;

create table favourites (
    user_id uuid not null references users (id) on delete cascade,
    place_id uuid not null references places (id) on delete cascade,
    created_at timestamptz not null default now(),
    primary key (user_id, place_id)
);
create index favourites_place_id_idx on favourites (place_id);

create table photos (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    place_id uuid not null references places (id) on delete cascade,
    -- Either an uploaded picture, or the address of a stock photo.
    data bytea,
    url text,
    alt text not null default '',
    credit text,
    credit_url text,
    check (num_nonnulls(data, url) = 1)
);
create index photos_place_id_idx on photos (place_id, created_at);

-- Only a hash of each session's token is kept, so a copy of this table
-- can't be used to sign in.
create table sessions (
    token_hash bytea primary key,
    user_id uuid not null references users (id) on delete cascade,
    created_at timestamptz not null default now(),
    expires_at timestamptz not null
);
create index sessions_user_id_idx on sessions (user_id);

create table rate_limits (
    bucket text not null,
    window_start timestamptz not null,
    hits integer not null default 1,
    primary key (bucket, window_start)
);

-- Plans made by the trip planner.
create table trips (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    user_id uuid not null references users (id) on delete cascade,
    title text not null,
    plan jsonb not null
);
create index trips_user_id_idx on trips (user_id, created_at);
