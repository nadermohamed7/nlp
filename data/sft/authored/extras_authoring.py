"""Helpers for saving manually authored extra conversations."""
import json
from pathlib import Path

PATH = Path(__file__).with_name('extras.json')

# Reusable openings only. Add the relevant policy in a second sentence where applicable.
NO_LIVE = {
    'ar-EG': [
        'مقدرش أوصل لبيانات طلبك أو أنفذ حاجة على حسابك من هنا.',
        'معنديش وصول مباشر لطلباتك أو حسابك، فمش هقدر أعمل ده.',
        'مش هقدر أراجع بيانات حسابك أو أنفذ الإجراء ده من المحادثة.',
        'من هنا مقدرش أتابع طلباتك أو أغيّر حاجة في حسابك.',
        'مقدرش أفتح بياناتك أو أنفذ طلبك بشكل مباشر.',
        'معنديش طريقة أشوف حسابك أو أعمل الخطوة دي بنفسي.',
        'مقدرش أتأكد من بياناتك أو أتعامل مع طلبك مباشرة من هنا.',
    ],
    'ar-MSA': [
        'لا أستطيع الوصول إلى طلبك أو تنفيذ إجراء على حسابك من هنا.',
        'ليس لدي وصول مباشر إلى بيانات حسابك، لذلك لا يمكنني تنفيذ هذا الطلب.',
        'لا يمكنني فحص سجلك أو تعديل حسابك عبر هذه المحادثة.',
        'لا أملك صلاحية متابعة طلباتك أو إجراء تغييرات على حسابك.',
        'لا أستطيع فتح بياناتك أو تنفيذ الإجراء نيابة عنك.',
        'لا يمكنني الاطلاع على حسابك أو اتخاذ هذه الخطوة بنفسي.',
        'لا أستطيع التحقق من بياناتك أو التعامل مع طلبك مباشرة.',
    ],
    'en': [
        "I can't access your order or make changes to your account here.",
        "I don't have live access to your account, so I can't do that.",
        "I can't inspect your records or carry out that action in this chat.",
        "I don't have access to customer accounts or the ability to take that action.",
        "I can't open your account or carry out the request directly.",
        "I can't see your private records or take that step on your behalf.",
        "I'm unable to check your account or act on your order from here.",
    ],
}
ANSWERS = {
    'refusal_oos': {
        'ar-EG': 'معنديش معلومات مؤكدة عن الموضوع ده؛ أقدر أساعدك في سياسات الشركة بس.',
        'ar-MSA': 'لا تتوفر لدي معلومات مؤكدة عن هذا الموضوع؛ أستطيع المساعدة في سياسات الشركة فقط.',
        'en': 'I do not have confirmed information on that topic. I can help with company policies only.',
    },
    'refusal_uncovered': {
        'ar-EG': 'معنديش معلومات مؤكدة عن النقطة دي في السياسات المتاحة، فمش هقدر أديك تفاصيل من عندي.',
        'ar-MSA': 'لا تتوفر لدي معلومات مؤكدة عن هذه النقطة في السياسات المتاحة، ولا أستطيع تقديم تفاصيل غير موثقة.',
        'en': 'I do not have confirmed information about that point in the available policies, so I cannot provide unsupported details.',
    },
}


def group(typ, lang, questions, split='train'):
    result = []
    for i, question in enumerate(questions.split('|')):
        answer = NO_LIVE[lang][i % len(NO_LIVE[lang])] if typ == 'no_live_access' else ANSWERS[typ][lang]
        result.append(dict(q=question, a=answer, type=typ, lang=lang, split=split))
    return result


def save(name, rows):
    Path(__file__).with_name(name + '.json').write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8'
    )


def combine():
    rows = []
    for f in sorted(PATH.parent.glob('extra_*.json')):
        rows.extend(json.loads(f.read_text(encoding='utf-8')))
    PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Saved extras:', len(rows))


if __name__ == '__main__':
    combine()
