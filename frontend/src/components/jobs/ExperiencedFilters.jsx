import React from 'react';

const EXP_BANDS = [
  { value: '', label: 'Any Experience' },
  { value: '1-3', label: '1–3 Years' },
  { value: '3-5', label: '3–5 Years' },
  { value: '5-8', label: '5–8 Years' },
  { value: '8+', label: '8+ Years' },
];

const ARRANGEMENTS = ['all', 'Remote', 'Hybrid', 'Onsite'];

const ExperiencedFilters = ({ filters, onChange, onBandSelect }) => {
  const update = (key, val) => onChange({ ...filters, [key]: val });

  return (
    <div className="pt-3 mt-3 border-t border-slate-100 space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-bold uppercase tracking-wider text-purple-700 mr-1">
          Experience Band:
        </span>
        {EXP_BANDS.map((band) => (
          <button
            key={band.value || 'any'}
            type="button"
            onClick={() => {
              const nextFilters = { ...filters, experience_range: band.value };
              onChange(nextFilters);
              onBandSelect?.(band.value);
            }}
            className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all cursor-pointer ${
              (filters.experience_range || '') === band.value
                ? 'bg-purple-600 text-white border-purple-600'
                : 'bg-slate-50 text-slate-600 border-slate-200 hover:border-purple-300'
            }`}
          >
            {band.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Exact Years</label>
          <input
            type="number"
            min="0"
            max="50"
            step="0.5"
            value={filters.exact_years ?? ''}
            onChange={(e) => update('exact_years', e.target.value)}
            placeholder="e.g. 3.5"
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Current Job Title</label>
          <input
            type="text"
            value={filters.current_title || ''}
            onChange={(e) => update('current_title', e.target.value)}
            placeholder="e.g. Backend Engineer"
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Previous Job Title</label>
          <input
            type="text"
            value={filters.previous_title || ''}
            onChange={(e) => update('previous_title', e.target.value)}
            placeholder="e.g. Software Developer"
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Industry</label>
          <input
            type="text"
            value={filters.industry || ''}
            onChange={(e) => update('industry', e.target.value)}
            placeholder="e.g. FinTech, SaaS"
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Work Arrangement</label>
          <select
            value={filters.work_arrangement || 'all'}
            onChange={(e) => update('work_arrangement', e.target.value)}
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          >
            {ARRANGEMENTS.map((a) => (
              <option key={a} value={a}>
                {a === 'all' ? 'All Arrangements' : a}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Job Type</label>
          <select
            value={filters.job_type || 'all'}
            onChange={(e) => update('job_type', e.target.value)}
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          >
            <option value="all">All Types</option>
            <option value="full_time">Full-time</option>
            <option value="contract">Contract</option>
            <option value="part_time">Part-time</option>
          </select>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Company</label>
          <input
            type="text"
            value={filters.company || ''}
            onChange={(e) => update('company', e.target.value)}
            placeholder="Filter by company"
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Notice Period</label>
          <select
            value={filters.notice_period || ''}
            onChange={(e) => update('notice_period', e.target.value)}
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          >
            <option value="">Any Notice Period</option>
            <option value="Immediate">Immediate</option>
            <option value="15 days">15 Days</option>
            <option value="30 days">30 Days</option>
            <option value="60+ days">60+ Days</option>
          </select>
        </div>
      </div>
    </div>
  );
};

export default ExperiencedFilters;
