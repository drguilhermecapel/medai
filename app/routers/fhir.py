from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnostic, Exam, Patient, User
from app.routers.auth import get_current_user
from app.services.audit_service import record_audit_event
from app.services.fhir_service import (
    build_patient_fhir_bundle,
    diagnostic_to_fhir_report,
    fhir_to_patient_data,
    patient_to_fhir,
)

router = APIRouter(prefix="/fhir", tags=["FHIR R4"])


@router.get("/Patient/{patient_id}")
async def get_fhir_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Paciente não encontrado")
    return patient_to_fhir(patient)


@router.post("/Patient", status_code=201)
async def create_fhir_patient(
    fhir_resource: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if fhir_resource.get("resourceType") != "Patient":
        raise HTTPException(status_code=400, detail="resourceType deve ser 'Patient'")

    patient_data = fhir_to_patient_data(fhir_resource)
    patient = Patient(**patient_data, created_by_id=current_user.id)
    db.add(patient)
    db.commit()
    db.refresh(patient)

    record_audit_event(
        db,
        current_user.id,
        "CREATE",
        "Patient",
        str(patient.id),
        {"source": "FHIR_R4"},
    )
    return patient_to_fhir(patient)


@router.get("/DiagnosticReport/{diagnostic_id}")
async def get_fhir_diagnostic_report(
    diagnostic_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    diagnostic = db.query(Diagnostic).filter(Diagnostic.id == diagnostic_id).first()
    if not diagnostic:
        raise HTTPException(status_code=404, detail="Diagnóstico não encontrado")

    patient = db.query(Patient).filter(Patient.id == diagnostic.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Paciente não encontrado")

    exam = (
        db.query(Exam).filter(Exam.id == diagnostic.exam_id).first()
        if diagnostic.exam_id
        else None
    )
    return diagnostic_to_fhir_report(diagnostic, patient, exam)


@router.get("/Bundle/patient/{patient_id}")
async def get_fhir_patient_bundle(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Paciente não encontrado")

    exams = db.query(Exam).filter(Exam.patient_id == patient_id).all()
    diagnostics = db.query(Diagnostic).filter(Diagnostic.patient_id == patient_id).all()
    return build_patient_fhir_bundle(patient, exams, diagnostics)
