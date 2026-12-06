from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class TokenPayload(BaseModel):
    sub: str
    exp: datetime


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    role: str = Field('student', min_length=3, max_length=32)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    email: Optional[EmailStr] = None
    target_role: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    custom_skills: Optional[List[str]] = None
    preferences: Optional[dict] = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str
    target_role: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    custom_skills: List[str] = []
    preferences: dict = {}
    created_at: datetime
    updated_at: datetime


class SkillAssessmentItem(BaseModel):
    name: str
    category: str = 'Other'
    current_score: float = 0.0
    target_score: float = 80.0
    gap_percentage: float = 0.0
    status: str = 'needs_improvement'
    source: str = 'verified'
    learning_progress: float = 0.0


class CustomSkillCreate(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=128)
    current_score: Optional[float] = Field(None, ge=0, le=100)


class SkillAssessmentUpdateRequest(BaseModel):
    skill_name: str
    current_score: float = Field(..., ge=0, le=100)
    target_score: Optional[float] = Field(80.0, ge=1, le=100)


class TargetGoalUpdateRequest(BaseModel):
    target_role: str
    target_score: float = Field(80.0, ge=1, le=100)


class SkillsResponse(BaseModel):
    extracted_skills: List[str] = []
    custom_skills: List[str] = []
    all_skills: List[str] = []
    categorized_skills: dict = {}
    target_role: Optional[str] = None
    target_score: float = 80.0
    overall_skill_gap_percentage: float = 0.0
    skills_to_improve: List[SkillAssessmentItem] = []
    skills_meeting_target: List[SkillAssessmentItem] = []
    assessments: List[SkillAssessmentItem] = []
    role_matching_skills: List[str] = []
    role_missing_skills: List[str] = []
    role_readiness_score: float = 0.0


class ResumeBase(BaseModel):
    filename: str
    status: str


