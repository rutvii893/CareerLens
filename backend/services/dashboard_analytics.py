from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .. import models, schemas
from .career_intelligence import DEFAULT_ROLE_PROFILES, find_or_create_role, role_skills


SKILL_CATEGORIES = {
    'Programming Languages': [
        'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'SQL', 'HTML', 'CSS',
        'Go', 'Rust', 'Ruby', 'PHP', 'Swift', 'Kotlin',
    ],
    'Frameworks & Libraries': [
        'React', 'Angular', 'Vue', 'Node.js', 'Django', 'FastAPI', 'Flask', 'Spring', 'Spring Boot',
        'Express', 'Next.js', 'Tailwind', 'Tailwind CSS', 'Bootstrap', 'PyTorch', 'TensorFlow',
        'Pandas', 'NumPy', 'Scikit-Learn',
    ],
    'Cloud & Databases': [
        'PostgreSQL', 'MySQL', 'MongoDB', 'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes',
        'Redis', 'Firebase', 'Terraform', 'Linux',
    ],
    'Tools & Methodologies': [
        'Git', 'REST API', 'GraphQL', 'Microservices', 'CI/CD', 'Agile', 'Scrum', 'Figma',
        'Wireframing', 'User Research', 'Product Strategy', 'Project Management', 'Data Analysis',
        'Machine Learning', 'Deep Learning', 'NLP', 'ETL', 'Data Warehousing', 'Spark', 'Kafka',
        'Airflow', 'Tableau', 'Power BI', 'System Design', 'Data Structures', 'Algorithms',
    ],
    'Core & Soft Skills': [
        'Communication', 'Problem-solving', 'Problem Solving', 'Leadership', 'Teamwork',
    ],
}

COMMUNICATION_KEYWORDS = {'communication', 'leadership', 'teamwork', 'presentation', 'collaboration', 'mentoring'}
PROBLEM_SOLVING_KEYWORDS = {
    'problem-solving', 'problem solving', 'data structures', 'algorithms', 'system design',
    'python', 'java', 'c++', 'sql', 'machine learning', 'data analysis', 'debugging',
}


def categorize_skill(skill: str) -> str:
    """Return the canonical category for a given skill name."""
    s_lower = skill.strip().lower()
    for category, known_list in SKILL_CATEGORIES.items():
        if any(k.lower() == s_lower for k in known_list):
            return category
    return 'Other'


def record_skill_history_snapshots(
    db: Session,
    user_id: int,
    skill_scores: Dict[str, float],
    source: str,
    recorded_at: Optional[datetime] = None,
) -> None:
    """Persist timestamped skill proficiency snapshots for historical progress tracking."""
    if not skill_scores:
        return
    ts = recorded_at or datetime.now(timezone.utc)
    for skill_name, score in skill_scores.items():
        cleaned = (skill_name or '').strip()
        if not cleaned:
            continue
        bounded = round(max(0.0, min(100.0, float(score))), 1)
        db.add(models.SkillHistory(
            user_id=user_id,
            skill_name=cleaned,
            score=bounded,
            source=source,
            recorded_at=ts,
        ))
    db.commit()


def _estimate_resume_skill_score(skill: str, resume_text: Optional[str]) -> float:
    """Derive a deterministic evidence score (75-90) from resume text occurrence frequency."""
    if not resume_text:
        return 75.0
    pattern = re.escape(skill).replace(r'\ ', r'\s+')
    matches = re.findall(rf'(?<!\w){pattern}(?!\w)', resume_text, flags=re.IGNORECASE)
    count = len(matches)
    if count <= 1:
        return 75.0
    return float(min(90.0, 75.0 + min(3, count - 1) * 5.0))


