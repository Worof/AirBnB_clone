-- Payments, messages, mail, shared trips, the map and Arabic.

alter table users
    add column lang text not null default 'en' check (lang in ('en', 'ar')),
    -- Mail about bookings only goes to addresses that were confirmed.
    add column verified_at timestamptz;

alter table bookings
    -- 'none' is for bookings from before payments existed.
    add column payment text not null default 'none'
        check (payment in ('none', 'pending', 'paid', 'refunded')),
    -- An unpaid booking holds the nights until this moment.
    add column hold_until timestamptz,
    add column stripe_session text,
    add column payment_ref text;
create index bookings_hold_idx on bookings (hold_until)
    where payment = 'pending' and status = 'confirmed';

-- A conversation is about one place, between its host and one guest.
create table messages (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    place_id uuid not null references places (id) on delete cascade,
    guest_id uuid not null references users (id) on delete cascade,
    from_host boolean not null,
    -- Written by the automatic host of the sample listings.
    by_ai boolean not null default false,
    text text not null check (length(text) between 1 and 2000),
    read_at timestamptz
);
create index messages_thread_idx
    on messages (place_id, guest_id, created_at);
create index messages_guest_idx on messages (guest_id);

-- Links sent by mail. Like for sessions, only a hash is kept.
create table mail_tokens (
    token_hash bytea primary key,
    user_id uuid not null references users (id) on delete cascade,
    purpose text not null check (purpose in ('verify', 'reset')),
    expires_at timestamptz not null
);
create index mail_tokens_user_idx on mail_tokens (user_id);

-- Whoever has the token can see the plan, without its budget and wishes.
alter table trips add column share_token text unique;

alter table places add column name_ar text, add column description_ar text;
alter table reviews add column text_ar text;

alter table cities
    add column latitude double precision not null default 0
        check (latitude between -90 and 90),
    add column longitude double precision not null default 0
        check (longitude between -180 and 180);
update cities set latitude = 6.5095, longitude = 3.3711
where id = '30000000-0000-4000-8000-000000000001';
update cities set latitude = 6.501, longitude = 3.3581
where id = '30000000-0000-4000-8000-000000000002';
update cities set latitude = 0.331, longitude = 32.596
where id = '30000000-0000-4000-8000-000000000003';
update cities set latitude = 0.3236, longitude = 32.579
where id = '30000000-0000-4000-8000-000000000004';
update cities set latitude = 6.452, longitude = 3.435
where id = '30000000-0000-4000-8000-000000000005';
update cities set latitude = 6.4478, longitude = 3.4723
where id = '30000000-0000-4000-8000-000000000006';
update cities set latitude = 30.0626, longitude = 31.2197
where id = '30000000-0000-4000-8000-000000000007';
update cities set latitude = 29.9602, longitude = 31.2569
where id = '30000000-0000-4000-8000-000000000008';
update cities set latitude = 30.052, longitude = 31.262
where id = '30000000-0000-4000-8000-000000000009';
update cities set latitude = 31.235, longitude = 29.949
where id = '30000000-0000-4000-8000-000000000010';
update cities set latitude = 31.095, longitude = 29.76
where id = '30000000-0000-4000-8000-000000000011';

-- Writes to people who host a sample listing in a demo account.
insert into users (id, first_name, last_name) values
    ('10000000-0000-4000-8000-000000000002', 'Sample', 'Guest')
on conflict (id) do nothing;

update places set name_ar = 'بيت الجملون الأصفر',
    description_ar = 'بيت كامل في شارع هادئ في يابا. تدخل شمس الصباح إلى المطبخ، وفي الطابق العلوي مكتب تحت نافذة السطح المائل.

السوق على بعد عشر دقائق سيرًا.'
where id = '50000000-0000-4000-8000-000000000001';
update places set name_ar = 'بيت صغير على عجلات',
    description_ar = 'صغير عن قصد: سرير وحمّام وإنترنت سريع ودرجة أمام الباب لقهوة الصباح.