class ResumeRead(ResumeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    file_path: str
    uploaded_at: datetime
    active: bool
    extracted_text: Optional[str] = None


class ATSResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    overall_score: Optional[float] = None
    keyword_score: Optional[float] = None
    missing_keywords: List[str] = []
    extracted_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_skills: List[str] = []
    recommendations: List[str] = []
    section_analysis: dict = {}
    embedding_model: Optional[str] = None
    created_at: datetime


class DashboardMetrics(BaseModel):
    readiness_score: float = 0.0
    recent_ats_score: float = 0.0
    active_resume_id: Optional[int] = None
    active_resume_filename: Optional[str] = None
    extracted_skills: List[str] = []
    total_skills_count: int = 0
    resume_improvement: List[str] = []
    job_match_percentage: float = 0.0
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_jobs: List[dict] = []
    career_skill_gap: List[str] = []
    overall_skill_gap: float = 0.0
    target_role: Optional[str] = None
    target_score: float = 80.0
    roadmap_progress: dict = {}
    interview_performance: dict = {}
    career_readiness_overview: dict = {}
    saved_jobs_count: int = 0
    applications_count: int = 0
    recent_applications: List[dict] = []
    recent_interviews: List[dict] = []
    recent_activity: List[dict] = []
    service_breakdowns: dict = {}


class ResumeAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    overall_score: float = 0.0
    keyword_score: float = 0.0
    missing_keywords: List[str] = []
    extracted_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_skills: List[str] = []
    recommendations: List[str] = []
    section_analysis: dict = {}
    embedding_model: Optional[str] = None


class ResumeUploadResponse(BaseModel):
    id: int
    filename: str
    status: str


class GeneratedResumeTechnology(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    knowledge_percent: float = Field(..., ge=0, le=100)

    @field_validator('name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Technology name cannot be blank')
        return value


class GeneratedResumeCertification(BaseModel):
    name: str = Field('', max_length=255)
    organization: str = Field('', max_length=255)
    issue_date: str = Field('', max_length=64)
    credential_id: str = Field('', max_length=255)
    credential_url: str = Field('', max_length=2048)


class GeneratedResumeHackathon(BaseModel):
    name: str = Field('', max_length=255)
    organization: str = Field('', max_length=255)
    date: str = Field('', max_length=64)
    position: str = Field('', max_length=128)
    project_name: str = Field('', max_length=255)
    description: str = Field('', max_length=4000)
    technologies: str = Field('', max_length=1000)


class GeneratedResumeAchievement(BaseModel):
    title: str = Field('', max_length=255)
    description: str = Field('', max_length=4000)
    date: str = Field('', max_length=64)
    organization: str = Field('', max_length=255)


class GeneratedResumeProject(BaseModel):
    name: str = Field('', max_length=255)
    description: str = Field('', max_length=4000)
    technologies: str = Field('', max_length=1000)
    contribution: str = Field('', max_length=2000)
    github_url: str = Field('', max_length=2048)
    demo_url: str = Field('', max_length=2048)


class GeneratedResumeEducation(BaseModel):
    degree: str = Field('', max_length=255)
    institution: str = Field('', max_length=255)
    specialization: str = Field('', max_length=255)
    start_year: str = Field('', max_length=32)
    graduation_year: str = Field('', max_length=32)
    grade: str = Field('', max_length=64)
    coursework: str = Field('', max_length=1000)


class GeneratedResumeExperience(BaseModel):
    company: str = Field('', max_length=255)
    role: str = Field('', max_length=255)
    start_date: str = Field('', max_length=64)
    end_date: str = Field('', max_length=64)
    responsibilities: str = Field('', max_length=4000)
    technologies: str = Field('', max_length=1000)


class GeneratedResumeContact(BaseModel):
    name: str = Field('', max_length=128)
    email: str = Field('', max_length=256)
    phone: str = Field('', max_length=64)
    location: str = Field('', max_length=255)
    linkedin_url: str = Field('', max_length=2048)
    github_url: str = Field('', max_length=2048)
    portfolio_url: str = Field('', max_length=2048)


class GeneratedResumeUpsert(BaseModel):
    title: str = Field('', max_length=255)
    career_role: str = Field(..., min_length=1, max_length=255)
    template: str = Field('classic', pattern='^(classic|modern|minimal|professional|student)$')
    technical_skills: List[GeneratedResumeTechnology] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    certifications: List[GeneratedResumeCertification] = Field(default_factory=list)
    hackathons: List[GeneratedResumeHackathon] = Field(default_factory=list)
    achievements: List[GeneratedResumeAchievement] = Field(default_factory=list)
    projects: List[GeneratedResumeProject] = Field(default_factory=list)
    education: List[GeneratedResumeEducation] = Field(default_factory=list)
    experience: List[GeneratedResumeExperience] = Field(default_factory=list)
    contact: GeneratedResumeContact = Field(default_factory=GeneratedResumeContact)
    summary: Optional[str] = None
    current_step: int = Field(1, ge=1, le=12)

    @field_validator('career_role')
    @classmethod
    def clean_career_role(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Career role cannot be blank')
        return value


class GeneratedResumeRead(GeneratedResumeUpsert):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

class MatchingRequest(BaseModel):
    resume_id: int
    job_description: Optional[str] = None
    job_id: Optional[int] = None


class JobCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    company: Optional[str] = Field(None, max_length=255)
    description: str = Field(..., min_length=20)
    location: Optional[str] = Field(None, max_length=128)


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    required_skills: List[str] = []
    posted_at: datetime


class JobMatchRead(BaseModel):
    job: JobRead
    match_score: float
    similarity_score: Optional[float] = None
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    embedding_model: Optional[str] = None


class AdzunaJobItem(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    formatted_salary: str
    salary_is_predicted: bool = False
    job_type: str = 'Full-time'
    category: Optional[str] = None
    redirect_url: str
    created: str
    created_iso: Optional[str] = None
    work_arrangement: str = 'Not specified'
    experience_required: str = 'Not specified'
    experience_min_years: Optional[float] = None
    experience_max_years: Optional[float] = None
    career_level_fit: str = 'any'
    company_logo: Optional[str] = None
    required_skills: List[str] = []
    match_score: Optional[float] = 0.0
    insufficient_data: bool = False
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    recommendation_reasons: List[str] = []
    experience_mismatch: Optional[str] = None
    score_breakdown: dict = {}
    url_valid: bool = True
    source: str = 'adzuna'


class AdzunaJobSearchResponse(BaseModel):
    results: List[AdzunaJobItem] = []
    total_count: int = 0
    page: int = 1
    results_per_page: int = 10
    total_pages: int = 1
    country: str = 'in'
    personalized: bool = False
    user_skills_used: List[str] = []
    career_level: str = 'fresher'
    sort_by: str = 'best_match'
    provider_status: str = 'ok'
    insufficient_profile_data: bool = False


class CareerLevelPreferencesUpdate(BaseModel):
    career_level: str = Field(..., pattern='^(fresher|experienced)$')
    years_of_experience: Optional[float] = Field(None, ge=0, le=60)
    current_job_title: Optional[str] = Field(None, max_length=255)
    previous_job_title: Optional[str] = Field(None, max_length=255)
    industry: Optional[str] = Field(None, max_length=128)
    notice_period: Optional[str] = Field(None, max_length=64)
    expected_salary: Optional[str] = Field(None, max_length=128)
    work_arrangement: Optional[str] = Field(None, max_length=64)


class SavedJobCreate(BaseModel):
    job_id: Optional[int] = None
    job_title: str
    company: Optional[str] = None
    location: Optional[str] = None
    redirect_url: Optional[str] = None
    salary: Optional[str] = None
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    match_score: Optional[float] = None
    status: str = 'saved'
    notes: Optional[str] = None


class SavedJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    job_id: Optional[int] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    redirect_url: Optional[str] = None
    salary: Optional[str] = None
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    match_score: Optional[float] = None
    status: str
    applied_at: datetime
    notes: Optional[str] = None


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(..., pattern='^(saved|applied|shortlisted|interviewing|interview_scheduled|offer|rejected)$')
    notes: Optional[str] = None


class MatchingResponse(BaseModel):
    match_score: float
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    similarity_score: Optional[float] = None
    embedding_model: Optional[str] = None


class CareerAnalyzeRequest(BaseModel):
    resume_id: Optional[int] = None
    target_role: str = Field(..., min_length=2, max_length=255)
    role_id: Optional[int] = None


class CareerRoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    required_skills: List[str] = []


class CareerRoleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    required_skills: List[str] = Field(..., min_length=1)


class CareerAnalysisResponse(BaseModel):
    role: CareerRoleRead
    resume_id: Optional[int] = None
    current_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_skills: List[str] = []
    similarity_score: Optional[float] = None
    embedding_model: Optional[str] = None


class CareerRoadmapResponse(BaseModel):
    id: Optional[int] = None
    role: Optional[CareerRoleRead] = None
    target_role: Optional[str] = None
    resume_id: Optional[int] = None
    missing_skills: List[str] = []
    recommended_skills: List[str] = []
    roadmap: List[dict] = []
    completed_phases: int = 0
    total_phases: int = 0
    progress_percentage: float = 0.0
    status: str = 'draft'


class RoadmapPhaseUpdate(BaseModel):
    status: Optional[str] = Field(None, pattern='^(ready|in_progress|completed)$')
    task_id: Optional[str] = None
    task_completed: Optional[bool] = None


class InterviewStartRequest(BaseModel):
    resume_id: Optional[int] = None
    target_role: str = Field(..., min_length=2, max_length=255)
    interview_type: str = Field('Mixed', min_length=2, max_length=32)


class InterviewEvaluateRequest(BaseModel):
    session_id: int
    question_id: int
    answer_text: str = Field(..., min_length=1, max_length=10000)


class InterviewEvaluationResponse(BaseModel):
    session_id: int
    question_id: int
    score: float
    strengths: List[str] = []
    missing_points: List[str] = []
    improvement_feedback: List[str] = []


class CareerCoachRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)
    resume_id: Optional[int] = None
    target_role: Optional[str] = Field(None, min_length=2, max_length=255)
    history: Optional[List[dict]] = None


class CareerCoachResponse(BaseModel):
    answer: str
    provider: str
    target_role: Optional[str] = None
    resume_id: Optional[int] = None
    current_skills: List[str] = []
    missing_skills: List[str] = []
    roadmap: List[dict] = []


class InterviewSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    resume_id: Optional[int] = None
    target_role: Optional[str] = None
    status: str
    questions: List[dict] = []
    answers: List[dict] = []
    feedback: List[dict] = []
    score: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class DashboardSummaryCards(BaseModel):
    career_readiness_score: float = 0.0
    total_skills_identified: int = 0
    matched_job_opportunities: int = 0
    applications_submitted: int = 0
    interview_opportunities: int = 0


class SkillProficiencyItem(BaseModel):
    name: str
    category: str = 'Other'
    proficiency: float = 0.0
    target_score: float = 80.0
    status: str = 'needs_improvement'
    source: str = 'verified'
    details: str = ''


class RadarDimensionItem(BaseModel):
    dimension: str
    score: Optional[float] = None
    available: bool = False
    explanation: str = ''


class SkillTimelinePoint(BaseModel):
    period_key: str
    period_label: str
    avg_skill_score: Optional[float] = None
    ats_score: Optional[float] = None
    skills_count: int = 0
    interview_score: Optional[float] = None
    records_count: int = 0


class SkillDevelopmentTimeline(BaseModel):
    period: str = 'monthly'
    has_sufficient_history: bool = False
    previous_avg_score: Optional[float] = None
    current_avg_score: Optional[float] = None
    trend_delta: Optional[float] = None
    points: List[SkillTimelinePoint] = []


class ApplicationStageItem(BaseModel):
    stage: str
    key: str
    count: int = 0


class ApplicationAnalytics(BaseModel):
    total_applications: int = 0
    saved_count: int = 0
    interviews_received: int = 0
    successful_applications: int = 0
    conversion_rate: float = 0.0
    days_filter: Optional[int] = None
    breakdown: List[ApplicationStageItem] = []


class SkillGapComparisonItem(BaseModel):
    name: str
    category: str = 'Other'
    current_score: float = 0.0
    required_score: float = 80.0
    gap: float = 0.0
    status: str = 'missing'
    priority: str = 'medium'


class SkillGapInsights(BaseModel):
    target_role: str
    target_score: float = 80.0
    overall_readiness: float = 0.0
    matching_skills: List[SkillGapComparisonItem] = []
    missing_skills: List[SkillGapComparisonItem] = []
    skills_requiring_improvement: List[SkillGapComparisonItem] = []
    recommended_priorities: List[str] = []


class DashboardAnalyticsResponse(BaseModel):
    target_role: str
    available_roles: List[str] = []
    summary_cards: DashboardSummaryCards
    skill_proficiency: List[SkillProficiencyItem] = []
    strongest_skills: List[str] = []
    skills_needing_improvement: List[str] = []
    readiness_radar: List[RadarDimensionItem] = []
    skill_timeline: SkillDevelopmentTimeline
    application_analytics: ApplicationAnalytics
    skill_gap_analysis: SkillGapInsights