def compute_skill_proficiency_profile(
    db: Session,
    user_db: Optional[models.User],
    latest_ats: Optional[models.ResumeAnalysis],
    target_role_override: Optional[str] = None,
) -> dict:
    """Compute unified skill proficiencies, gaps, and categories for a user from real DB data."""
    extracted = list(latest_ats.extracted_skills or []) if latest_ats else []
    resume_text = latest_ats.resume.extracted_text if (latest_ats and latest_ats.resume) else None
    custom = list(user_db.custom_skills or []) if user_db else []

    latest_gen_resume = None
    if user_db:
        latest_gen_resume = db.scalar(
            select(models.GeneratedResume)
            .where(models.GeneratedResume.user_id == user_db.id)
            .order_by(desc(models.GeneratedResume.updated_at))
        )

    gen_tech_scores: Dict[str, tuple[str, float]] = {}
    gen_soft_skills: List[str] = []
    if latest_gen_resume:
        for tech in latest_gen_resume.technical_skills or []:
            if isinstance(tech, dict) and tech.get('name'):
                name = str(tech['name']).strip()
                pct = float(tech.get('knowledge_percent') or 0.0)
                gen_tech_scores[name.lower()] = (name, pct)
        for soft in latest_gen_resume.soft_skills or []:
            if str(soft).strip():
                gen_soft_skills.append(str(soft).strip())

    all_skills = list(dict.fromkeys(
        extracted + custom + [name for name, _ in gen_tech_scores.values()] + gen_soft_skills
    ))

    prefs = dict(user_db.preferences or {}) if user_db else {}
    target_role = (
        target_role_override
        or (user_db.target_role if user_db and user_db.target_role else 'Full Stack Engineer')
    ).strip()
    target_score = float(prefs.get('target_score', 80.0))
    skill_assessments = dict(prefs.get('skill_assessments') or {})

    categorized = {cat: [] for cat in SKILL_CATEGORIES}
    categorized['Other'] = []
    for skill in all_skills:
        categorized[categorize_skill(skill)].append(skill)
    categorized = {k: v for k, v in categorized.items() if v}

    role_obj = find_or_create_role(db, None, target_role)
    req_skills = (
        role_skills(role_obj)
        if role_obj and role_obj.skills
        else DEFAULT_ROLE_PROFILES.get(
            target_role,
            ['Python', 'JavaScript', 'React', 'SQL', 'Git', 'REST API', 'Docker'],
        )
    )

    user_skills_map: Dict[str, dict] = {}
    for s in extracted:
        user_skills_map[s.lower()] = {
            'name': s,
            'source': 'resume',
            'learning_progress': 0.0,
            'explicit_score': None,
            'evidence_score': _estimate_resume_skill_score(s, resume_text),
        }
    for s in custom:
        if s.lower() not in user_skills_map:
            user_skills_map[s.lower()] = {
                'name': s,
                'source': 'custom',
                'learning_progress': 0.0,
                'explicit_score': None,
                'evidence_score': 65.0,
            }
    for s_low, (s_name, pct) in gen_tech_scores.items():
        if s_low in user_skills_map:
            user_skills_map[s_low]['explicit_score'] = max(
                float(user_skills_map[s_low]['explicit_score'] or 0.0), pct
            )
        else:
            user_skills_map[s_low] = {
                'name': s_name,
                'source': 'resume_builder',
                'learning_progress': 0.0,
                'explicit_score': pct,
                'evidence_score': pct,
            }
    for soft in gen_soft_skills:
        if soft.lower() not in user_skills_map:
            user_skills_map[soft.lower()] = {
                'name': soft,
                'source': 'resume_builder',
                'learning_progress': 0.0,
                'explicit_score': None,
                'evidence_score': 75.0,
            }

    for s, meta in skill_assessments.items():
        if not isinstance(meta, dict):
            continue
        s_low = s.lower()
        lp = float(meta.get('learning_progress', 0.0) or 0.0)
        exp = float(meta['current_score']) if meta.get('current_score') is not None else None
        if s_low in user_skills_map:
            user_skills_map[s_low]['learning_progress'] = lp
            if exp is not None:
                user_skills_map[s_low]['explicit_score'] = exp
        else:
            user_skills_map[s_low] = {
                'name': s,
                'source': 'assessed',
                'learning_progress': lp,
                'explicit_score': exp,
                'evidence_score': 0.0,
            }

    all_evaluated_skills = list(dict.fromkeys(req_skills + all_skills))
    assessments: List[schemas.SkillAssessmentItem] = []
    skills_to_improve: List[schemas.SkillAssessmentItem] = []
    skills_meeting: List[schemas.SkillAssessmentItem] = []
    individual_gaps: List[float] = []

    for skill in all_evaluated_skills:
        s_lower = skill.lower()
        if s_lower in user_skills_map:
            info = user_skills_map[s_lower]
            learning_pct = info['learning_progress']
            if info['explicit_score'] is not None:
                c_score = round(max(info['explicit_score'], learning_pct), 1)
            else:
                c_score = round(max(info['evidence_score'], learning_pct), 1)
            source_tag = info['source']
            gap_pct = round(max(0.0, target_score - c_score) / max(1.0, target_score) * 100.0, 1)
            status_label = 'meets_target' if c_score >= target_score else 'needs_improvement'
            learning_progress_val = learning_pct
        else:
            c_score = 0.0
            source_tag = 'missing'
            gap_pct = 100.0
            status_label = 'missing'
            learning_progress_val = 0.0

        if skill in req_skills:
            individual_gaps.append(gap_pct)

        item = schemas.SkillAssessmentItem(
            name=skill,
            category=categorize_skill(skill),
            current_score=c_score,
            target_score=target_score,
            gap_percentage=gap_pct,
            status=status_label,
            source=source_tag,
            learning_progress=learning_progress_val,
        )
        assessments.append(item)
        if status_label == 'meets_target':
            skills_meeting.append(item)
        else:
            skills_to_improve.append(item)

    overall_gap = round(sum(individual_gaps) / len(individual_gaps), 1) if individual_gaps else 0.0
    role_matching = [
        s for s in req_skills
        if s.lower() in user_skills_map and (
            user_skills_map[s.lower()]['explicit_score'] is not None
            or user_skills_map[s.lower()]['evidence_score'] > 0
            or user_skills_map[s.lower()]['learning_progress'] > 0
        )
    ]
    role_missing = [s for s in req_skills if s not in role_matching]
    role_readiness = round((len(role_matching) / len(req_skills) * 100), 1) if req_skills else 0.0

    return {
        'extracted_skills': extracted,
        'custom_skills': custom,
        'all_skills': all_skills,
        'categorized_skills': categorized,
        'target_role': target_role,
        'target_score': target_score,
        'required_skills': req_skills,
        'overall_skill_gap_percentage': overall_gap,
        'skills_to_improve': skills_to_improve,
        'skills_meeting_target': skills_meeting,
        'assessments': assessments,
        'role_matching_skills': role_matching,
        'role_missing_skills': role_missing,
        'role_readiness_score': role_readiness,
        'latest_gen_resume': latest_gen_resume,
    }


