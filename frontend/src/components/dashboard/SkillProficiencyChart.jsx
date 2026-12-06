import React from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';
import { Award, AlertTriangle, BarChart3, ArrowRight } from 'lucide-react';

const STATUS_COLORS = {
  strong: '#6D28D9',
  moderate: '#8B5CF6',
  needs_improvement: '#A78BFA',
  missing: '#CBD5E1',
};

const CustomSkillTooltip = ({ active, payload }) => {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="bg-white border border-purple-200 rounded-xl p-3 shadow-lg text-xs max-w-[240px]">
      <div className="font-bold font-jakarta text-slate-900 flex items-center justify-between gap-3">
        <span>{item.name}</span>
        <span className="text-purple-700 font-extrabold">{item.proficiency}%</span>
      </div>
      <div className="text-[11px] text-slate-500 mt-1">{item.category}</div>
      <div className="mt-2 pt-2 border-t border-slate-100 space-y-1 text-[11px]">
        <div className="flex justify-between text-slate-600">
          <span>Target benchmark:</span>
          <span className="font-semibold">{item.target_score}%</span>
        </div>
        <div className="flex justify-between text-slate-600">
          <span>Source:</span>
          <span className="font-semibold capitalize">{String(item.source || '').replace('_', ' ')}</span>
        </div>
        {item.details && <p className="text-slate-500 pt-0.5">{item.details}</p>}
      </div>
    </div>
  );
};

const SkillProficiencyChart = ({
  skills = [],
  strongestSkills = [],
  skillsNeedingImprovement = [],
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="card-base p-6 animate-pulse">
        <div className="h-4 w-48 bg-slate-200 rounded mb-2" />
        <div className="h-3 w-72 bg-slate-100 rounded mb-6" />
        <div className="h-64 bg-slate-100 rounded-xl" />
      </div>
    );
  }

  const displayedSkills = skills.slice(0, 10);
  const targetScore = displayedSkills[0]?.target_score || 80;

  return (
    <section
      className="card-base p-5 sm:p-6 flex flex-col justify-between"
      aria-label="Skill proficiency horizontal bar chart"
    >
      <div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h3 className="text-base font-bold font-jakarta text-slate-900 flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-purple-600" />
              <span>Skill Proficiency Overview</span>
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Proficiency derived from your uploaded resume, self-assessments, and skill builder
            </p>
          </div>
          <Link
            to="/skills"
            className="text-xs font-semibold text-purple-700 hover:text-purple-800 inline-flex items-center gap-1 shrink-0"
          >
            <span>Manage Skills</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {/* Highlights: Strongest vs Needs Improvement */}
        {displayedSkills.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 mb-4">
            <div className="p-2.5 rounded-xl bg-purple-50/70 border border-purple-100">
              <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 flex items-center gap-1 mb-1">
                <Award className="w-3 h-3" /> Strongest Skills
              </span>
              <div className="flex flex-wrap gap-1">
                {strongestSkills.length > 0 ? (
                  strongestSkills.slice(0, 4).map((s) => (
                    <span
                      key={s}
                      className="px-2 py-0.5 rounded-md bg-white text-purple-800 border border-purple-200 text-[11px] font-semibold"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-[11px] text-slate-500">Assess skills to highlight strengths</span>
                )}
              </div>
            </div>

            <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-600 flex items-center gap-1 mb-1">
                <AlertTriangle className="w-3 h-3 text-purple-500" /> Focus Areas
              </span>
              <div className="flex flex-wrap gap-1">
                {skillsNeedingImprovement.length > 0 ? (
                  skillsNeedingImprovement.slice(0, 4).map((s) => (
                    <span
                      key={s}
                      className="px-2 py-0.5 rounded-md bg-white text-slate-700 border border-slate-200 text-[11px] font-semibold"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-[11px] text-purple-700 font-medium">All target role skills on track</span>
                )}
              </div>
            </div>
          </div>
        )}

        {displayedSkills.length > 0 ? (
          <div className="h-72 w-full" role="img" aria-label="Horizontal bar chart of user skill proficiencies">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={displayedSkills}
                layout="vertical"
                margin={{ top: 6, right: 24, left: 10, bottom: 6 }}
              >
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#F1F5F9" />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tickFormatter={(v) => `${v}%`}
                  tick={{ fontSize: 11, fill: '#64748B' }}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={105}
                  tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }}
                />
                <Tooltip content={<CustomSkillTooltip />} cursor={{ fill: '#F5F3FF' }} />
                <ReferenceLine
                  x={targetScore}
                  stroke="#7C3AED"
                  strokeDasharray="4 4"
                  label={{ value: `Target ${targetScore}%`, position: 'top', fill: '#6D28D9', fontSize: 10 }}
                />
                <Bar dataKey="proficiency" radius={[0, 6, 6, 0]} barSize={16}>
                  {displayedSkills.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={STATUS_COLORS[entry.status] || '#8B5CF6'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="h-60 rounded-2xl border border-dashed border-purple-200 bg-purple-50/30 flex flex-col items-center justify-center text-center p-6">
            <BarChart3 className="w-8 h-8 text-purple-400 mb-2" />
            <p className="text-sm font-semibold text-slate-800">No skill proficiency records yet</p>
            <p className="text-xs text-slate-500 max-w-sm mt-1 mb-3">
              Upload your resume or rate your technical and communication competencies to visualize your skill profile.
            </p>
            <Link to="/resume" className="btn-accent text-xs">
              Upload Resume
            </Link>
          </div>
        )}
      </div>

      {displayedSkills.length > 0 && (
        <div className="pt-3 mt-3 border-t border-slate-100 flex flex-wrap items-center gap-4 text-[11px] text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#6D28D9]" /> Meets Target
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#8B5CF6]" /> Moderate
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#A78BFA]" /> Needs Improvement
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#CBD5E1]" /> Missing
          </span>
        </div>
      )}
    </section>
  );
};

export default SkillProficiencyChart;
