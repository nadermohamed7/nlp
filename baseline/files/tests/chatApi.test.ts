import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ChatApiError, CHAT_API_URL, chatErrorMessage, isChatReply, sendChatQuestion } from '../services/chatApi.ts';

const fixture = (overrides = {}) => ({
  answer: 'تنبيه ديمو\nنص تجريبي', abstained: false, reason: 'approved_passages_only',
  sources: [{ id: 'demo-kb-004', source: { evidence_type: 'mock_demo_policy' } }],
  retrieved_ids: ['demo-kb-004'], mock: true, data_kind: 'fictional_demo',
  company_name: 'لقمة ديمو', notice: 'تنبيه ديمو', ...overrides,
});

test('sends the exact Arabic/English question in one JSON POST and preserves metadata', async t => {
  const question = '  التوصيل بكام؟ English 123\n  ';
  let calls = 0;
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    calls++;
    assert.equal(url, CHAT_API_URL);
    assert.equal(options.method, 'POST');
    assert.equal(options.headers['Content-Type'], 'application/json');
    assert.deepEqual(JSON.parse(options.body), { question });
    return new Response(JSON.stringify(fixture()), { status: 200 });
  });
  const reply = await sendChatQuestion(question);
  assert.equal(reply.notice, 'تنبيه ديمو');
  assert.equal(reply.sources[0].id, 'demo-kb-004');
  assert.equal(calls, 1);
});

test('HTTP 200 abstention and unavailable results remain abstentions', async t => {
  for (const reason of ['no_verified_relevant_evidence', 'pipeline_unavailable:ProviderError', 'provider_disabled']) {
    t.mock.method(globalThis, 'fetch', async () => new Response(JSON.stringify(fixture({ abstained: true, reason, retrieved_ids: [] }))));
    const reply = await sendChatQuestion('سؤال');
    assert.equal(reply.abstained, true);
    assert.equal(reply.reason, reason);
    t.mock.restoreAll();
  }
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
    JSON.stringify(fixture({ answer: '' })), JSON.stringify(fixture({ notice: 'missing notice in answer' })),
    JSON.stringify(fixture({ sources: [] })), JSON.stringify(fixture({ retrieved_ids: [] }))];
  for (const body of bodies) {
    t.mock.method(globalThis, 'fetch', async () => new Response(body));
    await assert.rejects(sendChatQuestion('سؤال'), error => error instanceof ChatApiError && error.kind === 'invalid_response');
    t.mock.restoreAll();
  }
  assert.equal(isChatReply(fixture()), true);
});

test('network failures terminate with a recoverable message', async t => {
  t.mock.method(globalThis, 'fetch', async () => { throw new TypeError('connection refused'); });
  await assert.rejects(sendChatQuestion('سؤال'), error => error instanceof ChatApiError
    && error.kind === 'network' && chatErrorMessage(error).includes('FastAPI'));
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
