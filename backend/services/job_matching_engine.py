from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .. import crud, models
from .career_intelligence import evaluate_target_role_relevance
from .resume_intelligence import SKILL_CATALOG, _contains_skill


EXPERIENCE_RANGE_BOUNDS = {
    '0-1': (0.0, 1.5),
    '1-3': (1.0, 3.0),
    '3-5': (3.0, 5.0),
    '5-8': (5.0, 8.0),
    '8+': (8.0, 50.0),
}

FRESHER_KEYWORDS = (
    'intern', 'internship', 'fresher', 'graduate', 'trainee', 'entry level',
    'entry-level', 'junior', 'jr.', 'jr ', 'associate', 'apprentice', 'campus',
)

SENIOR_KEYWORDS = (
    'senior', 'sr.', 'sr ', 'staff', 'principal', 'lead', 'architect',
    'manager', 'director', 'head of', 'vp ',
)


def validate_application_url(url: Optional[str]) -> bool:
    """Validate that a job application URL uses http(s) and has a valid host structure."""
    if not url or not isinstance(url, str):
        return False
    trimmed = url.strip()
    return bool(re.match(r'^https?://[^\s/$.?#].[^\s]*$', trimmed, flags=re.IGNORECASE))


def parse_job_metadata(
    title: str,
    description: str,
    location: str = '',
    job_type: str = '',
    redirect_url: str = '',
) -> Dict[str, Any]:
    """Extract work arrangement, experience requirements, and required skills from a job listing."""
    combined = f'{title} {description} {location} {job_type}'.lower()
    title_low = (title or '').lower()

    # Work arrangement
    if any(k in combined for k in ('remote', 'work from home', 'wfh', 'telecommute')):
        if 'hybrid' in combined:
            work_arrangement = 'Hybrid'
        else:
            work_arrangement = 'Remote'
    elif 'hybrid' in combined:
        work_arrangement = 'Hybrid'
    elif any(k in combined for k in ('onsite', 'on-site', 'in-office', 'in office')) or (
        location and location.lower() not in ('location not specified', 'not specified', '')
    ):
        work_arrangement = 'Onsite'
    else:
        work_arrangement = 'Not specified'

    # Experience bounds parsing
    exp_min: Optional[float] = None
    exp_max: Optional[float] = None
    exp_label = 'Not specified'

    range_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:-|to|–)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:yrs?|years?)', combined)
    plus_match = re.search(r'(\d+(?:\.\d+)?)\s*\+\s*(?:yrs?|years?)', combined)
    min_match = re.search(r'(?:minimum|min\.?|at least)\s*(\d+(?:\.\d+)?)\s*(?:yrs?|years?)', combined)
    single_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:yrs?|years?)\s*(?:of\s+)?(?:exp|experience)', combined)

    if range_match:
        exp_min = float(range_match.group(1))
        exp_max = float(range_match.group(2))
        exp_label = f'{exp_min:g}-{exp_max:g} years'
    elif plus_match:
        exp_min = float(plus_match.group(1))
        exp_label = f'{exp_min:g}+ years'
    elif min_match:
        exp_min = float(min_match.group(1))
        exp_label = f'{exp_min:g}+ years'
    elif single_match:
        exp_min = float(single_match.group(1))
        exp_label = f'{exp_min:g}+ years'
    elif any(k in title_low for k in ('intern', 'internship')):
        exp_min, exp_max = 0.0, 1.0
        exp_label = 'Internship (0-1 years)'
    elif any(k in combined for k in ('graduate trainee', 'entry level', 'entry-level', 'fresher')):
        exp_min, exp_max = 0.0, 1.0
        exp_label = 'Entry-level (0-1 years)'
    elif any(k in title_low for k in ('junior', 'jr.', 'jr ', 'associate')):
        exp_min, exp_max = 0.0, 2.0
        exp_label = '0-2 years'
    elif any(k in title_low for k in ('principal', 'staff', 'architect', 'director')):
        exp_min = 7.0
        exp_label = '7+ years'
    elif any(k in title_low for k in ('senior', 'sr.', 'sr ', 'lead')):
        exp_min = 4.0
        exp_label = '4+ years'

    if exp_min is not None and exp_min <= 1.5 and (exp_max is None or exp_max <= 2.0):
        career_level_fit = 'fresher'
    elif any(k in title_low for k in FRESHER_KEYWORDS):
        career_level_fit = 'fresher'
    elif exp_min is not None and exp_min >= 2.0:
        career_level_fit = 'experienced'
    elif any(k in title_low for k in SENIOR_KEYWORDS):
        career_level_fit = 'experienced'
    else:
        career_level_fit = 'any'

    # Required skills
    req_skills = [skill for skill in SKILL_CATALOG if _contains_skill(f'{title} {description}', skill)]

    return {
        'work_arrangement': work_arrangement,
        'experience_required': exp_label,
        'experience_min_years': exp_min,
        'experience_max_years': exp_max,
        'career_level_fit': career_level_fit,
        'required_skills': req_skills,
        'url_valid': validate_application_url(redirect_url),
    }


