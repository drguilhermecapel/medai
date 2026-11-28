from datetime import date, datetime
from typing import Any, Dict, List, Optional


_GENDER_TO_FHIR = {
    "m": "male",
    "male": "male",
    "masculino": "male",
    "f": "female",
    "female": "female",
    "feminino": "female",
    "o": "other",
    "other": "other",
    "outro": "other",
}


def _map_gender_to_fhir(gender: Optional[str]) -> str:
    if not gender:
        return "unknown"
    return _GENDER_TO_FHIR.get(gender.strip().lower(), "unknown")


def _format_iso(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def patient_to_fhir(patient: Any) -> Dict[str, Any]:
    telecom: List[Dict[str, str]] = []
    if getattr(patient, "phone", None):
        telecom.append({"system": "phone", "value": patient.phone, "use": "mobile"})
    if getattr(patient, "email", None):
        telecom.append({"system": "email", "value": patient.email})

    address_list: List[Dict[str, Any]] = []
    if any(getattr(patient, field, None) for field in ("address", "city", "state")):
        addr: Dict[str, Any] = {}
        if getattr(patient, "address", None):
            addr["line"] = [patient.address]
        if getattr(patient, "city", None):
            addr["city"] = patient.city
        if getattr(patient, "state", None):
            addr["state"] = patient.state
        addr["country"] = "BR"
        address_list.append(addr)

    resource: Dict[str, Any] = {
        "resourceType": "Patient",
        "id": str(patient.id),
        "identifier": [
            {
                "use": "official",
                "system": "http://rnds.saude.gov.br/fhir/r4/NamingSystem/cpf",
                "value": getattr(patient, "cpf", None),
            }
        ],
        "name": [{"use": "official", "text": getattr(patient, "name", "")}],
        "gender": _map_gender_to_fhir(getattr(patient, "gender", None)),
    }

    birth_date = _format_iso(getattr(patient, "birth_date", None))
    if birth_date:
        resource["birthDate"] = birth_date
    if telecom:
        resource["telecom"] = telecom
    if address_list:
        resource["address"] = address_list

    return resource


def fhir_to_patient_data(fhir_resource: Dict[str, Any]) -> Dict[str, Any]:
    name = ""
    names = fhir_resource.get("name") or []
    if names:
        first_name = names[0]
        if isinstance(first_name, dict):
            if first_name.get("text"):
                name = first_name["text"]
            else:
                given = " ".join(first_name.get("given") or [])
                family = first_name.get("family") or ""
                name = f"{given} {family}".strip()

    cpf = None
    for identifier in fhir_resource.get("identifier") or []:
        if isinstance(identifier, dict) and identifier.get("value"):
            system = (identifier.get("system") or "").lower()
            if "cpf" in system or cpf is None:
                cpf = identifier["value"]

    phone = None
    email = None
    for contact in fhir_resource.get("telecom") or []:
        if not isinstance(contact, dict):
            continue
        system = (contact.get("system") or "").lower()
        if system == "phone" and not phone:
            phone = contact.get("value")
        elif system == "email" and not email:
            email = contact.get("value")

    address = None
    city = None
    state = None
    addresses = fhir_resource.get("address") or []
    if addresses and isinstance(addresses[0], dict):
        first_addr = addresses[0]
        lines = first_addr.get("line") or []
        if lines:
            address = ", ".join(str(line) for line in lines)
        elif first_addr.get("text"):
            address = first_addr["text"]
        city = first_addr.get("city")
        state = first_addr.get("state")
    raw_birth_date = fhir_resource.get("birthDate")
    birth_date = None
    if isinstance(raw_birth_date, date) and not isinstance(raw_birth_date, datetime):
        birth_date = raw_birth_date
    elif isinstance(raw_birth_date, str) and raw_birth_date.strip():
        try:
            birth_date = date.fromisoformat(raw_birth_date.strip()[:10])
        except ValueError:
            birth_date = None
    return {
        "name": name,
        "cpf": cpf,
        "birth_date": birth_date,
        "gender": fhir_resource.get("gender", "unknown"),
        "phone": phone,
        "email": email,
        "address": address,
        "city": city,
        "state": state,
    }


def exam_to_fhir_observation(exam: Any) -> Dict[str, Any]:
    components: List[Dict[str, Any]] = []
    results = getattr(exam, "results", None) or {}
    if isinstance(results, dict):
        for key, value in results.items():
            comp: Dict[str, Any] = {"code": {"text": str(key)}}
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                comp["valueQuantity"] = {"value": float(value)}
            else:
                comp["valueString"] = str(value)
            components.append(comp)

    observation: Dict[str, Any] = {
        "resourceType": "Observation",
        "id": str(exam.id),
        "status": "final",
        "code": {"text": getattr(exam, "exam_type", "laboratory")},
        "subject": {"reference": f"Patient/{exam.patient_id}"},
    }

    effective = _format_iso(getattr(exam, "exam_date", None) or getattr(exam, "created_at", None))
    if effective:
        observation["effectiveDateTime"] = effective
    if components:
        observation["component"] = components

    return observation


def diagnostic_to_fhir_report(
    diagnostic: Any,
    patient: Any,
    exam: Optional[Any] = None,
) -> Dict[str, Any]:
    patient_id = getattr(patient, "id", None) or getattr(diagnostic, "patient_id", None)
    conclusion = (
        getattr(diagnostic, "diagnostic_text", None)
        or getattr(diagnostic, "ai_analysis", None)
        or ""
    )

    report: Dict[str, Any] = {
        "resourceType": "DiagnosticReport",
        "id": str(diagnostic.id),
        "status": "final",
        "code": {"text": getattr(exam, "exam_type", "Diagnostic Report") if exam else "Diagnostic Report"},
        "subject": {"reference": f"Patient/{patient_id}"},
        "conclusion": conclusion,
        "presentedForm": [
            {
                "contentType": "application/pdf",
                "url": f"/api/v1/diagnostics/{diagnostic.id}/report.pdf",
            }
        ],
    }

    effective = _format_iso(getattr(diagnostic, "created_at", None))
    if effective:
        report["effectiveDateTime"] = effective
    if exam is not None:
        report["result"] = [{"reference": f"Observation/{exam.id}"}]

    return report


def build_patient_fhir_bundle(
    patient: Any,
    exams: List[Any],
    diagnostics: List[Any],
) -> Dict[str, Any]:
    entries: List[Dict[str, Any]] = [
        {
            "fullUrl": f"Patient/{patient.id}",
            "resource": patient_to_fhir(patient),
        }
    ]

    exam_by_id = {getattr(exam, "id", None): exam for exam in exams}

    for exam in exams:
        entries.append(
            {
                "fullUrl": f"Observation/{exam.id}",
                "resource": exam_to_fhir_observation(exam),
            }
        )

    for diagnostic in diagnostics:
        linked_exam = exam_by_id.get(getattr(diagnostic, "exam_id", None))
        entries.append(
            {
                "fullUrl": f"DiagnosticReport/{diagnostic.id}",
                "resource": diagnostic_to_fhir_report(diagnostic, patient, exam=linked_exam),
            }
        )

    return {
        "resourceType": "Bundle",
        "type": "collection",
        "total": len(entries),
        "entry": entries,
    }