def _parse_years_from_experience_text(exp_text: Optional[str]) -> Optional[float]:
    if not exp_text:
        return None
    lowered = exp_text.strip().lower()
    if any(tok in lowered for tok in ('fresher', 'student', 'no experience', '0 year', 'entry')):
        return 0.0
    match = re.search(r'(\d+(?:\.\d+)?)\s*\+?\s*(?:yrs?|years?)', lowered)
    if match:
        return float(match.group(1))
    num = re.fullmatch(r'\d+(?:\.\d+)?', lowered)
    if num:
        return float(num.group(0))
    return None


def _build_readiness_radar(
    user_db: Optional[models.User],
    latest_ats: Optional[models.ResumeAnalysis],
    latest_gen_resume: Optional[models.GeneratedResume],
    interviews: List[models.InterviewSession],
    proficiency_profile: dict,
) -> List[schemas.RadarDimensionItem]:
    assessments: List[schemas.SkillAssessmentItem] = proficiency_profile['assessments']
    all_skills_lower = {s.lower() for s in proficiency_profile['all_skills']}
    prefs = dict(user_db.preferences or {}) if user_db else {}

    # 1. Technical skills
    tech_items = [a for a in assessments if a.category != 'Core & Soft Skills' and a.current_score > 0]
    if tech_items:
        tech_avg = round(sum(a.current_score for a in tech_items) / len(tech_items), 1)
        tech_dim = schemas.RadarDimensionItem(
            dimension='Technical skills',
            score=tech_avg,
            available=True,
            explanation=f'Average proficiency across {len(tech_items)} verified/assessed technical skills.',
        )
    elif proficiency_profile['required_skills']:
        tech_dim = schemas.RadarDimensionItem(
            dimension='Technical skills',
            score=0.0,
            available=False,
            explanation='Upload a resume or add skills to measure technical proficiency.',
        )
    else:
        tech_dim = schemas.RadarDimensionItem(
            dimension='Technical skills',
            score=None,
            available=False,
            explanation='No technical skill data available yet.',
        )

    # 2. Communication
    comm_skills_present = [s for s in all_skills_lower if s in COMMUNICATION_KEYWORDS]
    behav_scores = []
    for sess in interviews:
        q_map = {q.get('id'): q for q in (sess.questions or []) if isinstance(q, dict)}
        for fb in (sess.feedback or []):
            if not isinstance(fb, dict):
                continue
            q = q_map.get(fb.get('question_id'), {})
            if (q.get('category') or '').lower() == 'behavioral' and fb.get('score') is not None:
                behav_scores.append(float(fb['score']))

    if behav_scores or comm_skills_present:
        parts = []
        if behav_scores:
            parts.append(sum(behav_scores) / len(behav_scores))
        if comm_skills_present:
            parts.append(min(90.0, 65.0 + len(comm_skills_present) * 8.0))
        comm_score = round(sum(parts) / len(parts), 1)
        comm_dim = schemas.RadarDimensionItem(
            dimension='Communication',
            score=comm_score,
            available=True,
            explanation=(
                f'Derived from {len(behav_scores)} behavioral interview evaluation(s) and '
                f'{len(comm_skills_present)} communication competency tag(s).'
            ),
        )
    else:
        comm_dim = schemas.RadarDimensionItem(
            dimension='Communication',
            score=None,
            available=False,
            explanation='Complete a behavioral mock interview or add soft skills to measure.',
        )

    # 3. Projects
    gen_projects = list(latest_gen_resume.projects or []) if latest_gen_resume else []
    sec_projects = bool(
        latest_ats and isinstance(latest_ats.section_analysis, dict)
        and (latest_ats.section_analysis.get('projects') or {}).get('present')
    )
    if gen_projects or sec_projects:
        proj_score = 70.0 if sec_projects else 55.0
        if gen_projects:
            proj_score = min(100.0, max(proj_score, 55.0 + len(gen_projects) * 15.0))
        proj_dim = schemas.RadarDimensionItem(
            dimension='Projects',
            score=round(proj_score, 1),
            available=True,
            explanation=(
                f'Based on {len(gen_projects)} documented builder project(s)'
                + (' and verified Projects section in uploaded resume.' if sec_projects else '.')
            ),
        )
    else:
        proj_dim = schemas.RadarDimensionItem(
            dimension='Projects',
            score=None,
            available=False,
            explanation='Upload a resume with a Projects section or add projects in Resume Builder.',
        )

    # 4. Professional experience
    gen_exp = list(latest_gen_resume.experience or []) if latest_gen_resume else []
    sec_exp = bool(
        latest_ats and isinstance(latest_ats.section_analysis, dict)
        and (latest_ats.section_analysis.get('experience') or {}).get('present')
    )
    years_exp = prefs.get('years_of_experience')
    if years_exp is None and user_db:
        years_exp = _parse_years_from_experience_text(user_db.experience)

    if years_exp is not None or gen_exp or sec_exp:
        if years_exp is not None:
            if years_exp <= 0:
                exp_score = 45.0 if (sec_exp or gen_exp) else 35.0
            elif years_exp < 2:
                exp_score = 65.0
            elif years_exp < 5:
                exp_score = 82.0
            else:
                exp_score = 94.0
        elif gen_exp:
            exp_score = min(92.0, 60.0 + len(gen_exp) * 15.0)
        else:
            exp_score = 72.0
        exp_dim = schemas.RadarDimensionItem(
            dimension='Professional experience',
            score=round(exp_score, 1),
            available=True,
            explanation='Calculated from profile experience duration, resume Experience section, and work entries.',
        )
    else:
        exp_dim = schemas.RadarDimensionItem(
            dimension='Professional experience',
            score=None,
            available=False,
            explanation='No experience history recorded in profile or uploaded resume yet.',
        )

    # 5. Problem-solving
    ps_skills = [s for s in all_skills_lower if s in PROBLEM_SOLVING_KEYWORDS]
    hackathons = list(latest_gen_resume.hackathons or []) if latest_gen_resume else []
    tech_interview_scores = []
    for sess in interviews:
        q_map = {q.get('id'): q for q in (sess.questions or []) if isinstance(q, dict)}
        for fb in (sess.feedback or []):
            if not isinstance(fb, dict):
                continue
            q = q_map.get(fb.get('question_id'), {})
            if (q.get('category') or '').lower() == 'technical' and fb.get('score') is not None:
                tech_interview_scores.append(float(fb['score']))

    if ps_skills or hackathons or tech_interview_scores:
        signals = []
        if ps_skills:
            signals.append(min(92.0, 55.0 + len(ps_skills) * 7.5))
        if hackathons:
            signals.append(min(95.0, 70.0 + len(hackathons) * 10.0))
        if tech_interview_scores:
            signals.append(sum(tech_interview_scores) / len(tech_interview_scores))
        ps_score = round(sum(signals) / len(signals), 1)
        ps_dim = schemas.RadarDimensionItem(
            dimension='Problem-solving',
            score=ps_score,
            available=True,
            explanation=(
                f'Computed from {len(ps_skills)} analytical/algorithmic skill(s), '
                f'{len(hackathons)} hackathon(s), and {len(tech_interview_scores)} technical interview answer(s).'
            ),
        )
    else:
        ps_dim = schemas.RadarDimensionItem(
            dimension='Problem-solving',
            score=None,
            available=False,
            explanation='Add analytical skills or complete technical interview questions to measure.',
        )

    # 6. Interview readiness
    scored_sessions = [float(s.score) for s in interviews if s.score is not None]
    if scored_sessions:
        iv_avg = round(sum(scored_sessions) / len(scored_sessions), 1)
        iv_dim = schemas.RadarDimensionItem(
            dimension='Interview readiness',
            score=iv_avg,
            available=True,
            explanation=f'Average score across {len(scored_sessions)} evaluated AI mock interview session(s).',
        )
    else:
        iv_dim = schemas.RadarDimensionItem(
            dimension='Interview readiness',
            score=None,
            available=False,
            explanation='Complete a mock interview session in Interview Prep to generate this score.',
        )

    return [tech_dim, comm_dim, proj_dim, exp_dim, ps_dim, iv_dim]


