from authoring import save

# Authored records for this batch; run this file to refresh its JSON.
rows = [{'n': 6,
  'eg': ['أدفع بإيه؟',
         'فيه تقسيط أو محفظة موبايل؟',
         'الكاش والكارت متاحين؟',
         'معايا رصيد استرداد، استخدمه إزاي؟',
         'payment methods ورصيد المحفظة عندكم إيه؟',
         'هل الرصيد الداخلي يخلص أو ينفع أسحبه بدل استخدامه للأكل؟'],
  'msa': ['ما وسائل الدفع المقبولة؟',
          'هل رصيد الاسترداد قابل للسحب أو له تاريخ انتهاء؟',
          'كيف يُدفع المتبقي بعد استخدام رصيد المحفظة؟'],
  'en': ['Which payment methods are allowed?',
         'Do you accept instalments or mobile wallets?',
         'Can I combine refund credit with cash?',
         'Does internal wallet credit expire?',
         'Can refund credit pay for a later meal, and how do I pay the rest?',
         'What restrictions apply to using and withdrawing the internal cash-refund balance?'],
  'a': {'eg': 'تقدر تدفع كاش عند الاستلام أو بكارت Visa أو MasterCard مقدمًا بالجنيه، لكن مفيش دفع بمحفظة موبايل أو '
              'تقسيط. رصيد استرداد الكاش ينفع لأكل في طلب بعد كده وتكمل الباقي كاش أو كارت، ومش بينتهي ولا ينفع '
              'تسحبه كاش.',
        'msa': 'الدفع نقداً عند التسليم أو مسبقاً ببطاقة Visa أو MasterCard بالجنيه المصري، دون محافظ موبايل أو '
               'تقسيط. يُستخدم رصيد الاسترداد النقدي لطلب طعام لاحق والباقي نقداً أو ببطاقة، ولا ينتهي الرصيد ولا '
               'يُسحب نقداً.',
        'en': 'Payment is cash on delivery or prepaid Visa or MasterCard in Egyptian pounds, with no mobile wallets '
              'or instalments. Cash-refund balance can pay toward a later food order with the remainder in cash or '
              'by card; it does not expire and cannot be withdrawn as cash.'},
  'false': ['أقدر أسحب رصيد الاسترداد كاش، صح؟', 'Mobile wallets are accepted as a payment method, right?'],
  'hop': 33,
  'multi': ['وسائل الدفع إيه ورصيد الاسترداد ينفع للتوصيل أو التحويل؟',
            'Can I use refund credit on a later meal, and how can I pay the rest?'],
  'test_key_facts': {'eg': ['مش بينتهي', 'ولا ينفع تسحبه كاش'],
                     'msa': ['الباقي نقداً أو ببطاقة'],
                     'en': ['does not expire', 'cannot be withdrawn as cash']},
  'multi_eg_answer': 'تقدر تدفع كاش عند الاستلام أو بكارت Visa أو MasterCard مقدمًا. رصيد الاسترداد لقيمة الأكل في '
                     'طلب بعد كده، ومينفعش تستخدمه للتوصيل أو تحوّله لحساب تاني.',
  'multi_en_answer': 'Cash-refund credit can be used toward food in a later order, with the remainder paid in cash '
                     'or by card. Credit cannot be withdrawn as cash or transferred to another account.',
  'false_en_intro': 'No.'},
 {'n': 7,
  'eg': ['الصنف الناقص يترد إزاي؟',
         'الطلب كله موصلش، إيه شروط الاسترداد؟',
         'الأكل معجبنيش، ينفع يرجع تمنه؟',
         'التأخير لوحده بيديني refund؟',
         'إيه مواعيد بلاغ النقص وعدم التسليم؟',
         'محتاج أفهم الفرق بين استرداد صنف متأثر وطلب كامل لم يصل'],
  'msa': ['ما شروط الاسترداد لصنف ناقص أو خاطئ أو تالف؟',
          'هل عدم الإعجاب بالطعم سبب كاف للاسترداد؟',
          'ما نطاق المبلغ المسترد عند ثبوت عدم تسليم الطلب كاملاً؟'],
  'en': ['What qualifies for an item refund?',
         'How is a whole undelivered order handled?',
         'Can taste alone justify a refund?',
         'Does a delivered but late order get automatic compensation?',
         'Are the deadlines different for a missing item and an order that never arrived?',
         'How do the eligible amount and evidence of nondelivery affect a refund?'],
  'a': {'eg': 'بلّغ عن الناقص أو الغلط أو التالف خلال 24 ساعة من التسليم، وبعد الموافقة بيرجع ثمن الجزء المتأثر '
              'بضريبته من غير التوصيل. لو الطلب كله موصلش والدعم أكد ده، بيرجع المدفوع مع التوصيل بشرط البلاغ خلال '
              '24 ساعة من نهاية أقصى تقدير؛ الطعم أو تأخير طلب وصل مش سبب استرداد، ومفيش تعويض زيادة أو رد لكاش '
              'متدفعش.',
        'msa': 'يُبلّغ عن الصنف الناقص أو الخاطئ أو التالف خلال 24 ساعة من التسليم، وبعد الموافقة يُرد ثمن الصنف '
               'المتأثر شاملاً ضريبته دون التوصيل؛ وعند تأكيد الدعم عدم تسليم الطلب كله يُرد المدفوع شاملاً التوصيل '
               'بشرط البلاغ خلال 24 ساعة من نهاية أقصى وقت توصيل متوقع. عدم الإعجاب بالطعم وحده أو تأخر طلب وصل ليس '
               'سبباً للاسترداد، ولا يوجد تعويض إضافي أو رد لنقد لم يُدفع.',
        'en': 'Report missing, wrong or damaged items within 24 hours of delivery; after approval, the affected item '
              'price including tax is returned without delivery fees, while confirmed total nondelivery returns the '
              'paid order amount including delivery if reported within 24 hours of the maximum estimated delivery '
              'endpoint. Taste alone or lateness of a delivered order does not qualify, and there is no extra '
              'compensation or refund of unpaid cash.'},
  'false': ['تأخير أي طلب وصل بيديني استرداد تلقائي، صح؟',
            'A late order that was delivered is automatically eligible for a refund, right?'],
  'hop': 23,
  'multi': ['شروط استرداد الناقص إيه وأكتب إيه في بلاغه وهل محتاج صورة؟',
            'How do I report a missing item, and what refund can I receive?'],
  'test_key_facts': {'eg': ['ثمن الجزء المتأثر', 'من غير التوصيل', 'مع التوصيل'],
                     'msa': ['يُرد المدفوع شاملاً التوصيل'],
                     'en': ['confirmed total nondelivery', 'including delivery']},
  'multi_test_key_facts': ['affected item price including tax', 'A photo of the absent item is not required'],
  'multi_eg_answer': 'بلّغ عن الناقص خلال 24 ساعة من التسليم، وبعد الموافقة بيرجع ثمن الجزء المتأثر بضريبته من غير '
                     'التوصيل. اكتب اسم الصنف والكمية الناقصة؛ مش محتاج صورة للصنف الغايب.',
  'multi_en_answer': 'Report a missing item within 24 hours of delivery; after approval, the affected item price '
                     'including tax is refunded without delivery fees. Identify the item and missing quantity; a '
                     'photo of the absent item is not required.',
  'false_en_intro': 'Not quite.'},
 {'n': 8,
  'eg': ['الاسترداد خطواته ومدته إيه؟',
         'لازم صورة للصنف الناقص؟',
         'قرار الدعم بياخد قد إيه وبعده الفلوس إمتى؟',
         'دفعت كاش، الاسترداد هيروح فين؟',
         'refund للكارت بيبدأ حسابه من البلاغ؟',
         'فرّقلي بين تقديم الطلب وموافقة الدعم ومدة رد المدفوعات'],
  'msa': ['كيف أقدم طلب استرداد وما مواعيده؟',
          'متى تبدأ مدة رد البطاقة وما المقصود بأيام العمل؟',
          'ما مستندات طلب الاسترداد ووجهة رد النقد المدفوع؟'],
  'en': ['How do I request a refund and when is it processed?',
         'Do missing items need a photo?',
         'Where does a paid cash refund go?',
         'Does the card return clock start at the report?',
         'Which days count for a card refund after approval?',
         'Separate the support decision deadline from the payment-method return period.'],
  'a': {'eg': 'مسار البلاغ «المساعدة > محادثة الدعم» مش متصل حاليًا؛ البلاغ بيحتاج رقم الأوردر والسبب والصنف المتأثر '
              'وصورة للغلط أو التالف، وقرار الدعم خلال 24 ساعة من البلاغ. بعد الموافقة، المبلغ اللي اتدفع بالكارت '
              'بيرجع لنفس الكارت خلال 5 أيام عمل من الأحد للخميس ما عدا الإجازات الرسمية، والكاش المدفوع لرصيد '
              'المحفظة خلال 24 ساعة تقويمية؛ مقدرش أنفّذ الاسترداد.',
        'msa': 'مسار البلاغ «المساعدة > محادثة الدعم» غير متصل حالياً؛ يتطلب البلاغ رقم الطلب والسبب والصنف المتأثر، '
               'مع صورة للخاطئ أو التالف دون الناقص، ويصدر قرار الدعم خلال 24 ساعة من البلاغ. بعد الموافقة يعود مبلغ '
               'البطاقة إلى البطاقة نفسها خلال 5 أيام عمل من الأحد إلى الخميس دون الإجازات الرسمية، والنقد المدفوع '
               'إلى رصيد المحفظة خلال 24 ساعة تقويمية؛ لا أستطيع تنفيذ الاسترداد.',
        'en': 'The report route is Help > Support chat, which is not connected currently; a report needs the order '
              'number, reason and affected item, plus a photo for wrong or damaged items but not missing ones. The '
              'decision is within 24 hours of reporting; after approval, the amount paid by card returns to the same '
              'card within 5 business days, Sunday to Thursday excluding official holidays, and paid cash returns to '
              'wallet balance within 24 calendar hours; I cannot execute refunds.'},
  'false': ['ميعاد رد الكارت بيتحسب من البلاغ مش من الموافقة، صح؟',
            'I reported the issue yesterday, so the card-refund clock started then, not after approval?'],
  'hop': 31,
  'multi': ['إجراءات الاسترداد ومدته إيه وهل رقم المرجع دليل إن الفلوس وصلت؟',
            'How long do refunds take, and does a reference number prove the transfer happened?'],
  'test_key_facts': {'eg': ['قرار الدعم خلال 24 ساعة', 'بعد الموافقة', '5 أيام عمل'],
                     'msa': ['صورة للخاطئ أو التالف', 'النقد المدفوع إلى رصيد المحفظة'],
                     'en': ['within 24 hours of reporting', '5 business days', '24 calendar hours']},
  'false_test_key_facts': ['after approval', '5 business days'],
  'multi_eg_answer': 'بلاغ الاسترداد بيحتاج رقم الأوردر والسبب والصنف المتأثر وصورة للغلط أو التالف؛ قرار الدعم خلال '
                     '24 ساعة، وبعد الموافقة الكارت خلال 5 أيام عمل والكاش المدفوع للمحفظة خلال 24 ساعة تقويمية. '
                     'الرقم المرجعي لوحده مش دليل إن الفلوس وصلت.',
  'multi_en_answer': 'A refund report needs the order number, reason and affected item, plus a photo for wrong or '
                     'damaged items. The decision is due within 24 hours of reporting; after approval, card refunds '
                     'return within 5 business days and paid cash returns to wallet credit within 24 calendar hours, '
                     'but a reference alone does not prove the transfer.',
  'false_en_intro': "That's not correct."},
 {'n': 9,
  'eg': ['الاشتراك بكام ومميزاته إيه؟',
         'التوصيل مجاني مهما كانت السلة؟',
         'فيه free trial؟',
         'ليه لسه بدفع توصيل وأنا مشترك؟',
         'الاشتراك بيجدد لوحده وبيخصم من الأكل؟',
         'لخصلي السعر ودورة الاشتراك وشروط الإعفاء من التوصيل'],
  'msa': ['ما تكلفة الاشتراك ومدته وشروط مزاياه؟',
          'هل يمنح الاشتراك خصماً على الطعام أو تجربة مجانية؟',
          'متى يستحق المشترك التوصيل المجاني وماذا يحدث إن فشل التجديد؟'],
  'en': ['What does the subscription cost and include?',
         'Is there a free trial or food discount?',
         'Why might a member still pay delivery?',
         'How often does renewal happen?',
         'State the membership price, duration and free-delivery threshold.',
         'How much is the subscription, when is delivery free, and what if renewal fails?'],
  'a': {'eg': 'الاشتراك بـ59 جنيه شامل الضرايب لكل 30 يوم، وبالكارت وتجديده تلقائي إلا لو وقفته قبل الخصم؛ مفيش '
              'تجربة مجانية أو خصم على الأكل. التوصيل مجاني مع اشتراك ساري لأكل بـ150 جنيه أو أكتر قبل التوصيل جوه '
              'القاهرة وفي مواعيد الطلب، وإلا التوصيل بـ20 جنيه؛ لو التجديد فشل، المزايا بتنتهي مع الفترة المدفوعة '
              'لحد شراء فترة جديدة.',
        'msa': 'سعر الاشتراك 59 جنيهاً شاملاً الضرائب لكل 30 يوماً من التفعيل، ببطاقة فقط وتجديد تلقائي بالسعر نفسه '
               'ما لم يُلغ قبل الخصم؛ لا توجد تجربة مجانية أو خصم للطعام. التوصيل مجاني لطلبات الطعام داخل القاهرة '
               'أثناء ساعات الطلب مع اشتراك سار وقيمة طعام قبل التوصيل 150 جنيهاً فأكثر، ودون ذلك رسوم 20 جنيهاً؛ '
               'رفض بطاقة التجديد ينهي المزايا بنهاية الفترة الحالية حتى شراء فترة جديدة.',
        'en': 'The subscription costs 59 EGP including tax per 30 days from activation, paid by card with automatic '
              'same-price renewal unless cancelled before charging; there is no free trial or food discount. Food '
              'delivery in Cairo during ordering hours is free with an active subscription and food value before '
              'delivery of at least 150 EGP, otherwise delivery costs 20 EGP; a declined renewal card ends benefits '
              'at the current period end until a new period is purchased.'},
  'false': ['أي طلب بالاشتراك عليه توصيل مجاني حتى لو أقل من الحد، صح؟',
            'Membership gives free delivery even if the food value is below the threshold, right?'],
  'hop': 40,
  'multi': ['شروط التوصيل المجاني إيه وهل أجمع قيمة أوردر قديم مع الحالي؟',
            'When do members get free delivery, and do previous orders count toward the minimum?'],
  'test_key_facts': {'eg': ['59 جنيه', '30 يوم', '150 جنيه'],
                     'msa': ['150 جنيهاً', 'ينهي المزايا بنهاية الفترة الحالية'],
                     'en': ['59 EGP', '150 EGP', 'ends benefits at the current period end']},
  'multi_eg_answer': 'التوصيل مجاني مع اشتراك ساري وأكل بـ150 جنيه أو أكتر قبل التوصيل، جوه القاهرة وفي مواعيد '
                     'الطلب. كل طلب بيتحسب لوحده ومينفعش تجمع عليه قيمة طلب قديم.',
  'multi_en_answer': 'Free delivery requires an active subscription and at least 150 EGP of food before delivery, in '
                     'Cairo during ordering hours. Each order is assessed separately, so previous orders do not '
                     'count toward the current threshold.',
  'false_en_intro': 'No.'},
 {'n': 10,
  'eg': ['ألغي تجديد الاشتراك إزاي؟',
         'المزايا بتقف أول ما ألغي؟',
         'الأيام المتبقية يرجع تمنها؟',
         'مش عايز خصم جديد، أعمل إيه؟',
         'cancel renewal عليه غرامة؟',
         'إيه أثر وقف التجديد على الفترة المدفوعة ومصاريفها؟'],
  'msa': ['ما طريقة إلغاء التجديد وأثرها على المزايا؟',
          'هل يُرد مقابل الأيام المتبقية أو تُفرض غرامة؟',
          'متى يجب إيقاف التجديد لتجنب الخصم القادم؟'],
  'en': ['How do I stop subscription renewal?',
         'Do benefits stop immediately when I cancel renewal?',
         'Are unused days refundable?',
         'Is there a renewal cancellation penalty?',
         'How can I stop the next charge while keeping the current benefits?',
         'What happens to the current membership fee and benefits after renewal is disabled?'],
  'a': {'eg': 'تقدر توقف التجديد من «حسابي > {pro} > إلغاء التجديد» قبل الخصم الجاي، والمزايا تفضل شغالة لآخر فترة '
              'الـ30 يوم المدفوعة. رسوم الفترة الحالية 59 جنيه مش بترجع حتى جزئيًا، ومفيش غرامة إلغاء أو التزام '
              'بفترة تانية.',
        'msa': 'إلغاء التجديد وفق السياسة من «حسابي > {pro} > إلغاء التجديد» قبل الخصم القادم؛ يتوقف الخصم التالي '
               'وتستمر المزايا لنهاية الفترة المدفوعة البالغة 30 يوماً. رسوم الفترة الحالية 59 جنيهاً غير مستردة ولو '
               'جزئياً، ولا توجد غرامة إلغاء أو التزام بفترة إضافية.',
        'en': 'The policy gives My account > {pro} > Cancel renewal before the next charge; this stops only the next '
              'charge while benefits continue to the end of the paid 30-day period. The current 59 EGP fee is '
              'non-refundable with no prorated return, cancellation penalty or extra-term commitment.'},
  'false': ['وقف التجديد بيرجع رسوم الفترة الحالية، صح؟',
            'Stopping renewal refunds the unused part of the current membership fee, right?'],
  'hop': 30,
  'multi': ['وقف تجديد الاشتراك خطواته إيه وهل ده يلغي أوردر الأكل؟',
            'How do I stop renewal, and does that also cancel a current food order?'],
  'test_key_facts': {'eg': ['لآخر فترة الـ30 يوم', 'مش بترجع'],
                     'msa': ['قبل الخصم القادم'],
                     'en': ['end of the paid 30-day period', 'non-refundable']},
  'multi_eg_answer': 'وقف التجديد من «حسابي > {pro} > إلغاء التجديد» قبل الخصم الجاي، والمزايا تفضل لآخر الفترة '
                     'المدفوعة. وقف التجديد مش بيلغي أوردر أكل قائم.',
  'multi_en_answer': 'Stop renewal through My account > {pro} > Cancel renewal before the next charge. This does not '
                     'cancel an existing food order, and benefits last to the end of the paid period.',
  'false_en_intro': 'Not quite.'}]
save('batch_02', rows)
