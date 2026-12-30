-- More demo listings, and fuller versions of the first four.

insert into states (id, name) values
    ('20000000-0000-4000-8000-000000000003', 'Cairo'),
    ('20000000-0000-4000-8000-000000000004', 'Alexandria')
on conflict (id) do nothing;

insert into cities (id, name, state_id) values
    ('30000000-0000-4000-8000-000000000005', 'Ikoyi',
     '20000000-0000-4000-8000-000000000001'),
    ('30000000-0000-4000-8000-000000000006', 'Lekki',
     '20000000-0000-4000-8000-000000000001'),
    ('30000000-0000-4000-8000-000000000007', 'Zamalek',
     '20000000-0000-4000-8000-000000000003'),
    ('30000000-0000-4000-8000-000000000008', 'Maadi',
     '20000000-0000-4000-8000-000000000003'),
    ('30000000-0000-4000-8000-000000000009', 'El Gamaleya',
     '20000000-0000-4000-8000-000000000003'),
    ('30000000-0000-4000-8000-000000000010', 'Stanley',
     '20000000-0000-4000-8000-000000000004'),
    ('30000000-0000-4000-8000-000000000011', 'Agami',
     '20000000-0000-4000-8000-000000000004')
on conflict (id) do nothing;

insert into amenities (id, name) values
    ('40000000-0000-4000-8000-000000000004', 'Air conditioning'),
    ('40000000-0000-4000-8000-000000000005', 'Washing machine'),
    ('40000000-0000-4000-8000-000000000006', 'Free parking'),
    ('40000000-0000-4000-8000-000000000007', 'Balcony'),
    ('40000000-0000-4000-8000-000000000008', 'Garden'),
    ('40000000-0000-4000-8000-000000000009', 'Sea view'),
    ('40000000-0000-4000-8000-000000000010', 'Workspace')
on conflict (id) do nothing;

update places set
    name = 'The yellow gable', kind = 'House', art = 'gable',
    cleaning_fee = 20,
    description = 'A whole house on a quiet Yaba street. The kitchen gets the morning sun, and there is a desk upstairs under the gable window.

The market is a ten-minute walk away.',
    amenity_ids = '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000010,40000000-0000-4000-8000-000000000006}'
where id = '50000000-0000-4000-8000-000000000001';

update places set
    name = 'Tiny house on wheels', kind = 'Tiny house', art = 'tiny',
    cleaning_fee = 10,
    description = 'Small on purpose: a bed, a shower room, fast internet and a front step for morning coffee.

It sleeps two people who like each other.',
    amenity_ids = '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000008}'
where id = '50000000-0000-4000-8000-000000000002';

update places set
    name = 'The arcade suite', kind = 'Suite', art = 'arcade',
    cleaning_fee = 35,
    description = 'The corner suite behind the arches, with its own jacuzzi and a small kitchen for late breakfasts.

The arcade keeps it cool through the afternoon.',
    amenity_ids = '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000003,40000000-0000-4000-8000-000000000004}'
where id = '50000000-0000-4000-8000-000000000003';

update places set
    name = 'Third-floor family flat', kind = 'Apartment', art = 'block',
    cleaning_fee = 30,
    description = 'Three bedrooms around one big living room, with a table that seats everyone.

Each bedroom has a balcony over the street.',
    amenity_ids = '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000007,40000000-0000-4000-8000-000000000005,40000000-0000-4000-8000-000000000004}'
where id = '50000000-0000-4000-8000-000000000004';

insert into places
    (id, name, user_id, city_id, kind, art, number_rooms, number_bathrooms,
     max_guest, price_by_night, cleaning_fee, description, amenity_ids) values
    ('50000000-0000-4000-8000-000000000005', 'Room above the bakery', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000007', 'Apartment', 'bakery',
     1, 1, 2, 58, 12,
     'A bright one-bedroom flat two floors above a bakery. You will wake up to the smell of bread, and there is no better alarm.

There is no lift, but it is only two flights.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000004}'),
    ('50000000-0000-4000-8000-000000000006', 'Rooftop room over the city', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000008', 'Rooftop', 'rooftop',
     1, 1, 2, 72, 15,
     'One room and a very large roof, with a long table outside and the whole skyline around it.

Five floors up, with a lift to the fourth.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000008,40000000-0000-4000-8000-000000000010}'),
    ('50000000-0000-4000-8000-000000000007', 'Curved balcony by the sea', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000010', 'Apartment', 'seaside',
     2, 1, 4, 95, 20,
     'Two bedrooms on the corner of the building, with a rounded balcony that faces the water.

The corniche starts across the road.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000007,40000000-0000-4000-8000-000000000009,40000000-0000-4000-8000-000000000005}'),
    ('50000000-0000-4000-8000-000000000008', 'Garden house with a veranda', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000003', 'House', 'veranda',
     4, 3, 8, 210, 45,
     'Four bedrooms and a deep veranda looking onto a garden full of palms. Good for two families travelling together.

There is parking for three cars.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000008,40000000-0000-4000-8000-000000000006,40000000-0000-4000-8000-000000000005,40000000-0000-4000-8000-000000000010}'),
    ('50000000-0000-4000-8000-000000000009', 'Old city courtyard house', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000009', 'House', 'courtyard',
     3, 2, 6, 160, 35,
     'Carved doors, thick stone walls and a planted courtyard that stays cool until evening.

Cars can''t reach the door. The last 200 metres are on foot.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000008,40000000-0000-4000-8000-000000000004}'),
    ('50000000-0000-4000-8000-000000000010', 'Glass loft with a long desk', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000006', 'Loft', 'loft',
     1, 1, 3, 130, 25,
     'A double-height loft with a wall of glass, a mezzanine bed and a desk long enough for two.

The blinds close with one button.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000010,40000000-0000-4000-8000-000000000004,40000000-0000-4000-8000-000000000006}'),
    ('50000000-0000-4000-8000-000000000011', 'Beach cabin with a raised deck', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000011', 'Cabin', 'stilts',
     2, 1, 5, 88, 18,
     'A wooden cabin a short walk from the sand, raised high enough to catch the breeze.

The outdoor shower is for sandy feet.',
     '{40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000009,40000000-0000-4000-8000-000000000007,40000000-0000-4000-8000-000000000006}'),
    ('50000000-0000-4000-8000-000000000012', 'Tall pink townhouse', '10000000-0000-4000-8000-000000000001',
     '30000000-0000-4000-8000-000000000005', 'House', 'townhouse',
     3, 2, 5, 175, 30,
     'Four narrow floors with one room on each, and a reading chair at the very top.

It has a lot of stairs, so it doesn''t suit small children.',
     '{40000000-0000-4000-8000-000000000001,40000000-0000-4000-8000-000000000002,40000000-0000-4000-8000-000000000007,40000000-0000-4000-8000-000000000005,40000000-0000-4000-8000-000000000010}')
on conflict (id) do nothing;
