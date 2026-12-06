import React, { useState } from 'react';
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip,
} from 'recharts';
import { Compass, Info } from 'lucide-react';

const CustomRadarTooltip = ({ active, payload }) => {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="bg-white border border-purple-200 rounded-xl p-3 shadow-lg text-xs max-w-[240px]">
      <div className="font-bold font-jakarta text-slate-900 flex items-center justify-between gap-2">
        <span>{item.dimension}</span>
        <span className="text-purple-700 font-extrabold">
          {item.available ? `${item.displayScore}%` : 'Unavailable'}
        </span>
      </div>
      <p className="text-[11px] text-slate-500 mt-1 leading-relaxed">{item.explanation}</p>
    </div>
  );
};

const CareerReadinessRadar = ({ dimensions = [], loading = false }) => {
  const [showMethodology, setShowMethodology] = useState(false);

  if (loading) {
    return (
      <div className="card-base p-6 animate-pulse">
        <div className="h-4 w-48 bg-slate-200 rounded mb-2" />
        <div className="h-3 w-64 bg-slate-100 rounded mb-6" />
        <div className="h-64 bg-slate-100 rounded-xl" />
      </div>
    );
  }

  const availableDims = dimensions.filter((d) => d.available && d.score !== null);
  const chartData = dimensions.map((d) => ({
    dimension: d.dimension,
    shortLabel:
      d.dimension === 'Professional experience'
        ? 'Experience'
        : d.dimension === 'Interview readiness'
        ? 'Interview'
        : d.dimension === 'Technical skills'
        ? 'Technical'
        : d.dimension,
    score: d.available && d.score !== null ? d.score : 0,
    displayScore: d.score,
    available: d.available,
    explanation: d.explanation,
  }));

  return (
    <section
      className="card-base p-5 sm:p-6 flex flex-col justify-between"
      aria-label="Career readiness radar chart"
    >
      <div>
        <div className="flex items-start justify-between gap-2 mb-3">
          <div>
            <h3 className="text-base font-bold font-jakarta text-slate-900 flex items-center gap-2">
              <Compass className="w-4 h-4 text-purple-600" />
              <span>Career Readiness Radar</span>
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Multi-dimensional readiness across {availableDims.length} of {dimensions.length || 6} measured pillars
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowMethodology(!showMethodology)}
            className="text-xs font-semibold text-purple-700 hover:text-purple-800 inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-purple-50 border border-purple-100 cursor-pointer shrink-0"
          >
            <Info className="w-3.5 h-3.5" />
            <span>{showMethodology ? 'Hide Formula' : 'How Calculated'}</span>
          </button>
        </div>

        {availableDims.length > 0 ? (
          <div className="h-72 w-full" role="img" aria-label="Six-dimension career readiness radar chart">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="74%" data={chartData}>
                <PolarGrid stroke="#E2E8F0" />
                <PolarAngleAxis
                  dataKey="shortLabel"
                  tick={{ fontSize: 11, fill: '#475569', fontWeight: 600 }}
                />
                <PolarRadiusAxis
                  angle={30}
                  domain={[0, 100]}
                  tick={{ fontSize: 10, fill: '#94A3B8' }}
                />
                <Tooltip content={<CustomRadarTooltip />} />
                <Radar
                  name="Readiness"
                  dataKey="score"
                  stroke="#7C3AED"
                  strokeWidth={2}
                  fill="#8B5CF6"
                  fillOpacity={0.28}
                />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="h-60 rounded-2xl border border-dashed border-purple-200 bg-purple-50/30 flex flex-col items-center justify-center text-center p-6">
            <Compass className="w-8 h-8 text-purple-400 mb-2" />
            <p className="text-sm font-semibold text-slate-800">Insufficient readiness evidence</p>
            <p className="text-xs text-slate-500 max-w-sm mt-1">
              Upload a resume, complete profile details, or run a mock interview to unlock your 6-pillar radar assessment.
            </p>
          </div>
        )}
      </div>

      {/* Dimension Status / Transparent Explanation */}
      <div className="mt-3 pt-3 border-t border-slate-100 space-y-2">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {dimensions.map((d) => (
            <div
              key={d.dimension}
              className="px-2.5 py-1.5 rounded-lg bg-slate-50 border border-slate-200/70 flex items-center justify-between gap-1.5 text-[11px]"
              title={d.explanation}
            >
              <span className="text-slate-600 truncate font-medium">{d.dimension}</span>
              <span className={`font-bold shrink-0 ${d.available ? 'text-purple-700' : 'text-slate-400'}`}>
                {d.available && d.score !== null ? `${Math.round(d.score)}%` : 'N/A'}
              </span>
            </div>
          ))}
        </div>

        {showMethodology && (
          <div className="p-3 rounded-xl bg-purple-50/60 border border-purple-100 space-y-1.5 text-[11px] text-slate-600">
            {dimensions.map((d) => (
              <div key={d.dimension}>
                <strong className="text-slate-800">{d.dimension}:</strong> {d.explanation}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
};

export default CareerReadinessRadar;
