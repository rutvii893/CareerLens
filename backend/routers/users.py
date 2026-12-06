from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from .. import crud, models, schemas
from ..dependencies import get_current_user, get_db
from ..services.career_intelligence import DEFAULT_ROLE_PROFILES
from ..services.dashboard_analytics import build_dashboard_analytics, compute_skill_proficiency_profile

router = APIRouter(prefix='/users', tags=['users'])

SKILL_CATEGORIES = {
    'Programming Languages': ['Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'SQL', 'HTML', 'CSS', 'Go', 'Rust', 'Ruby', 'PHP', 'Swift', 'Kotlin'],
    'Frameworks & Libraries': ['React', 'Angular', 'Vue', 'Node.js', 'Django', 'FastAPI', 'Flask', 'Spring', 'Express', 'Next.js', 'Tailwind', 'Bootstrap', 'PyTorch', 'TensorFlow', 'Pandas', 'NumPy'],
    'Cloud & Databases': ['PostgreSQL', 'MySQL', 'MongoDB', 'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Redis', 'Firebase'],
    'Tools & Methodologies': ['Git', 'REST API', 'GraphQL', 'CI/CD', 'Linux', 'Agile', 'Scrum', 'Figma', 'Wireframing', 'User Research', 'Product Strategy', 'Project Management', 'Data Analysis', 'Machine Learning', 'Deep Learning'],
}


@router.get('/me', response_model=schemas.UserRead)
def read_me(current_user: schemas.UserRead = Depends(get_current_user), db: Session = Depends(get_db)):
    user_db = crud.get_user(db, current_user.id)
    if not user_db:
        raise HTTPException(status_code=404, detail='User not found')
    return user_db


@router.put('/me', response_model=schemas.UserRead)
def update_me(updates: schemas.UserUpdate, db: Session = Depends(get_db), current_user: schemas.UserRead = Depends(get_current_user)):
    user_db = crud.get_user(db, current_user.id)
    if not user_db:
        raise HTTPException(status_code=404, detail='User not found')

    if updates.email and updates.email != user_db.email:
        existing = crud.get_user_by_email(db, updates.email)
        if existing and existing.id != user_db.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Email already in use')

    updated = crud.update_user(db, user_db, updates)
    return updated


@router.get('/me/dashboard', response_model=schemas.DashboardMetrics)
def get_dashboard(
    targetRole: str | None = None,
    db: Session = Depends(get_db),
    current_user: schemas.UserRead = Depends(get_current_user),
):
    return crud.get_dashboard_metrics(db, current_user.id, target_role_override=targetRole)


@router.get('/me/analytics', response_model=schemas.DashboardAnalyticsResponse)
def get_dashboard_analytics(
    targetRole: str | None = None,
    period: str = Query('monthly', pattern='^(weekly|monthly)$'),
    days: int | None = Query(None, ge=1, le=3650),
    db: Session = Depends(get_db),
    current_user: schemas.UserRead = Depends(get_current_user),
):
    """Return full user-specific dashboard analytics computed from persisted database records."""
    return build_dashboard_analytics(
        db=db,
        user_id=current_user.id,
        target_role_override=targetRole,
        period=period,
        days=days,
    )


@router.put('/me/career-preferences', response_model=schemas.UserRead)
def update_career_preferences(
    prefs_in: schemas.CareerLevelPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: schemas.UserRead = Depends(get_current_user),
):
    """Persist career level (fresher/experienced) and job-search profile preferences."""
    user_db = crud.get_user(db, current_user.id)
    if not user_db:
        raise HTTPException(status_code=404, detail='User not found')
    prefs = dict(user_db.preferences or {})
    for key, value in prefs_in.model_dump(exclude_none=True).items():
        prefs[key] = value
    user_db.preferences = prefs
    if prefs_in.years_of_experience is not None and not user_db.experience:
        user_db.experience = f'{prefs_in.years_of_experience:g} years'
    elif prefs_in.career_level == 'fresher' and not user_db.experience:
        user_db.experience = 'Fresher (0-1 years)'
    db.add(user_db)
    db.commit()
    db.refresh(user_db)
    return user_db


@router.put('/me/target-goal', response_model=schemas.UserRead)
def update_target_goal(goal_in: schemas.TargetGoalUpdateRequest, db: Session = Depends(get_db), current_user: schemas.UserRead = Depends(get_current_user)):
    user = crud.update_user_target_goal(db, current_user.id, goal_in.target_role, goal_in.target_score)
    if not user:
        raise HTTPException(status_code=404, detail='User not found')
    return user


@router.get('/me/skills', response_model=schemas.SkillsResponse)
def get_user_skills(
    targetRole: str | None = None,
    db: Session = Depends(get_db),
    current_user: schemas.UserRead = Depends(get_current_user),
):
    user_db = crud.get_user(db, current_user.id)
    latest_ats = crud.get_latest_ats_result(db, current_user.id)
    profile = compute_skill_proficiency_profile(db, user_db, latest_ats, target_role_override=targetRole)

    return schemas.SkillsResponse(
        extracted_skills=profile['extracted_skills'],
        custom_skills=profile['custom_skills'],
        all_skills=profile['all_skills'],
        categorized_skills=profile['categorized_skills'],
        target_role=profile['target_role'],
        target_score=profile['target_score'],
        overall_skill_gap_percentage=profile['overall_skill_gap_percentage'],
        skills_to_improve=profile['skills_to_improve'],
        skills_meeting_target=profile['skills_meeting_target'],
        assessments=profile['assessments'],
        role_matching_skills=profile['role_matching_skills'],
        role_missing_skills=profile['role_missing_skills'],
        role_readiness_score=profile['role_readiness_score'],
    )


@router.put('/me/skills/assessment', response_model=schemas.SkillsResponse)
def update_skill_assessment(
    assessment_in: schemas.SkillAssessmentUpdateRequest,
    db: Session = Depends(get_db),
    current_user: schemas.UserRead = Depends(get_current_user),
):
    crud.update_user_skill_assessment(
        db,
        current_user.id,
        assessment_in.skill_name.strip(),
        assessment_in.current_score,
        assessment_in.target_score or 80.0,
    )
    return get_user_skills(db=db, current_user=current_user)


@router.post('/me/skills', response_model=schemas.SkillsResponse)
def add_custom_skill(skill_in: schemas.CustomSkillCreate, db: Session = Depends(get_db), current_user: schemas.UserRead = Depends(get_current_user)):
    if not skill_in.skill_name.strip():
        raise HTTPException(status_code=400, detail='Skill name cannot be empty')
    crud.add_user_custom_skill(db, current_user.id, skill_in.skill_name.strip())
    if skill_in.current_score is not None:
        crud.update_user_skill_assessment(db, current_user.id, skill_in.skill_name.strip(), skill_in.current_score)
    return get_user_skills(db=db, current_user=current_user)


@router.delete('/me/skills/{skill_name}', response_model=schemas.SkillsResponse)
def delete_custom_skill(skill_name: str, db: Session = Depends(get_db), current_user: schemas.UserRead = Depends(get_current_user)):
    crud.remove_user_custom_skill(db, current_user.id, skill_name)
    return get_user_skills(db=db, current_user=current_user)
