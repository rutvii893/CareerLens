import React from 'react';
import { GraduationCap, Briefcase, CheckCircle2 } from 'lucide-react';

const LEVELS = [
  {
    id: 'fresher',
    title: 'Fresher',
    subtitle: 'Students, recent graduates, 0–1 years & internships',
    detail: 'Prioritizes technical skills, academic projects, certifications, and coursework without penalizing work history.',
    icon: GraduationCap,
  },
  {
    id: 'experienced',
    title: 'Experienced',
    subtitle: 'Working professionals, career switchers & senior roles',
    detail: 'Prioritizes total experience, previous roles, industry alignment, achievements, and leadership.',
    icon: Briefcase,
  },
];

const CareerLevelSelector = ({ value = 'fresher', onChange, saving = false }) => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3" role="radiogroup" aria-label="Career level selection">
      {LEVELS.map((lvl) => {
        const Icon = lvl.icon;
        const active = value === lvl.id;
        return (
          <button
            key={lvl.id}
            type="button"
            role="radio"
            aria-checked={active}
            disabled={saving}
            onClick={() => onChange?.(lvl.id)}
            className={`text-left p-4 rounded-2xl border transition-all cursor-pointer flex items-start gap-3.5 ${
              active
                ? 'bg-purple-50/70 border-purple-400 shadow-xs ring-2 ring-purple-500/15'
                : 'bg-white border-slate-200 hover:border-purple-200 hover:bg-slate-50/60'
            }`}
          >
            <div
              className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                active ? 'bg-purple-600 text-white' : 'bg-slate-100 text-slate-500'
              }`}
            >
              <Icon className="w-5 h-5" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-bold font-jakarta text-slate-900">{lvl.title}</span>
                {active && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold text-purple-700 bg-white px-2 py-0.5 rounded-full border border-purple-200">
                    <CheckCircle2 className="w-3 h-3" /> Active
                  </span>
                )}
              </div>
              <p className="text-xs font-medium text-slate-600 mt-0.5">{lvl.subtitle}</p>
              <p className="text-[11px] text-slate-500 mt-1 leading-relaxed">{lvl.detail}</p>
            </div>
          </button>
        );
      })}
    </div>
  );
};

export default CareerLevelSelector;
