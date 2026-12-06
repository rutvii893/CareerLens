import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { TrendingUp, TrendingDown, Minus, Calendar } from 'lucide-react';

const CustomTimelineTooltip = ({ active, payload, label }) => {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0]?.payload;
  return (
    <div className="bg-white border border-purple-200 rounded-xl p-3 shadow-lg text-xs">
      <div className="font-bold font-jakarta text-slate-900 mb-1.5">{label}</div>
      <div className="space-y-1 text-[11px]">
        {row?.avg_skill_score !== null && row?.avg_skill_score !== undefined && (
          <div className="flex justify-between gap-4">
            <span className="text-slate-600">Avg Skill Score:</span>
            <span className="font-bold text-purple-700">{row.avg_skill_score}%</span>
          </div>
        )}
        {row?.ats_score !== null && row?.ats_score !== undefined && (
          <div className="flex justify-between gap-4">
            <span className="text-slate-600">ATS Score:</span>
            <span className="font-bold text-indigo-600">{row.ats_score}%</span>
          </div>
        )}
        {row?.interview_score !== null && row?.interview_score !== undefined && (
          <div className="flex justify-between gap-4">
            <span className="text-slate-600">Interview Score:</span>
            <span className="font-bold text-violet-600">{row.interview_score}%</span>
          </div>
        )}
        <div className="text-slate-400 pt-1 border-t border-slate-100">
          {row?.records_count || 0} recorded snapshot(s)
        </div>
      </div>
    </div>
  );
};

const SkillProgressChart = ({
  timeline,
  period = 'monthly',
  onPeriodChange,
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="card-base p-6 animate-pulse">
        <div className="h-4 w-48 bg-slate-200 rounded mb-2" />
        <div className="h-3 w-64 bg-slate-100 rounded mb-6" />
        <div className="h-64 bg-slate-100 rounded-xl" />
      </div>
    );
  }

  const points = timeline?.points || [];
  const prevScore = timeline?.previous_avg_score;
  const currScore = timeline?.current_avg_score;
  const delta = timeline?.trend_delta;

  return (
    <section
      className="card-base p-5 sm:p-6 flex flex-col justify-between"
      aria-label="Skill development timeline chart"
    >
      <div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-base font-bold font-jakarta text-slate-900 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-purple-600" />
              <span>Skill Development Timeline</span>
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Historical progress from stored resume analyses, skill assessments, and mock interviews
            </p>
          </div>

          <div className="inline-flex rounded-xl bg-slate-100 p-1 border border-slate-200/80 self-start sm:self-auto">
            {['weekly', 'monthly'].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => onPeriodChange?.(p)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold capitalize transition-all cursor-pointer ${
                  period === p
                    ? 'bg-purple-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {/* Previous vs Current Summary Strip */}
        {currScore !== null && currScore !== undefined && (
          <div className="grid grid-cols-3 gap-2.5 mb-4">
            <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">Previous</span>
              <span className="text-base font-extrabold font-jakarta text-slate-700">
                {prevScore !== null && prevScore !== undefined ? `${prevScore}%` : '—'}
              </span>
            </div>
            <div className="p-2.5 rounded-xl bg-purple-50/70 border border-purple-100">
              <span className="text-[10px] font-bold uppercase tracking-wider text-purple-600 block">Current</span>
              <span className="text-base font-extrabold font-jakarta text-purple-900">{currScore}%</span>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">Trend</span>
              <span className={`text-base font-extrabold font-jakarta inline-flex items-center gap-1 ${
                delta > 0 ? 'text-purple-700' : delta < 0 ? 'text-amber-600' : 'text-slate-600'
              }`}>
                {delta !== null && delta !== undefined ? (
                  <>
                    {delta > 0 ? <TrendingUp className="w-3.5 h-3.5" /> : delta < 0 ? <TrendingDown className="w-3.5 h-3.5" /> : <Minus className="w-3.5 h-3.5" />}
                    {delta > 0 ? `+${delta}%` : `${delta}%`}
                  </>
                ) : (
                  'Baseline'
                )}
              </span>
            </div>
          </div>
        )}

        {points.length > 0 ? (
          <div className="h-64 w-full" role="img" aria-label="Line chart of skill and ATS score progression over time">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={points} margin={{ top: 10, right: 16, left: -16, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F1F5F9" />
                <XAxis dataKey="period_label" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip content={<CustomTimelineTooltip />} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="avg_skill_score"
                  name="Avg Skill Score"
                  stroke="#7C3AED"
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: '#7C3AED' }}
                  connectNulls
                />
                <Line
                  type="monotone"
                  dataKey="ats_score"
                  name="Resume ATS Score"
                  stroke="#4F46E5"
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={{ r: 3.5, fill: '#4F46E5' }}
                  connectNulls
                />
                <Line
                  type="monotone"
                  dataKey="interview_score"
                  name="Interview Score"
                  stroke="#A855F7"
                  strokeWidth={2}
                  dot={{ r: 3.5, fill: '#A855F7' }}
                  connectNulls
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="h-60 rounded-2xl border border-dashed border-purple-200 bg-purple-50/30 flex flex-col items-center justify-center text-center p-6">
            <Calendar className="w-8 h-8 text-purple-400 mb-2" />
            <p className="text-sm font-semibold text-slate-800">No historical snapshots yet</p>
            <p className="text-xs text-slate-500 max-w-sm mt-1">
              Your real skill progression will appear here as you upload resumes, update skill assessments, or complete mock interviews.
            </p>
          </div>
        )}
      </div>

      {points.length === 1 && (
        <p className="text-[11px] text-slate-400 mt-3 pt-2 border-t border-slate-100">
          Showing your initial recorded baseline. Additional assessments or resume scans will plot your trend line over time.
        </p>
      )}
    </section>
  );
};

export default SkillProgressChart;
