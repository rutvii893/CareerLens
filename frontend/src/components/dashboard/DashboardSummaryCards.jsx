import React from 'react';
import { Target, Layers, Briefcase, Send, CalendarCheck } from 'lucide-react';

const CARD_DEFS = [
  {
    key: 'career_readiness_score',
    label: 'Career Readiness',
    suffix: '%',
    subtitle: 'Composite role alignment',
    icon: Target,
  },
  {
    key: 'total_skills_identified',
    label: 'Skills Identified',
    suffix: '',
    subtitle: 'Verified & profile skills',
    icon: Layers,
  },
  {
    key: 'matched_job_opportunities',
    label: 'Matched Jobs',
    suffix: '',
    subtitle: 'Target-role aligned',
    icon: Briefcase,
  },
  {
    key: 'applications_submitted',
    label: 'Applications Sent',
    suffix: '',
    subtitle: 'Active tracked pipeline',
    icon: Send,
  },
  {
    key: 'interview_opportunities',
    label: 'Interview Opps',
    suffix: '',
    subtitle: 'Shortlisted & interviews',
    icon: CalendarCheck,
  },
];

const DashboardSummaryCards = ({ summary, loading = false }) => {
  if (loading) {
    return (
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5" aria-busy="true">
        {CARD_DEFS.map((card) => (
          <div key={card.key} className="card-base p-4 animate-pulse">
            <div className="h-3 w-20 bg-slate-200 rounded mb-4" />
            <div className="h-7 w-14 bg-slate-200 rounded mb-2" />
            <div className="h-2.5 w-24 bg-slate-100 rounded" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <section aria-label="Career readiness summary metrics" className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
      {CARD_DEFS.map((card) => {
        const Icon = card.icon;
        const rawVal = summary?.[card.key] ?? 0;
        const displayVal = card.suffix ? `${Math.round(Number(rawVal))}${card.suffix}` : String(rawVal);

        return (
          <div
            key={card.key}
            className="card-base p-4 sm:p-5 flex flex-col justify-between border-purple-100/80 hover:border-purple-300/80"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 truncate">
                {card.label}
              </span>
              <div className="w-8 h-8 rounded-xl bg-purple-50 text-purple-600 border border-purple-100 flex items-center justify-center shrink-0">
                <Icon className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-3">
              <div className="text-2xl sm:text-3xl font-extrabold font-jakarta text-slate-900 tracking-tight">
                {displayVal}
              </div>
              <span className="text-[11px] text-slate-500 block mt-0.5 truncate">
                {card.subtitle}
              </span>
            </div>
          </div>
        );
      })}
    </section>
  );
};

export default DashboardSummaryCards;
