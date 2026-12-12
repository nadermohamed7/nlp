import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { CHAT_GREETING, DEMO_NOTICE } from '../constants/demo';
import { chatErrorMessage, guessLanguage, sendChatQuestion } from '../services/chatApi';
import type { ChatContextTurn } from '../services/chatApi';
import type { Language, Message, ReplyLanguage } from '../types';

export function useTextChat() {
  const [messages, setMessages] = useState<Message[]>([
    { role: 'model', text: CHAT_GREETING, status: 'answered', language: 'ar-EG', dir: 'rtl', timestamp: new Date() },
  ]);
  const [inputValue, setInputValue] = useState('');
  const [replyLanguage, setReplyLanguage] = useState<ReplyLanguage>('auto');
  const [isLoading, setIsLoading] = useState(false);
  const [notice, setNotice] = useState(DEMO_NOTICE);
  const [noticeLanguage, setNoticeLanguage] = useState<Language>('ar-EG');
  const pending = useRef(false);
  const activeRequest = useRef<AbortController | null>(null);
  const context = useRef<ChatContextTurn[]>([]);

  useEffect(() => () => {
    activeRequest.current?.abort();
    activeRequest.current = null;
  }, []);

  const handleSendMessage = async (event?: FormEvent) => {
    event?.preventDefault();
    if (!inputValue.trim() || pending.current) return;
    pending.current = true; // Synchronous guard also catches rapid submits before React rerenders.
    const question = inputValue;
    const askedLanguage: Language = replyLanguage === 'auto' ? guessLanguage(question) : replyLanguage;
    const controller = new AbortController();
    activeRequest.current = controller;
    setInputValue('');
    setIsLoading(true);
    setMessages(prev => [...prev, {
      role: 'user', text: question, timestamp: new Date(), language: askedLanguage,
      dir: askedLanguage === 'en' ? 'ltr' : 'rtl',
    }]);
    try {
      const reply = await sendChatQuestion(question, { replyLanguage, signal: controller.signal, context: context.current });
      if (activeRequest.current !== controller) return;
      if ((reply.status === 'answered' || reply.status === 'partial') && reply.fact_ids.length) {
        context.current = [...context.current, { policy_ids: reply.retrieved_ids.slice(0, 8), fact_ids: reply.fact_ids.slice(0, 8) }].slice(-4);
      }
      setNotice(reply.notice);
      setNoticeLanguage(reply.language);
      setMessages(prev => [...prev, {
        role: 'model', text: reply.answer, timestamp: new Date(), status: reply.status,
        language: reply.language, dir: reply.dir, sources: reply.sources,
        missing: reply.missing,
      }]);
    } catch (error) {
      if (activeRequest.current !== controller) return;
      setMessages(prev => [...prev, {
        role: 'model', text: chatErrorMessage(error, askedLanguage), status: 'error',
        language: askedLanguage, dir: askedLanguage === 'en' ? 'ltr' : 'rtl',
        timestamp: new Date(),
      }]);
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        pending.current = false;
        setIsLoading(false);
      }
    }
  };

  const resetConversation = () => {
    activeRequest.current?.abort();
    activeRequest.current = null;
    pending.current = false;
    context.current = [];
    setMessages([{ role: 'model', text: CHAT_GREETING, status: 'smalltalk', language: 'ar-EG', dir: 'rtl', timestamp: new Date() }]);
    setInputValue('');
    setIsLoading(false);
  };

  return {
    messages, inputValue, setInputValue, isLoading, notice, noticeLanguage,
    replyLanguage, setReplyLanguage, handleSendMessage, resetConversation,
  };
}
