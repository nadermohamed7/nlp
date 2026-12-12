import { company_name, disclaimer } from '../data/sft/policies_frozen.json';

// The frozen policy source is the single source of truth for the company name.
export const COMPANY_NAME = company_name;
export const DEMO_NOTICE = disclaimer;
export const CHAT_GREETING =
  `أهلاً! أنا أسامة، مساعد ${COMPANY_NAME}. أقدر أشرح السياسات، لكن مقدرش أتابع أو أغيّر طلب، أنفذ استرداد، أو أوصّلك بالدعم من هنا.`;
