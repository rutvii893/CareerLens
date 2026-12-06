import React from 'react';
import {
  Building,
  MapPin,
  CheckCircle2,
  Bookmark,
  BookmarkCheck,
  ExternalLink,
  Sparkles,
  AlertTriangle,
} from 'lucide-react';

const getScoreBadge = (score) => {
  if (score >= 80) return { bg: 'bg-purple-50 text-purple-800 border-purple-200', dot: 'bg-purple-600' };
  if (score >= 60) return { bg: 'bg-indigo-50 text-indigo-800 border-indigo-200', dot: 'bg-indigo-600' };
  if (score >= 40) return { bg: 'bg-violet-50 text-violet-700 border-violet-200', dot: 'bg-violet-500' };
  return { bg: 'bg-slate-100 text-slate-600 border-slate-200', dot: 'bg-slate-400' };
};

const JobCard = ({
  job,
  personalized = true,
  isSaved = false,
  isExpanded = false,
  onToggleExpand,
  onSave,
}) => {
  const hasScore = personalized && !job.insufficient_data && job.match_score !== null && job.match_score !== undefined;
  const badge = getScoreBadge(job.match_score || 0);

  return (
    <article className="bg-white p-6 rounded-2xl border border-slate-200/80 hover:border-purple-300/80 shadow-sm transition-all">
      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-5">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            {job.company_logo ? (
              <img
                src={job.company_logo}
                alt={`${job.company} logo`}
                className="w-10 h-10 rounded-xl object-contain border border-slate-200 bg-white shrink-0"
              />
            ) : (
              <div className="w-10 h-10 rounded-xl bg-purple-50 border border-purple-100 text-purple-700 flex items-center justify-center shrink-0 font-bold text-sm">
                {(job.company || 'C').slice(0, 1).toUpperCase()}
              </div>
            )}

            <div className="min-w-0">
              <h2 className="text-lg font-bold font-jakarta text-slate-900 leading-snug">
                {job.title}
              </h2>
              <p className="text-sm font-semibold text-slate-600 mt-0.5 flex flex-wrap items-center gap-1.5">
                <Building className="w-4 h-4 text-slate-400" />
                <span>{job.company}</span>
                <span className="text-slate-300">•</span>
                <MapPin className="w-3.5 h-3.5 text-slate-400" />
                <span>{job.location}</span>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 mt-3 text-xs">
            {job.formatted_salary && (
              <span className="px-2.5 py-1 bg-purple-50 text-purple-800 border border-purple-200/70 rounded-lg font-bold">
                {job.formatted_salary}
              </span>
            )}
            {job.work_arrangement && job.work_arrangement !== 'Not specified' && (
              <span className="px-2.5 py-1 bg-indigo-50 text-indigo-700 border border-indigo-200/70 rounded-lg font-semibold">
                {job.work_arrangement}
              </span>
            )}
            {job.experience_required && job.experience_required !== 'Not specified' && (
              <span className="px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg font-medium">
                Exp: {job.experience_required}
              </span>
            )}
            <span className="px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg font-medium">
              {job.job_type}
            </span>
            <span className="px-2 py-0.5 bg-slate-50 text-slate-500 rounded-md border border-slate-200/70 text-[11px] font-medium uppercase">
              {job.source || 'adzuna'}
            </span>
          </div>

          <div className="text-xs text-slate-600 mt-3 leading-relaxed">
            <p>{isExpanded ? job.description : `${job.description?.slice(0, 220) || ''}${job.description?.length > 220 ? '...' : ''}`}</p>
            {job.description?.length > 220 && (
              <button
                type="button"
                onClick={onToggleExpand}
                className="text-xs font-bold text-purple-700 hover:underline mt-1 cursor-pointer"
              >
                {isExpanded ? 'Show less' : 'Read more'}
              </button>
            )}
          </div>

          {/* Why this job is recommended */}
          {job.recommendation_reasons?.length > 0 && (
            <div className="mt-3 p-3 rounded-xl bg-purple-50/50 border border-purple-100 text-xs">
              <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 flex items-center gap-1 mb-1">
                <Sparkles className="w-3 h-3" /> Why this job is recommended
              </span>
              <ul className="space-y-0.5 text-slate-600 list-disc list-inside">
                {job.recommendation_reasons.map((reason, idx) => (
                  <li key={idx}>{reason}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Experience mismatch warning */}
          {job.experience_mismatch && (
            <div className="mt-2.5 px-3 py-2 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs flex items-center gap-2">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
              <span>{job.experience_mismatch}</span>
            </div>
          )}

          {(job.matched_skills?.length > 0 || job.missing_skills?.length > 0) && (
            <div className="flex flex-wrap items-center gap-1.5 mt-3 pt-3 border-t border-slate-100 text-xs">
              {job.matched_skills.map((s) => (
                <span key={s} className="px-2 py-0.5 bg-purple-50 text-purple-800 border border-purple-200 rounded-md font-medium flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3 text-purple-600" /> {s}
                </span>
              ))}
              {job.missing_skills.map((s) => (
                <span key={s} className="px-2 py-0.5 bg-slate-100 text-slate-600 border border-slate-200 rounded-md font-medium">
                  + {s}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Score & Actions */}
        <div className="flex lg:flex-col items-center lg:items-end justify-between gap-3 shrink-0 pt-3 lg:pt-0 border-t lg:border-t-0 border-slate-100">
          {hasScore ? (
            <div className={`px-3.5 py-2 rounded-xl border text-right ${badge.bg}`}>
              <div className="flex items-center gap-1.5 justify-end">
                <span className={`w-2 h-2 rounded-full ${badge.dot}`} />
                <span className="text-base font-extrabold font-jakarta">{job.match_score}%</span>
              </div>
              <span className="text-[10px] block font-semibold uppercase tracking-wider opacity-90">
                AI Match
              </span>
            </div>
          ) : job.insufficient_data ? (
            <div className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 text-slate-500 text-[11px] font-medium text-right">
              Insufficient profile data
            </div>
          ) : (
            <div className="text-xs text-slate-400 font-medium">Adzuna Verified</div>
          )}

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onSave?.(job)}
              disabled={isSaved}
              className={`px-3 py-2 text-xs font-semibold rounded-xl border transition-all flex items-center gap-1.5 ${
                isSaved
                  ? 'bg-slate-100 text-slate-400 border-slate-200 cursor-not-allowed'
                  : 'bg-white hover:bg-slate-50 text-slate-700 border-slate-200 shadow-sm cursor-pointer'
              }`}
            >
              {isSaved ? <BookmarkCheck className="w-4 h-4 text-purple-600" /> : <Bookmark className="w-4 h-4" />}
              {isSaved ? 'Saved' : 'Save Job'}
            </button>

            {job.url_valid !== false && job.redirect_url ? (
              <a
                href={job.redirect_url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 shadow-sm"
              >
                Apply <ExternalLink className="w-3.5 h-3.5" />
              </a>
            ) : (
              <span className="px-3 py-2 bg-slate-100 text-slate-400 rounded-xl text-xs font-medium">
                No URL
              </span>
            )}
          </div>
        </div>
      </div>
    </article>
  );
};

export default JobCard;
