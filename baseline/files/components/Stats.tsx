import React from 'react';
import { StatItem } from '../types';

const stats: StatItem[] = [
  { count: "10", label: "فقرات سياسات وهمية", icon: "fa-check-double" },
  { count: "محلي", label: "تشغيل النموذج على جهازك", icon: "fa-heart" },
  { count: "ديمو", label: "مش خدمة عملاء حقيقية", icon: "fa-clock" },
];

export const Stats: React.FC = () => {
  return (
    <section id="stats" className="py-20 bg-gray-900 text-white relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute top-0 left-0 w-full h-full overflow-hidden opacity-10">
         <div className="absolute top-[-50%] left-[-20%] w-[500px] h-[500px] bg-[#FF5A00] rounded-full blur-[120px]"></div>
         <div className="absolute bottom-[-50%] right-[-20%] w-[500px] h-[500px] bg-purple-600 rounded-full blur-[120px]"></div>
      </div>

      <div className="container mx-auto px-6 relative z-10">
        <div className="grid md:grid-cols-3 gap-8 text-center divide-y md:divide-y-0 md:divide-x md:divide-x-reverse divide-gray-700">
          {stats.map((stat, index) => (
            <div key={index} className="py-8 md:py-0">
              <div className="text-[#FF5A00] text-4xl mb-4 opacity-80">
                <i className={`fa-solid ${stat.icon}`}></i>
              </div>
              <div className="text-5xl font-black mb-2 tracking-tight">{stat.count}</div>
              <div className="text-gray-400 font-medium text-lg">{stat.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
