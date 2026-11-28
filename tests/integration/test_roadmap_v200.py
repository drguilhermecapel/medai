"""
Integration tests for Roadmap v2.0.0 endpoints:
- Hash-chained Audit Trail (blockchain-like)
- FHIR R4 Interoperability
- Explainable Advanced AI Diagnostics
"""
from fastapi.testclient import TestClient

from app.models import AuditLog, Diagnostic


def test_audit_trail_chain_and_verify(client: TestClient, auth_headers):
    """Test recording multiple audit blocks, verifying previous_hash chaining and /verify."""
    events = [
        {
            "action": "create",
            "resource_type": "patient",
            "resource_id": "101",
            "payload": {"name": "Alice"},
        },
        {
            "action": "update",
            "resource_type": "patient",
            "resource_id": "101",
            "payload": {"name": "Alice Updated"},
        },
        {
            "action": "analyze",
            "resource_type": "exam",
            "resource_id": "202",
            "payload": {"modality": "xray"},
        },
    ]

    recorded = []
    for event in events:
        response = client.post("/api/v1/audit/record", json=event, headers=auth_headers)
        assert response.status_code == 201
        recorded.append(response.json())

    chain_response = client.get("/api/v1/audit/chain", headers=auth_headers)
    assert chain_response.status_code == 200
    chain = chain_response.json()
    assert len(chain) >= 3

    for idx in range(1, len(chain)):
        assert chain[idx]["previous_hash"] == chain[idx - 1]["block_hash"]
        assert chain[idx]["sequence_number"] == chain[idx - 1]["sequence_number"] + 1

    verify_response = client.get("/api/v1/audit/verify", headers=auth_headers)
    assert verify_response.status_code == 200
    verify_data = verify_response.json()
    assert verify_data["valid"] is True
    assert verify_data["broken_at"] is None


def test_audit_trail_tamper_detection(client: TestClient, auth_headers, db_session):
    """Test that tampering with an audit record in DB causes /verify to fail with broken_at."""
    for i in range(2):
        res = client.post(
            "/api/v1/audit/record",
            json={
                "action": f"action_{i}",
                "resource_type": "diagnostic",
                "resource_id": str(i + 1),
                "payload": {"step": i},
            },
            headers=auth_headers,
        )
        assert res.status_code == 201

    first_record = db_session.query(AuditLog).order_by(AuditLog.sequence_number.asc()).first()
    assert first_record is not None
    first_record.action = "tampered_action"
    db_session.commit()

    verify_response = client.get("/api/v1/audit/verify", headers=auth_headers)
    assert verify_response.status_code == 200
    verify_data = verify_response.json()
    assert verify_data["valid"] is False
    assert verify_data["broken_at"] == first_record.sequence_number


def test_fhir_patient_export_and_import(client: TestClient, auth_headers, test_patient):
    """Test GET /fhir/Patient/{id}, valid POST /fhir/Patient, and 400 on invalid resourceType."""
    get_res = client.get(f"/api/v1/fhir/Patient/{test_patient.id}", headers=auth_headers)
    assert get_res.status_code == 200
    patient_fhir = get_res.json()
    assert patient_fhir["resourceType"] == "Patient"
    assert patient_fhir["id"] == str(test_patient.id)

    valid_payload = {
        "resourceType": "Patient",
        "identifier": [
            {
                "use": "official",
                "system": "http://rnds.saude.gov.br/fhir/r4/NamingSystem/cpf",
                "value": "98765432100",
            }
        ],
        "name": [{"use": "official", "text": "Carlos Eduardo"}],
        "gender": "male",
        "birthDate": "1980-03-10",
    }
    post_res = client.post("/api/v1/fhir/Patient", json=valid_payload, headers=auth_headers)
    assert post_res.status_code == 201
    imported = post_res.json()
    assert imported["resourceType"] == "Patient"
    assert "id" in imported

    invalid_payload = {"resourceType": "Observation", "status": "final"}
    bad_res = client.post("/api/v1/fhir/Patient", json=invalid_payload, headers=auth_headers)
    assert bad_res.status_code == 400


def test_fhir_diagnostic_report_and_bundle(
    client: TestClient, auth_headers, db_session, test_patient, test_exam
):
    """Test GET /fhir/DiagnosticReport/{id} and GET /fhir/Bundle/patient/{id}."""
    diagnostic = Diagnostic(
        patient_id=test_patient.id,
        exam_id=test_exam.id,
        diagnostic_text="No acute cardiopulmonary abnormality",
        severity="low",
        confidence=0.94,
        recommendations="Routine follow-up",
    )
    db_session.add(diagnostic)
    db_session.commit()
    db_session.refresh(diagnostic)

    report_res = client.get(
        f"/api/v1/fhir/DiagnosticReport/{diagnostic.id}", headers=auth_headers
    )
    assert report_res.status_code == 200
    report = report_res.json()
    assert report["resourceType"] == "DiagnosticReport"
    assert report["id"] == str(diagnostic.id)

    bundle_res = client.get(
        f"/api/v1/fhir/Bundle/patient/{test_patient.id}", headers=auth_headers
    )
    assert bundle_res.status_code == 200
    bundle = bundle_res.json()
    assert bundle["resourceType"] == "Bundle"
    assert "entry" in bundle
    assert len(bundle["entry"]) >= 2


def test_explainable_advanced_ai_analysis(
    client: TestClient, auth_headers, db_session, test_exam
):
    """Test POST /diagnostics/analyze-advanced/{exam_id} and automatic audit trail entry."""
    before_count = db_session.query(AuditLog).count()

    response = client.post(
        f"/api/v1/diagnostics/analyze-advanced/{test_exam.id}",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()

    assert "risk_level" in data
    assert "risk_score" in data
    assert "confidence_interval" in data
    assert "attributions" in data and len(data["attributions"]) > 0
    assert "differential_suggestions" in data
    assert data["requires_physician_review"] is True

    after_count = db_session.query(AuditLog).count()
    assert after_count > before_count
