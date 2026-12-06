import React from 'react';

const FRESHER_ROLE_TYPES = [
  { value: 'all', label: 'All Entry Roles' },
  { value: 'internship', label: 'Internship' },
  { value: 'graduate_trainee', label: 'Graduate Trainee' },
  { value: 'entry_level', label: 'Entry-Level' },
  { value: 'full_time', label: 'Full-Time' },
];

const ARRANGEMENTS = ['all', 'Remote', 'Hybrid', 'Onsite'];

const FresherFilters = ({ filters, onChange }) => {
  const update = (key, val) => onChange({ ...filters, [key]: val });

  return (
    <div className="pt-3 mt-3 border-t border-slate-100 space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-bold uppercase tracking-wider text-purple-700 mr-1">
          Fresher Role Type:
        </span>
        {FRESHER_ROLE_TYPES.map((rt) => (
          <button
            key={rt.value}
            type="button"
            onClick={() => update('job_type', rt.value)}
            className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all cursor-pointer ${
              (filters.job_type || 'all') === rt.value
                ? 'bg-purple-600 text-white border-purple-600'
                : 'bg-slate-50 text-slate-600 border-slate-200 hover:border-purple-300'
            }`}
          >
            {rt.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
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
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Experience</label>
          <select
            value={filters.experience_range || '0-1'}
            onChange={(e) => update('experience_range', e.target.value)}
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          >
            <option value="0-1">0–1 Years (Fresher)</option>
            <option value="">Any Experience</option>
          </select>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Company</label>
          <input
            type="text"
            value={filters.company || ''}
            onChange={(e) => update('company', e.target.value)}
            placeholder="e.g. Google,TCS..."
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">Technical Skills</label>
          <input
            type="text"
            value={filters.skills || ''}
            onChange={(e) => update('skills', e.target.value)}
            placeholder="Python, React, SQL..."
            className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:border-purple-500"
          />
        </div>
      </div>
    </div>
  );
};

export default FresherFilters;
