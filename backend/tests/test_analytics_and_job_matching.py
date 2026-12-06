from uuid import uuid4
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.services.job_matching_engine import matches_search_filters, parse_job_metadata, score_job_for_candidate


client = TestClient(app)


def _register_and_login(prefix: str = 'analytics'):
    email = f'{prefix}-{uuid4().hex[:8]}@careerlens.io'
    reg = client.post(
        '/api/v1/auth/register',
        json={'name': f'{prefix} Tester', 'email': email, 'password': 'password123', 'role': 'student'},
    )
    assert reg.status_code == 201
    login = client.post('/api/v1/auth/login', json={'email': email, 'password': 'password123'})
    assert login.status_code == 200
    return {'Authorization': f"Bearer {login.json()['access_token']}"}


def test_dashboard_analytics_empty_and_populated_user_isolation():
    headers_a = _register_and_login('userA')
    headers_b = _register_and_login('userB')

    # Empty state for new user A
    empty_res = client.get('/api/v1/users/me/analytics', headers=headers_a)
    assert empty_res.status_code == 200
    empty_data = empty_res.json()
    assert empty_data['summary_cards']['total_skills_identified'] == 0
    assert empty_data['application_analytics']['total_applications'] == 0
    assert empty_data['skill_timeline']['has_sufficient_history'] is False
    assert all(not d['available'] for d in empty_data['readiness_radar'])

    # Populate user A skills, applications, and target role
    client.put('/api/v1/users/me/target-goal', json={'target_role': 'Backend Engineer', 'target_score': 80.0}, headers=headers_a)
    client.post('/api/v1/users/me/skills', json={'skill_name': 'Python', 'current_score': 88.0}, headers=headers_a)
    client.post('/api/v1/users/me/skills', json={'skill_name': 'FastAPI', 'current_score': 82.0}, headers=headers_a)

    app1 = client.post(
        '/api/v1/jobs/save',
        json={'job_title': 'Backend Dev', 'company': 'Acme', 'status': 'applied', 'match_score': 85.0},
        headers=headers_a,
    )
    assert app1.status_code == 201
    app2 = client.post(
        '/api/v1/jobs/save',
        json={'job_title': 'API Engineer', 'company': 'Beta', 'status': 'interview_scheduled', 'match_score': 90.0},
        headers=headers_a,
    )
    assert app2.status_code == 201

    res_a = client.get('/api/v1/users/me/analytics?period=weekly&days=30', headers=headers_a)
    assert res_a.status_code == 200
    data_a = res_a.json()
    assert data_a['summary_cards']['total_skills_identified'] == 2
    assert data_a['summary_cards']['applications_submitted'] == 2
    assert data_a['summary_cards']['interview_opportunities'] == 1
    assert data_a['application_analytics']['conversion_rate'] == 50.0
    assert len(data_a['skill_timeline']['points']) >= 1
    assert 'Python' in data_a['strongest_skills']

    # User B must remain completely isolated
    res_b = client.get('/api/v1/users/me/analytics', headers=headers_b)
    assert res_b.status_code == 200
    data_b = res_b.json()
    assert data_b['summary_cards']['total_skills_identified'] == 0
    assert data_b['application_analytics']['total_applications'] == 0


def test_unified_job_matching_fresher_vs_experienced():
    fresher_candidate = {
        'skills': ['Python', 'React', 'SQL', 'Git'],
        'has_resume': True,
        'projects_count': 3,
        'certifications_count': 1,
        'has_education': True,
        'has_internship_or_coursework': True,
        'years_of_experience': 0.0,
        'career_level': 'fresher',
        'target_role': 'Full Stack Developer',
        'has_sufficient_data': True,
    }
    entry_job = {
        'title': 'Junior Full Stack Developer Intern',
        'description': 'Entry level internship requiring Python, React, SQL, and Git.',
        'location': 'Remote',
        'job_type': 'Full Time',
        'redirect_url': 'https://example.com/jobs/1',
    }
    fresher_res = score_job_for_candidate(entry_job, fresher_candidate, career_level='fresher')
    assert fresher_res['insufficient_data'] is False
    assert fresher_res['match_score'] >= 80.0
    assert fresher_res['work_arrangement'] == 'Remote'
    assert fresher_res['experience_mismatch'] is None

    # Experienced candidate with 2 years vs Senior 6+ years role
    exp_candidate = {
        'skills': ['Python', 'FastAPI', 'PostgreSQL', 'Docker'],
        'has_resume': True,
        'projects_count': 2,
        'certifications_count': 1,
        'has_education': True,
        'years_of_experience': 2.0,
        'career_level': 'experienced',
        'target_role': 'Backend Engineer',
        'current_title': 'Backend Engineer',
        'industry': 'FinTech',
        'achievements_count': 2,
        'has_leadership': False,
        'has_sufficient_data': True,
    }
    senior_job = {
        'title': 'Senior Backend Engineer',
        'description': 'Requires 6+ years of experience with Python, FastAPI, PostgreSQL, Docker in FinTech.',
        'location': 'Bengaluru',
        'job_type': 'Full Time',
        'redirect_url': 'https://example.com/jobs/2',
    }
    exp_res = score_job_for_candidate(senior_job, exp_candidate, career_level='experienced')
    assert exp_res['experience_mismatch'] is not None
    assert '6+ years' in exp_res['experience_mismatch']

    # Insufficient data must not fabricate a score
    empty_candidate = {'has_sufficient_data': False, 'skills': []}
    empty_res = score_job_for_candidate(entry_job, empty_candidate, career_level='fresher')
    assert empty_res['insufficient_data'] is True
    assert empty_res['match_score'] is None