def _bucket_key_and_label(dt: datetime, period: str) -> tuple[str, str]:
    if period == 'weekly':
        iso_year, iso_week, _ = dt.isocalendar()
        return f'{iso_year}-W{iso_week:02d}', f'W{iso_week} {iso_year}'
    return dt.strftime('%Y-%m'), dt.strftime('%b %Y')


def _build_skill_timeline(
    db: Session,
    user_id: int,
    period: str = 'monthly',
) -> schemas.SkillDevelopmentTimeline:
    safe_period = 'weekly' if period == 'weekly' else 'monthly'

    history_rows = db.scalars(
        select(models.SkillHistory)
        .where(models.SkillHistory.user_id == user_id)
        .order_by(models.SkillHistory.recorded_at.asc())
    ).all()

    ats_rows = db.scalars(
        select(models.ResumeAnalysis)
        .join(models.Resume)
        .where(models.Resume.user_id == user_id)
        .order_by(models.ResumeAnalysis.created_at.asc())
    ).all()

    interview_rows = db.scalars(
        select(models.InterviewSession)
        .where(models.InterviewSession.user_id == user_id)
        .order_by(models.InterviewSession.created_at.asc())
    ).all()

    buckets: Dict[str, dict] = defaultdict(lambda: {
        'label': '',
        'skill_scores': [],
        'ats_scores': [],
        'skills_counts': [],
        'interview_scores': [],
        'records_count': 0,
    })

    for row in history_rows:
        if not row.recorded_at:
            continue
        key, label = _bucket_key_and_label(row.recorded_at, safe_period)
        buckets[key]['label'] = label
        buckets[key]['skill_scores'].append(float(row.score))
        buckets[key]['records_count'] += 1

    for ats in ats_rows:
        if not ats.created_at:
            continue
        key, label = _bucket_key_and_label(ats.created_at, safe_period)
        buckets[key]['label'] = label
        if ats.overall_score is not None:
            buckets[key]['ats_scores'].append(float(ats.overall_score))
        buckets[key]['skills_counts'].append(len(ats.extracted_skills or []))
        buckets[key]['records_count'] += 1

    for sess in interview_rows:
        if not sess.created_at or sess.score is None:
            continue
        key, label = _bucket_key_and_label(sess.created_at, safe_period)
        buckets[key]['label'] = label
        buckets[key]['interview_scores'].append(float(sess.score))
        buckets[key]['records_count'] += 1

    points: List[schemas.SkillTimelinePoint] = []
    for key in sorted(buckets.keys()):
        b = buckets[key]
        avg_skill = round(sum(b['skill_scores']) / len(b['skill_scores']), 1) if b['skill_scores'] else None
        avg_ats = round(sum(b['ats_scores']) / len(b['ats_scores']), 1) if b['ats_scores'] else None
        avg_iv = round(sum(b['interview_scores']) / len(b['interview_scores']), 1) if b['interview_scores'] else None
        max_skills_cnt = max(b['skills_counts']) if b['skills_counts'] else 0
        points.append(schemas.SkillTimelinePoint(
            period_key=key,
            period_label=b['label'],
            avg_skill_score=avg_skill,
            ats_score=avg_ats,
            skills_count=max_skills_cnt,
            interview_score=avg_iv,
            records_count=b['records_count'],
        ))

    # Compute previous vs current from real points having avg_skill_score (or ats_score)
    metric_series = [p.avg_skill_score for p in points if p.avg_skill_score is not None]
    if len(metric_series) < 2:
        ats_series = [p.ats_score for p in points if p.ats_score is not None]
        if len(ats_series) >= len(metric_series):
            metric_series = ats_series

    prev_val = metric_series[-2] if len(metric_series) >= 2 else (metric_series[0] if metric_series else None)
    curr_val = metric_series[-1] if metric_series else None
    delta = round(curr_val - prev_val, 1) if (curr_val is not None and prev_val is not None and len(metric_series) >= 2) else None

    return schemas.SkillDevelopmentTimeline(
        period=safe_period,
        has_sufficient_history=len(points) >= 2,
        previous_avg_score=prev_val,
        current_avg_score=curr_val,
        trend_delta=delta,
        points=points,
    )


