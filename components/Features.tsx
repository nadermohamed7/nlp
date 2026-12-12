import React from 'react';
import { FeatureItem } from '../types';
import { Icon, IconName } from './Icon';

const features: FeatureItem[] = [
  {
    title: 'إجابات عن السياسات',
    description: 'اسأل عن الطلبات أو التوصيل أو الدفع وغيرها. المساعد يشرح السياسات لكنه لا ينفّذ العمليات.',
    icon: 'bolt',
  },
  {
    title: 'حقائق معتمدة',
    description: 'كل إجابة من حقائق وسياسات مكتوبة مسبقاً، والمصادر المعتمدة بتظهر مع الرسالة.',
    icon: 'shield',
  },
  {
    title: 'ثلاث لغات',
    description: 'مصري وفصحى وإنجليزي، مع اختيار لغة الرد أو تركها تلقائية حسب السؤال.',
    icon: 'globe',
  },
];

export const Features: React.FC = () => {
  return (
    <section id="features" className="py-24 bg-white">
      <div className="container mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">ليه تجرب أسامة؟</h2>
          <p className="text-gray-500 max-w-2xl mx-auto">إجابات واضحة من السياسات والحقائق المكتوبة</p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <div key={index} className="group p-8 rounded-3xl bg-gray-50 border border-gray-100 hover:bg-white hover:shadow-2xl hover:shadow-orange-500/10 hover:-translate-y-2 transition-all duration-300">
              <div className="w-16 h-16 bg-white rounded-2xl shadow-sm flex items-center justify-center text-[#FF5A00] mb-6 group-hover:scale-110 group-hover:bg-[#FF5A00] group-hover:text-white transition-all duration-300">
                <Icon name={feature.icon as IconName} className="w-8 h-8" />
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-3">{feature.title}</h3>
              <p className="text-gray-600 leading-relaxed">{feature.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