يتّسع لشخصين يحبّ أحدهما الآخر.'
where id = '50000000-0000-4000-8000-000000000002';
update places set name_ar = 'جناح الأقواس',
    description_ar = 'جناح في الزاوية خلف الأقواس، فيه جاكوزي خاص ومطبخ صغير لفطور متأخر.

تُبقيه الأقواس باردًا طوال بعد الظهر.'
where id = '50000000-0000-4000-8000-000000000003';
update places set name_ar = 'شقة عائلية في الطابق الثالث',
    description_ar = 'ثلاث غرف نوم حول غرفة معيشة كبيرة، وطاولة تتّسع للجميع.

لكل غرفة نوم شرفة تطل على الشارع.'
where id = '50000000-0000-4000-8000-000000000004';
update places set name_ar = 'غرفة فوق المخبز',
    description_ar = 'شقة مضيئة بغرفة نوم واحدة على بعد طابقين فوق مخبز. ستستيقظ على رائحة الخبز، ولا منبّه أفضل منها.

لا يوجد مصعد، لكنهما طابقان فقط.'
where id = '50000000-0000-4000-8000-000000000005';
update places set name_ar = 'غرفة على السطح فوق المدينة',
    description_ar = 'غرفة واحدة وسطح واسع جدًا، وطاولة طويلة في الخارج يحيط بها أفق المدينة كله.

في الطابق الخامس، والمصعد يصل إلى الرابع.'
where id = '50000000-0000-4000-8000-000000000006';
update places set name_ar = 'شرفة مستديرة على البحر',
    description_ar = 'غرفتا نوم في زاوية المبنى، وشرفة مستديرة تواجه البحر.

يبدأ الكورنيش من الجهة المقابلة للشارع.'
where id = '50000000-0000-4000-8000-000000000007';
update places set name_ar = 'بيت بحديقة وشرفة أرضية',
    description_ar = 'أربع غرف نوم وشرفة أرضية عميقة تطل على حديقة مليئة بالنخيل. مناسب لعائلتين تسافران معًا.

يوجد موقف لثلاث سيارات.'
where id = '50000000-0000-4000-8000-000000000008';
update places set name_ar = 'بيت بفناء في المدينة القديمة',
    description_ar = 'أبواب منقوشة وجدران حجرية سميكة وفناء مزروع يبقى باردًا حتى المساء.

لا تصل السيارات إلى الباب، وآخر 200 متر سيرًا على الأقدام.'
where id = '50000000-0000-4000-8000-000000000009';
update places set name_ar = 'لوفت زجاجي بمكتب طويل',
    description_ar = 'لوفت بارتفاع طابقين وجدار من الزجاج وسرير في الطابق المعلّق ومكتب يكفي شخصين.

تُغلق الستائر بزر واحد.'
where id = '50000000-0000-4000-8000-000000000010';
update places set name_ar = 'كوخ شاطئي بشرفة مرتفعة',
    description_ar = 'كوخ خشبي على بعد خطوات من الرمل، مرتفع بما يكفي ليصله النسيم.

الدش الخارجي مخصص للأقدام المليئة بالرمل.'
where id = '50000000-0000-4000-8000-000000000011';
update places set name_ar = 'بيت وردي طويل',
    description_ar = 'أربعة طوابق ضيقة في كل منها غرفة واحدة، وكرسي للقراءة في الأعلى تمامًا.

فيه درج كثير، لذلك لا يناسب الأطفال الصغار.'
where id = '50000000-0000-4000-8000-000000000012';

