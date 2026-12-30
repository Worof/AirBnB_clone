"""The Arabic texts of the site. The keys are the English ones."""

MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")

# For one, two, 3 to 10, and more.
COUNTS = {
    "guest": ("ضيف واحد", "ضيفان", "ضيوف", "ضيفًا"),
    "night": ("ليلة واحدة", "ليلتان", "ليالٍ", "ليلة"),
    "place": ("مكان واحد", "مكانان", "أماكن", "مكانًا"),
    "bedroom": ("غرفة نوم واحدة", "غرفتا نوم", "غرف نوم", "غرفة نوم"),
    "bathroom": ("حمّام واحد", "حمّامان", "حمّامات", "حمّامًا"),
    "booking": ("حجز واحد", "حجزان", "حجوزات", "حجزًا"),
    "member": ("عضو واحد", "عضوان", "أعضاء", "عضوًا"),
    "guest review": (
        "تقييم واحد من ضيف", "تقييمان من ضيفين",
        "تقييمات من ضيوف", "تقييمًا من ضيوف"),
}

# What the script in the page needs.
IN_BROWSER = (
    "${} a night, now ${}",
    "Cleaning",
    "Comparing with places nearby",
    "Copied",
    "Hide the map",
    "Make my plan",
    "Nights: {}",
    "No answer came back. Try again.",
    "One moment",
    "Open a demo account below first.",
    "Replace what you wrote with a draft?",
    "Right, in {} seconds",
    "Save",
    "Saved",
    "Show the map",
    "Some of these nights are taken.",
    "That didn't reach the site. Check your connection and try again.",
    "That didn't work. Try again.",
    "The agents are working",
    "The assistant can't be reached. Check your connection and try again.",
    "The connection dropped. Try again.",
    "The host is typing",
    "The planner can't be reached. Try again.",
    "Thinking",
    "Total",
    "Use ${}",
    "Writing",
    "{} of {} right",
    "{} of {}: {}",
    "{}, ${} a night",
)

