import React from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
} from 'recharts';
import { Briefcase, ArrowRight } from 'lucide-react';

const STAGE_COLORS = {
  applied: '#7C3AED',
  shortlisted: '#8B5CF6',
  interview_scheduled: '#4F46E5',
  rejected: '#CBD5E1',
  offer: '#A855F7',
};

const DATE_FILTERS = [
  { label: 'All Time', value: null },
  { label: '7D', value: 7 },
  { label: '30D', value: 30 },
  { label: '90D', value: 90 },
];

const CustomDonutTooltip = ({ active, payload }) => {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="bg-white border border-purple-200 rounded-xl p-2.5 shadow-lg text-xs">
      <div className="font-bold text-slate-900">{item.stage}</div>
      <div className="text-purple-700 font-extrabold mt-0.5">{item.count} application(s)</div>
    </div>
  );
};

const ApplicationDonutChart = ({
  analytics,
  daysFilter = null,
  onDaysChange,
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

  const breakdown = analytics?.breakdown || [];
  const activeSlices = breakdown.filter((b) => b.count > 0);
  const totalApps = analytics?.total_applications || 0;
  const interviewsReceived = analytics?.interviews_received || 0;
  const successfulApps = analytics?.successful_applications || 0;
  const conversionRate = analytics?.conversion_rate || 0;
  const savedCount = analytics?.saved_count || 0;

  return (
    <section
      className="card-base p-5 sm:p-6 flex flex-col justify-between"
      aria-label="Job application analytics donut chart"
    >
      <div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-base font-bold font-jakarta text-slate-900 flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-purple-600" />
              <span>Job Application Analytics</span>
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Pipeline conversion across submitted applications ({savedCount} saved)
            </p>
          </div>

          <div className="inline-flex rounded-xl bg-slate-100 p-1 border border-slate-200/80 self-start sm:self-auto">
            {DATE_FILTERS.map((f) => (
              <button
                key={String(f.value)}
                type="button"
                onClick={() => onDaysChange?.(f.value)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all cursor-pointer ${
                  daysFilter === f.value
                    ? 'bg-purple-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        {/* 4 Key Application Stats */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4">
          <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">Total Sent</span>
            <span className="text-lg font-extrabold font-jakarta text-slate-900">{totalApps}</span>
          </div>
          <div className="p-2.5 rounded-xl bg-purple-50/70 border border-purple-100">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 block">Interviews</span>
            <span className="text-lg font-extrabold font-jakarta text-purple-900">{interviewsReceived}</span>
          </div>
          <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">Offers</span>
            <span className="text-lg font-extrabold font-jakarta text-slate-900">{successfulApps}</span>
          </div>
          <div className="p-2.5 rounded-xl bg-purple-50/70 border border-purple-100">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 block">Conversion</span>
            <span className="text-lg font-extrabold font-jakarta text-purple-900">{conversionRate}%</span>
          </div>
        </div>

        {activeSlices.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-12 items-center gap-4">
            <div className="sm:col-span-6 h-52" role="img" aria-label="Donut chart of application stages">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={activeSlices}
                    dataKey="count"
                    nameKey="stage"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {activeSlices.map((entry) => (
                      <Cell key={entry.key} fill={STAGE_COLORS[entry.key] || '#8B5CF6'} />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomDonutTooltip />} />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="sm:col-span-6 space-y-2">
              {breakdown.map((item) => (
                <div key={item.key} className="flex items-center justify-between text-xs">
                  <span className="inline-flex items-center gap-2 text-slate-600 font-medium">
                    <span
                      className="w-2.5 h-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: STAGE_COLORS[item.key] || '#8B5CF6' }}
                    />
                    {item.stage}
                  </span>
                  <span className="font-bold text-slate-900">{item.count}</span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="h-52 rounded-2xl border border-dashed border-purple-200 bg-purple-50/30 flex flex-col items-center justify-center text-center p-6">
            <Briefcase className="w-8 h-8 text-purple-400 mb-2" />
            <p className="text-sm font-semibold text-slate-800">No submitted applications yet</p>
            <p className="text-xs text-slate-500 max-w-sm mt-1 mb-3">
              Save jobs and update their status to Applied, Shortlisted, or Interview Scheduled in the Job Tracker.
            </p>
            <Link to="/jobs" className="btn-accent text-xs inline-flex items-center gap-1">
              <span>Explore Jobs</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        )}
      </div>
    </section>
  );
};

export default ApplicationDonutChart;
