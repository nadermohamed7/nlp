import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

// Render the real React views without a browser or a running backend.
test('chat and landing pages omit demo banners while preserving capability limits', async () => {
  const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'silent' });
  try {
    const { ChatPage } = await vite.ssrLoadModule('/components/ChatPage.tsx');
    const { ChatWidget } = await vite.ssrLoadModule('/components/ChatWidget.tsx');
    const { ChatMessage } = await vite.ssrLoadModule('/components/ChatMessage.tsx');
    const { Hero } = await vite.ssrLoadModule('/components/Hero.tsx');
    const { Footer } = await vite.ssrLoadModule('/components/Footer.tsx');
    const { COMPANY_NAME } = await vite.ssrLoadModule('/constants/demo.ts');
    const frozen = JSON.parse(await readFile('data/sft/policies_frozen.json', 'utf8'));
    assert.equal(COMPANY_NAME, frozen.company_name);
    const noop = () => {};
    const views = [
      React.createElement(ChatPage, { onNavigate: noop }),
      React.createElement(ChatWidget, { isOpen: true, setIsOpen: noop }),
      React.createElement(Hero, { onStartChat: noop, onNavigate: noop }),
      React.createElement(Footer),
      React.createElement(ChatMessage, { message: {
        role: 'model', text: 'The standard delivery fee is 20 EGP.', status: 'answered',
        language: 'en', dir: 'ltr', timestamp: new Date('2026-01-01T00:00:00Z'),
        sources: [{ id: 'demo-kb-004', source: { section: 'demo-kb-004', evidence_type: 'mock_demo_policy' } }],
      } }),
      React.createElement(ChatMessage, { message: {
        role: 'model', text: 'Not enough information.', status: 'unsupported',
        language: 'en', dir: 'ltr', timestamp: new Date('2026-01-01T00:00:00Z'),
      } }),
    ];
    const markup = views.map(view => renderToStaticMarkup(view)).join('\n');
    assert.doesNotMatch(markup, /\b(?:demo|fictional|mock)\b|ديمو|خيال|وهمي|تجريبي/i);
    assert.match(markup, /مقدرش أتابع أو أغيّر طلب/);
    assert.match(markup, /Policy 4/);
    assert.match(markup, /Not enough verified information/);
    assert.doesNotMatch(markup, /mock_demo_policy|demo-kb-004/);
    assert.ok(markup.includes(COMPANY_NAME));
    const index = await readFile('index.html', 'utf8');
    assert.doesNotMatch(index, /\b(?:demo|fictional)\b|ديمو|خيال|وهمي|تجريبي/i);
  } finally {
    await vite.close();
  }
});