def _build_application_analytics(
    db: Session,
    user_id: int,
    days_filter: Optional[int] = None,
) -> schemas.ApplicationAnalytics:
    query = select(models.Application).where(models.Application.user_id == user_id)
    if days_filter is not None and days_filter > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_filter)
        query = query.where(models.Application.applied_at >= cutoff)

    apps = db.scalars(query).all()
    saved_count = sum(1 for a in apps if a.status == 'saved')
    applied_count = sum(1 for a in apps if a.status == 'applied')
    shortlisted_count = sum(1 for a in apps if a.status == 'shortlisted')
    interview_count = sum(1 for a in apps if a.status in {'interviewing', 'interview_scheduled'})
    rejected_count = sum(1 for a in apps if a.status == 'rejected')
    offer_count = sum(1 for a in apps if a.status == 'offer')

    total_submitted = applied_count + shortlisted_count + interview_count + rejected_count + offer_count
    interviews_received = shortlisted_count + interview_count + offer_count
    successful_apps = offer_count
    conversion_rate = round((interviews_received / total_submitted) * 100.0, 1) if total_submitted > 0 else 0.0

    breakdown = [
        schemas.ApplicationStageItem(stage='Applied', key='applied', count=applied_count),
        schemas.ApplicationStageItem(stage='Shortlisted', key='shortlisted', count=shortlisted_count),
        schemas.ApplicationStageItem(stage='Interview Scheduled', key='interview_scheduled', count=interview_count),
        schemas.ApplicationStageItem(stage='Rejected', key='rejected', count=rejected_count),
        schemas.ApplicationStageItem(stage='Offers Received', key='offer', count=offer_count),
    ]

    return schemas.ApplicationAnalytics(
        total_applications=total_submitted,
        saved_count=saved_count,
        interviews_received=interviews_received,
        successful_applications=successful_apps,
        conversion_rate=conversion_rate,
        days_filter=days_filter,
        breakdown=breakdown,
    )


