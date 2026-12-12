import React, { useEffect, useState } from 'react';
import { StatItem } from '../types';
import { Icon, IconName } from './Icon';

export const Stats: React.FC = () => {
  const [counts, setCounts] = useState<{ policies: number; facts: number } | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/health', { signal: controller.signal })
      .then(async response => {
        if (!response.ok) return;
        const info = await response.json();
        if (Number.isInteger(info.policy_count) && info.policy_count > 0
            && Number.isInteger(info.fact_count) && info.fact_count > 0) {
          setCounts({ policies: info.policy_count, facts: info.fact_count });
        }
      })
      .catch(() => {});
    return () => controller.abort();
  }, []);
  const stats: StatItem[] = [
    { count: counts ? String(counts.policies) : '—', label: 'سياسات معتمدة', icon: 'check-double' },
    { count: counts ? String(counts.facts) : '—', label: 'حقيقة ذرية قابلة للاستشهاد', icon: 'shield' },
    { count: '3', label: 'لغات رد: مصري وفصحى وإنجليزي', icon: 'globe' },
  ];
  return (
    <section id="stats" className="py-20 bg-gray-900 text-white relative overflow-hidden">
      <div className="absolute top-0 left-0 w-full h-full overflow-hidden opacity-10">
        <div className="absolute top-[-50%] left-[-20%] w-[500px] h-[500px] bg-[#FF5A00] rounded-full blur-[120px]" />
        <div className="absolute bottom-[-50%] right-[-20%] w-[500px] h-[500px] bg-purple-600 rounded-full blur-[120px]" />
      </div>

      <div className="container mx-auto px-6 relative z-10">
        <div className="grid md:grid-cols-3 gap-8 text-center divide-y md:divide-y-0 md:divide-x md:divide-x-reverse divide-gray-700">
          {stats.map((stat, index) => (
            <div key={index} className="py-8 md:py-0 flex flex-col items-center">
              <div className="text-[#FF5A00] mb-4 opacity-80">
                <Icon name={stat.icon as IconName} className="w-10 h-10" />
              </div>
              <div className="text-5xl font-black mb-2 tracking-tight" dir="ltr">{stat.count}</div>
              <div className="text-gray-400 font-medium text-lg">{stat.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
