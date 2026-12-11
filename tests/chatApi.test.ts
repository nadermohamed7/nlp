import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ChatApiError, CHAT_API_URL, chatErrorMessage, guessLanguage, isChatReply, sendChatQuestion } from '../services/chatApi.ts';
import { sourceLabel } from '../services/sourceLabels.ts';

const notice = 'ديمو خيالي لشركة devX support hub؛ مش شركة حقيقية.';
const fixture = (overrides = {}) => ({
  answer: 'التوصيل 20 جنيه.', abstained: false, reason: 'approved_facts_only',
  sources: [{ id: 'demo-kb-004', source: { evidence_type: 'mock_demo_policy', section: 'demo-kb-004' } }],
  retrieved_ids: ['demo-kb-004'], fact_ids: ['fact-delivery-fee'],
  status: 'answered', partial: false, missing: [],
  language: 'ar-EG', detected_language: 'ar-EG', dir: 'rtl',
  mock: true, data_kind: 'fictional_demo',
  company_name: 'devX support hub', notice, ...overrides,
});
const abstention = (overrides = {}) => fixture({
  answer: 'مفيش معلومة كافية.', abstained: true, reason: 'unsupported_by_demo_policies',
  sources: [], retrieved_ids: [], fact_ids: [], status: 'unsupported', ...overrides,
});

test('the browser uses a same-origin API and friendly source labels', () => {
  assert.equal(CHAT_API_URL, '/api/chat');
  assert.equal(sourceLabel('demo-kb-004', 'en', 0), 'Policy 4');
  assert.equal(sourceLabel('demo-kb-007', 'ar-EG', 1), 'السياسة 7');
  assert.equal(sourceLabel('unexpected-id', 'en', 2), 'Reference 3');
});

test('smalltalk is a successful source-free reply with a strict contract', () => {
  const reply = fixture({ status: 'smalltalk', reason: 'smalltalk:greeting', sources: [], retrieved_ids: [], fact_ids: [] });
  assert.equal(isChatReply(reply), true);
  assert.equal(isChatReply({ ...reply, abstained: true }), false);
  assert.equal(isChatReply({ ...reply, fact_ids: ['fabricated'] }), false);
  assert.equal(isChatReply({ ...reply, missing: ['detail'] }), false);
});

test('validated reference-only context is forwarded separately from the question', async t => {
  const context = [{ policy_ids: ['demo-kb-009'], fact_ids: ['fact-pro-price'] }];
  t.mock.method(globalThis, 'fetch', async (_url, options) => {
    assert.deepEqual(JSON.parse(options.body), { question: 'وبكام؟', reply_language: 'auto', context });
    return new Response(JSON.stringify(fixture()));
  });
  await sendChatQuestion('وبكام؟', { context });
});

test('sends the exact Arabic/English question and reply_language in one JSON POST', async t => {
  const question = '  التوصيل بكام؟ English 123\n  ';
  let calls = 0;
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    calls++;
    assert.equal(url, CHAT_API_URL);
    assert.equal(options.method, 'POST');
    assert.equal(options.headers['Content-Type'], 'application/json');
    assert.deepEqual(JSON.parse(options.body), { question, reply_language: 'auto' });
    return new Response(JSON.stringify(fixture()), { status: 200 });
  });
  const reply = await sendChatQuestion(question);
  assert.equal(reply.notice, notice);
  assert.equal(reply.sources[0].id, 'demo-kb-004');
  assert.equal(reply.fact_ids[0], 'fact-delivery-fee');
  assert.equal(reply.language, 'ar-EG');
  assert.equal(calls, 1);
});

test('explicit reply language is forwarded to the API', async t => {
  t.mock.method(globalThis, 'fetch', async (_url, options) => {
    assert.deepEqual(JSON.parse(options.body), { question: 'How much?', reply_language: 'ar-MSA' });
    return new Response(JSON.stringify(fixture({
      answer: 'رسوم التوصيل 20 جنيهاً.', language: 'ar-MSA', dir: 'rtl',
    })));
  });
  const reply = await sendChatQuestion('How much?', { replyLanguage: 'ar-MSA' });
  assert.equal(reply.language, 'ar-MSA');
  assert.equal(reply.dir, 'rtl');
});

test('English answers are LTR and retain separate provenance metadata', async t => {
  const english = fixture({
    answer: 'Delivery is 20 EGP.',
    notice: 'Fictional demo for devX support hub; not a real company.',
    language: 'en', detected_language: 'en', dir: 'ltr',
  });
  assert.equal(isChatReply(english), true);
  t.mock.method(globalThis, 'fetch', async () => new Response(JSON.stringify(english)));
  const reply = await sendChatQuestion('How much is delivery?');
  assert.equal(reply.dir, 'ltr');
  assert.equal(reply.language, 'en');
});