def _parse_candidate_years(exp_text: Optional[str], resume_text: str) -> Optional[float]:
    if exp_text:
        low = exp_text.strip().lower()
        if any(tok in low for tok in ('fresher', 'student', 'no experience', '0 year', 'entry')):
            return 0.0
        match = re.search(r'(\d+(?:\.\d+)?)\s*\+?\s*(?:yrs?|years?)', low)
        if match:
            return float(match.group(1))
        if re.fullmatch(r'\d+(?:\.\d+)?', low):
            return float(low)
    if resume_text:
        m = re.search(r'(\d+(?:\.\d+)?)\s*\+?\s*(?:yrs?|years?)\s*(?:of\s+)?(?:experience|exp)', resume_text.lower())
        if m:
            return float(m.group(1))
    return None


def extract_candidate_profile(
    db: Optional[Session],
    user_id: Optional[int],
    resume_id: Optional[int] = None,
    overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build unified candidate profile from User, Resume/ATS, and GeneratedResume."""
    overrides = overrides or {}
    if db is None or user_id is None:
        skills = list(overrides.get('skills') or [])
        career_level = overrides.get('career_level') or 'fresher'
        return {
            'skills': skills,
            'has_resume': False,
            'resume_text': '',
            'projects_count': 0,
            'certifications_count': 0,
            'has_education': False,
            'has_internship_or_coursework': False,
            'years_of_experience': overrides.get('exact_years'),
            'career_level': career_level,
            'target_role': overrides.get('target_role') or '',
            'current_title': overrides.get('current_title') or '',
            'previous_title': overrides.get('previous_title') or '',
            'industry': overrides.get('industry') or '',
            'achievements_count': 0,
            'has_leadership': False,
            'has_sufficient_data': bool(skills),
        }

    user_db = crud.get_user(db, user_id)
    prefs = dict(user_db.preferences or {}) if user_db else {}

    resume = None
    ats_result = None
    if resume_id is not None:
        candidate_res = crud.get_resume(db, resume_id)
        if candidate_res and candidate_res.user_id == user_id:
            resume = candidate_res
            ats_result = candidate_res.ats_results[-1] if candidate_res.ats_results else None
    else:
        ats_result = crud.get_latest_ats_result(db, user_id)
        resume = ats_result.resume if ats_result else crud.get_latest_resume(db, user_id)

    latest_gen_resume = db.scalar(
        select(models.GeneratedResume)
        .where(models.GeneratedResume.user_id == user_id)
        .order_by(desc(models.GeneratedResume.updated_at))
    )

    skills: List[str] = []
    if ats_result and ats_result.extracted_skills:
        skills.extend(ats_result.extracted_skills)
    if user_db and user_db.custom_skills:
        skills.extend(user_db.custom_skills)
    if latest_gen_resume:
        for tech in latest_gen_resume.technical_skills or []:
            if isinstance(tech, dict) and tech.get('name'):
                skills.append(str(tech['name']).strip())
        for soft in latest_gen_resume.soft_skills or []:
            if str(soft).strip():
                skills.append(str(soft).strip())
    skills = list(dict.fromkeys([s for s in skills if s]))

    resume_text = (resume.extracted_text or '') if resume else ''
    resume_low = resume_text.lower()
    sec = dict(ats_result.section_analysis or {}) if ats_result else {}

    projects_count = len(latest_gen_resume.projects or []) if latest_gen_resume else 0
    if (sec.get('projects') or {}).get('present'):
        projects_count = max(projects_count, 1)
    elif 'project' in resume_low or 'github.com' in resume_low:
        projects_count = max(projects_count, 1)

    certs_count = len(latest_gen_resume.certifications or []) if latest_gen_resume else 0
    if (sec.get('certifications') or {}).get('present') or 'certified' in resume_low or 'certification' in resume_low:
        certs_count = max(certs_count, 1)

    has_education = bool(
        (user_db and user_db.education)
        or (latest_gen_resume and latest_gen_resume.education)
        or (sec.get('education') or {}).get('present')
    )

    has_internship_or_coursework = any(
        tok in resume_low
        for tok in ('intern', 'coursework', 'b.tech', 'b.e', 'bachelor', 'master', 'hackathon', 'university', 'college')
    ) or bool(latest_gen_resume and (latest_gen_resume.hackathons or latest_gen_resume.education))

    years_exp = overrides.get('exact_years')
    if years_exp is None and prefs.get('years_of_experience') is not None:
        years_exp = float(prefs['years_of_experience'])
    if years_exp is None:
        years_exp = _parse_candidate_years(user_db.experience if user_db else None, resume_text)
    if years_exp is None and latest_gen_resume and latest_gen_resume.experience:
        years_exp = float(len(latest_gen_resume.experience))

    career_level = (
        overrides.get('career_level')
        or prefs.get('career_level')
        or ('experienced' if (years_exp is not None and years_exp >= 1.5) else 'fresher')
    )

    achievements_count = len(latest_gen_resume.achievements or []) if latest_gen_resume else 0
    if re.search(r'\b\d+%|\$\d+|led |architected |mentored |scaled ', resume_low):
        achievements_count = max(achievements_count, 1)

    has_leadership = any(tok in resume_low for tok in ('lead', 'led ', 'mentor', 'managed', 'architect', 'team lead'))

    has_sufficient_data = bool(
        skills
        or resume_text.strip()
        or projects_count > 0
        or years_exp is not None
        or (user_db and (user_db.education or user_db.experience or user_db.target_role))
    )

    return {
        'skills': skills,
        'has_resume': bool(resume_text.strip()),
        'resume_text': resume_text,
        'projects_count': projects_count,
        'certifications_count': certs_count,
        'has_education': has_education,
        'has_internship_or_coursework': has_internship_or_coursework,
        'years_of_experience': years_exp,
        'career_level': career_level,
        'target_role': overrides.get('target_role') or (user_db.target_role if user_db else '') or '',
        'current_title': overrides.get('current_title') or prefs.get('current_job_title') or '',
        'previous_title': overrides.get('previous_title') or prefs.get('previous_job_title') or '',
        'industry': overrides.get('industry') or prefs.get('industry') or '',
        'achievements_count': achievements_count,
        'has_leadership': has_leadership,
        'has_sufficient_data': has_sufficient_data,
    }


def score_job_for_candidate(
    job_dict: Dict[str, Any],
    candidate: Dict[str, Any],
    career_level: Optional[str] = None,
    selected_experience_band: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Unified AI Job Matching Engine supporting both Fresher and Experienced modes.
    Computes transparent, weighted match scores and human-readable recommendation reasons.
    """
    mode = career_level or candidate.get('career_level') or 'fresher'
    title = job_dict.get('title') or ''
    description = job_dict.get('description') or ''
    location = job_dict.get('location') or ''
    job_type = job_dict.get('job_type') or ''
    redirect_url = job_dict.get('redirect_url') or ''

    meta = parse_job_metadata(title, description, location, job_type, redirect_url)
    required_skills = job_dict.get('required_skills') or meta['required_skills']

    if not candidate.get('has_sufficient_data'):
        return {
            **meta,
            'required_skills': required_skills,
            'match_score': None,
            'insufficient_data': True,
            'matched_skills': [],
            'missing_skills': required_skills,
            'recommendation_reasons': [
                'Upload your resume or add skills to your profile to generate an AI match score.'
            ],
            'experience_mismatch': None,
            'score_breakdown': {},
        }

    user_skills = candidate.get('skills') or []
    user_skill_map = {s.lower(): s for s in user_skills}
    full_job_text = f'{title} {description}'.lower()

    matched_skills: List[str] = []
    missing_skills: List[str] = []
    if required_skills:
        for req in required_skills:
            if req.lower() in user_skill_map:
                matched_skills.append(req)
            else:
                missing_skills.append(req)
        skill_score = (len(matched_skills) / len(required_skills)) * 100.0
    else:
        for s_low, s_orig in user_skill_map.items():
            if _contains_skill(full_job_text, s_orig):
                matched_skills.append(s_orig)
        skill_score = min(90.0, (len(matched_skills) / max(1, len(user_skills))) * 100.0 + 25.0) if matched_skills else 30.0

    # Role relevance
    ref_role = candidate.get('current_title') or candidate.get('target_role') or candidate.get('previous_title') or ''
    role_rel = evaluate_target_role_relevance(title, description, ref_role) if ref_role else {'relevance_score': 0.5, 'tier': 'Related Opportunity'}
    role_score = float(role_rel.get('relevance_score', 0.5)) * 100.0

    reasons: List[str] = []
    exp_mismatch: Optional[str] = None
    exp_min = meta['experience_min_years']

    if matched_skills:
        total_req = len(required_skills) if required_skills else len(matched_skills)
        reasons.append(f'Matches {len(matched_skills)}/{total_req} key skills ({", ".join(matched_skills[:4])}).')

    if mode == 'fresher':
        # Do NOT penalize freshers for 0 prior employment; prioritize skills, projects, certs, education
        projects_cnt = candidate.get('projects_count', 0)
        has_intern_course = candidate.get('has_internship_or_coursework', False)
        projects_score = min(100.0, (projects_cnt * 28.0) + (25.0 if has_intern_course else 0.0) + (role_score * 0.35))
        if projects_cnt > 0:
            reasons.append(f'Evaluated {projects_cnt} academic/portfolio project(s) and coursework without penalizing work history.')

        certs_cnt = candidate.get('certifications_count', 0)
        has_edu = candidate.get('has_education', False)
        edu_cert_score = min(100.0, (55.0 if has_edu else 20.0) + min(45.0, certs_cnt * 22.0))
        if certs_cnt > 0 or has_edu:
            reasons.append('Educational background and certifications strengthen entry-level readiness.')

        if exp_min is None or exp_min <= 1.5 or meta['career_level_fit'] == 'fresher':
            entry_fit_score = 100.0
            reasons.append('Entry-level / internship friendly experience requirement.')
        elif exp_min <= 2.5:
            entry_fit_score = 72.0
            exp_mismatch = f'Requests ~{exp_min:g} years experience; highlighted as an achievable stretch role.'
        else:
            entry_fit_score = 30.0
            exp_mismatch = f'Requires {exp_min:g}+ years experience, above typical fresher range.'

        final_score = (
            skill_score * 0.45
            + projects_score * 0.25
            + edu_cert_score * 0.15
            + entry_fit_score * 0.15
        )
        breakdown = {
            'technical_skills': round(skill_score, 1),
            'projects_and_coursework': round(projects_score, 1),
            'education_and_certifications': round(edu_cert_score, 1),
            'entry_level_alignment': round(entry_fit_score, 1),
        }
    else:
        # Experienced mode: keep candidate_experience_years separate from selected_experience_band
        cand_years = candidate.get('years_of_experience')
        band_bounds = EXPERIENCE_RANGE_BOUNDS.get(selected_experience_band) if selected_experience_band else None
        in_selected_band = True
        if band_bounds and exp_min is not None:
            b_lo, b_hi = band_bounds
            eff_max = meta['experience_max_years'] if meta['experience_max_years'] is not None else 50.0
            if (b_lo >= 1.0 and exp_min == 0.0 and (meta['experience_max_years'] is None or meta['experience_max_years'] <= 1.0)):
                in_selected_band = False
            elif eff_max < b_lo or exp_min > b_hi:
                in_selected_band = False
        elif band_bounds and exp_min is None:
            in_selected_band = False

        if not in_selected_band:
            exp_score = 20.0
            exp_mismatch = f'Outside selected {selected_experience_band} years filter ({meta["experience_required"]}).'
        elif cand_years is not None and exp_min is not None:
            if cand_years >= exp_min:
                gap = cand_years - exp_min
                exp_score = 100.0 if gap <= 4 else 88.0
                reasons.append(f'Your {cand_years:g} years of experience meets the {meta["experience_required"]} requirement.')
            else:
                deficit = exp_min - cand_years
                if deficit >= 2.0:
                    exp_score = max(20.0, 65.0 - deficit * 15.0)
                    exp_mismatch = f'Experience mismatch: job requires {exp_min:g}+ years vs {cand_years:g} years on profile.'
                else:
                    exp_score = 78.0
                    exp_mismatch = f'Slightly below target experience ({cand_years:g} vs {exp_min:g}+ years).'
        elif cand_years is not None and cand_years > 0:
            exp_score = 80.0
            reasons.append(f'Considers your {cand_years:g} years of professional experience.')
        elif selected_experience_band:
            exp_score = 75.0
            reasons.append(f'Matches selected {selected_experience_band} years search band ({meta["experience_required"]}).')
        elif exp_min is not None:
            exp_score = 50.0
            exp_mismatch = f'Job specifies {meta["experience_required"]}; enter your exact years of experience to refine fit.'
        else:
            exp_score = 55.0

        # Previous / current role & industry alignment
        industry = (candidate.get('industry') or '').strip().lower()
        industry_bonus = 15.0 if (industry and industry in full_job_text) else 0.0
        prev_title = (candidate.get('previous_title') or '').strip().lower()
        prev_bonus = 15.0 if (prev_title and any(tok in full_job_text for tok in prev_title.split() if len(tok) > 3)) else 0.0
        role_domain_score = min(100.0, role_score * 0.8 + industry_bonus + prev_bonus)
        if role_rel.get('tier') == 'Direct Match':
            reasons.append(f'Strong role alignment with {ref_role}.')
        elif industry_bonus > 0:
            reasons.append(f'Matches your {candidate.get("industry")} industry background.')

        ach_cnt = candidate.get('achievements_count', 0)
        has_lead = candidate.get('has_leadership', False)
        ach_score = min(100.0, 50.0 + min(30.0, ach_cnt * 15.0) + (20.0 if has_lead else 0.0))

        final_score = (
            exp_score * 0.30
            + role_domain_score * 0.25
            + skill_score * 0.25
            + ach_score * 0.20
        )
        breakdown = {
            'experience_alignment': round(exp_score, 1),
            'role_and_industry': round(role_domain_score, 1),
            'technical_skills': round(skill_score, 1),
            'achievements_and_leadership': round(ach_score, 1),
        }

    final_score = round(max(0.0, min(100.0, final_score)), 1)
    if not reasons:
        reasons.append(f'Evaluated for {mode} career level based on available job requirements.')

    return {
        **meta,
        'required_skills': required_skills,
        'match_score': final_score,
        'insufficient_data': False,
        'matched_skills': sorted(matched_skills),
        'missing_skills': sorted(missing_skills),
        'recommendation_reasons': reasons[:4],
        'experience_mismatch': exp_mismatch,
        'score_breakdown': breakdown,
    }


def matches_search_filters(
    job: Dict[str, Any],
    career_level: str,
    work_arrangement: Optional[str] = None,
    job_type_filter: Optional[str] = None,
    experience_range: Optional[str] = None,
    company: Optional[str] = None,
    required_skills_filter: Optional[List[str]] = None,
    industry: Optional[str] = None,
) -> bool:
    """Apply client-requested post-fetch filters cleanly without dropping valid matches unexpectedly."""
    if work_arrangement and work_arrangement.lower() != 'all':
        wa = (job.get('work_arrangement') or '').lower()
        if wa != work_arrangement.lower():
            return False

    if company and company.strip():
        if company.strip().lower() not in (job.get('company') or '').lower():
            return False

    if industry and industry.strip():
        text = f"{job.get('title', '')} {job.get('description', '')} {job.get('category', '')}".lower()
        if industry.strip().lower() not in text:
            return False

    if job_type_filter and job_type_filter.lower() != 'all':
        jt = job_type_filter.lower().replace('_', ' ').replace('-', ' ')
        text = f"{job.get('title', '')} {job.get('job_type', '')} {job.get('description', '')}".lower()
        if jt == 'internship':
            if 'intern' not in text:
                return False
        elif jt == 'graduate trainee':
            if not any(k in text for k in ('graduate', 'trainee', 'fresher')):
                return False
        elif jt == 'entry level':
            if not any(k in text for k in FRESHER_KEYWORDS) and (job.get('experience_min_years') or 0) > 1.5:
                return False
        elif jt == 'full time':
            if 'part time' in (job.get('job_type') or '').lower():
                return False
        elif jt not in text:
            return False

    if experience_range and experience_range in EXPERIENCE_RANGE_BOUNDS:
        lo, hi = EXPERIENCE_RANGE_BOUNDS[experience_range]
        j_min = job.get('experience_min_years')
        j_max = job.get('experience_max_years')
        # Do not show jobs with unknown experience as matching a specific experience band
        if j_min is None:
            return False
        # Exclude 0-year / fresher / 0-1 year jobs from experienced bands (1-3, 3-5, 5-8, 8+)
        if lo >= 1.0 and j_min == 0.0 and (j_max is None or j_max <= 1.0):
            return False
        effective_max = j_max if j_max is not None else 50.0
        if effective_max < lo or j_min > hi:
            return False

    if required_skills_filter:
        job_text = f"{job.get('title', '')} {job.get('description', '')}".lower()
        if not any(_contains_skill(job_text, s) for s in required_skills_filter if s.strip()):
            return False

    return True
