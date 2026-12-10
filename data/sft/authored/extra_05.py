from extras_authoring import save

def conv(q,a,q2,a2,ids,lang,split='train'):
    return dict(q=q,a=a,turns=[[q2,a2]],ids=[f'demo-kb-{n:03d}' for n in ids],lang=lang,type='multiturn',split=split)

save('extra_05',[
conv('أقل قيمة أكل أقدر أطلبها كام؟','الحد الأدنى لقيمة الأكل 50 جنيه قبل رسوم التوصيل.','والأسعار دي فيها ضريبة؟','أيوه، الأسعار بالجنيه المصري وشاملة الضرائب، ومفيش رسوم خدمة أو بقشيش تلقائي.',[2],'ar-EG'),
conv('ميعاد الوصول بيتحسب من موافقة المطعم؟','أيوه، التوصيل المتوقع من 30 لحد 60 دقيقة من موافقة المطعم.','يبقى أقصى المدة وعد أكيد بالوصول؟','لأ، المدة تقدير مش ضمان.',[4],'ar-EG'),
conv('لو المطعم وافق أقدر ألغي بعد كده؟','لأ، بعد موافقة المطعم مفيش إلغاء بطلب العميل.','ولو بعت رسالة أطلب فيها الإلغاء؟','إرسال رسالة إلغاء بعد الموافقة مش بيرجع أهلية الإلغاء.',[5,27],'ar-EG'),
conv('لو الحاجة ناقصة لازم أصورها؟','مش مطلوب صورة للصنف الناقص.','أكتب أنهي تفاصيل عنه طيب؟','اكتب اسم الصنف والكمية الناقصة.',[23],'ar-EG'),
conv('وقف تجديد العضوية بيوقفها فوراً؟','إلغاء التجديد بيوقف الخصم القادم بس، والمزايا تفضل لنهاية الفترة المدفوعة 30 يوم.','طيب ده يلغي أوردر الأكل اللي لسه قائم؟','لأ، إلغاء التجديد مش بيلغي أوردر أكل قائم.',[10,30],'ar-EG'),
conv('How much is the usual delivery fee per order?','The standard delivery fee is 20 EGP per order.','Is the arrival range guaranteed?','No, delivery is estimated at 30 to 60 minutes from restaurant acceptance, without a guarantee.',[4],'en'),
conv('Where does a card refund return after approval?','It returns to the same card within 5 business days after approval.','Which days count as business days here?','Sunday to Thursday, excluding official holidays.',[8],'en'),
conv('Can I combine food voucher codes in the basket?','Only one food voucher is permitted per order.','Will its deadline extend on its own?','No automatic extension is provided; expiry is the deadline in its description, in Cairo time.',[35,36],'en'),
conv('Can I spend refund credit on a later meal?','Internal refund credit is usable for food value only.','May I transfer the remaining credit to someone else?','No, refund credit cannot be transferred to another account or withdrawn as cash.',[33],'en'),
conv('هل تعد صورة الوجبة تحققاً من مكوناتها؟','صور الأصناف في الأمثلة لا تتحقق من مكونات وجبة فعلية.','وهل وصف المكونات ينفي التلامس العرضي؟','وصف المكونات وحده لا ينفي احتمال التلامس العرضي، ولا أؤكد إجراءات مطبخ فعلي أو خلوه من مسببات الحساسية.',[53,57],'ar-MSA'),
conv('هل اختيار الاشتراك كاف لبدء المزايا؟','تبدأ المزايا بعد تأكيد سداد فترة الاشتراك بالبطاقة، وليس بمجرد الاختيار.','وهل تُجمع قيمة طلب سابق لتحقيق حد التوصيل المجاني؟','لا، تُراجع الأهلية لكل طلب منفرداً وفق نشاط الاشتراك وقيمة الطعام، ولا تُجمع قيمة الطلب السابق.',[39,40],'ar-MSA','val'),
conv('أراجع عنوان السلة قبل التأكيد؟','أيوه، مراجعة عنوان السلة بتكون قبل تأكيد الطلب.','ولو عدلت العنوان المحفوظ بعدين؟','تعديل عنوان محفوظ مش بيغير عنوان أوردر اتأكد بالفعل.',[44],'ar-EG','val'),
conv('Does saving my selection mean the restaurant has accepted it?','No, a saved basket is not a restaurant-accepted order.','When should I inspect the quantities?','Review items and quantities before confirming the basket.',[13],'en','test'),
conv('رسالة الدعم بعد آخر الدوام يتعمل فيها إيه؟','الرسالة بعد 23:00 يبدأ التعامل معاها 09:00 اليوم التالي بتوقيت القاهرة.','والرد الأول هو نفس قرار الاسترداد؟','لأ، موعد أول رد مش هو موعد قرار الاسترداد أو وصول الفلوس.',[1,48],'ar-EG','test'),
conv('هل وسم الطعام الخالي من الغلوتين شهادة مستقلة؟','التسمية في مثال ليست شهادة تحقق مستقلة.','هل تضمن إذاً مناسبة الطعام لحالتي الصحية؟','لا، التسمية الغذائية ليست ضماناً لملاءمة الوجبة لحالة صحية معينة.',[58],'ar-MSA','test')
])