test('HTTP 200 abstention and unavailable results remain abstentions', async t => {
  for (const reason of ['no_verified_relevant_evidence', 'pipeline_unavailable:ProviderError', 'provider_disabled']) {
    t.mock.method(globalThis, 'fetch', async () => new Response(JSON.stringify(abstention({
      reason, status: reason === 'pipeline_unavailable:ProviderError' || reason === 'provider_disabled' ? 'unavailable' : 'unsupported',
    }))));
    const reply = await sendChatQuestion('سؤال');
    assert.equal(reply.abstained, true);
    assert.equal(reply.reason, reason);
    assert.deepEqual(reply.sources, []);
    t.mock.restoreAll();
  }
});

test('partial answers keep sources and missing parts', () => {
  const partial = fixture({ status: 'partial', partial: true, missing: ['هل فيه خصم للطلبة؟'] });
  assert.equal(isChatReply(partial), true);
  assert.deepEqual(partial.sources.map(source => source.id), ['demo-kb-004']);
  assert.deepEqual(partial.missing, ['هل فيه خصم للطلبة؟']);
});

test('422 and 500 are explicit typed failures with understandable messages', async t => {
  for (const status of [422, 500]) {
    t.mock.method(globalThis, 'fetch', async () => new Response('{"detail":"error"}', { status }));
    await assert.rejects(sendChatQuestion('سؤال'), error => error instanceof ChatApiError
      && error.kind === (status === 422 ? 'validation' : 'server') && !!chatErrorMessage(error));
    t.mock.restoreAll();
  }
});

test('malformed JSON and unsafe or incomplete response shapes are rejected', async t => {
  const bodies = ['not JSON', JSON.stringify({}), JSON.stringify(fixture({ mock: false })),
    JSON.stringify(fixture({ answer: '' })), JSON.stringify(fixture({ notice: '' })),
    JSON.stringify(fixture({ sources: [] })), JSON.stringify(fixture({ retrieved_ids: [] })),
    JSON.stringify(fixture({ language: 'fr' })), JSON.stringify(fixture({ language: 'en', dir: 'rtl' })),
    JSON.stringify(fixture({ status: 'answered', partial: true })), JSON.stringify(fixture({ status: 'bogus' })),
    JSON.stringify(fixture({ missing: [42] })), JSON.stringify(abstention({ sources: [{ id: 'x', source: {} }] }))];
  for (const body of bodies) {
    t.mock.method(globalThis, 'fetch', async () => new Response(body));
    await assert.rejects(sendChatQuestion('سؤال'), error => error instanceof ChatApiError && error.kind === 'invalid_response');
    t.mock.restoreAll();
  }
  assert.equal(isChatReply(fixture()), true);
  assert.equal(isChatReply(abstention()), true);
});

test('network failures terminate with a recoverable message in the requested language', async t => {
  t.mock.method(globalThis, 'fetch', async () => { throw new TypeError('connection refused'); });
  await assert.rejects(sendChatQuestion('سؤال'), error => error instanceof ChatApiError
    && error.kind === 'network' && chatErrorMessage(error).includes('خدمة'));
  assert.match(chatErrorMessage(new ChatApiError('network'), 'en'), /cannot reach the service/i);
  assert.doesNotMatch(chatErrorMessage(new ChatApiError('network'), 'en'), /127\.0\.0\.1|localhost/);
});

test('timeout aborts the request rather than waiting forever', async t => {
  t.mock.method(globalThis, 'fetch', (_url, options) => new Promise((_resolve, reject) => {
    options.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
  }));
  await assert.rejects(sendChatQuestion('سؤال', { timeoutMs: 5 }), error => error instanceof ChatApiError && error.kind === 'timeout');
});

test('invalid local input never makes a fetch request', async t => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => { throw new Error('must not be called'); });
  for (const question of [' \n\t', 'x'.repeat(2001)]) {
    await assert.rejects(sendChatQuestion(question), error => error instanceof ChatApiError && error.kind === 'validation');
  }
  assert.equal(fetchMock.mock.callCount(), 0);
});

test('client language guess mirrors the documented fallback for errors', () => {
  assert.equal(guessLanguage('How much is delivery?'), 'en');
  assert.equal(guessLanguage('ما هي رسوم التوصيل وكم تستغرق؟'), 'ar-MSA');
  assert.equal(guessLanguage('ما تكلفة الإرجاع؟'), 'ar-MSA');
  assert.equal(guessLanguage('التوصيل بكام؟'), 'ar-EG');
  assert.equal(guessLanguage('delivery بكام؟'), 'ar-EG');
});
