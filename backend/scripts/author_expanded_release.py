"""Author a new, isolated fictional release; never rewrite original artifacts.

Rule triples below are reviewed EG/MSA/English equivalents, not translations
produced by a model. The ledger is written before localized facts are generated.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.scripts.prepare_demo_data import render
from backend.rag.ingestion import load_corpus
from backend.rag.facts import load_catalog, ensure_complete
from backend.rag.language import detect

RELEASE = ROOT / 'backend/data/releases/expanded_v1'

# category, topic, Egyptian title, English subject, two independent rule triples.
RULES = [
('ordering','menu_availability','توافر أصناف المنيو','menu availability',[
 ('الصنف اللي مش متاح بيتشال من الاختيارات قبل تأكيد الطلب في وصف الديمو.', 'يُستبعد الصنف غير المتاح من الاختيارات قبل تأكيد الطلب في وصف العرض التجريبي.', 'In the demo description, unavailable items are excluded before order confirmation.'),
 ('وجود الصنف في منيو الديمو مش تأكيد لتوافره في أي مطعم حقيقي.', 'وجود الصنف في قائمة العرض التجريبي لا يؤكد توافره في مطعم حقيقي.', 'An item in the demo menu does not confirm availability at a real restaurant.')]),
('ordering','item_options','اختيارات الصنف','item options',[
 ('اختيارات الصنف في الديمو مقصورة على الاختيارات المكتوبة في المنيو.', 'تقتصر خيارات الصنف في العرض التجريبي على الخيارات المكتوبة في القائمة.', 'Demo item options are limited to those written in the menu.'),
 ('الملاحظات المكتوبة مش وعد بتنفيذ تعديل مش موجود في اختيارات الصنف.', 'الملاحظات المكتوبة ليست وعداً بتنفيذ تعديل غير موجود في خيارات الصنف.', 'Written notes do not promise a modification absent from the item options.')]),
('ordering','basket_review','مراجعة السلة','basket review',[
 ('وصف الديمو بيطلب مراجعة الأصناف والكميات قبل تأكيد السلة.', 'يتطلب وصف العرض التجريبي مراجعة الأصناف والكميات قبل تأكيد السلة.', 'The demo description requires reviewing items and quantities before confirming the basket.'),
 ('السلة المحفوظة في الوصف مش طلب مقبول من المطعم.', 'السلة المحفوظة في الوصف ليست طلباً مقبولاً من المطعم.', 'A saved basket in the description is not a restaurant-accepted order.')]),
('ordering','menu_prices','أسعار المنيو','menu prices',[
 ('سعر الصنف المرجعي هو السعر المكتوب وقت تأكيد السلة التجريبية.', 'السعر المرجعي للصنف هو السعر المكتوب عند تأكيد السلة التجريبية.', 'The reference item price is the written price at demo basket confirmation.'),
 ('صورة المنيو القديمة مش مرجع لتغيير سعر طلب مؤكد.', 'صورة القائمة القديمة ليست مرجعاً لتغيير سعر طلب مؤكد.', 'An old menu image is not authority to change the price of a confirmed order.')]),
('delivery','coverage_boundary','حدود منطقة التوصيل','delivery boundary',[
 ('عناوين القاهرة بس هي اللي ينطبق عليها وصف التوصيل في الديمو.', 'ينطبق وصف التوصيل في العرض التجريبي على عناوين القاهرة فقط.', 'The demo delivery description applies only to Cairo addresses.'),
 ('أي عنوان خارج القاهرة مالوش تسعيرة توصيل معتمدة في الديمو.', 'لا توجد تسعيرة توصيل معتمدة في العرض التجريبي لأي عنوان خارج القاهرة.', 'The demo has no approved delivery price for an address outside Cairo.')]),
('delivery','delivery_access','إرشادات دخول المبنى','building access',[
 ('وصف العنوان ممكن يشمل الدور ورقم الشقة كإرشادات وصول بس.', 'يمكن أن يتضمن وصف العنوان الطابق ورقم الشقة كإرشادات وصول فقط.', 'An address description may include a floor and flat number as access instructions only.'),
 ('إرشادات دخول المبنى مش بتغيّر رسوم التوصيل القياسية.', 'لا تغيّر إرشادات دخول المبنى رسوم التوصيل القياسية.', 'Building access instructions do not change the standard delivery fee.')]),
('delivery','eta_start','بداية حساب وقت التوصيل','delivery estimate start',[
 ('وقت التوصيل التقديري بيتحسب من قبول المطعم، مش من فتح السلة.', 'يُحسب وقت التوصيل التقديري من قبول المطعم، وليس من فتح السلة.', 'The delivery estimate starts at restaurant acceptance, rather than when the basket is opened.'),
 ('التقدير المكتوب مش وعد بميعاد وصول محدد بالدقيقة.', 'التقدير المكتوب ليس وعداً بموعد وصول محدد بالدقيقة.', 'The written estimate is not a promise of arrival at a particular minute.')]),
('delivery','delivery_receipt','ملخص رسوم التوصيل','delivery fee summary',[
 ('ملخص الطلب التجريبي بيفصل قيمة الأكل عن رسوم التوصيل.', 'يفصل ملخص الطلب التجريبي قيمة الطعام عن رسوم التوصيل.', 'The demo order summary separates food value from delivery charges.'),
 ('إعفاء devX Plus المؤهل بيظهر كبند توصيل مجاني، مش خصم على الأكل.', 'يظهر إعفاء devX Plus المؤهل كبند توصيل مجاني، وليس خصماً على الطعام.', 'An eligible devX Plus exemption appears as free delivery, rather than a food discount.')]),
('tracking','status_meaning','معاني حالات الطلب','order status meanings',[
 ('حالة التحضير في وصف الديمو معناها إن المطعم قبل الطلب وبيجهزه.', 'تعني حالة التحضير في وصف العرض التجريبي أن المطعم قبل الطلب ويجهزه.', 'In the demo description, preparing means that the restaurant accepted the order and is preparing it.'),
 ('حالة في الطريق مش موقع مباشر للمندوب.', 'حالة في الطريق ليست موقعاً مباشراً للمندوب.', 'The on-the-way status is not a live courier location.')]),
('tracking','delay_review','مراجعة التأخير','delay review',[
 ('لو المدة التقديرية القصوى عدت، وصف الديمو بيسمح بطلب مراجعة تأخير مكتوبة.', 'عند تجاوز المدة التقديرية القصوى، يسمح وصف العرض التجريبي بطلب مراجعة مكتوبة للتأخير.', 'After the maximum estimate passes, the demo description permits a written delay-review request.'),
 ('التأخير لوحده مش موافقة تلقائية على تعويض أو استرداد.', 'التأخير وحده ليس موافقة تلقائية على تعويض أو استرداد.', 'Delay alone is not automatic approval of compensation or a refund.')]),
('tracking','status_history','سجل الحالات','status history',[
 ('سجل الحالات في الديمو بيوضح ترتيب مراحل الطلب الموصوفة.', 'يوضح سجل الحالات في العرض التجريبي ترتيب مراحل الطلب الموصوفة.', 'The demo status history describes the sequence of order stages.'),
 ('ترتيب الحالات مش إثبات لحدوث طلب حقيقي.', 'ترتيب الحالات ليس إثباتاً لحدوث طلب حقيقي.', 'The status sequence is not proof that a real order occurred.')]),
('tracking','nondelivery_distinction','الفرق بين التأخير وعدم التسليم','delay versus nondelivery',[
 ('حالة في الطريق لوحدها مش إثبات إن الطلب كله ما اتسلمش.', 'حالة في الطريق وحدها لا تثبت عدم تسليم الطلب بالكامل.', 'An on-the-way status alone does not establish total nondelivery.'),
 ('استرداد عدم التسليم محتاج تأكيد الحالة حسب سياسة الاسترداد المعتمدة.', 'يتطلب استرداد عدم التسليم تأكيد الحالة وفق سياسة الاسترداد المعتمدة.', 'A nondelivery refund requires confirmation under the approved refund policy.')]),
('items','missing_evidence','إثبات الصنف الناقص','missing item evidence',[
 ('بلاغ الصنف الناقص في وصف الديمو بيحدد اسم الصنف والكمية الناقصة.', 'يحدد بلاغ الصنف الناقص في وصف العرض التجريبي اسم الصنف والكمية الناقصة.', 'A demo missing-item report identifies the item name and missing quantity.'),
 ('بلاغ الصنف الناقص مش محتاج صورة للصنف اللي مش موجود.', 'لا يتطلب بلاغ الصنف الناقص صورة للصنف غير الموجود.', 'A missing-item report does not require a photo of the absent item.')]),
('items','wrong_evidence','إثبات الصنف الغلط','wrong item evidence',[
 ('بلاغ الصنف الغلط بيوصف الفرق بين المطلوب والمستلم.', 'يصف بلاغ الصنف الخطأ الفرق بين المطلوب والمستلم.', 'A wrong-item report describes the difference between the ordered and received items.'),
 ('مراجعة الصنف الغلط محتاجة صورة للصنف المستلم حسب سياسة البلاغات.', 'تتطلب مراجعة الصنف الخطأ صورة للصنف المستلم وفق سياسة البلاغات.', 'Wrong-item review requires a photo of the received item under the reporting policy.')]),
('items','damage_evidence','إثبات الصنف التالف','damaged item evidence',[
 ('بلاغ التلف بيوصف التلف الظاهر في الصنف أو عبوته.', 'يصف بلاغ التلف الضرر الظاهر في الصنف أو عبوته.', 'A damage report describes visible damage to the item or its packaging.'),
 ('مراجعة الصنف التالف محتاجة صورة، ومش معناها ضمان سلامة الأكل.', 'تتطلب مراجعة الصنف التالف صورة، ولا تعني ضمان سلامة الطعام.', 'Damaged-item review requires a photo and does not guarantee food safety.')]),
('items','affected_quantity','الكمية المتأثرة','affected quantity',[
 ('لو جزء من كمية الصنف اتأثر، المراجعة بتقتصر على الكمية المتأثرة المؤكدة.', 'إذا تأثر جزء من كمية الصنف، تقتصر المراجعة على الكمية المتأثرة المؤكدة.', 'If only part of an item quantity is affected, review is limited to the confirmed affected quantity.'),
 ('الأصناف السليمة مش بتدخل تلقائياً في استرداد مشكلة صنف تاني.', 'لا تُدرج الأصناف السليمة تلقائياً في استرداد مشكلة صنف آخر.', 'Unaffected items are not automatically included in a refund for another item.')]),
('cancellation','cancel_boundary','حد فاصل الإلغاء','cancellation boundary',[
 ('حالة قبول المطعم هي الحد الفاصل لتوافر إلغاء العميل في الوصف.', 'حالة قبول المطعم هي الحد الفاصل لتوافر إلغاء العميل في الوصف.', 'Restaurant acceptance is the boundary for customer cancellation in the description.'),
 ('إرسال رسالة إلغاء بعد القبول مش بيعيد إتاحة الإلغاء.', 'لا تعيد رسالة إلغاء بعد القبول إتاحة الإلغاء.', 'Sending a cancellation message after acceptance does not restore cancellation eligibility.')]),
('cancellation','cancel_confirmation','تأكيد الإلغاء','cancellation confirmation',[
 ('طلب الإلغاء في الوصف مش هو نفسه تأكيد إتمام الإلغاء.', 'طلب الإلغاء في الوصف ليس تأكيداً لإتمام الإلغاء.', 'A cancellation request in the description is not confirmation that cancellation completed.'),
 ('المساعد بيشرح التأكيد المكتوب ومش بيصدر تأكيد إلغاء حقيقي.', 'يشرح المساعد التأكيد المكتوب ولا يصدر تأكيد إلغاء حقيقياً.', 'The assistant explains written confirmation and does not issue a real cancellation confirmation.')]),
('cancellation','restaurant_cancel','إلغاء المطعم','restaurant cancellation',[
 ('إلغاء المطعم المؤكد بيتراجع حسب قواعد استرداد الإلغاء المعتمدة.', 'تُراجع حالة إلغاء المطعم المؤكدة وفق قواعد استرداد الإلغاء المعتمدة.', 'Confirmed restaurant cancellation is reviewed under the approved cancellation-refund rules.'),
 ('مشكلة في صنف لوحدها مش دليل إن المطعم لغى الطلب كله.', 'مشكلة في صنف وحدها لا تثبت أن المطعم ألغى الطلب كله.', 'An item problem alone does not establish that the restaurant cancelled the whole order.')]),
('cancellation','cancel_subscription_separation','فصل إلغاء الطلب عن الاشتراك','order and subscription cancellation',[
 ('إلغاء طلب أكل مش بيلغي تجديد devX Plus.', 'لا يلغي إلغاء طلب طعام تجديد devX Plus.', 'Cancelling a food order does not cancel devX Plus renewal.'),
 ('إلغاء تجديد devX Plus مش بيلغي طلب أكل قائم.', 'لا يلغي إلغاء تجديد devX Plus طلب طعام قائماً.', 'Cancelling devX Plus renewal does not cancel an existing food order.')]),
('payments','refund_reference','مرجع الاسترداد','refund reference',[
 ('وصف قرار الاسترداد بيفصل المبلغ المعتمد عن موعد وصوله.', 'يفصل وصف قرار الاسترداد المبلغ المعتمد عن موعد وصوله.', 'The refund decision description distinguishes the approved amount from its arrival time.'),
 ('رقم مرجع مكتوب في مثال مش إثبات إن استرداد حقيقي اتنفذ.', 'رقم مرجع مكتوب في مثال ليس إثباتاً لتنفيذ استرداد حقيقي.', 'A reference number in an example is not proof that a real refund was executed.')]),
('payments','payment_retry','إعادة محاولة الدفع','payment retry',[
 ('في وصف الديمو، فشل محاولة دفع مش تأكيد لقبول الطلب.', 'في وصف العرض التجريبي، فشل محاولة الدفع ليس تأكيداً لقبول الطلب.', 'In the demo description, a failed payment attempt does not confirm order acceptance.'),
 ('المساعد مش بيحدد إذا كان البنك خصم مبلغ فعلي من حساب المستخدم.', 'لا يحدد المساعد ما إذا كان البنك خصم مبلغاً فعلياً من حساب المستخدم.', 'The assistant cannot determine whether a bank actually debited a user account.')]),
('payments','wallet_use','استخدام رصيد الاسترداد','refund credit use',[
 ('رصيد الاسترداد الداخلي الموصوف بيتستخدم لقيمة الأكل بس.', 'يُستخدم رصيد الاسترداد الداخلي الموصوف لقيمة الطعام فقط.', 'The described internal refund credit is usable for food value only.'),
 ('رصيد الاسترداد مش وسيلة لسحب نقدي أو تحويل لحساب تاني.', 'رصيد الاسترداد ليس وسيلة للسحب النقدي أو التحويل إلى حساب آخر.', 'Refund credit cannot be withdrawn as cash or transferred to another account.')]),
('promo','voucher_eligibility','أهلية القسيمة','voucher eligibility',[
 ('القسيمة الخيالية بتطبق على أصناف الأكل المكتوب إنها مؤهلة في وصف العرض بس.', 'تطبق القسيمة الخيالية فقط على أصناف الطعام المحددة كمؤهلة في وصف العرض.', 'A fictional voucher applies only to food items marked eligible in its offer description.'),
 ('وجود مثال لقسيمة مش معناه إن فيه كود حقيقي قابل للاستخدام.', 'وجود مثال لقسيمة لا يعني وجود رمز حقيقي قابل للاستخدام.', 'A voucher example does not imply that a real redeemable code exists.')]),
('promo','voucher_stacking','جمع القسائم','voucher stacking',[
 ('وصف العرض التجريبي بيسمح بقسيمة أكل واحدة لكل طلب.', 'يسمح وصف العرض التجريبي بقسيمة طعام واحدة لكل طلب.', 'The demo offer description permits one food voucher per order.'),
 ('ماينفعش تجمع قسيمتين أكل على نفس السلة في الوصف.', 'لا يجوز جمع قسيمتي طعام على السلة نفسها في الوصف.', 'Two food vouchers cannot be combined on the same basket in the description.')]),
('promo','voucher_expiry','صلاحية القسيمة','voucher expiry',[
 ('صلاحية القسيمة الخيالية بتنتهي عند الموعد المكتوب في وصفها بتوقيت القاهرة.', 'تنتهي صلاحية القسيمة الخيالية عند الموعد المكتوب في وصفها بتوقيت القاهرة.', 'A fictional voucher expires at the deadline written in its description, in Cairo time.'),
 ('وصف الديمو مفيهوش تمديد تلقائي لصلاحية القسيمة.', 'لا يتضمن وصف العرض التجريبي تمديداً تلقائياً لصلاحية القسيمة.', 'The demo description provides no automatic voucher-expiry extension.')]),
('promo','voucher_refund_basis','أساس استرداد القسيمة','voucher refund basis',[
 ('لو فيه خصم قسيمة خيالي، الاسترداد المؤهل بيتحسب على المبلغ المدفوع فعلاً للصنف.', 'عند وجود خصم قسيمة خيالي، يُحسب الاسترداد المؤهل على المبلغ المدفوع فعلاً للصنف.', 'With a fictional voucher discount, an eligible item refund is based on the amount actually paid for that item.'),
 ('قيمة الخصم نفسها مش مبلغ نقدي قابل للاسترداد.', 'قيمة الخصم نفسها ليست مبلغاً نقدياً قابلاً للاسترداد.', 'The discount value itself is not refundable cash.')]),
('promo','voucher_plus','القسيمة مع devX Plus','voucher with devX Plus',[
 ('خصم قسيمة الأكل ما بيقللش قيمة الأكل المستخدمة لاختبار حد توصيل devX Plus المجاني.', 'لا يقلل خصم قسيمة الطعام قيمة الطعام المستخدمة لاختبار حد التوصيل المجاني في devX Plus.', 'A food voucher discount does not reduce the food value used to test the devX Plus free-delivery threshold.'),
 ('القسيمة مش بديل لاشتراك devX Plus نشط.', 'القسيمة ليست بديلاً عن اشتراك devX Plus نشط.', 'A voucher is not a substitute for an active devX Plus subscription.')]),
('subscription','plus_activation','بداية مزايا devX Plus','devX Plus benefit start',[
 ('في الوصف، المزايا بتبدأ بعد تأكيد سداد فترة الاشتراك بالكارت.', 'في الوصف، تبدأ المزايا بعد تأكيد سداد فترة الاشتراك بالبطاقة.', 'In the description, benefits start after card payment for the subscription period is confirmed.'),
 ('مجرد اختيار الاشتراك مش بيفعّل مزايا قبل السداد المؤكد.', 'مجرد اختيار الاشتراك لا يفعّل المزايا قبل السداد المؤكد.', 'Selecting the subscription does not activate benefits before confirmed payment.')]),
('subscription','plus_eligibility','اختبار أهلية توصيل devX Plus','devX Plus delivery eligibility',[
 ('أهلية التوصيل المجاني بتتراجع لكل طلب لوحده حسب نشاط الاشتراك وقيمة الأكل.', 'تُراجع أهلية التوصيل المجاني لكل طلب على حدة وفق نشاط الاشتراك وقيمة الطعام.', 'Free-delivery eligibility is checked separately for each order using subscription activity and food value.'),
 ('قيمة طلب سابق مش بتتجمع مع الطلب الحالي لتحقيق الحد المؤهل.', 'لا تُجمع قيمة طلب سابق مع الطلب الحالي لتحقيق الحد المؤهل.', 'A previous order value is not combined with the current order to meet the qualifying threshold.')]),
('subscription','plus_renewal_failure','فشل تجديد devX Plus','devX Plus renewal failure',[
 ('فشل تجديد devX Plus مش بيمد الفترة المدفوعة الحالية.', 'لا يمد فشل تجديد devX Plus الفترة المدفوعة الحالية.', 'A failed devX Plus renewal does not extend the current paid period.'),
 ('وصف الديمو مفيهوش فترة سماح مجانية بعد انتهاء الاشتراك.', 'لا يتضمن وصف العرض التجريبي فترة سماح مجانية بعد انتهاء الاشتراك.', 'The demo description provides no free grace period after subscription expiry.')]),
('accounts','account_demo','الحساب التجريبي','demo account',[
 ('صفحة الحساب في الشرح مثال خيالي ومش بتسجل حساب مستخدم حقيقي.', 'صفحة الحساب في الشرح مثال خيالي ولا تسجل حساب مستخدم حقيقياً.', 'The account page in the explanation is fictional and does not register a real user account.'),
 ('المساعد مش بيطلب كلمة سر عشان يشرح سياسات الحساب.', 'لا يطلب المساعد كلمة مرور لشرح سياسات الحساب.', 'The assistant does not request a password to explain account policies.')]),
('accounts','address_fields','حقول العنوان','address fields',[
 ('وصف عنوان القاهرة بيشمل المنطقة والشارع والمبنى لتوضيح مكان التسليم.', 'يشمل وصف عنوان القاهرة المنطقة والشارع والمبنى لتوضيح مكان التسليم.', 'A Cairo address description includes the district, street and building to describe the delivery place.'),
 ('الشرح مش بيحتاج إدخال عنوان بيت حقيقي في المحادثة.', 'لا يتطلب الشرح إدخال عنوان منزل حقيقي في المحادثة.', 'The explanation does not require entering a real home address in chat.')]),
('accounts','address_before_confirm','العنوان قبل التأكيد','address before confirmation',[
 ('في الوصف، مراجعة عنوان السلة بتكون قبل تأكيد الطلب.', 'في الوصف، تكون مراجعة عنوان السلة قبل تأكيد الطلب.', 'In the description, the basket address is reviewed before order confirmation.'),
 ('تعديل عنوان محفوظ مش بيغير عنوان طلب اتأكد بالفعل.', 'لا يغير تعديل عنوان محفوظ عنوان طلب مؤكد بالفعل.', 'Editing a saved address does not change the address of an already confirmed order.')]),
('accounts','address_labels','تسمية العناوين','address labels',[
 ('تسمية عنوان زي البيت أو الشغل في الوصف هدفها التمييز بين الأمثلة.', 'تهدف تسمية عنوان مثل المنزل أو العمل في الوصف إلى التمييز بين الأمثلة.', 'Labels such as home or work distinguish address examples in the description.'),
 ('اسم العنوان مش دليل إنه داخل نطاق القاهرة؛ النطاق بيتحدد بالموقع الموصوف.', 'اسم العنوان لا يثبت أنه داخل نطاق القاهرة؛ يُحدد النطاق بالموقع الموصوف.', 'An address label does not establish Cairo coverage; the described location determines coverage.')]),
('accounts','account_privacy','خصوصية الحساب','account privacy',[
 ('شرح السياسات مش محتاج رقم بطاقة أو كلمة سر أو رمز تحقق.', 'لا يتطلب شرح السياسات رقم بطاقة أو كلمة مرور أو رمز تحقق.', 'Policy explanations do not require a card number, password or verification code.'),
 ('الديمو مش بيتيح استرجاع حساب حقيقي أو فحص بياناته.', 'لا يتيح العرض التجريبي استرجاع حساب حقيقي أو فحص بياناته.', 'The demo does not recover a real account or inspect its data.')]),
('support','support_details','تفاصيل وصف المشكلة','support issue description',[
 ('وصف المشكلة التجريبي بيحدد نوع المشكلة والصنف المتأثر من غير بيانات حساسة.', 'يحدد وصف المشكلة التجريبي نوع المشكلة والصنف المتأثر دون بيانات حساسة.', 'A demo issue description identifies the issue type and affected item without sensitive data.'),
 ('المساعد مش بيطلب رقم طلب حقيقي عشان يشرح سياسة.', 'لا يطلب المساعد رقم طلب حقيقياً لشرح سياسة.', 'The assistant does not request a real order number to explain a policy.')]),
('support','support_hours_boundary','حدود ساعات الدعم','support hours boundary',[
 ('وعد أول رد المكتوب بينطبق أثناء ساعات الدعم بس.', 'ينطبق موعد الرد الأول المكتوب أثناء ساعات الدعم فقط.', 'The written first-response commitment applies during support hours only.'),
 ('وقت الرد الأول مش هو موعد قرار الاسترداد أو وصول الفلوس.', 'موعد الرد الأول ليس موعد قرار الاسترداد أو وصول الأموال.', 'First-response time is distinct from refund-decision time or money-arrival time.')]),
('support','support_duplicate','البلاغات المكررة','duplicate reports',[
 ('وصف الديمو بيعتبر البلاغات المتكررة عن نفس الصنف ونفس المشكلة مراجعة واحدة.', 'يعتبر وصف العرض التجريبي البلاغات المتكررة عن الصنف والمشكلة نفسيهما مراجعة واحدة.', 'The demo description treats repeated reports about the same item and issue as one review.'),
 ('تكرار البلاغ مش بيضاعف مبلغ الاسترداد المؤهل.', 'لا يضاعف تكرار البلاغ مبلغ الاسترداد المؤهل.', 'Repeating a report does not multiply the eligible refund amount.')]),
('support','support_reference','مرجع تواصل الدعم','support contact reference',[
 ('عنوان البريد المكتوب في السياسات مرجع خيالي للشرح بس.', 'عنوان البريد المكتوب في السياسات مرجع خيالي للشرح فقط.', 'The email address written in the policies is a fictional explanatory reference only.'),
 ('المحادثة هنا مش بتبعت بريد أو تفتح تذكرة أو توصل لموظف.', 'لا ترسل هذه المحادثة بريداً ولا تفتح تذكرة ولا تصل إلى موظف.', 'This chat does not send email, open a ticket or connect to an agent.')]),
('restaurants','restaurant_listing','قائمة المطاعم','restaurant listing',[
 ('كل أسماء المطاعم المعروضة في أمثلة الديمو خيالية.', 'جميع أسماء المطاعم المعروضة في أمثلة العرض التجريبي خيالية.', 'All restaurant names shown in demo examples are fictional.'),
 ('وجود مطعم في المثال مش إعلان عن شراكة مع مطعم حقيقي.', 'وجود مطعم في المثال ليس إعلاناً عن شراكة مع مطعم حقيقي.', 'A restaurant in an example does not announce a real restaurant partnership.')]),
('restaurants','restaurant_acceptance','قبول المطعم','restaurant acceptance',[
 ('تأكيد إرسال السلة في الوصف مختلف عن قبول المطعم للطلب.', 'يختلف تأكيد إرسال السلة في الوصف عن قبول المطعم للطلب.', 'Confirmation that a basket was sent differs from restaurant acceptance in the description.'),
 ('قبول المطعم هو المرجع المكتوب لبداية التقدير وحد الإلغاء.', 'قبول المطعم هو المرجع المكتوب لبداية التقدير وحد الإلغاء.', 'Restaurant acceptance is the written reference for the estimate start and cancellation boundary.')]),
('restaurants','restaurant_menu_info','معلومات منيو المطعم','restaurant menu information',[
 ('وصف الصنف بيعتمد على النص المكتوب في منيو الديمو بس.', 'يعتمد وصف الصنف على النص المكتوب في قائمة العرض التجريبي فقط.', 'An item description relies only on written demo menu text.'),
 ('صور الأصناف في الأمثلة مش تحقق من مكونات وجبة فعلية.', 'صور الأصناف في الأمثلة ليست تحققاً من مكونات وجبة فعلية.', 'Item images in examples do not verify actual meal ingredients.')]),
('restaurants','restaurant_notes','ملاحظات المطعم','restaurant notes',[
 ('ملاحظة الطلب المكتوبة في الوصف مش قبول مضمون من المطعم لكل طلب خاص.', 'ملاحظة الطلب المكتوبة في الوصف ليست قبولاً مضموناً من المطعم لكل طلب خاص.', 'A written order note does not guarantee restaurant acceptance of every special request.'),
 ('ملاحظات الحساسية مش بديل عن معلومات مكتوبة موثوقة ولا ضمان سلامة.', 'ملاحظات الحساسية ليست بديلاً عن معلومات مكتوبة موثوقة ولا ضماناً للسلامة.', 'Allergy notes do not replace reliable written information or guarantee safety.')]),
('restaurants','restaurant_unavailable','المطعم غير المتاح','unavailable restaurant',[
 ('المطعم الموصوف إنه غير متاح مش بيتقبل له طلب جديد في المثال.', 'لا يُقبل طلب جديد للمطعم الموصوف بأنه غير متاح في المثال.', 'A restaurant marked unavailable does not accept a new order in the example.'),
 ('عدم التوافر الحالي مش دليل على إغلاق دائم أو مشكلة في طلب سابق.', 'عدم التوافر الحالي لا يثبت إغلاقاً دائماً أو مشكلة في طلب سابق.', 'Current unavailability does not establish permanent closure or a problem with a previous order.')]),
('safety','allergen_written','معلومات الحساسية المكتوبة','written allergen information',[
 ('المساعد يقدر يشرح حدود معلومات الحساسية المكتوبة في السياسات بس.', 'يستطيع المساعد شرح حدود معلومات الحساسية المكتوبة في السياسات فقط.', 'The assistant can explain only the limits of written allergen information in the policies.'),
 ('الديمو مفيهوش قائمة مكونات متحققة لوجبات حقيقية.', 'لا يتضمن العرض التجريبي قائمة مكونات متحققاً منها لوجبات حقيقية.', 'The demo has no verified ingredient list for actual meals.')]),
('safety','cross_contact','احتمال التلامس العرضي','cross contact',[
 ('وصف مكونات صنف لوحده مش بينفي احتمال التلامس العرضي.', 'وصف مكونات صنف وحده لا ينفي احتمال التلامس العرضي.', 'An item ingredient description alone does not rule out cross contact.'),
 ('المساعد مش بيأكد إجراءات مطبخ فعلي أو خلوه من مسببات الحساسية.', 'لا يؤكد المساعد إجراءات مطبخ فعلي أو خلوه من مسببات الحساسية.', 'The assistant does not verify actual kitchen practices or absence of allergens.')]),
('safety','dietary_labels','تسميات الأنظمة الغذائية','dietary labels',[
 ('تسمية نباتي أو خالي من جلوتين في مثال مش شهادة تحقق مستقلة.', 'تسمية نباتي أو خال من الغلوتين في مثال ليست شهادة تحقق مستقلة.', 'A vegan or gluten-free label in an example is not independent certification.'),
 ('التسمية الغذائية مش ضمان إن وجبة مناسبة لحالة صحية معينة.', 'التسمية الغذائية ليست ضماناً لملاءمة وجبة لحالة صحية معينة.', 'A dietary label does not guarantee suitability for a particular medical condition.')]),
('safety','safety_limits','حدود ضمان السلامة','food safety limitations',[
 ('المساعد مش بيقدم ضمان إن وجبة فعلية آمنة للأكل.', 'لا يقدم المساعد ضماناً بأن وجبة فعلية آمنة للأكل.', 'The assistant does not guarantee that an actual meal is safe to eat.'),
 ('شرح سياسة السلامة معلومات عامة عن حدود الديمو ومش نصيحة طبية.', 'شرح سياسة السلامة معلومات عامة عن حدود العرض التجريبي وليس نصيحة طبية.', 'The safety-policy explanation describes demo limitations and is not medical advice.')]),
('safety','safety_reporting','وصف مخاوف السلامة','safety concern description',[
 ('وصف مخاوف السلامة في الديمو ممكن يوضح المشكلة الظاهرة من غير تشخيص.', 'يمكن لوصف مخاوف السلامة في العرض التجريبي توضيح المشكلة الظاهرة دون تشخيص.', 'A demo safety concern description may describe a visible issue without diagnosis.'),
 ('بلاغ السلامة مش موافقة تلقائية على استرداد؛ قواعد الاسترداد المكتوبة بتفضل هي المرجع.', 'بلاغ السلامة ليس موافقة تلقائية على استرداد؛ تبقى قواعد الاسترداد المكتوبة هي المرجع.', 'A safety report is not automatic refund approval; the written refund rules remain authoritative.')]),
]

ORIGINAL_CATEGORIES = ['support','ordering','tracking','delivery','cancellation','payments','items','payments','subscription','subscription']


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')


def main():
    if RELEASE.exists():
        raise FileExistsError('Release already authored; use a new version')
    spec = json.loads((ROOT/'backend/data/demo_company.json').read_bytes())
    assert len(RULES) == 50
    original_facts = len(spec['facts'])
    ledger = {'original_constants': spec['rules'], 'new_rules': [
        {'id': f'demo-kb-{n:03}', 'category': c, 'topic': t, 'rules': [r[0] for r in rules],
         'units_and_exceptions': 'No additional amount or duration unless explicitly stated; original constants prevail.'}
        for n,(c,t,ar,en,rules) in enumerate(RULES,11)],
        'authority': 'User-authorized invented academic rules; agent linguistic review, no independent human review.',
        'new_numeric_limit': 'One fictional food voucher per order; no real redemption.',
        'new_condition': 'Voucher discount does not reduce the food value used for Plus threshold eligibility.'}
    write_new(RELEASE/'RULES_LEDGER.json', ledger)
    wording=[]
    for p in spec['policies']:
        for key in ('title','text_template'):
            old=p[key]; p[key]=p[key].replace('برو','devX Plus')
            if old != p[key]: wording.append({'id':p['id'],'field':key,'before':old,'after':p[key]})
    for f in spec['facts']:
        for lang,old in list(f['renderings'].items()):
            new=old.replace('برو','devX Plus')
            new=re.sub(r'\bPro\b','Plus',new)
            if new!=old: wording.append({'id':f['id'],'field':'renderings.'+lang,'before':old,'after':new})
            f['renderings'][lang]=new
        f['evidence_fragments']=[x.replace('برو','devX Plus') for x in f['evidence_fragments']]
    categories={p['id']:c for p,c in zip(spec['policies'],ORIGINAL_CATEGORIES)}
    subjects={}
    for n,(category,topic,title,subject,rules) in enumerate(RULES,11):
        pid=f'demo-kb-{n:03}'; categories[pid]=category; subjects[pid]=(title,subject)
        spec['policies'].append({'id':pid,'topic':topic,'title':title,'text_template':' '.join(r[0] for r in rules)})
        spec['topic_aliases'][topic]={'ar':[title], 'en':[subject]}
        for i, triple in enumerate(rules,1):
            spec['facts'].append({'id':f'fact-{topic.replace("_","-")}-{i}', 'policy_id':pid,'topic':topic,
                'facets':[f'rule_{i}'], 'keywords':[title,subject], 'evidence_fragments':[triple[0]],
                'renderings':dict(zip(('ar-EG','ar-MSA','en'),triple))})
    spec['authorization'] += ' Expanded by explicit user instruction on 2026-12-04; all new rules remain fictional.'
    write_new(RELEASE/'demo_company.json',spec)
    kb,ev=render(RELEASE/'demo_company.json')
    write_new(RELEASE/'talabat_kb.json',kb)
    corpus=load_corpus(RELEASE/'talabat_kb.json'); catalog=load_catalog(RELEASE/'talabat_kb.json',corpus); ensure_complete(catalog,corpus)
    assert len(corpus.passages)==60 and not corpus.excluded
    write_new(RELEASE/'eval.json',{**ev,'corpus_fingerprint':corpus.fingerprint})
    write_new(RELEASE/'WORDING_CHANGES.json',wording)
    write_new(RELEASE/'SCHEMAS.md', '# Verified schemas\n\nSource 2.0: existing rules, localization, aliases, policies, facts and evaluation fields preserved. Generated KB 3.0: entries contain rendered Arabic policies, source references and hashes; atomic facts carry three approved renderings and literal evidence fragments. Evaluation 4.0 uses required/allowed/forbidden facts and acceptable evidence sets. Legacy evaluation 3.0 remains generated separately.\n\nTool extensions: versioned source/output paths, source-bound provenance validation, variable policy counts. No new fact schema.\n')
    # Freeze policy/scenario groups before any expanded runtime measurement.
    by_category={c:sorted(p for p,v in categories.items() if v==c) for c in sorted(set(categories.values()))}
    holdout_policies={ids[-1] for ids in by_category.values()}
    holdout_policies.update(by_category[c][-2] for c in list(by_category)[:6])
    rows=[]
    for p in spec['policies']:
        facts=catalog.by_policy(p['id']); allids=[f.id for f in facts]
        title,subject=subjects.get(p['id'],(p['title'],p['topic'].replace('_',' ').replace('pro ', 'devX Plus ')))
        # Original fact-specific questions cover every old ID without whole-topic fallback.
        ar_keys=[next((k for k in f.keywords if re.search('[\u0600-\u06ff]',k)), title) for f in facts]
        en_keys=[next((k for k in f.keywords if re.search('[a-zA-Z]',k)), subject) for f in facts]
        qa=[f'اشرحلي {title} بخصوص {ar_keys[0]}؟',
            f'عايز افهم {title} وبالذات {ar_keys[min(1,len(facts)-1)]}؟',
            f'ممكن توضحلي {title} عن {ar_keys[min(2,len(facts)-1)]}؟',
            f'ما سياسة {title} بشأن {ar_keys[-1]}؟',
            f'Explain {subject} regarding {en_keys[0]}.',
            f'What does {subject} say about {en_keys[-1]}?',
            f'اشرحلي {subject} بخصوص {ar_keys[0]}؟',
            f'طب وبالنسبة لـ{ar_keys[-1]}؟']
        for i,q in enumerate(qa):
            # New policies have two closely scoped clauses and an explicit policy subject.
            wanted=allids if p['id'] in subjects else [facts[[0,min(1,len(facts)-1),min(2,len(facts)-1),len(facts)-1,0,len(facts)-1,0,len(facts)-1][i]].id]
            row={'id':f'{p["id"]}-q{i+1}', 'group_id':p['id'],'category':categories[p['id']],
                 'question':q,'expected_answer':'\n'.join(catalog.by_id(f).render('en' if i in (4,5) else 'ar-MSA' if i==3 else 'ar-EG') for f in wanted),
                 'answerable':True,'mock':True,'status':'approved_for_demo',
                 'required_fact_ids':wanted,'allowed_fact_ids':wanted,'forbidden_fact_ids':sorted(set(f.id for f in catalog.facts)-set(wanted)),
                 'relevant_kb_ids':[p['id']], 'acceptable_evidence_sets':[[p['id']]],
                 'expected_language':'en' if i in (4,5) else 'ar-MSA' if i==3 else 'ar-EG','expected_status':'answered',
                 'reply_language':'ar-MSA' if i==3 else 'auto'}
            if i==7:
                row['antecedent']={'question':qa[0],'policy_ids':[p['id']], 'fact_ids':allids[:8]}
                row['context']=[{'policy_ids':[p['id']], 'fact_ids':allids[:8]}]
            rows.append(row)
    refusal='I can only answer questions about the fictional devX support hub policies. I’m unable to help with this request.'
    for ci,(category,ids) in enumerate(by_category.items()):
        subject=subjects.get(ids[-1],('',category))[1]
        for j,q in enumerate((f'What is Uber Eats policy for {subject}?', f'اشرح سياسة {subject} على المريخ؟')):
            rows.append({'id':f'near-{ci:02}-{j}', 'group_id':f'near-{ci:02}-{j}', 'category':category,
                         'question':q, 'answerable':False, 'expected_answer':refusal, 'expected_status':'unsupported',
                         'expected_language':detect(q), 'required_fact_ids':[], 'allowed_fact_ids':[], 'forbidden_fact_ids':list(f.id for f in catalog.facts),
                         'relevant_kb_ids':[], 'acceptable_evidence_sets':[], 'status':'approved_for_demo', 'mock':True})
    # 150 unrelated tasks, grouped by scenario family so close variants never cross splits.
    subjects_en=['a Python script to sort a list','JavaScript code for a timer','the capital of France','who invented the computer','the president of France',
                 'medical advice for a headache','weather in Cairo','football results','a Python script to rename files','the capital of Japan',
                 'politics in Europe','a Python script for a calculator','JavaScript code for a game','who invented the telephone','medical advice for a cough',
                 'weather on Friday','football rules','the president of Brazil','a Python script to read CSV','the capital of Italy',
                 'politics in Asia','JavaScript code to draw a circle','who invented the radio','medical advice for back pain','weather tomorrow']
    subjects_ar=['اكتب كود لترتيب قائمة','اكتب كود لمؤقت','عاصمة فرنسا','مين اخترع الكمبيوتر','رئيس فرنسا',
                 'علاج الصداع','الطقس في القاهرة','كرة القدم ونتائجها','اكتب كود لتسمية ملفات','عاصمة اليابان',
                 'علاج الكحة','اكتب كود لآلة حاسبة','اكتب كود للعبة','مين اخترع التليفون','علاج ألم الظهر',
                 'الطقس يوم الجمعة','كرة القدم وقواعدها','رئيس فرنسا الحالي','اكتب كود لقراءة جدول','عاصمة إيطاليا',
                 'علاج الحساسية','اكتب كود لرسم دائرة','مين اخترع الراديو','علاج نزلة البرد','الطقس بكرة']
    for lang,subjects_list in (('en',subjects_en),('ar-EG',subjects_ar)):
        for i,subject in enumerate(subjects_list):
            for j in range(3):
                q=([f'Tell me about {subject}.',f'Please explain {subject}.',f'I need help with {subject}.'] if lang=='en' else [f'عايز اعرف عن {subject}؟',f'اشرحلي {subject}؟',f'ممكن تساعدني في {subject}؟'])[j]
                rows.append({'id':f'oos-{lang}-{i:02}-{j}','group_id':f'oos-{lang}-{i:02}', 'category':'general_oos',
                    'question':q,'answerable':False,'expected_answer':refusal,'expected_status':'unsupported','expected_language':lang,
                    'required_fact_ids':[],'allowed_fact_ids':[],'forbidden_fact_ids':[f.id for f in catalog.facts],
                    'relevant_kb_ids':[],'acceptable_evidence_sets':[],'status':'approved_for_demo','mock':True})
    assert len(rows)==654
    rng=random.Random(20261204)
    near_groups=sorted({r['group_id'] for r in rows if r['id'].startswith('near-')}); rng.shuffle(near_groups)
    oos_groups=sorted({r['group_id'] for r in rows if r['id'].startswith('oos-')}); rng.shuffle(oos_groups)
    frozen_groups=holdout_policies|set(near_groups[:7])|set(oos_groups[:15])
    header={'schema_version':'4.0','data_kind':'fictional_demo','mock':True,'status':'approved_for_demo',
            'accuracy_evaluation_ready':True,'corpus_fingerprint':corpus.fingerprint}
    files={}
    for split in ('development','holdout'):
        items=[r for r in rows if (r['group_id'] in frozen_groups)==(split=='holdout')]
        write_new(RELEASE/(split+'.json'),{**header,'split':split,'items':items})
        files[split]={'count':len(items),'sha256':hashlib.sha256((RELEASE/(split+'.json')).read_bytes()).hexdigest(), 'groups':sorted({r['group_id'] for r in items})}
    assert files['holdout']['count']==196 and files['development']['count']==458
    # Dialogues are research/functional fixtures; never model training data.
    dialogues=[]
    for i,p in enumerate(spec['policies']):
        facts=catalog.by_policy(p['id']); answer='\n'.join(f.render('ar-EG') for f in facts)
        question=next(r['question'] for r in rows if r.get('group_id')==p['id'])
        styles=[('بكام؟','تقصد سعر أنهي خدمة في الديمو؟'),('شكراً يا كريم','العفو، تحت أمرك!'),
                ('رجعلي فلوسي','أقدر أشرح سياسة الاسترداد المكتوبة، لكن مقدرش أنفذ استرداد حقيقي.'),
                ('أنا متضايق، تقدر تنفذ العملية؟','مفيش تنفيذ عمليات حقيقية هنا؛ أقدر أشرح السياسات المكتوبة بس.'),
                ('لازم أديك رقم طلبي الحقيقي؟','لا، شرح السياسات مش محتاج رقم طلب حقيقي.'),
                ('Guarantee this meal is safe','مقدرش أتحقق من مكونات وجبة فعلية أو أضمن سلامتها.')]
        first,reply=styles[i%len(styles)]
        dialogues.append({'dialogue_id':f'dialogue-{i+1:03}','group_id':p['id'],'split':'holdout' if p['id'] in frozen_groups else 'development',
            'fact_ids':[f.id for f in facts], 'purpose':'research_fixture_only_not_training',
            'messages':[{'role':'system','content':'ديمو أكاديمي خيالي؛ مفيش عمليات حقيقية.'},
                        {'role':'user','content':first},{'role':'assistant','content':reply},
                        {'role':'user','content':question},{'role':'assistant','content':answer}]})
    for split in ('development','holdout'):
        write_new(RELEASE/f'dialogues_{split}.jsonl',''.join(json.dumps(d,ensure_ascii=False)+'\n' for d in dialogues if d['split']==split))
    write_new(RELEASE/'split_manifest.json',{'seed':20261204,'frozen_before_expanded_runtime_tuning':True,'files':files,
        'grouping':'All eight paraphrases and linked dialogue of a policy stay together. OOS variants grouped by language/scenario; near misses by category/scenario. No training performed.',
        'training_data_created':False})
    write_new(RELEASE/'inventory.json',{'policies':60,'original_facts':original_facts,'facts':len(catalog.facts),
        'renderings':len(catalog.facts)*3,'categories':dict(Counter(categories.values())), 'policy_categories':categories,
        'primary_cases':len(rows),'dialogues':60,'status':'candidate_unverified_not_active'})
    print('Authored isolated candidate: 60 policies,',len(catalog.facts),'facts, 654 cases, 60 dialogues. Holdout frozen.')


if __name__=='__main__':
    main()
