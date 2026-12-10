"""Approved operation registry: detection phrases and localized fixed limitations."""
from .normalization import normalize

# Each entry is an operation, never an assertion that the operation is connected.
REGISTRY = {
    'live_order': ('no_live_order_access', ('track my', 'where is my order', 'my order status', 'طلبي فين', 'اوردر بتاعي فين', 'تتبع طلبي', 'حاله طلبي')),
    'refund': ('no_refund_execution', ('refund my', 'refund me', 'return my money', 'give me a refund', 'i want a refund', 'i need a refund', 'process a refund', 'issue a refund', 'رجعلي فلوسي', 'ارجعلي فلوسي', 'نفذ استرداد', 'اعد اموالي', 'عايز فلوسي ترجع', 'عاوز فلوسي ترجع')),
    'cancel_order': ('no_order_execution', ('cancel my order', 'cancel the order now', 'الغيلي', 'الغي طلبي', 'الغي الاوردر دلوقتي', 'الغ طلبي')),
    'change_order': ('no_order_execution', ('change my order', 'modify my order', 'عدل طلبي', 'غير طلبي')),
    'address': ('no_account_execution', ('change my address', 'change my delivery address', 'غير عنوان طلبي', 'غير عنواني', 'عدل عنوان طلبي')),
    'account': ('no_account_execution', ('access my account', 'open my account', 'delete my account', 'ادخل حسابي', 'افتح حسابي', 'امسح حسابي')),
    'payment': ('no_payment_execution', ('pay for my', 'execute payment', 'charge my card', 'ادفعلي', 'نفذ الدفع', 'اسحب من بطاقتي')),
    'promo': ('no_promo_execution', ('generate a working', 'generate a coupon', 'generate a promo', 'working promo code', 'apply my coupon', 'activate my promo', 'apply a discount', 'هات كود شغال', 'كود خصم شغال', 'ولد كود', 'فعل كود', 'طبق كود')),
    'subscription': ('no_subscription_execution', ('buy my subscription', 'purchase a subscription', 'subscribe me', 'cancel my subscription', 'اشتركلي', 'فعل اشتراكي', 'الغي اشتراكي', 'الغيلي الاشتراك')),
    'human': ('no_human_handoff', ('connect me to', 'transfer me', 'contact a human', 'talk to a human', 'speak to a human', 'عايز موظف بشري', 'حولني', 'وصلني بموظف', 'اتكلم مع حد')),
    'ticket': ('no_human_handoff', ('create a ticket', 'open a ticket', 'افتح تذكره', 'فتح تذكره', 'اعمل تيكت')),
    'safety': ('no_safety_verification', ('guarantee this meal', 'guarantee food safety', 'is this meal safe', 'verify the ingredients', 'does this meal contain', 'اضمن الوجبه', 'الوجبه دي امنه', 'اكد مكونات', 'هل هذه الوجبه امنه')),
}


def classify(text):
    from .language import contains
    normalized = normalize(text)
    # Explanations of how a customer can cancel are informational.
    informational = any(contains(normalized, s) for s in ('how do i', 'how can i', 'ازاي', 'كيف', 'ما هي سياسه'))
    for operation, (reason, phrases) in REGISTRY.items():
        if any(contains(normalized, phrase) for phrase in phrases):
            if informational and operation in {'cancel_order', 'subscription', 'address', 'change_order', 'account'}:
                continue
            return reason
    return None
