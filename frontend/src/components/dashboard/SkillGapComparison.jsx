import React from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { Target, CheckCircle2, AlertCircle, XCircle, Map } from 'lucide-react';

const CustomGapTooltip = ({ active, payload, label }) => {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0]?.payload;
  return (
    <div className="bg-white border border-purple-200 rounded-xl p-3 shadow-lg text-xs">
      <div className="font-bold font-jakarta text-slate-900 mb-1">{label}</div>
      <div className="space-y-1 text-[11px]">
        <div className="flex justify-between gap-4">
          <span className="text-slate-600">Current:</span>
          <span className="font-bold text-purple-700">{row?.current_score}%</span>
        </div>
        <div className="flex justify-between gap-4">
          <span className="text-slate-600">Required:</span>
          <span className="font-bold text-slate-700">{row?.required_score}%</span>
        </div>
        <div className="flex justify-between gap-4">
          <span className="text-slate-600">Gap:</span>
          <span className="font-bold text-violet-700">{row?.gap}%</span>
        </div>
      </div>
    </div>
  );
};

const SkillGapComparison = ({
  skillGapAnalysis,
  availableRoles = [],
  selectedRole,
  onRoleChange,
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="card-base p-6 animate-pulse">
        <div className="h-4 w-52 bg-slate-200 rounded mb-2" />
        <div className="h-64 bg-slate-100 rounded-xl mt-4" />
      </div>
    );
  }

  const matching = skillGapAnalysis?.matching_skills || [];
  const improving = skillGapAnalysis?.skills_requiring_improvement || [];
  const missing = skillGapAnalysis?.missing_skills || [];
  const priorities = skillGapAnalysis?.recommended_priorities || [];
  const chartData = [...matching, ...improving, ...missing].slice(0, 8);

  return (
    <section
      className="card-base p-5 sm:p-6 space-y-5"
      aria-label="Skill gap comparison against target role"
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold font-jakarta text-slate-900 flex items-center gap-2">
            <Target className="w-4 h-4 text-purple-600" />
            <span>Skill Gap Analysis</span>
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Current proficiency vs. required benchmark for <strong className="text-slate-700">{skillGapAnalysis?.target_role || selectedRole}</strong>
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="gap-role-select" className="text-[11px] font-semibold text-slate-500">
            Target Role:
          </label>
          <select
            id="gap-role-select"
            value={selectedRole || skillGapAnalysis?.target_role || ''}
            onChange={(e) => onRoleChange?.(e.target.value)}
            className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-semibold text-slate-800 focus:outline-none focus:border-purple-500"
          >
            {availableRoles.map((role) => (
              <option key={role} value={role}>
                {role}
              </option>
            ))}
          </select>
        </div>
      </div>

      {chartData.length > 0 ? (
        <div className="h-64 w-full" role="img" aria-label="Grouped bar chart comparing current and required skill scores">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 10, right: 16, left: -16, bottom: 16 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: '#475569' }}
                interval={0}
                angle={-20}
                textAnchor="end"
              />
              <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: '#64748B' }} />
              <Tooltip content={<CustomGapTooltip />} />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <Bar dataKey="current_score" name="Current Level" fill="#7C3AED" radius={[6, 6, 0, 0]} />
              <Bar dataKey="required_score" name="Required Level" fill="#DDD6FE" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : null}

      {/* Categorized Lists */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div className="p-3.5 rounded-xl bg-purple-50/60 border border-purple-100">
          <div className="text-[11px] font-bold uppercase tracking-wider text-purple-700 flex items-center gap-1.5 mb-2">
            <CheckCircle2 className="w-3.5 h-3.5" /> Matching ({matching.length})
          </div>
          <div className="flex flex-wrap gap-1.5">
            {matching.length > 0 ? (
              matching.map((s) => (
                <span key={s.name} className="px-2 py-0.5 rounded-md bg-white border border-purple-200 text-purple-800 text-[11px] font-semibold">
                  {s.name} ({s.current_score}%)
                </span>
              ))
            ) : (
              <span className="text-[11px] text-slate-500">None meeting target yet</span>
            )}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5 mb-2">
            <AlertCircle className="w-3.5 h-3.5 text-purple-500" /> Needs Improvement ({improving.length})
          </div>
          <div className="flex flex-wrap gap-1.5">
            {improving.length > 0 ? (
              improving.map((s) => (
                <span key={s.name} className="px-2 py-0.5 rounded-md bg-white border border-slate-200 text-slate-700 text-[11px] font-semibold">
                  {s.name} ({s.current_score}%/{s.required_score}%)
                </span>
              ))
            ) : (
              <span className="text-[11px] text-slate-500">No partial gaps</span>
            )}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5 mb-2">
            <XCircle className="w-3.5 h-3.5 text-slate-400" /> Missing ({missing.length})
          </div>
          <div className="flex flex-wrap gap-1.5">
            {missing.length > 0 ? (
              missing.map((s) => (
                <span key={s.name} className="px-2 py-0.5 rounded-md bg-white border border-slate-200 text-slate-600 text-[11px] font-semibold">
                  {s.name}
                </span>
              ))
            ) : (
              <span className="text-[11px] text-purple-700 font-medium">No missing skills</span>
            )}
          </div>
        </div>
      </div>

      {/* Recommended Learning Priorities */}
      {priorities.length > 0 && (
        <div className="p-3.5 rounded-xl bg-purple-50/40 border border-purple-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="space-y-1">
            <span className="text-[11px] font-bold uppercase tracking-wider text-purple-700 block">
              Recommended Learning Priorities
            </span>
            <ul className="text-xs text-slate-600 space-y-0.5 list-disc list-inside">
              {priorities.map((p, i) => (
                <li key={i}>{p}</li>
              ))}
            </ul>
          </div>
          <Link
            to={`/career/roadmap?targetRole=${encodeURIComponent(skillGapAnalysis?.target_role || selectedRole || '')}`}
            className="btn-accent text-xs shrink-0"
          >
            <Map className="w-3.5 h-3.5" />
            <span>Open Roadmap</span>
          </Link>
        </div>
      )}
    </section>
  );
};

export default SkillGapComparison;
