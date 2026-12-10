import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { CHAT_GREETING, DEMO_NOTICE } from '../constants/demo';
import { chatErrorMessage, sendChatQuestion } from '../services/chatApi';
import type { Message } from '../types';

export function useTextChat() {
  const [messages, setMessages] = useState<Message[]>([
    { role: 'model', text: CHAT_GREETING, timestamp: new Date() },
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [notice, setNotice] = useState(DEMO_NOTICE);
  const pending = useRef(false);
  const activeRequest = useRef<AbortController | null>(null);

  useEffect(() => () => {
    activeRequest.current?.abort();
    activeRequest.current = null;
  }, []);

  const handleSendMessage = async (event?: FormEvent) => {
    event?.preventDefault();
    if (!inputValue.trim() || pending.current) return;
    pending.current = true; // Synchronous guard also catches rapid submits before React rerenders.
    const question = inputValue;
    const controller = new AbortController();
    activeRequest.current = controller;
    setInputValue('');
    setIsLoading(true);
    setMessages(prev => [...prev, { role: 'user', text: question, timestamp: new Date() }]);
    try {
      const reply = await sendChatQuestion(question, { signal: controller.signal });
      if (activeRequest.current !== controller) return;
      setNotice(reply.notice);
      const unavailable = reply.abstained && (reply.reason.startsWith('pipeline_unavailable:') || reply.reason === 'provider_disabled');
      setMessages(prev => [...prev, {
        role: 'model', text: reply.answer, timestamp: new Date(),
        status: unavailable ? 'unavailable' : reply.abstained ? 'abstention' : 'answer',
      }]);
    } catch (error) {
      if (activeRequest.current !== controller) return;
      setMessages(prev => [...prev, { role: 'model', text: chatErrorMessage(error), status: 'error', timestamp: new Date() }]);
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        pending.current = false;
        setIsLoading(false);
      }
    }
  };

  return { messages, inputValue, setInputValue, isLoading, notice, handleSendMessage };
}

export function messageStatus(status: Message['status']): string | null {
  if (status === 'abstention') return 'مفيش معلومة كافية في سياسات الديمو للسؤال ده';
  if (status === 'unavailable') return 'الخدمة المحلية غير متاحة — شغّل FastAPI وOllama وجرّب تاني';
  if (status === 'error') return 'تعذر إرسال السؤال — تقدر تجرب تاني';
  return null;
}
