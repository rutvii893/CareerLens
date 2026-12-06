from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import settings

DATABASE_URL = str(settings.database_url)
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

engine_kwargs = {'echo': False, 'future': True}
if not DATABASE_URL.startswith('sqlite'):
    engine_kwargs.update({
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 5,
        'max_overflow': 10,
        'pool_timeout': 30,
        'connect_args': {
            'connect_timeout': 15,
            'options': '-c statement_timeout=30000',
        },
    })

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def ensure_interview_columns() -> None:
    sync_database_schema()


def ensure_generated_resume_columns(target_engine=engine) -> None:
    if target_engine.dialect.name == 'postgresql':
        with target_engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE IF EXISTS generated_resumes ADD COLUMN IF NOT EXISTS template VARCHAR(32) NOT NULL DEFAULT 'classic'"
            ))
        return

    inspector = inspect(target_engine)
    if 'generated_resumes' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('generated_resumes')}
    if 'template' not in columns:
        with target_engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE generated_resumes ADD COLUMN template VARCHAR(32) NOT NULL DEFAULT 'classic'"
            ))


def sync_database_schema(force: bool = False) -> None:
    """Sync schema columns efficiently. In PostgreSQL, uses fast batch DDL instead of 10+ round-trip inspections."""
    if not force and not settings.auto_sync_db:
        return

    if engine.dialect.name == 'postgresql':
        batch_ddl = """
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS target_role VARCHAR(255) NULL;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS location VARCHAR(128) NULL;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS bio TEXT NULL;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS education VARCHAR(255) NULL;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS experience VARCHAR(255) NULL;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS custom_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS preferences JSON NOT NULL DEFAULT '{}'::json;

            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS extracted_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS missing_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS recommended_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS section_analysis JSON NOT NULL DEFAULT '{}'::json;
            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS embedding JSON NULL;
            ALTER TABLE IF EXISTS ats_results ADD COLUMN IF NOT EXISTS embedding_model VARCHAR(128) NULL;

            ALTER TABLE IF EXISTS jobs ADD COLUMN IF NOT EXISTS owner_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL;
            ALTER TABLE IF EXISTS jobs ADD COLUMN IF NOT EXISTS required_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS jobs ADD COLUMN IF NOT EXISTS embedding JSON NULL;
            ALTER TABLE IF EXISTS jobs ADD COLUMN IF NOT EXISTS embedding_model VARCHAR(128) NULL;

            ALTER TABLE IF EXISTS interview_sessions ADD COLUMN IF NOT EXISTS answers JSON NOT NULL DEFAULT '[]'::json;

            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS job_title VARCHAR(255) NULL;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS company VARCHAR(255) NULL;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS location VARCHAR(128) NULL;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS redirect_url TEXT NULL;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS salary VARCHAR(128) NULL;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS matched_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS missing_skills JSON NOT NULL DEFAULT '[]'::json;
            ALTER TABLE IF EXISTS applications ADD COLUMN IF NOT EXISTS match_score FLOAT NULL;

            ALTER TABLE IF EXISTS generated_resumes ADD COLUMN IF NOT EXISTS template VARCHAR(32) NOT NULL DEFAULT 'classic';
        """
        with engine.begin() as connection:
            connection.execute(text(batch_ddl))
        return

    # Fallback for non-Postgres (e.g. SQLite test runs)
    ensure_generated_resume_columns()
    insp = inspect(engine)
    tables = insp.get_table_names()

    with engine.begin() as connection:
        if 'users' in tables:
            cols = {c['name'] for c in insp.get_columns('users')}
            if 'target_role' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN target_role VARCHAR(255) NULL"))
            if 'location' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN location VARCHAR(128) NULL"))
            if 'bio' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN bio TEXT NULL"))
            if 'education' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN education VARCHAR(255) NULL"))
            if 'experience' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN experience VARCHAR(255) NULL"))
            if 'custom_skills' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN custom_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'preferences' not in cols:
                connection.execute(text("ALTER TABLE users ADD COLUMN preferences JSON NOT NULL DEFAULT '{}'::json"))

        if 'ats_results' in tables:
            cols = {c['name'] for c in insp.get_columns('ats_results')}
            if 'extracted_skills' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN extracted_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'missing_skills' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN missing_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'recommended_skills' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN recommended_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'section_analysis' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN section_analysis JSON NOT NULL DEFAULT '{}'::json"))
            if 'embedding' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN embedding JSON NULL"))
            if 'embedding_model' not in cols:
                connection.execute(text("ALTER TABLE ats_results ADD COLUMN embedding_model VARCHAR(128) NULL"))

        if 'jobs' in tables:
            cols = {c['name'] for c in insp.get_columns('jobs')}
            if 'owner_user_id' not in cols:
                connection.execute(text("ALTER TABLE jobs ADD COLUMN owner_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL"))
            if 'required_skills' not in cols:
                connection.execute(text("ALTER TABLE jobs ADD COLUMN required_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'embedding' not in cols:
                connection.execute(text("ALTER TABLE jobs ADD COLUMN embedding JSON NULL"))
            if 'embedding_model' not in cols:
                connection.execute(text("ALTER TABLE jobs ADD COLUMN embedding_model VARCHAR(128) NULL"))

        if 'interview_sessions' in tables:
            cols = {c['name'] for c in insp.get_columns('interview_sessions')}
            if 'answers' not in cols:
                connection.execute(text("ALTER TABLE interview_sessions ADD COLUMN answers JSON NOT NULL DEFAULT '[]'::json"))

        if 'applications' in tables:
            cols = {c['name'] for c in insp.get_columns('applications')}
            if 'job_title' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN job_title VARCHAR(255) NULL"))
            if 'company' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN company VARCHAR(255) NULL"))
            if 'location' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN location VARCHAR(128) NULL"))
            if 'redirect_url' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN redirect_url TEXT NULL"))
            if 'salary' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN salary VARCHAR(128) NULL"))
            if 'matched_skills' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN matched_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'missing_skills' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN missing_skills JSON NOT NULL DEFAULT '[]'::json"))
            if 'match_score' not in cols:
                connection.execute(text("ALTER TABLE applications ADD COLUMN match_score FLOAT NULL"))


def ensure_db_defaults(force: bool = False) -> None:
    """Ensure database defaults and indexes. In PostgreSQL, uses fast single-batch DDL."""
    if not force and not settings.auto_sync_db:
        return

    if engine.dialect.name == 'postgresql':
        batch_ddl = """
            ALTER TABLE IF EXISTS users ALTER COLUMN created_at SET DEFAULT now();
            ALTER TABLE IF EXISTS users ALTER COLUMN updated_at SET DEFAULT now();
            ALTER TABLE IF EXISTS resumes ALTER COLUMN uploaded_at SET DEFAULT now();
            ALTER TABLE IF EXISTS ats_results ALTER COLUMN created_at SET DEFAULT now();
            ALTER TABLE IF EXISTS jobs ALTER COLUMN posted_at SET DEFAULT now();
            ALTER TABLE IF EXISTS job_matches ALTER COLUMN created_at SET DEFAULT now();
            ALTER TABLE IF EXISTS applications ALTER COLUMN applied_at SET DEFAULT now();
            ALTER TABLE IF EXISTS interview_sessions ALTER COLUMN created_at SET DEFAULT now();
            ALTER TABLE IF EXISTS interview_sessions ALTER COLUMN updated_at SET DEFAULT now();
            ALTER TABLE IF EXISTS career_roadmaps ALTER COLUMN created_at SET DEFAULT now();
            ALTER TABLE IF EXISTS career_roadmaps ALTER COLUMN updated_at SET DEFAULT now();

            CREATE INDEX IF NOT EXISTS ix_resumes_user_id ON resumes (user_id);
            CREATE INDEX IF NOT EXISTS ix_ats_results_resume_id ON ats_results (resume_id);
            CREATE INDEX IF NOT EXISTS ix_career_roadmaps_user_id ON career_roadmaps (user_id);
            CREATE INDEX IF NOT EXISTS ix_interview_sessions_user_id ON interview_sessions (user_id);
            CREATE INDEX IF NOT EXISTS ix_applications_user_id ON applications (user_id);
            CREATE INDEX IF NOT EXISTS ix_skill_history_user_id ON skill_history (user_id);
        """
        try:
            with engine.begin() as connection:
                connection.execute(text(batch_ddl))
        except Exception:
            pass
        return

    tables = inspect(engine).get_table_names()
    statements = []
    if 'users' in tables:
        statements.extend([
            "ALTER TABLE users ALTER COLUMN created_at SET DEFAULT now()",
            "ALTER TABLE users ALTER COLUMN updated_at SET DEFAULT now()",
        ])
    if 'resumes' in tables:
        statements.append("ALTER TABLE resumes ALTER COLUMN uploaded_at SET DEFAULT now()")
    if 'ats_results' in tables:
        statements.append("ALTER TABLE ats_results ALTER COLUMN created_at SET DEFAULT now()")
    if 'jobs' in tables:
        statements.append("ALTER TABLE jobs ALTER COLUMN posted_at SET DEFAULT now()")
    if 'job_matches' in tables:
        statements.append("ALTER TABLE job_matches ALTER COLUMN created_at SET DEFAULT now()")
    if 'applications' in tables:
        statements.append("ALTER TABLE applications ALTER COLUMN applied_at SET DEFAULT now()")
    if 'interview_sessions' in tables:
        statements.extend([
            "ALTER TABLE interview_sessions ALTER COLUMN created_at SET DEFAULT now()",
            "ALTER TABLE interview_sessions ALTER COLUMN updated_at SET DEFAULT now()",
        ])
    if 'career_roadmaps' in tables:
        statements.extend([
            "ALTER TABLE career_roadmaps ALTER COLUMN created_at SET DEFAULT now()",
            "ALTER TABLE career_roadmaps ALTER COLUMN updated_at SET DEFAULT now()",
        ])

    index_statements = [
        "CREATE INDEX IF NOT EXISTS ix_resumes_user_id ON resumes (user_id)",
        "CREATE INDEX IF NOT EXISTS ix_ats_results_resume_id ON ats_results (resume_id)",
        "CREATE INDEX IF NOT EXISTS ix_career_roadmaps_user_id ON career_roadmaps (user_id)",
        "CREATE INDEX IF NOT EXISTS ix_interview_sessions_user_id ON interview_sessions (user_id)",
        "CREATE INDEX IF NOT EXISTS ix_applications_user_id ON applications (user_id)",
        "CREATE INDEX IF NOT EXISTS ix_skill_history_user_id ON skill_history (user_id)",
    ]
    statements.extend(index_statements)

    with engine.begin() as connection:
        for stmt in statements:
            try:
                connection.execute(text(stmt))
            except Exception:
                pass


