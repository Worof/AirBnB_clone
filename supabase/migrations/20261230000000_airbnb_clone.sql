-- Tables for the AirBnB clone. Every name starts with airbnb_, so they can
-- share a project with other apps.
--
-- Access: the website's public key can only read, and never sees emails or
-- passwords. Changes need the project's secret key, which the console uses.

create table public.airbnb_users (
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

create table public.airbnb_states (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    extra jsonb not null default '{}'
);

create table public.airbnb_cities (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    state_id uuid references public.airbnb_states (id),
    extra jsonb not null default '{}'
);

create table public.airbnb_amenities (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    extra jsonb not null default '{}'
);

create table public.airbnb_places (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    name text not null default '',
    user_id uuid references public.airbnb_users (id),
    city_id uuid references public.airbnb_cities (id),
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

create table public.airbnb_reviews (
    id uuid primary key,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    text text not null default '',
    user_id uuid references public.airbnb_users (id),
    place_id uuid references public.airbnb_places (id) on delete cascade,
    extra jsonb not null default '{}'
);

create index airbnb_cities_state_id_idx on public.airbnb_cities (state_id);
create index airbnb_places_user_id_idx on public.airbnb_places (user_id);
create index airbnb_places_city_id_idx on public.airbnb_places (city_id);
create index airbnb_reviews_user_id_idx on public.airbnb_reviews (user_id);
create index airbnb_reviews_place_id_idx on public.airbnb_reviews (place_id);

-- Supabase may grant everything to the public roles by default. Start from
-- nothing, then allow reading only.
revoke all on public.airbnb_users, public.airbnb_states,
    public.airbnb_cities, public.airbnb_amenities, public.airbnb_places,
    public.airbnb_reviews from anon, authenticated;

grant select on public.airbnb_states, public.airbnb_cities,
    public.airbnb_amenities, public.airbnb_places, public.airbnb_reviews
    to anon, authenticated;
grant select (id, created_at, updated_at, first_name, last_name)
    on public.airbnb_users to anon, authenticated;
grant select, insert, update, delete on public.airbnb_users,
    public.airbnb_states, public.airbnb_cities, public.airbnb_amenities,
    public.airbnb_places, public.airbnb_reviews to service_role;

alter table public.airbnb_users enable row level security;
alter table public.airbnb_states enable row level security;
alter table public.airbnb_cities enable row level security;
alter table public.airbnb_amenities enable row level security;
alter table public.airbnb_places enable row level security;
alter table public.airbnb_reviews enable row level security;

create policy "Anyone can read" on public.airbnb_users
    for select to anon, authenticated using (true);
create policy "Anyone can read" on public.airbnb_states
    for select to anon, authenticated using (true);
create policy "Anyone can read" on public.airbnb_cities
    for select to anon, authenticated using (true);
create policy "Anyone can read" on public.airbnb_amenities
    for select to anon, authenticated using (true);
create policy "Anyone can read" on public.airbnb_places
    for select to anon, authenticated using (true);
create policy "Anyone can read" on public.airbnb_reviews
    for select to anon, authenticated using (true);
