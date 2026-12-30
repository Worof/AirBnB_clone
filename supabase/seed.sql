-- Demo listings, based on the project's original static pages.
-- Safe to run again: rows that already exist are left alone.

insert into public.airbnb_users (id, first_name, last_name) values
    ('10000000-0000-4000-8000-000000000001', 'Demo', 'Host')
on conflict (id) do nothing;

insert into public.airbnb_states (id, name) values
    ('20000000-0000-4000-8000-000000000001', 'Lagos'),
    ('20000000-0000-4000-8000-000000000002', 'Kampala')
on conflict (id) do nothing;

insert into public.airbnb_cities (id, name, state_id) values
    ('30000000-0000-4000-8000-000000000001', 'Yaba',
     '20000000-0000-4000-8000-000000000001'),
    ('30000000-0000-4000-8000-000000000002', 'Surulere',
     '20000000-0000-4000-8000-000000000001'),
    ('30000000-0000-4000-8000-000000000003', 'Kololo',
     '20000000-0000-4000-8000-000000000002'),
    ('30000000-0000-4000-8000-000000000004', 'Nakasero',
     '20000000-0000-4000-8000-000000000002')
on conflict (id) do nothing;

insert into public.airbnb_amenities (id, name) values
    ('40000000-0000-4000-8000-000000000001', 'Internet'),
    ('40000000-0000-4000-8000-000000000002', 'Kitchen'),
    ('40000000-0000-4000-8000-000000000003', 'Jacuzzi')
on conflict (id) do nothing;

insert into public.airbnb_places
    (id, name, user_id, city_id, description, number_rooms,
     number_bathrooms, max_guest, price_by_night, amenity_ids) values
    ('50000000-0000-4000-8000-000000000001', 'My home',
     '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000001',
     'A one-bedroom home with a full kitchen and a quiet corner to work in.',
     1, 1, 2, 80,
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002}'),
    ('50000000-0000-4000-8000-000000000002', 'Tiny House',
     '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000003',
     'Small on purpose: a bed, a bathroom, fast internet and a front step for morning coffee.',
     1, 1, 2, 65,
     '{40000000-0000-4000-8000-000000000001}'),
    ('50000000-0000-4000-8000-000000000003', 'A suite',
     '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000004',
     'A suite for two with its own jacuzzi and a kitchen for late breakfasts.',
     1, 1, 2, 190,
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000003}'),
    ('50000000-0000-4000-8000-000000000004', 'Family flat',
     '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000002',
     'Three bedrooms around one big living room, with space for everyone at the table.',
     3, 2, 6, 120,
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002}')
on conflict (id) do nothing;