def build_dashboard_analytics(
    db: Session,
    user_id: int,
    target_role_override: Optional[str] = None,
    period: str = 'monthly',
    days: Optional[int] = None,
) -> schemas.DashboardAnalyticsResponse:
    """Build complete, user-isolated dashboard analytics strictly from persisted DB records."""
    from .. import crud

    user_db = crud.get_user(db, user_id)
    latest_ats = crud.get_latest_ats_result(db, user_id)
    dash_metrics = crud.get_dashboard_metrics(db, user_id, target_role_override=target_role_override)
    proficiency_profile = compute_skill_proficiency_profile(
        db, user_db, latest_ats, target_role_override=target_role_override
    )
    interviews = crud.list_user_interview_sessions(db, user_id)

    assessments: List[schemas.SkillAssessmentItem] = proficiency_profile['assessments']
    target_role = proficiency_profile['target_role']
    target_score = proficiency_profile['target_score']
    req_skills_set = {s.lower() for s in proficiency_profile['required_skills']}

    # Skill Proficiency Overview items (prioritize user skills + top missing required skills)
    proficiency_items: List[schemas.SkillProficiencyItem] = []
    for item in assessments:
        if item.current_score <= 0 and item.name.lower() not in req_skills_set:
            continue
        if item.current_score >= target_score:
            st = 'strong'
            detail = f'Meets {target_score:.0f}% target benchmark ({item.source})'
        elif item.current_score >= 50.0:
            st = 'moderate'
            detail = f'{round(target_score - item.current_score, 1)}% below target ({item.source})'
        elif item.current_score > 0.0:
            st = 'needs_improvement'
            detail = f'Developing skill ({item.source})'
        else:
            st = 'missing'
            detail = f'Required for {target_role}; not yet verified'

        proficiency_items.append(schemas.SkillProficiencyItem(
            name=item.name,
            category=item.category,
            proficiency=item.current_score,
            target_score=item.target_score,
            status=st,
            source=item.source,
            details=detail,
        ))

    # Sort descending by proficiency, then required skills first
    proficiency_items.sort(
        key=lambda x: (x.proficiency, 1 if x.name.lower() in req_skills_set else 0),
        reverse=True,
    )

    strongest = [p.name for p in proficiency_items if p.proficiency >= max(75.0, target_score * 0.9)][:5]
    needing_improvement = [
        p.name for p in proficiency_items
        if p.proficiency < target_score and p.name.lower() in req_skills_set
    ][:5]

    radar = _build_readiness_radar(
        user_db=user_db,
        latest_ats=latest_ats,
        latest_gen_resume=proficiency_profile['latest_gen_resume'],
        interviews=interviews,
        proficiency_profile=proficiency_profile,
    )

    timeline = _build_skill_timeline(db, user_id, period=period)
    app_analytics = _build_application_analytics(db, user_id, days_filter=days)

    # Skill Gap Analysis for target role
    matching_gap_items: List[schemas.SkillGapComparisonItem] = []
    improving_gap_items: List[schemas.SkillGapComparisonItem] = []
    missing_gap_items: List[schemas.SkillGapComparisonItem] = []

    assessment_by_lower = {a.name.lower(): a for a in assessments}
    for req in proficiency_profile['required_skills']:
        a = assessment_by_lower.get(req.lower())
        c_score = a.current_score if a else 0.0
        gap_val = round(max(0.0, target_score - c_score), 1)
        if c_score >= target_score:
            g_status = 'matching'
            prio = 'low'
        elif c_score > 0:
            g_status = 'improving'
            prio = 'medium' if gap_val <= 25 else 'high'
        else:
            g_status = 'missing'
            prio = 'high'

        comp_item = schemas.SkillGapComparisonItem(
            name=req,
            category=categorize_skill(req),
            current_score=c_score,
            required_score=target_score,
            gap=gap_val,
            status=g_status,
            priority=prio,
        )
        if g_status == 'matching':
            matching_gap_items.append(comp_item)
        elif g_status == 'improving':
            improving_gap_items.append(comp_item)
        else:
            missing_gap_items.append(comp_item)

    priorities: List[str] = []
    for item in missing_gap_items[:3]:
        priorities.append(f'Build foundational proficiency in {item.name} (0% vs {target_score:.0f}% required)')
    for item in improving_gap_items[:2]:
        priorities.append(f'Close {item.gap:.0f}% gap in {item.name} ({item.current_score:.0f}% -> {target_score:.0f}%)')

    skill_gap_insights = schemas.SkillGapInsights(
        target_role=target_role,
        target_score=target_score,
        overall_readiness=proficiency_profile['role_readiness_score'],
        matching_skills=matching_gap_items,
        missing_skills=missing_gap_items,
        skills_requiring_improvement=improving_gap_items,
        recommended_priorities=priorities,
    )

    # Summary cards (strictly real backend counts)
    all_apps = crud.get_user_saved_jobs(db, user_id)
    submitted_count = sum(1 for a in all_apps if a.status != 'saved')
    interview_opps = sum(
        1 for a in all_apps if a.status in {'shortlisted', 'interviewing', 'interview_scheduled', 'offer'}
    )
    matched_jobs_count = len(dash_metrics.recommended_jobs or []) + sum(
        1 for a in all_apps if (a.match_score or 0) > 0
    )

    summary_cards = schemas.DashboardSummaryCards(
        career_readiness_score=round(dash_metrics.readiness_score, 1),
        total_skills_identified=len(proficiency_profile['all_skills']),
        matched_job_opportunities=matched_jobs_count,
        applications_submitted=submitted_count,
        interview_opportunities=interview_opps,
    )

    available_roles = [r.name for r in crud.list_career_roles(db)] or list(DEFAULT_ROLE_PROFILES.keys())

    return schemas.DashboardAnalyticsResponse(
        target_role=target_role,
        available_roles=available_roles,
        summary_cards=summary_cards,
        skill_proficiency=proficiency_items,
        strongest_skills=strongest,
        skills_needing_improvement=needing_improvement,
        readiness_radar=radar,
        skill_timeline=timeline,
        application_analytics=app_analytics,
        skill_gap_analysis=skill_gap_insights,
    )