def test_career_preferences_and_jobs_search_endpoint():
    headers = _register_and_login('jobprefs')
    pref_res = client.put(
        '/api/v1/users/me/career-preferences',
        json={'career_level': 'experienced', 'years_of_experience': 4.0, 'industry': 'SaaS'},
        headers=headers,
    )
    assert pref_res.status_code == 200
    assert pref_res.json()['preferences']['career_level'] == 'experienced'

    mock_result = {
        'results': [
            {
                'id': '201',
                'title': 'Backend Engineer',
                'company': 'CloudSaaS',
                'location': 'Remote',
                'description': 'Build SaaS APIs with Python and FastAPI.',
                'salary_min': 1200000.0,
                'salary_max': 1600000.0,
                'formatted_salary': '₹1,200,000 - ₹1,600,000',
                'salary_is_predicted': False,
                'job_type': 'Full Time',
                'category': 'IT Jobs',
                'redirect_url': 'https://www.adzuna.in/details/201',
                'created': 'Dec 01, 2026',
                'work_arrangement': 'Remote',
                'experience_required': '3-5 years',
                'career_level_fit': 'experienced',
                'required_skills': ['Python', 'FastAPI'],
                'match_score': 88.0,
                'insufficient_data': False,
                'matched_skills': ['Python', 'FastAPI'],
                'missing_skills': [],
                'recommendation_reasons': ['Matches 2/2 key skills (Python, FastAPI).'],
                'url_valid': True,
                'source': 'adzuna',
            }
        ],
        'total_count': 1,
        'page': 1,
        'results_per_page': 10,
        'total_pages': 1,
        'country': 'in',
        'personalized': True,
        'user_skills_used': ['Python', 'FastAPI'],
        'career_level': 'experienced',
        'sort_by': 'best_match',
        'provider_status': 'ok',
        'insufficient_profile_data': False,
    }

    with patch('backend.routers.jobs.search_adzuna_jobs', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_result
        res = client.get('/api/v1/jobs/search?query=Backend&career_level=experienced&sort_by=best_match', headers=headers)
        assert res.status_code == 200
        body = res.json()
        assert body['career_level'] == 'experienced'
        assert body['results'][0]['work_arrangement'] == 'Remote'
        assert body['results'][0]['match_score'] == 88.0


def test_experience_band_filtering_and_separation():
    job_0y = parse_job_metadata('Software Intern', 'Fresher 0-1 years Python', 'Remote')
    job_4plus = parse_job_metadata('Backend Engineer', 'Requires 4+ years experience in Python', 'Remote')
    job_9plus = parse_job_metadata('Principal Architect', 'Requires 9+ years experience in distributed systems', 'Remote')
    job_unknown = parse_job_metadata('Software Developer', 'Build web apps with Python and React', 'Remote')

    assert job_unknown['experience_min_years'] is None

    # 1-3 years excludes 0-year jobs
    assert matches_search_filters(job_0y, 'experienced', experience_range='1-3') is False

    # 3-5 years excludes 0-1 year jobs
    assert matches_search_filters(job_0y, 'experienced', experience_range='3-5') is False

    # 5-8 years excludes 0-year, unknown, and 9+ year jobs; includes 4+ years (overlaps 5-8)
    assert matches_search_filters(job_0y, 'experienced', experience_range='5-8') is False
    assert matches_search_filters(job_unknown, 'experienced', experience_range='5-8') is False
    assert matches_search_filters(job_9plus, 'experienced', experience_range='5-8') is False
    assert matches_search_filters(job_4plus, 'experienced', experience_range='5-8') is True

    # Candidate with 0 years does not overwrite 5-8 band or print "Considers your 0 years"
    cand_0y = {
        'skills': ['Python'],
        'years_of_experience': 0.0,
        'career_level': 'experienced',
        'has_sufficient_data': True,
    }
    scored = score_job_for_candidate(
        {'title': 'Backend Engineer', 'description': 'Requires 4+ years experience in Python', 'redirect_url': 'https://example.com/1'},
        cand_0y,
        career_level='experienced',
        selected_experience_band='5-8',
    )
    assert all('0 years of professional experience' not in r for r in scored['recommendation_reasons'])
