from extras_authoring import save

def qa(n,q,a,lang):
    return dict(q=q,a=a,ids=[f'demo-kb-{n:03d}'],lang=lang,type='direct',split='train')

save('extra_06',[
qa(1,'قناة الدعم المكتوبة إيه وهل البريد شغال؟','السياسة بتذكر «المساعدة > محادثة الدعم» والبريد support@devx.example، لكن البريد مش شغال ومفيش محادثة دعم متصلة في النسخة الحالية. أنا مقدرش أرسل بريد أو أوصلك بموظف.','ar-EG'),
qa(1,'Which support contact is described, and is the email working?','The policy describes Help > Support chat and support@devx.example, but the email is not working and no support chat is connected in this version. I cannot send email or connect you to an agent.','en'),
qa(2,'خطوات تكوين أوردر حسب السياسة إيه؟','اعمل حساب واختار عنوان جوه القاهرة وأصناف من مطعم واحد لكل أوردر، وراجع السلة ووسيلة الدفع وبعدين اضغط تأكيد حسب الخطوات المكتوبة. أنا بشرح الخطوات ومقدرش أنفذ أوردر فعلي.','ar-EG'),
qa(2,'Can one written ordering flow include food from several restaurants?','The policy describes an account, an address inside Cairo, and items from one restaurant per order, followed by reviewing the basket and payment method and confirming. I can explain these written steps, not execute an actual order.','en'),
qa(4,'عدّى وقت التوصيل المكتوب والطلب وصل متأخر، هل الاسترداد تلقائي؟','لو عدت 60 دقيقة فالسياسة بتذكر التواصل مع الدعم لمراجعة الحالة. مجرد تأخير طلب وصل مش بيدي استرداد تلقائي أو تعويض.','ar-EG'),
qa(4,'Which membership condition makes the normal delivery charge free?','Delivery is free only with an active {pro} subscription and food value of at least 150 EGP.','en'),
qa(6,'أقدر أسدد العضوية من رصيد محفظة الاسترداد؟','اشتراك {pro} بيتدفع بكارت فقط ومش من رصيد المحفظة.','ar-EG'),
qa(6,'Is internal wallet balance a way to pay the membership fee?','The {pro} subscription is paid by card only, not from wallet balance.','en'),
qa(8,'ينفع استرداد الكارت يتحول لبنك تاني أو أستلمه نقدي؟','مفيش تحويل لبنك مختلف أو رد نقدي حسب السياسة. ولو متدفعتش فلوس مفيش مبلغ يرجع، وأنا مقدرش أنفّذ استرداد مالي.','ar-EG'),
qa(8,'Can a refund be paid out as cash or transferred to another bank?','There is no transfer to a different bank and no cash payout. If nothing was paid, nothing is refunded, and I cannot execute a financial refund.','en'),
qa(9,'الاشتراك يغير الحد الأدنى العام للأكل؟','الحد الأدنى العام لقيمة الأكل يفضل 50 جنيه، والاشتراك مش بيخفض أسعار الأكل.','ar-EG'),
qa(9,'Does the plan reduce menu prices or remove the general food minimum?','The subscription does not discount food prices, and the general food order minimum is 50 EGP.','en'),
qa(42,'هل صفحة الحساب في الشرح تسجلني كمستخدم فعلي؟','صفحة الحساب في الشرح مش بتسجل حساب مستخدم حقيقي. مش بطلب كلمة سر عشان أشرح سياسات الحساب.','ar-EG'),
qa(42,'Does the account page described in the explanation register a real user?','The account page in the explanation does not register a real user account. I do not request a password to explain account policies.','en'),
dict(qa(50,'هل عنوان البريد المذكور قناة أقدر أعتمد عليها لتنفيذ بلاغ؟','البريد المذكور مرجع للشرح بس ومش شغال حسب سياسة قناة الدعم. المحادثة هنا مش بتبعت بريد أو تفتح تذكرة أو توصل لموظف.','ar-EG'),ids=['demo-kb-001','demo-kb-050']),
qa(50,'Does the email reference mean this conversation opens a support case?','The email address is an explanatory reference only. This chat does not send email, open a ticket or connect to an agent.','en'),
qa(7,'الكاش اللي مدفعتوش ينفع أطلب رده مع تعويض إضافي؟','مفيش فلوس تترد عن كاش متدفعش. ومفيش تعويض زيادة على مبلغ الاسترداد المستحق.','ar-EG'),
qa(10,'إذا أوقفت التجديد فهل ألزم بفترة إضافية؟','لا توجد غرامة إلغاء أو التزام بفترة إضافية. إلغاء التجديد يوقف الخصم القادم فقط وتستمر المزايا لنهاية الفترة المدفوعة.','ar-MSA'),
qa(17,'هل حساب المدة يبدأ بمجرد فتح سلة الطعام؟','يبدأ تقدير التوصيل عند موافقة المطعم، لا عند فتح السلة. التقدير لا يعد بالوصول في دقيقة محددة.','ar-MSA'),
qa(34,'هل أستنتج من وصف قسيمة وجود رمز فعلي صالح للاستبدال؟','لا، وجود القسيمة في شرح لا يثبت وجود رمز فعلي قابل للاستخدام. أهلية الأصناف تحددها الأصناف المذكورة كمؤهلة في وصف العرض.','ar-MSA')
])
