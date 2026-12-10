from authoring import save

# Authored records for this batch; run this file to refresh its JSON.
rows = [{'n': 1,
  'eg': ['مواعيد الدعم إيه؟',
         'لو بعت بعد قفل الدعم هيردوا إمتى؟',
         'مستني الرد ومتعصب، الدعم شغال لحد كام؟',
         'هو اول رد بياخد اد ايه جوه ساعات الشغل؟',
         'عايز أعرف بداية ونهاية شغل فريق المساعدة',
         'رسالتي اتبعتت بالليل بعد انتهاء الدوام؛ هتتعاملوا معاها إزاي؟'],
  'msa': ['ما ساعات عمل الدعم والمدة المحددة للرد الأول؟',
          'متى تبدأ معالجة رسالة ترد بعد إغلاق الدعم؟',
          'هل يسري توقيت الرد الأول على رسالة خارج ساعات العمل؟'],
  'en': ['When is support open?',
         'How soon is the first support reply during opening hours?',
         'I wrote after closing; when does handling start?',
         'I am annoyed at waiting. Explain your support schedule.',
         'What daily window does the help team operate in, and in which time zone?',
         'If my message arrives overnight, at what point does it enter handling?'],
  'a': {'eg': 'الدعم شغال كل يوم من 09:00 لـ23:00 بتوقيت القاهرة، وأول رد خلال 10 دقايق في المواعيد دي. لو الرسالة '
              'وصلت بعد 23:00، التعامل معاها بيبدأ 09:00 تاني يوم.',
        'msa': 'يعمل الدعم يومياً من 09:00 إلى 23:00 بتوقيت القاهرة، والرد الأول خلال 10 دقائق داخل هذه الساعات. '
               'تبدأ معالجة الرسائل الواردة بعد 23:00 الساعة 09:00 من اليوم التالي.',
        'en': 'Support hours are daily from 09:00 to 23:00 Cairo time, with a first reply within 10 minutes during '
              'those hours. Messages arriving after 23:00 are handled from 09:00 the next day.'},
  'false': ['الدعم شغال بعد معاد القفل بالليل، صح؟', 'Support replies overnight even when it is closed, right?'],
  'hop': 8,
  'multi': ['الدعم بيرد إمتى وقرار الاسترداد وعودة الفلوس بياخدوا قد إيه؟',
            'When is support open, and how long do the refund decision and payment take?'],
  'test_key_facts': {'eg': ['09:00 تاني يوم'], 'msa': ['09:00 من اليوم التالي'], 'en': ['09:00 the next day']},
  'multi_test_key_facts': ['09:00 to 23:00', 'within 24 hours of reporting', '5 business days'],
  'multi_eg_answer': 'الدعم شغال من 09:00 لـ23:00 بتوقيت القاهرة، وأول رد خلال 10 دقايق في المواعيد دي. قرار '
                     'الاسترداد خلال 24 ساعة من البلاغ، وبعد الموافقة الكارت خلال 5 أيام عمل والكاش المدفوع للمحفظة '
                     'خلال 24 ساعة تقويمية.',
  'multi_en_answer': 'Support is open daily from 09:00 to 23:00 Cairo time, with a first reply within 10 minutes '
                     'during those hours. A refund decision is due within 24 hours of reporting; after approval, '
                     'card refunds return within 5 business days and paid cash returns to wallet credit within 24 '
                     'calendar hours.',
  'false_en_intro': 'Not quite.'},
 {'n': 2,
  'eg': ['أقل أوردر وساعات الطلب إيه؟',
         'ينفع أطلب من بره القاهرة؟',
         'الاسعار شامله الضريبه ولا هتزيدوا مصاريف؟',
         'عايز أطلب أكل، إيه حدود المكان والوقت والقيمة؟',
         'اشرحلي minimum order ومصاريف الخدمة',
         'قبل ما أجهز السلة، إيه قيود تقديم طلب من حيث المدينة والتوقيت والأسعار؟'],
  'msa': ['ما نطاق الخدمة ومواعيد الطلب والحد الأدنى؟',
          'هل تُضاف ضريبة أو رسوم خدمة تلقائياً إلى الأسعار؟',
          'ما الشروط الأساسية لقيمة الطعام والمنطقة التي تقبلون منها الطلب؟'],
  'en': ['What is the order minimum and service area?',
         'Which city and ordering hours are covered?',
         'Do listed prices already include tax?',
         'Are service fees or tips added automatically?',
         'Before placing a basket, explain the location, hours and minimum value rules.',
         'Which geographical, time and price conditions govern submitting a food order?'],
  'a': {'eg': 'الطلبات جوه القاهرة كل يوم من 09:00 لحد قبل 22:00، ولازم الأكل يبقى بـ50 جنيه على الأقل قبل التوصيل. '
              'الأسعار شاملة الضرايب، ومفيش رسوم خدمة أو بقشيش بيتضافوا تلقائي.',
        'msa': 'الخدمة داخل مدينة القاهرة فقط، والطلبات يومياً من 09:00 حتى قبل 22:00. الحد الأدنى للطعام 50 جنيهاً '
               'قبل التوصيل، والأسعار بالجنيه المصري شاملة الضرائب دون رسوم خدمة أو بقشيش تلقائي.',
        'en': 'Service covers Cairo city only, with orders daily from 09:00 until before 22:00. The food minimum is '
              '50 EGP before delivery; prices are in Egyptian pounds including tax, with no service fee or automatic '
              'tip.'},
  'false': ['الطلب متاح بره القاهرة برضه، صح؟', 'Orders are accepted outside Cairo too, right?'],
  'hop': 4,
  'multi': ['الحد الأدنى للأكل كام والتوصيل العادي بكام ومتوقع إمتى؟',
            "What's the minimum food order, and what are the normal delivery fee and time?"],
  'test_key_facts': {'eg': ['القاهرة', '50 جنيه'], 'msa': ['القاهرة', '50 جنيهاً'], 'en': ['Cairo', '50 EGP']},
  'false_test_key_facts': ['Cairo city only'],
  'multi_eg_answer': 'الحد الأدنى للأكل 50 جنيه قبل التوصيل. التوصيل العادي بـ20 جنيه، ومتوقع من 30 لـ60 دقيقة بعد '
                     'موافقة المطعم.',
  'multi_en_answer': 'The food minimum is 50 EGP before delivery. Standard delivery is 20 EGP, estimated at 30 to 60 '
                     'minutes from restaurant acceptance.',
  'false_en_intro': "That's not correct."},
 {'n': 3,
  'eg': ['أتابع الأوردر منين؟',
         'حالات الطلب بتمشي إزاي؟',
         'لو اديتك رقم الطلب تقدر تعرف هو فين؟',
         'عايز tracking ومكان المندوب دلوقتي',
         'الاوردر الملغي بيتكتب قدامه إيه؟',
         'إيه اللي صفحة التفاصيل بتوصفه وإيه اللي تقدر تشوفه فعلياً من هنا؟'],
  'msa': ['ما مسار متابعة الطلب وتسلسل حالاته؟',
          'هل يتيح رقم الطلب للمساعد الوصول إلى موقع المندوب؟',
          'كيف أفرق بين شرح حالات الطلب والوصول الفعلي إليها؟'],
  'en': ['Where does the policy say to track an order?',
         'What stages does an order go through?',
         'Can you see my courier if I give an order number?',
         'What does a cancelled order show?',
         'What tracking information can this assistant actually access?',
         'What stages appear in order details, and can you see my delivery?'],
  'a': {'eg': 'تابع من «طلباتي > تفاصيل الطلب»: الحالات بتبدأ بتم الاستلام، بعدها وافق المطعم، بيتجهز، مع المندوب، '
              'وتم التسليم، والملغي بيظهر «ملغي». مقدرش أشوف حالة أوردر أو مكان مندوبك مباشرة حتى لو معاك رقمه.',
        'msa': 'المتابعة حسب السياسة من «طلباتي > تفاصيل الطلب»، والحالات: تم الاستلام، وافق المطعم، قيد التحضير، مع '
               'المندوب، تم التسليم؛ ويظهر الطلب الملغى «ملغي». لا أملك وصولاً إلى حالة طلب أو موقع مندوب لحظي حتى '
               'باستخدام رقم الطلب.',
        'en': 'The policy describes My orders > Order details, with stages received, restaurant accepted, preparing, '
              'with the courier, and delivered; cancelled orders show Cancelled. I cannot access individual order '
              'states or live courier locations, even with an order number.'},
  'false': ['بمجرد ما أديك رقم الأوردر تقدر تشوف مكان المندوب، صح؟',
            'You can track my courier live if I share the order number, right?'],
  'hop': 19,
  'multi': ['المتابعة مراحلها إيه وحالة بيتجهز معناها إيه؟',
            'What are the tracking stages, and what does preparing mean?'],
  'test_key_facts': {'eg': ['تفاصيل الطلب', 'مقدرش أشوف'],
                     'msa': ['تفاصيل الطلب', 'لا أملك وصولاً'],
                     'en': ['Order details', 'cannot access']},
  'multi_eg_answer': 'تابع من «طلباتي > تفاصيل الطلب»: تم الاستلام، وافق المطعم، بيتجهز، مع المندوب، وتم التسليم، '
                     'والملغي بيظهر «ملغي». «بيتجهز» معناها إن المطعم وافق وبيحضّر الأوردر.',
  'multi_en_answer': 'In My orders > Order details, the stages are received, restaurant accepted, preparing, with '
                     'the courier, and delivered; cancelled orders show Cancelled. Preparing means the restaurant '
                     'accepted the order and is preparing it.',
  'false_en_intro': 'No.'},
 {'n': 4,
  'eg': ['التوصيل بكام وبياخد وقت قد إيه؟',
         'المدة بتتحسب من فتح السلة؟',
         'ليه اتأخرتوا؟ إيه التقدير المكتوب للتوصيل؟',
         'عايز delivery fee والوقت المتوقع',
         'ميعاد الوصول مضمون ولا تقديري؟',
         'عند قبول المطعم، إيه المدة المتوقعة والمبلغ العادي للشحن؟'],
  'msa': ['ما رسوم التوصيل العادية والمدة المتوقعة؟',
          'من أي لحظة يُحسب تقدير التوصيل؟',
          'هل نطاق وقت الوصول التزام بموعد ثابت؟'],
  'en': ['What does standard delivery cost and how long is it estimated to take?',
         'Does delivery timing start at restaurant acceptance?',
         'Is the delivery window guaranteed?',
         'Tell me the normal courier fee and time range.',
         'What charge and arrival estimate should I expect once the restaurant accepts?',
         'How is the delivery estimate anchored, and what is the standard per-order fee?'],
  'a': {'eg': 'التوصيل العادي بـ20 جنيه للأوردر، والمدة المتوقعة من 30 لـ60 دقيقة من وقت موافقة المطعم. ده تقدير مش '
              'ميعاد مضمون.',
        'msa': 'رسوم التوصيل العادية 20 جنيهاً لكل طلب، والمدة المتوقعة من 30 إلى 60 دقيقة من موافقة المطعم. هذا '
               'تقدير وليس ضماناً.',
        'en': 'Standard delivery costs 20 EGP per order, with an estimate of 30 to 60 minutes from restaurant '
              'acceptance. The estimate is not a guarantee.'},
  'false': ['التوصيل العادي مجاني لكل الطلبات، صح؟', 'Standard delivery is free for every order, right?'],
  'hop': 9,
  'multi': ['التوصيل العادي بكام وإمتى الاشتراك يعفيني منه؟',
            'What is the regular delivery fee, and when does membership waive it?'],
  'test_key_facts': {'eg': ['20 جنيه', '30 لـ60 دقيقة'],
                     'msa': ['ليس ضماناً'],
                     'en': ['20 EGP', 'restaurant acceptance']},
  'multi_eg_answer': 'التوصيل العادي بـ20 جنيه للأوردر. مع اشتراك ساري وأكل بـ150 جنيه على الأقل قبل التوصيل، '
                     'التوصيل مجاني جوه القاهرة وفي مواعيد الطلب.',
  'multi_en_answer': 'Standard delivery costs 20 EGP per order. It is free for an active member with at least 150 '
                     'EGP of food before delivery, in Cairo during ordering hours.',
  'false_en_intro': 'Not quite.'},
 {'n': 5,
  'eg': ['ألغي الأوردر إمتى والفلوس ترجع؟',
         'لو المطعم وافق لسه ينفع ألغي؟',
         'الأوردر كاش ومتدفعش، إيه اللي يرجع؟',
         'أنا متضايق وعايز أفهم قواعد الإلغاء',
         'ازاي cancel قبل قبول المطعم؟',
         'مين يقدر يلغي بعد إرسال الطلب وإيه نطاق رد المبلغ المدفوع؟'],
  'msa': ['ما حد إلغاء العميل وما أثره المالي؟',
          'هل يشمل استرداد الطلب الملغى رسوم توصيل مدفوعة؟',
          'ما الفرق بين الإلغاء قبل قبول المطعم وبعده؟'],
  'en': ['When may I cancel and what is refunded?',
         'Can I cancel after restaurant acceptance?',
         'Does cancellation return paid delivery charges?',
         'What happens with an unpaid cash order?',
         'When can I cancel, and which payments come back?',
         'At what boundary does my cancellation right end, and which paid amounts are returned?'],
  'a': {'eg': 'تقدر تلغي من «طلباتي > تفاصيل الطلب > إلغاء» قبل موافقة المطعم من غير رسوم، وبعد الموافقة العميل '
              'ميقدرش يلغي. لو الإلغاء مؤهل أو من المطعم أو الشركة، بيرجع المدفوع للأوردر والتوصيل المدفوع من غير '
              'رسوم الاشتراك؛ الكاش اللي متدفعش ملوش استرداد.',
        'msa': 'يمكن الإلغاء من «طلباتي > تفاصيل الطلب > إلغاء» قبل موافقة المطعم دون رسوم، ولا يحق للعميل الإلغاء '
               'بعد الموافقة. إلغاء المطعم أو الشركة أو إلغاء العميل قبل الموافقة يعيد المبلغ المدفوع للطلب شاملاً '
               'التوصيل المدفوع فعلاً، باستثناء رسوم الاشتراك؛ ولا يُرد نقد لم يُدفع.',
        'en': 'You may cancel through My orders > Order details > Cancel before restaurant acceptance without a fee; '
              'customer cancellation is unavailable after acceptance. Restaurant or company cancellation, or '
              'customer cancellation before acceptance, returns the paid order amount including delivery actually '
              'paid, excluding subscription fees; unpaid cash has nothing to refund.'},
  'false': ['أقدر ألغي بنفسي بعد موافقة المطعم، صح؟',
            'I can cancel the order myself after the restaurant accepts it, right?'],
  'hop': 30,
  'multi': ['إلغاء أوردر الأكل ينفع إمتى وهل بيلغي تجديد الاشتراك كمان؟',
            'When can I cancel a food order, and does that stop my membership renewal?'],
  'test_key_facts': {'eg': ['قبل موافقة المطعم', 'التوصيل المدفوع'],
                     'msa': ['قبل موافقة المطعم', 'بعد الموافقة'],
                     'en': ['before restaurant acceptance', 'including delivery actually paid']},
  'multi_eg_answer': 'تقدر تلغي الأوردر قبل موافقة المطعم من غير رسوم، وبعد الموافقة العميل ميقدرش يلغيه. إلغاء '
                     'الأكل مش بيوقف تجديد الاشتراك.',
  'multi_en_answer': 'You can cancel before restaurant acceptance without a fee, but not afterward. Cancelling a '
                     'food order does not stop subscription renewal.',
  'false_en_intro': "That's not correct."}]
save('batch_01', rows)