update reviews set text_ar = 'سهّل المكتب في الطابق العلوي العمل لبضعة أيام، والشارع هادئ ليلًا.'
where is_sample and text = 'The upstairs desk made it easy to work for a few days, and the street is quiet at night.';
update reviews set text_ar = 'ضوء جميل في المطبخ. الدرج شديد الانحدار، فخفّف أمتعتك.'
where is_sample and text = 'Lovely light in the kitchen. The stairs are steep, so pack light.';
update reviews set text_ar = 'لكل شيء مكانه، والمساحة أكبر مما تتوقع.'
where is_sample and text = 'Everything has its place and there is more room than you would think.';
update reviews set text_ar = 'القهوة على الدرجة الأمامية كانت أجمل ما في الإقامة. على طوال القامة أن ينحنوا قليلًا.'
where is_sample and text = 'Coffee on the front step was the best part. Tall guests will need to duck.';
update reviews set text_ar = 'يبقى الفناء باردًا طوال اليوم، ويمكنك تناول الفطور متأخرًا كما تشاء.'
where is_sample and text = 'The courtyard stays cool all day and breakfast can be as late as you like.';
update reviews set text_ar = 'مكان هادئ تعود إليه في المساء.'
where is_sample and text = 'A calm place to come back to in the evening.';
update reviews set text_ar = 'قضينا عطلة نهاية الأسبوع كلها حول الطاولة الكبيرة.'
where is_sample and text = 'The big table was where we spent the whole weekend.';
update reviews set text_ar = 'مساحة واسعة لستة أشخاص. الشرفات رائعة في الصباح.'
where is_sample and text = 'Plenty of space for six. The balconies are good for the morning.';
update reviews set text_ar = 'تستيقظ فعلًا على رائحة الخبز.'
where is_sample and text = 'You really do wake up to the smell of bread.';
update reviews set text_ar = 'طابقان من الدرج، لكن المكان يستحق. يزدحم الشارع نحو الثامنة.'
where is_sample and text = 'Two flights of stairs, but worth it. The street gets busy around eight.';
update reviews set text_ar = 'السطح وقت الغروب سبب كافٍ للإقامة هنا.'
where is_sample and text = 'The roof at sunset is the reason to stay here.';
update reviews set text_ar = 'الغرفة بسيطة والمنظر يتكفّل بالباقي.'
where is_sample and text = 'The room is simple and the view does the rest.';
update reviews set text_ar = 'تناولنا كل وجباتنا في الشرفة.'
where is_sample and text = 'We ate every meal on the balcony.';
update reviews set text_ar = 'تسمع صوت البحر، وبعض السيارات أيضًا. أحضر سدادات أذن إن كان نومك خفيفًا.'
where is_sample and text = 'You can hear the sea, and some traffic too. Bring earplugs if you sleep lightly.';
update reviews set text_ar = 'اتّسع البيت لعائلتين بسهولة، ولم يغادر الأطفال الحديقة.'
where is_sample and text = 'Two families fitted easily and the children never left the garden.';
update reviews set text_ar = 'بيت حقيقي بمطبخ حقيقي.'
where is_sample and text = 'A proper house with a proper kitchen.';
update reviews set text_ar = 'الدخول من الشارع يشبه الانتقال إلى مدينة أخرى.'
where is_sample and text = 'Walking in from the street feels like changing cities.';
update reviews set text_ar = 'المسافة الأخيرة سيرًا، فأحضر حقيبة تستطيع حملها.'
where is_sample and text = 'The last stretch is on foot, so bring a bag you can carry.';
update reviews set text_ar = 'مكتب رائع وضوء رائع. أغلق الستائر إن أردت النوم أكثر.'
where is_sample and text = 'Great desk, great light. Close the blinds if you want to sleep in.';
update reviews set text_ar = 'جئت لأعمل يومين فبقيت أربعة.'
where is_sample and text = 'I came to work for two days and stayed four.';
update reviews set text_ar = 'بسيط، مليء بالرمل، وقريب من الماء.'
where is_sample and text = 'Simple, sandy and close to the water.';
update reviews set text_ar = 'يصعب ترك الشرفة في المساء.'
where is_sample and text = 'The deck in the evening is hard to leave.';
update reviews set text_ar = 'كرسي القراءة في الطابق العلوي رائع كما يبدو.'
where is_sample and text = 'The reading chair on the top floor is as good as it sounds.';
update reviews set text_ar = 'بيت جميل، لكن الدرج كان متعبًا مع الحقائب.'
where is_sample and text = 'Beautiful house, but the stairs were a lot with luggage.';
