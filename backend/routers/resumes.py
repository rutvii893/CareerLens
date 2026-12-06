import logging
import os
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from .. import config, crud, schemas
from ..dependencies import get_current_user, get_db
from ..services.resume_intelligence import ResumeIntelligenceError, analyze_resume_file

router = APIRouter(prefix='/resumes', tags=['resumes'])
logger = logging.getLogger(__name__)
MAX_RESUME_BYTES = 10 * 1024 * 1024


@router.post('/upload', response_model=schemas.ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    filename_lower = (file.filename or '').lower()
    is_pdf = file.content_type in ('application/pdf', 'application/x-pdf') or filename_lower.endswith('.pdf')
    is_docx = file.content_type in (
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/msword',
        'application/docx',
    ) or filename_lower.endswith('.docx')
    if not (is_pdf or is_docx):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unsupported file type. Please upload a PDF or DOCX file.')

    upload_root = os.path.abspath(config.settings.upload_dir)
    user_folder = os.path.join(upload_root, str(current_user.id))
    os.makedirs(user_folder, exist_ok=True)
    original_filename = os.path.basename(file.filename or 'resume')
    stored_filename = f'{uuid4().hex}_{original_filename}'
    destination_path = os.path.join(user_folder, stored_filename)
    file_bytes = file.file.read(MAX_RESUME_BYTES + 1)
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Uploaded file is empty. Please select a readable PDF or DOCX file.',
        )
    if len(file_bytes) > MAX_RESUME_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail='Resume file must be 10 MB or smaller')
    with open(destination_path, 'wb') as buffer:
        buffer.write(file_bytes)

    resume = crud.create_resume(db, current_user.id, original_filename, destination_path)
    try:
        analysis = analyze_resume_file(destination_path, file.content_type)
    except ResumeIntelligenceError as exc:
        logger.warning('Resume parsing failed for user_id=%s resume_id=%s: %s', current_user.id, resume.id, exc)
        resume.status = 'extraction_failed'
        db.add(resume)
        db.commit()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    crud.update_resume_analysis_text(db, resume, analysis['extracted_text'])
    crud.create_ats_result(db, resume.id, analysis)
    from ..services.dashboard_analytics import _estimate_resume_skill_score, record_skill_history_snapshots
    skill_scores = {
        skill: _estimate_resume_skill_score(skill, analysis.get('extracted_text'))
        for skill in (analysis.get('extracted_skills') or [])
    }
    record_skill_history_snapshots(db, current_user.id, skill_scores, source='resume_analysis')
    return schemas.ResumeUploadResponse(id=resume.id, filename=resume.filename, status=resume.status)


@router.get('/', response_model=list[schemas.ResumeRead])
def list_resumes(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return crud.list_resumes(db, current_user.id)


@router.get('/{resume_id}', response_model=schemas.ResumeRead)
def get_resume(resume_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    resume = crud.get_resume(db, resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Resume not found')
    return resume


@router.get('/{resume_id}/analysis', response_model=schemas.ResumeAnalysisResponse)
def get_resume_analysis(resume_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    resume = crud.get_resume(db, resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Resume not found')
    analysis = resume.ats_results[-1] if resume.ats_results else None
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Resume analysis not found')
    return schemas.ResumeAnalysisResponse.model_validate(analysis, from_attributes=True)