TEXTS = {
    "Find a short stay, book it with pretend money, and let AI agents plan "
    "the days.":
        "ابحث عن إقامة قصيرة، واحجزها بمال وهمي، ودع وكلاء الذكاء الاصطناعي "
        "يخططون أيامك.",
    "What you can do here": "ماذا يمكنك أن تفعل هنا",
    "Say it, and the assistant prepares it": "قلها، والمساعد يجهّزها",
    "Ask in English or Arabic. The assistant searches the stays, checks "
    "dates and prices, looks up the weather, and prepares the booking. You "
    "press Confirm.":
        "اسأل بالعربية أو الإنجليزية. يبحث المساعد في الأماكن، ويراجع "
        "المواعيد والأسعار، ويتحقّق من الطقس، ويجهّز الحجز. وأنت تضغط على "
        "زر التأكيد.",
    "An example of a chat": "مثال على محادثة",
    "Book the {} for two": "احجز {} لشخصين",
    "Search on a map": "ابحث على الخريطة",
    "Filter by date, price and area, and see every stay with its price.":
        "حدّد التاريخ والسعر والمنطقة، وشاهد كل مكان مع سعره.",
    "Browse the stays": "تصفّح الأماكن",
    "Book and pay, for pretend": "احجز وادفع بمال وهمي",
    "Try a card that works or one that gets declined. Cancel and the money "
    "comes back.":
        "جرّب بطاقة تعمل أو بطاقة تُرفض. وإذا ألغيت الحجز عاد إليك المبلغ.",
    "Pick a place to book": "اختر مكانًا لتحجزه",
    "Plan and share a trip": "خطّط لرحلة وشاركها",
    "Get a schedule from five agents, change it with a sentence, and send "
    "friends a link.":
        "احصل على برنامج من خمسة وكلاء، وغيّره بجملة، وأرسل رابطه إلى "
        "أصدقائك.",
    "Be a host": "كن مضيفًا",
    "Add a place, see what it earns, and let an agent suggest a price.":
        "أضف مكانًا، وتابع دخله، ودع وكيلًا يقترح عليك سعرًا.",
    "Open hosting": "افتح الاستضافة",
    "Write to hosts": "راسل المضيفين",
    "Ask before you book. When you host, AI drafts your answers.":
        "اسأل قبل أن تحجز. وعندما تستضيف، يكتب الذكاء الاصطناعي مسودات "
        "ردودك.",
    "Open messages": "افتح الرسائل",
    "Use it in Arabic": "استخدمه بالإنجليزية",
    "The whole site switches, right to left, with the listings and the "
    "reviews.":
        "يتحوّل الموقع كله إلى الإنجليزية، بما فيه الأماكن والتقييمات.",
    "Switch to Arabic": "التبديل إلى الإنجليزية",
    "A demo account opens with one press. It comes with a sample listing "
    "and a guest who wrote to you.":
        "يُفتح الحساب التجريبي بضغطة واحدة، ومعه إعلان تجريبي وضيف راسلك.",
    ", ": "، ",
    "${:,} for the stay, ${:,} left for the days":
        "${:,} للإقامة، ويبقى ${:,} للأيام",
    "${:,} for the stay, ${:,} over budget":
        "${:,} للإقامة، بزيادة ${:,} عن الميزانية",
    "${:,} in total, with ${:,} for cleaning":
        "${:,} إجمالًا، منها ${:,} للتنظيف",
    "${} for {}": "${} × {}",
    "${} in total": "${} إجمالًا",
    "${} is booked for the two months after, and {}% of your next 30 nights "
    "are taken.":
        "${} محجوزة للشهرين التاليين، و{}% من الليالي الثلاثين القادمة "
        "محجوزة.",
    "${} left for the days": "يبقى ${} للأيام",
    "${} over budget": "${} فوق الميزانية",
    "${} this month": "${} هذا الشهر",
    "A demo of a booking site: search by date, book, host, and plan a trip "
    "with AI agents.":
        "موقع حجز تجريبي: ابحث بالتاريخ، واحجز، واستضف، وخطّط لرحلتك مع "
        "وكلاء الذكاء الاصطناعي.",
    "A free day.": "يوم حر.",
    "A listing can have {} photos. Remove one first.":
        "يمكن أن يحتوي الإعلان على {} صور. احذف واحدة أولًا.",
    "AI can be wrong, so check what matters. Don't share private details.":
        "قد يخطئ الذكاء الاصطناعي، فتحقّق مما يهمّك ولا تشارك معلومات خاصة.",
    "About": "بخصوص",
    "About ${} a person": "نحو ${} للشخص",
    "Account": "الحساب",
    "Add a listing": "أضف إعلانًا",
    "Add a photo": "أضف صورة",
    "Add photo": "إضافة الصورة",
    "Add something": "أضف شيئًا",
    "Add to calendar": "أضف إلى التقويم",
    "Adding up the costs": "يحسب التكاليف",
    "Adds it all up": "يحسب كل شيء",
    "Admin": "الإدارة",
    "After this you'll get mail about your bookings and messages.":
        "بعد ذلك ستصلك رسائل بريد عن حجوزاتك ومحادثاتك.",
    "Afternoon": "بعد الظهر",
    "Alexandria": "الإسكندرية",
    "All messages": "كل الرسائل",
    "Any": "أي سعر",
    "Anyone with this link can see the plan and the stay, but not your "
    "budget, wishes or name.":
        "من لديه هذا الرابط يرى الخطة ومكان الإقامة، لكنه لا يرى ميزانيتك "
        "أو رغباتك أو اسمك.",
    "Apply": "تطبيق",
    "Approve": "موافقة",
    "Area": "المنطقة",
    "Arrive": "الوصول",
    "Ask about a place, dates or a city": "اسأل عن مكان أو مواعيد أو مدينة",
    "Ask about the place, the area or your dates.":
        "اسأل عن المكان أو المنطقة أو مواعيدك.",
    "Ask the assistant": "اسأل المساعد",
    "Asks {} questions and marks the answers with fixed rules: every price, "
    "link and place has to come from the site's data. It takes a few "
    "minutes.":
        "يطرح {} سؤالًا ويقيّم الإجابات بقواعد ثابتة: كل سعر ورابط ومكان "
        "يجب أن يأتي من بيانات الموقع. يستغرق ذلك بضع دقائق.",
    "Assistant": "المساعد",
    "At least 10 characters.": "عشرة أحرف على الأقل.",
    "At least 10 characters. Don't reuse one from another site.":
        "عشرة أحرف على الأقل. لا تستخدم كلمة مرور من موقع آخر.",
    "At least 40 characters. Say what's good, and what guests should know.":
        "أربعون حرفًا على الأقل. اذكر ما يميّز المكان وما يجب أن يعرفه "
        "الضيوف.",
    "Bathrooms": "الحمّامات",
    "Bedrooms": "غرف النوم",
    "Book the cheapest place in Cairo for next weekend":
        "احجز أرخص مكان في القاهرة لنهاية الأسبوع القادم",
    "Book this stay": "احجز هذه الإقامة",
    "Book {}": "حجز {}",
    "Booked and paid. There's a file for your calendar below.":
        "تم الحجز والدفع. ستجد ملفًا للتقويم بالأسفل.",
    "Booked: {}": "تم الحجز: {}",
    "Booking cancelled.": "أُلغي الحجز.",
    "Bookings": "الحجوزات",
    "Budget agent": "وكيل الميزانية",
    "Budget in dollars, for everything": "الميزانية الكاملة بالدولار",
    "Cairo": "القاهرة",
    "Calendar agent": "وكيل التقويم",
    "Cancel": "إلغاء",
    "Cancel booking": "إلغاء الحجز",
    "Cancel the booking": "ألغِ الحجز",
    "Cancel the bookings first, or pause the listing so that nobody else "
    "can book it.":
        "ألغِ الحجوزات أولًا، أو أوقف الإعلان مؤقتًا حتى لا يحجزه أحد آخر.",
    "Cancel this booking": "ألغِ هذا الحجز",
    "Cancel this booking?": "هل تريد إلغاء هذا الحجز؟",
    "Cancel this guest's booking?": "هل تريد إلغاء حجز هذا الضيف؟",
    "Cancel {}": "إلغاء {}",
    "Cancelled": "ملغاة",
    "Cancelled: {}": "أُلغي: {}",
    "Change": "تغيير",
    "Change password": "تغيير كلمة المرور",
    "Change the plan": "غيّر الخطة",
    "Change {}": "تغيير {}",
    "Changes saved.": "حُفظت التغييرات.",
    "Check and book": "راجع واحجز",
    "Check and confirm": "راجع ثم أكّد",
    "Check in": "الوصول",
    "Check out": "المغادرة",
    "Check the assistant": "اختبار المساعد",
    "Check-in can't be in the past.":
        "لا يمكن أن يكون تاريخ الوصول في الماضي.",
    "Check-out has to be after check-in.": "يجب أن تكون المغادرة بعد الوصول.",
    "Checking dates and prices": "يراجع المواعيد والأسعار",
    "Checking the weather": "يتحقّق من الطقس",
    "Checking which places are free": "يبحث عن الأماكن المتاحة",
    "Choose": "اختر",
    "Choose a JPEG, PNG or WebP photo.":
        "اختر صورة بصيغة JPEG أو PNG أو WebP.",
    "Choose a check-in and a check-out date.":
        "اختر تاريخ الوصول وتاريخ المغادرة.",
    "Choose a date within the next 11 months.":
        "اختر تاريخًا خلال الأشهر الأحد عشر القادمة.",
    "Choose a new password": "اختر كلمة مرور جديدة",
    "Choose a password": "اختر كلمة مرور",
    "Choose a photo under 4 MB.": "اختر صورة أصغر من 4 ميجابايت.",
    "Choose a pretend card": "اختر بطاقة وهمية",
    "Choose dates within the next year.": "اختر مواعيد خلال السنة القادمة.",
    "Choose one from the list.": "اختر من القائمة.",
    "Choose other dates": "اختر مواعيد أخرى",
    "Choosing the best matches": "يختار الأنسب لك",
    "City": "المدينة",
    "City, area or word": "مدينة أو منطقة أو كلمة",
    "Cleaning": "التنظيف",
    "Cleaning, once per stay": "التنظيف، مرة لكل إقامة",
    "Close": "إغلاق",
    "Close the assistant": "أغلق المساعد",
    "Coming up": "القادمة",
    "Confirm booking": "تأكيد الحجز",
    "Confirm my email": "أكّد بريدي",
    "Confirm your email": "أكّد بريدك الإلكتروني",
    "Confirm your email to get mail about bookings and messages.":
        "أكّد بريدك لتصلك رسائل عن الحجوزات والمحادثات.",
    "Continue to Stripe": "المتابعة إلى Stripe",
    "Coordinator": "المنسّق",
    "Copy": "نسخ",
    "Couldn't find ideas this time": "لم يجد أفكارًا هذه المرة",
    "Create a real account": "أنشئ حسابًا حقيقيًا",
    "Create account": "إنشاء الحساب",
    "Create an account": "أنشئ حسابًا",
    "Current password": "كلمة المرور الحالية",
    "Dates": "المواعيد",
    "Day by day": "يومًا بيوم",
    "Delete": "حذف",
    "Delete account": "حذف الحساب",
    "Delete this listing?": "هل تريد حذف هذا الإعلان؟",
    "Delete this plan?": "هل تريد حذف هذه الخطة؟",
    "Delete your account? This can't be undone.":
        "هل تريد حذف حسابك؟ لا يمكن التراجع عن ذلك.",
    "Demo account. It's private, and it's deleted {} at {} UTC.":
        "حساب تجريبي خاص بك، ويُحذف يوم {} الساعة {} بالتوقيت العالمي.",
    "Description": "الوصف",
    "Dollars": "دولار",
    "Dollars a night": "السعر بالدولار لليلة",
    "Draft an answer": "اكتب مسودة رد",
    "Edit": "تعديل",
    "Edit listing": "تعديل الإعلان",
    "Edit {}": "تعديل {}",
    "Email": "البريد الإلكتروني",
    "Enter a number from {} to {:,}.": "أدخل رقمًا من {} إلى {:,}.",
    "Enter an email address, like name@mail.com.":
        "أدخل بريدًا إلكترونيًا مثل name@mail.com.",
    "Enter {}.": "أدخل {}.",
    "Evening": "المساء",
    "Every door on this street is a place to stay":
        "كل باب في هذا الشارع مكان للإقامة",
    "Filters": "خيارات البحث",
    "Find a place": "ابحث عن مكان",
    "Finds places that are free, and moves the dates if it must":
        "يجد الأماكن المتاحة، ويعدّل المواعيد عند الضرورة",
    "First name": "الاسم الأول",
    "Five agents check dates, pick a place, read a travel guide and write a "
    "day-by-day schedule.":
        "خمسة وكلاء يراجعون المواعيد ويختارون المكان ويقرؤون دليل السفر "
        "ويكتبون برنامجًا يومًا بيوم.",
    "Forgot your password?": "نسيت كلمة المرور؟",
    "Former guest": "ضيف سابق",
    "Found {} ideas in {}": "وجد {} فكرة في {}",
    "Four cities so far": "أربع مدن حتى الآن",
    "Fr": "جمعة",
    "Free places in {}: {}": "الأماكن المتاحة في {}: {}",
    "Free, or no price listed": "مجاني، أو بلا سعر مذكور",
    "Friday": "الجمعة",
    "Gets declined, to see what happens": "تُرفض، لترى ما يحدث",
    "Go back": "رجوع",
    "Go back and try again.": "ارجع وحاول مرة أخرى.",
    "Go to payment": "إلى الدفع",
    "Go to the front page": "إلى الصفحة الرئيسية",
    "Good places to start": "أماكن جيدة للبداية",
    "Guest": "ضيف",
    "Guests": "الضيوف",
    "Guests are still coming": "ما زال هناك ضيوف قادمون",
    "Guests coming": "الضيوف القادمون",
    "Have an account?": "لديك حساب؟",
    "Hello! We land at 7 in the morning. Could we leave our bags at the "
    "flat before check-in? And is there a place nearby for breakfast?":
        "مرحبًا! نصل في السابعة صباحًا. هل يمكننا ترك حقائبنا في الشقة قبل "
        "موعد الدخول؟ وهل يوجد مكان قريب للفطور؟",
    "Highest price": "الأعلى سعرًا",
    "Highest price a night": "أعلى سعر لليلة",
    "Hosted by {}": "المضيف: {}",
    "Hosting": "الاستضافة",
    "How was {}?": "كيف كانت إقامتك في {}؟",
    "I can find a place, prepare a booking for you to confirm, change your "
    "trip plans, and look things up online.":
        "أستطيع أن أجد لك مكانًا، وأجهّز حجزًا لتؤكّده بنفسك، وأعدّل خطط "
        "رحلاتك، وأبحث على الإنترنت.",
    "If there is an account with that address, a link is on its way. Look "
    "in the spam folder too.":
        "إن كان هناك حساب بهذا العنوان، فالرابط في طريقه إليك. راجع مجلد "
        "الرسائل غير المرغوبة أيضًا.",
    "If you didn't ask for this, ignore this mail. Your password stays the "
    "same.":
        "إن لم تطلب ذلك فتجاهل هذه الرسالة، وستبقى كلمة مرورك كما هي.",
    "If you didn't create an account, ignore this mail.":
        "إن لم تنشئ حسابًا فتجاهل هذه الرسالة.",
    "It has": "يتوفر فيه",
    "It was used already, or it's too old. Ask for a new one.":
        "استُخدم من قبل أو انتهت مدته. اطلب رابطًا جديدًا.",
    "JPEG, PNG or WebP under 4 MB, that you took or may use. The first one "
    "is the cover.":
        "صورة JPEG أو PNG أو WebP أصغر من 4 ميجابايت، التقطتها أنت أو يحق "
        "لك استخدامها. الأولى هي صورة الغلاف.",
    "Just looking?": "تريد التجربة فقط؟",
    "Kampala": "كمبالا",
    "Kind of place": "نوع المكان",
    "Lagos": "لاجوس",
    "Last name": "اسم العائلة",
    "Last name (optional)": "اسم العائلة (اختياري)",
    "Link": "الرابط",
    "List a place in a few minutes. It shows on the site once it's approved.":
        "أضف مكانك في دقائق. يظهر على الموقع بعد الموافقة عليه.",
    "Listed price: {}": "السعر المذكور: {}",
    "Listing deleted.": "حُذف الإعلان.",
    "Listing is on the site again.": "عاد الإعلان إلى الموقع.",
    "Listing paused. Guests can't see it.":
        "أُوقف الإعلان مؤقتًا. لا يراه الضيوف.",
    "Local guide": "المرشد المحلي",
    "Look around": "تصفّح الأماكن",
    "Look in your mail": "راجع بريدك",
    "Look in your mail and press the button there.":
        "راجع بريدك واضغط على الزر في الرسالة.",
    "Looking at your bookings": "يراجع حجوزاتك",
    "Looking it up online": "يبحث على الإنترنت",
    "Lowest price": "الأقل سعرًا",
    "Main": "القائمة الرئيسية",
    "Make a link": "أنشئ رابطًا",
    "Make a private link for the people you travel with.":
        "أنشئ رابطًا خاصًا لمن يسافرون معك.",
    "Make day 2 cheaper, or: more food, fewer museums":
        "اجعل اليوم الثاني أرخص، أو: طعام أكثر ومتاحف أقل",
    "Make my plan": "أعدّوا خطتي",
    "Make your own": "أنشئ خطتك",
    "Map": "الخريطة",
    "Map of the trip": "خريطة الرحلة",
    "Message the host": "راسل المضيف",
    "Messages": "الرسائل",
    "Mo": "اثنين",
    "Monday": "الاثنين",
    "Money by the month guests arrive in. Pretend money, like everything "
    "here.":
        "الدخل حسب شهر وصول الضيوف. مال وهمي ككل شيء هنا.",
    "Morning": "الصباح",
    "Move": "نقل",
    "Move it to": "انقله إلى",
    "Name": "الاسم",
    "New chat": "محادثة جديدة",
    "New here?": "جديد هنا؟",
    "New message about {}": "رسالة جديدة عن {}",
    "New password": "كلمة المرور الجديدة",
    "Newest": "الأحدث",
    "Next": "التالي",
    "Next comes a payment with pretend money. You can cancel until the day "
    "before check-in and get it back. The stay isn't real.":
        "الخطوة التالية دفع بمال وهمي. يمكنك الإلغاء حتى اليوم السابق "
        "للوصول واسترداده. الإقامة ليست حقيقية.",
    "Nights": "الليالي",
    "No draft this time. Try again in a minute.":
        "لم تُكتب مسودة هذه المرة. حاول بعد دقيقة.",
    "No longer free on these dates.": "لم يعد متاحًا في هذه المواعيد.",
    "No place in {} is free around these dates for {}. Try other dates or "
    "fewer guests.":
        "لا يوجد مكان متاح في {} قرب هذه المواعيد لعدد {}. جرّب مواعيد أخرى "
        "أو عددًا أقل.",
    "No places match": "لا توجد أماكن مطابقة",
    "No reviews yet": "لا توجد تقييمات بعد",
    "No reviews yet. Guests can write one after their stay.":
        "لا توجد تقييمات بعد. يمكن للضيوف الكتابة بعد إقامتهم.",
    "Not approved": "غير مقبول",
    "Not paid yet": "لم يُدفع بعد",
    "Nothing is free near these dates": "لا شيء متاح قرب هذه المواعيد",
    "Nothing is waiting.": "لا شيء بانتظار الموافقة.",
    "Nothing planned": "لا شيء مخطّط",
    "Nothing was free on the dates you asked for, so the calendar agent "
    "moved the trip a little.":
        "لم يتوفر مكان في المواعيد التي طلبتها، فحرّك وكيل التقويم الرحلة "
        "قليلًا.",
    "Nothing was paid yet.": "لم يُدفع شيء بعد.",
    "Old streets, street food, nothing before 10":
        "شوارع قديمة، وأكل شعبي، ولا شيء قبل العاشرة",
    "On the site": "على الموقع",
    "One checks the calendar, one picks the place, one reads a travel guide "
    "for things to do, one adds up the costs, and the last one turns it "
    "into a schedule you can book.":
        "واحد يراجع التقويم، وواحد يختار المكان، وواحد يقرأ دليل السفر، "
        "وواحد يحسب التكاليف، والأخير يحوّل كل ذلك إلى برنامج يمكنك حجزه.",
    "One color for each day, starting from the place you stay. The lines "
    "show the order, not the roads.":
        "لون لكل يوم، بدءًا من مكان إقامتك. الخطوط تبيّن الترتيب لا الطرق.",
    "Only you can see this page.": "أنت فقط ترى هذه الصفحة.",
    "Open a demo account": "افتح حسابًا تجريبيًا",
    "Open a private demo account. There's nothing to fill in, and it's "
    "deleted after 24 hours.":
        "افتح حسابًا تجريبيًا خاصًا. لا تحتاج إلى ملء أي بيانات، ويُحذف بعد "
        "24 ساعة.",
    "Open the booking": "افتح الحجز",
    "Open the plan": "افتح الخطة",
    "Page not found": "الصفحة غير موجودة",
    "Page {} of {}": "صفحة {} من {}",
    "Pages": "الصفحات",
    "Paid": "مدفوع",
    "Password": "كلمة المرور",
    "Password changed. Other devices were signed out.":
        "تغيّرت كلمة المرور، وسُجّل خروج الأجهزة الأخرى.",
    "Past stays": "إقامات سابقة",
    "Pause": "إيقاف مؤقت",
    "Paused": "متوقف مؤقتًا",
    "Pay ${}": "ادفع ${}",
    "Pay now": "ادفع الآن",
    "Payment": "الدفع",
    "Payment happens on Stripe, in test mode. Use the card number 4242 4242 "
    "4242 4242 with any future date and any code. Never type in a real card.":
        "يتم الدفع على Stripe في وضع الاختبار. استخدم رقم البطاقة 4242 4242 "
        "4242 4242 مع أي تاريخ قادم وأي رمز. لا تكتب بيانات بطاقة حقيقية "
        "أبدًا.",
    "Photo": "صورة",
    "Photo added.": "أُضيفت الصورة.",
    "Photo credits": "مصادر الصور",
    "Photo not added": "لم تُضف الصورة",
    "Photo removed.": "حُذفت الصورة.",
    "Photos": "الصور",
    "Pick your check-in day, then your check-out day. Crossed-out nights "
    "are taken.":
        "اختر يوم الوصول ثم يوم المغادرة. الليالي المشطوبة محجوزة.",
    "Picked {}": "اختار {}",
    "Picks the places that suit you": "يختار الأماكن التي تناسبك",
    "Picks things to do from a travel guide": "يختار الأنشطة من دليل سفر",
    "Place": "المكان",
    "Places to stay": "أماكن للإقامة",
    "Places to stay, scrolls sideways": "أماكن للإقامة، مرّر جانبًا",
    "Plan a trip": "خطّط لرحلة",
    "Plan a trip with five agents": "خطّط لرحلتك مع خمسة وكلاء",
    "Plan deleted.": "حُذفت الخطة.",
    "Plans are saved to an account. A demo account takes one press.":
        "تُحفظ الخطط في حساب. يمكنك فتح حساب تجريبي بضغطة واحدة.",
    "Press the button to choose a new password. The link works for one hour.":
        "اضغط على الزر لاختيار كلمة مرور جديدة. الرابط صالح لمدة ساعة.",
    "Press the button to get mail about your bookings and messages. The "
    "link works for two days.":
        "اضغط على الزر لتصلك رسائل عن حجوزاتك ومحادثاتك. الرابط صالح ليومين.",
    "Press the heart on a place to keep it here.":
        "اضغط على القلب في أي مكان لتحتفظ به هنا.",
    "Previous": "السابق",
    "Publish review": "انشر التقييم",
    "Put it here": "ضعه هنا",
    "Putting the days together": "يرتّب الأيام",
    "Questions to hosts and guests show up here.":
        "ستظهر هنا محادثاتك مع المضيفين والضيوف.",
    "Rating": "التقييم",
    "Read the message": "اقرأ الرسالة",
    "Reading the travel guide": "يقرأ دليل السفر",
    "Refunded": "أُعيد المبلغ",
    "Reject": "رفض",
    "Remove": "حذف",
    "Resume": "استئناف",
    "Review published.": "نُشر التقييم.",
    "Reviewed": "تم التقييم",
    "Reviews": "التقييمات",
    "Reviews from demo accounts are only shown to you.":
        "تقييمات الحسابات التجريبية لا يراها غيرك.",
    "Run the check": "ابدأ الاختبار",
    "Sa": "سبت",
    "Sample review": "تقييم تجريبي",
    "Sample reviews were written for this demo. They aren't from real "
    "guests.":
        "كُتبت التقييمات التجريبية لهذا العرض، وليست من ضيوف حقيقيين.",
    "Saturday": "السبت",
    "Save": "حفظ",
    "Save and sign in": "احفظ وسجّل الدخول",
    "Save changes": "حفظ التغييرات",
    "Save it": "احفظه",
    "Save name": "حفظ الاسم",
    "Save this place": "احفظ هذا المكان",
    "Save {}": "حفظ {}",
    "Saved": "محفوظ",
    "Saved places": "الأماكن المحفوظة",
    "Saved.": "تم الحفظ.",
    "Saved. The listing will show on the site once it's approved.":
        "تم الحفظ. سيظهر الإعلان على الموقع بعد الموافقة عليه.",
    "Say where, when and what you like. They work together and hand you a "
    "schedule.":
        "قل أين ومتى وماذا تحب، وسيعملون معًا ليسلّموك برنامجًا جاهزًا.",
    "Search": "بحث",
    "Searching the listings": "يبحث في الأماكن",
    "See all places": "شاهد كل الأماكن",
    "See saved places": "الأماكن المحفوظة",
    "See when it's free": "شاهد المواعيد المتاحة",
    "See your bookings": "حجوزاتك",
    "Send": "إرسال",
    "Send for approval": "أرسل للموافقة",
    "Send me the link": "أرسل لي الرابط",
    "Send the link": "أرسل الرابط",
    "Share this plan": "شارك هذه الخطة",
    "Show all places": "اعرض كل الأماكن",
    "Show the map": "اعرض الخريطة",
    "Sign in": "تسجيل الدخول",
    "Sign in first, or open a demo account.":
        "سجّل الدخول أولًا، أو افتح حسابًا تجريبيًا.",
    "Sign out": "تسجيل الخروج",
    "Signed in as {}": "مسجّل الدخول باسم {}",
    "Signed out.": "تم تسجيل الخروج.",
    "Similar places nearby come to about ${} a night for this many guests, "
    "and {}% of your next 60 nights are booked.":
        "الأماكن المشابهة القريبة بنحو ${} لليلة لهذا العدد من الضيوف، و{}% "
        "من لياليك الستين القادمة محجوزة.",
    "Skip to content": "انتقل إلى المحتوى",
    "Some fields need another look.": "بعض الخانات تحتاج إلى مراجعة.",
    "Some of these nights are already booked. Choose other dates.":
        "بعض هذه الليالي محجوز. اختر مواعيد أخرى.",
    "Someone just booked some of these nights. Choose other dates.":
        "حجز شخص آخر بعض هذه الليالي للتو. اختر مواعيد أخرى.",
    "Someone shared this plan with you.": "شارك أحدهم هذه الخطة معك.",
    "Someone wrote to you about {}.": "كتب إليك أحدهم بخصوص {}.",
    "Something broke on our side": "حدث خلل لدينا",
    "Somewhere by the sea for 4 people": "مكان على البحر لأربعة أشخاص",
    "Sort by": "الترتيب حسب",
    "Stay scout": "كشّاف الإقامة",
    "Stay: {}": "إقامة: {}",
    "Stays": "الأماكن",
    "Stays can be up to {} nights.": "أقصى مدة للإقامة {} ليلة.",
    "Stop sharing": "أوقف المشاركة",
    "Su": "أحد",
    "Suggest a price": "اقترح سعرًا",
    "Sunday": "الأحد",
    "Swap it for": "بدّله بـ",
    "Tell five agents what you like. Get a day-by-day plan.":
        "أخبر خمسة وكلاء بما تحب، واحصل على خطة يومًا بيوم.",
    "Tell the agents what to change": "قل للوكلاء ما تريد تغييره",
    "Th": "خميس",
    "Thanks for your message! I can't write a proper answer right now, so "
    "please try again later.":
        "شكرًا لرسالتك! لا أستطيع كتابة رد مناسب الآن، فحاول لاحقًا من فضلك.",
    "That didn't work": "لم ينجح ذلك",
    "That file is too large": "الملف كبير جدًا",
    "That isn't your current password.": "هذه ليست كلمة مرورك الحالية.",
    "That's all for today. The assistant is back tomorrow.":
        "هذا كل شيء لليوم. يعود المساعد غدًا.",
    "That's all the plans for today. Come back tomorrow.":
        "انتهت خطط اليوم. عُد غدًا.",
    "The address is wrong, or the page was removed.":
        "العنوان غير صحيح أو أُزيلت الصفحة.",
    "The agents couldn't do that this time. Try again, or change it by hand.":
        "لم يتمكن الوكلاء من ذلك هذه المرة. حاول مرة أخرى أو غيّرها بنفسك.",
    "The assistant can't answer right now. You can still use the search on "
    "the Stays page.":
        "لا يستطيع المساعد الرد الآن. يمكنك استخدام البحث في صفحة الأماكن.",
    "The booking wasn't cancelled": "لم يُلغَ الحجز",
    "The card was declined. Nothing was charged. Try the other card.":
        "رُفضت البطاقة ولم يُخصم شيء. جرّب البطاقة الأخرى.",
    "The database isn't answering. Try again in a minute.":
        "قاعدة البيانات لا تستجيب. حاول بعد دقيقة.",
    "The dates moved to {}": "انتقلت المواعيد إلى {}",
    "The draft is written by Google's AI from this conversation and your "
    "listing. Read it before you send it.":
        "يكتب المسودة ذكاء جوجل الاصطناعي من هذه المحادثة وإعلانك. اقرأها "
        "قبل إرسالها.",
    "The email or the password is wrong.":
        "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
    "The form was sent from another site. Open the page here and try again.":
        "أُرسل النموذج من موقع آخر. افتح الصفحة هنا وحاول مرة أخرى.",
    "The host of the sample listings is made up. An AI answers, and its "
    "messages say so.":
        "مضيف الأماكن التجريبية غير حقيقي. يجيب عنه ذكاء اصطناعي، ورسائله "
        "توضّح ذلك.",
    "The link doesn't work anymore.": "لم يعد الرابط يعمل.",
    "The link is ready. Anyone who has it can see the plan.":
        "الرابط جاهز. كل من لديه الرابط يرى الخطة.",
    "The listing is paused.": "الإعلان متوقف مؤقتًا.",
    "The listing is waiting for approval.": "الإعلان بانتظار الموافقة.",
    "The listing wasn't approved. Change it to send it again.":
        "لم يُقبل الإعلان. عدّله لإرساله مرة أخرى.",
    "The nights are held for you. Pay within half an hour to keep them.":
        "الليالي محجوزة لك مؤقتًا. ادفع خلال نصف ساعة لتثبيتها.",
    "The payment can't be checked right now. Try again in a minute.":
        "لا يمكن التحقق من الدفع الآن. حاول بعد دقيقة.",
    "The payment page can't be opened right now. Try again.":
        "لا يمكن فتح صفحة الدفع الآن. حاول مرة أخرى.",
    "The photos are by these photographers, from Unsplash. They show other "
    "places than the made-up listings. The drawings were made for this site.":
        "الصور لهؤلاء المصورين من Unsplash، وهي لأماكن أخرى غير الأماكن "
        "الوهمية المعروضة. أما الرسوم فصُنعت لهذا الموقع.",
    "The plan couldn't be saved. Try again.":
        "تعذّر حفظ الخطة. حاول مرة أخرى.",
    "The plan was changed.": "تغيّرت الخطة.",
    "The price has changed. Check it, then confirm again.":
        "تغيّر السعر. راجعه ثم أكّد مرة أخرى.",
    "The refund couldn't be made right now. Try again in a few minutes.":
        "تعذّر رد المبلغ الآن. حاول بعد دقائق.",
    "The site can't load right now": "لا يمكن تحميل الموقع الآن",
    "The spot is approximate. The made-up places don't have a real address.":
        "الموقع تقريبي، فالأماكن الوهمية ليس لها عنوان حقيقي.",
    "The stays, prices and sample reviews are made up, no real money is "
    "taken, and it has nothing to do with Airbnb.":
        "الأماكن والأسعار والتقييمات التجريبية من نسج الخيال، ولا يُدفع مال "
        "حقيقي، ولا علاقة للموقع بشركة Airbnb.",
    "There is already an account with this email. Sign in instead.":
        "يوجد حساب بهذا البريد. سجّل الدخول بدلًا من ذلك.",
    "These nights are held for you for half an hour.":
        "هذه الليالي محجوزة لك مؤقتًا لمدة نصف ساعة.",
    "Things to do come from Wikivoyage, shortened. Costs are rough guesses. "
    "Check hours and prices before you go.":
        "الأنشطة مختصرة من Wikivoyage، والتكاليف تقديرية. تحقّق من المواعيد "
        "والأسعار قبل الذهاب.",
    "Things to do, estimated for {}": "الأنشطة، تقديرًا لعدد {}",
    "Thinking": "يفكّر",
    "This deletes your bookings, listings, messages, saved places and "
    "plans. Reviews stay, without your name. It can't be undone.":
        "يحذف هذا حجوزاتك وإعلاناتك ورسائلك وأماكنك المحفوظة وخططك. تبقى "
        "التقييمات دون اسمك. لا يمكن التراجع عن ذلك.",
    "This is a demo project.": "هذا مشروع تجريبي.",
    "This is a demo project. The stays aren't real.":
        "هذا مشروع تجريبي، والإقامات ليست حقيقية.",
    "This is pretend money. The site never asks for a real card.":
        "هذا مال وهمي. لا يطلب الموقع بطاقة حقيقية أبدًا.",
    "This is your own place, so you can't book it.":
        "هذا مكانك أنت، فلا يمكنك حجزه.",
    "This isn't possible anymore. Ask the assistant again.":
        "لم يعد هذا ممكنًا. اسأل المساعد مرة أخرى.",
    "This link doesn't work anymore": "لم يعد هذا الرابط يعمل",
    "This listing is only in your demo account, so you can try hosting: "
    "change the price, read the numbers and answer the guest.":
        "هذا الإعلان في حسابك التجريبي فقط لتجرّب الاستضافة: غيّر السعر، "
        "واقرأ الأرقام، وأجب الضيف.",
    "This place takes up to {}.": "يتّسع هذا المكان لعدد {} كحد أقصى.",
    "This request was blocked": "تم حظر هذا الطلب",
    "This took too long. Try again.":
        "استغرق ذلك وقتًا طويلًا. حاول مرة أخرى.",
    "Thursday": "الخميس",
    "Together, out of ${}": "المجموع من أصل ${}",
    "Too many tries": "محاولات كثيرة",
    "Total": "الإجمالي",
    "Trip planner": "مخطّط الرحلات",
    "Try again. If it keeps happening, the reference is {}.":
        "حاول مرة أخرى. إن تكرّر الأمر فالرقم المرجعي {}.",
    "Try fewer filters or other dates.": "جرّب خيارات أقل أو مواعيد أخرى.",
    "Try the demo": "جرّب الموقع",
    "Tu": "ثلاثاء",
    "Tuesday": "الثلاثاء",
    "Turns it into a schedule": "يحوّلها إلى برنامج",
    "Type in your email and you'll get a link to choose a new one.":
        "اكتب بريدك وسيصلك رابط لاختيار كلمة مرور جديدة.",
    "Unsplash license": "رخصة Unsplash",
    "Use at least {} characters.": "استخدم {} أحرف على الأقل.",
    "Use at most {} characters.": "استخدم {} حرفًا كحد أقصى.",
    "Wait a few minutes, then try again.": "انتظر بضع دقائق ثم حاول مرة أخرى.",
    "Waiting for approval": "بانتظار الموافقة",
    "We": "أربعاء",
    "Wednesday": "الأربعاء",
    "What do you like?": "ماذا تحب؟",
    "What it has": "ما يتوفر فيه",
    "What makes it easy to picture?": "ما الذي يجعل تخيّله سهلًا؟",
    "What should the next guest know?": "ماذا يجب أن يعرف الضيف القادم؟",
    "What's the weather like in Cairo now?": "كيف الطقس في القاهرة الآن؟",
    "When it's free": "المواعيد المتاحة",
    "Where": "أين",
    "Where it is": "الموقع",
    "Where to stay": "مكان الإقامة",
    "Works": "تعمل",
    "Write a message first.": "اكتب رسالة أولًا.",
    "Write a review": "اكتب تقييمًا",
    "Written by AI": "كتبها ذكاء اصطناعي",
    "You can delete the account at any time.": "يمكنك حذف الحساب في أي وقت.",
    "You can have up to {} listings.": "يمكنك إضافة {} إعلانات كحد أقصى.",
    "You get ${:,} back.": "تسترد ${:,}.",
    "You haven't booked anything yet.": "لم تحجز شيئًا بعد.",
    "You'll get mail about your bookings, your messages and a forgotten "
    "password. Nothing else.":
        "ستصلك رسائل عن حجوزاتك ومحادثاتك وكلمة المرور المنسية فقط.",
    "You'll see the total before you confirm. Payment is with pretend money.":
        "سترى الإجمالي قبل التأكيد. الدفع بمال وهمي.",
    "You're in a private demo account. It's deleted after 24 hours.":
        "أنت في حساب تجريبي خاص يُحذف بعد 24 ساعة.",
    "Your account and its data were deleted.": "حُذف حسابك وبياناته.",
    "Your account is ready.": "حسابك جاهز.",
    "Your email is confirmed.": "تم تأكيد بريدك.",
    "Your email is only used to sign in. The site doesn't send mail yet, so "
    "a forgotten password can't be reset.":
        "يُستخدم بريدك لتسجيل الدخول فقط. لا يرسل الموقع رسائل بعد، لذلك لا "
        "يمكن استعادة كلمة المرور المنسية.",
    "Your listings": "إعلاناتك",
    "Your message": "رسالتك",
    "Your plans": "خططك",
    "Your rating": "تقييمك",
    "Your review": "رأيك",
    "Your sample flat in Zamalek": "شقتك التجريبية في الزمالك",
    "Your schedule is ready": "برنامجك جاهز",
    "a description": "وصفًا",
    "a few words about the stay": "بضع كلمات عن الإقامة",
    "a message": "رسالة",
    "a name": "اسمًا",
    "a night": "لليلة",
    "for the stay": "للإقامة",
    "free from {} to {}": "متاحة من {} إلى {}",
    "hbnb, short stays in four cities": "hbnb، إقامات قصيرة في أربع مدن",
    "made {}": "أُنشئت {}",
    "night taken": "ليلة محجوزة",
    "out of 5": "من 5",
    "sample": "تجريبي",
    "unread messages": "رسائل غير مقروءة",
    "your first name": "اسمك الأول",
    "your last name": "اسم عائلتك",
    "your wishes": "رغباتك",
    "{} booked {}": "حجز جديد من {}: {}",
    "{} from ${}": "{} ابتداءً من ${}",
    "{} in {}": "{} في {}",
    "{} in {}, {}": "{} في {}، {}",
    "{} to {}": "{} إلى {}",
    "{} to {}, {} in total": "{} إلى {}، {} إجمالًا",
    "{}, ${}": "{}، ${}",
    "{}, {}": "{}، {}",
    "${} a night, now ${}": "${} لليلة، والآن ${}",
    "Comparing with places nearby": "يقارن بالأماكن القريبة",
    "Copied": "تم النسخ",
    "Hide the map": "أخفِ الخريطة",
    "Nights: {}": "الليالي: {}",
    "No answer came back. Try again.": "لم يصل رد. حاول مرة أخرى.",
    "One moment": "لحظة",
    "Open a demo account below first.": "افتح حسابًا تجريبيًا بالأسفل أولًا.",
    "Replace what you wrote with a draft?": "هل تريد استبدال ما كتبته بمسودة؟",
    "Right, in {} seconds": "صحيح، خلال {} ثانية",
    "Some of these nights are taken.": "بعض هذه الليالي محجوز.",
    "That didn't reach the site. Check your connection and try again.":
        "لم يصل ذلك إلى الموقع. تحقّق من اتصالك وحاول مرة أخرى.",
    "That didn't work. Try again.": "لم ينجح ذلك. حاول مرة أخرى.",
    "The agents are working": "الوكلاء يعملون",
    "The assistant can't be reached. Check your connection and try again.":
        "لا يمكن الوصول إلى المساعد. تحقّق من اتصالك وحاول مرة أخرى.",
    "The connection dropped. Try again.": "انقطع الاتصال. حاول مرة أخرى.",
    "The host is typing": "المضيف يكتب",
    "The planner can't be reached. Try again.":
        "لا يمكن الوصول إلى المخطّط. حاول مرة أخرى.",
    "Use ${}": "استخدم ${}",
    "Writing": "يكتب",
    "{} of {} right": "{} من {} صحيحة",
    "{} of {}: {}": "{} من {}: {}",
    "{}, ${} a night": "{}، ${} لليلة",
    "Apartment": "شقة",
    "House": "بيت",
    "Suite": "جناح",
    "Loft": "لوفت",
    "Rooftop": "سطح",
    "Cabin": "كوخ",
    "Tiny house": "بيت صغير",
    "Room": "غرفة",
    "Yaba": "يابا",
    "Surulere": "سوروليري",
    "Ikoyi": "إيكويي",
    "Lekki": "ليكي",
    "Kololo": "كولولو",
    "Nakasero": "ناكاسيرو",
    "Zamalek": "الزمالك",
    "Maadi": "المعادي",
    "El Gamaleya": "الجمالية",
    "Stanley": "ستانلي",
    "Agami": "العجمي",
    "Internet": "إنترنت",
    "Kitchen": "مطبخ",
    "Jacuzzi": "جاكوزي",
    "Air conditioning": "تكييف",
    "Washing machine": "غسالة ملابس",
    "Free parking": "موقف مجاني",
    "Balcony": "شرفة",
    "Garden": "حديقة",
    "Sea view": "إطلالة على البحر",
    "Workspace": "مساحة للعمل",
    "Balcony overlooking the sea": "شرفة تطل على البحر",
    "Beach huts on the sand": "أكواخ شاطئية على الرمل",
    "Bedroom with a blue headboard": "غرفة نوم بلوح سرير أزرق",
    "Bedroom with blue walls": "غرفة نوم بجدران زرقاء",
    "Bedroom with dark walls": "غرفة نوم بجدران داكنة",
    "Bedroom with plants and light bedding": "غرفة نوم بنباتات ومفروشات فاتحة",
    "Bedroom with white linen": "غرفة نوم بمفروشات بيضاء",
    "Bright living room with a pale sofa": "غرفة معيشة مضيئة بأريكة فاتحة",
    "Chairs by a sea window": "كراسي بجوار نافذة على البحر",
    "Cosy bedroom with a bedside lamp": "غرفة نوم دافئة بمصباح جانبي",
    "Courtyard tables under fruit trees": "طاولات في فناء تحت أشجار الفاكهة",
    "Courtyard with a carved door": "فناء بباب منقوش",
    "Courtyard with a pool": "فناء بمسبح",
    "Garden path through tropical plants": "ممر حديقة بين نباتات استوائية",
    "Green bakery front on the street": "واجهة مخبز خضراء على الشارع",
    "Kitchen with a large island": "مطبخ بطاولة وسطية كبيرة",
    "Kitchen with open shelves": "مطبخ برفوف مفتوحة",
    "Large bedroom with a rug": "غرفة نوم واسعة بسجادة",
    "Living room with a green couch": "غرفة معيشة بأريكة خضراء",
    "Living room with a grey sofa": "غرفة معيشة بأريكة رمادية",
    "Living room with a large window": "غرفة معيشة بنافذة كبيرة",
    "Living room with a wall of glass": "غرفة معيشة بجدار زجاجي",
    "Long wooden desk by the windows": "مكتب خشبي طويل بجوار النوافذ",
    "Ornate doorway with curtains": "مدخل مزخرف بستائر",
    "Pink and green beach hut with a raised deck":
        "كوخ شاطئي وردي وأخضر بشرفة مرتفعة",
    "Pink building with small balconies": "مبنى وردي بشرفات صغيرة",
    "Pink umbrella on a balcony": "مظلة وردية في شرفة",
    "Rooftop terrace with a city skyline":
        "شرفة على السطح تطل على أفق المدينة",
    "Rustic kitchen with a wooden island": "مطبخ ريفي بطاولة خشبية",
    "Sea view from the window": "منظر البحر من النافذة",
    "Sunlit bedroom with wall art": "غرفة نوم مشمسة بلوحات على الجدار",
    "Tiny house lit up at night": "بيت صغير مضاء ليلًا",
    "Tiny house on a green field": "بيت صغير في حقل أخضر",
    "White building with balconies under a blue sky":
        "مبنى أبيض بشرفات تحت سماء زرقاء",
    "White courtyard with arched colonnades": "فناء أبيض بأروقة مقوّسة",
    "White house behind tall palms": "بيت أبيض خلف نخيل طويل",
    "White kitchen": "مطبخ أبيض",
    "White kitchen with a marble island": "مطبخ أبيض بطاولة رخامية",
    "Yellow wooden house among trees": "بيت خشبي أصفر بين الأشجار",
}
