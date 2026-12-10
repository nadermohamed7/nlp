import React from 'react';
import { FeatureItem } from '../types';

const features: FeatureItem[] = [
  {
    title: "شات محلي",
    description: "الرد بييجي من الخدمة المحلية لما FastAPI وOllama يكونوا شغالين.",
    icon: "fa-bolt"
  },
  {
    title: "تقنية RAG الذكية",
    description: "بيبحث في السياسات الوهمية المكتوبة؛ معندوش تاريخ أوردراتك أو بيانات لحظية.",
    icon: "fa-brain"
  },
  {
    title: "أسئلة بالمصري",
    description: "اسأل بالمصري عن الديمو؛ الإجابات من نصوص السياسات التجريبية فقط.",
    icon: "fa-comments"
  }
];

export const Features: React.FC = () => {
  return (
    <section id="features" className="py-24 bg-white">
      <div className="container mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">ليه تختار كريم؟</h2>
          <p className="text-gray-500 max-w-2xl mx-auto">تكنولوجيا متطورة صممت خصيصاً عشان راحتك وتوفير وقتك</p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <div key={index} className="group p-8 rounded-3xl bg-gray-50 border border-gray-100 hover:bg-white hover:shadow-2xl hover:shadow-orange-500/10 hover:-translate-y-2 transition-all duration-300">
              <div className="w-16 h-16 bg-white rounded-2xl shadow-sm flex items-center justify-center text-[#FF5A00] text-3xl mb-6 group-hover:scale-110 group-hover:bg-[#FF5A00] group-hover:text-white transition-all duration-300">
                <i className={`fa-solid ${feature.icon}`}></i>
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-3">{feature.title}</h3>
              <p className="text-gray-600 leading-relaxed">
                {feature.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
