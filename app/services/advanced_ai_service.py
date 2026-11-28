import re
from typing import Any, Dict, List, Optional, Tuple


_DEFAULT_REFERENCES: Dict[str, Tuple[float, float]] = {
    "glucose": (70.0, 99.0),
    "glicemia": (70.0, 99.0),
    "hemoglobin": (12.0, 17.5),
    "hemoglobina": (12.0, 17.5),
    "cholesterol": (0.0, 200.0),
    "colesterol": (0.0, 200.0),
    "ldl": (0.0, 130.0),
    "hdl": (40.0, 100.0),
    "triglycerides": (0.0, 150.0),
    "triglicerideos": (0.0, 150.0),
    "creatinine": (0.6, 1.3),
    "creatinina": (0.6, 1.3),
    "tsh": (0.4, 4.0),
    "leukocytes": (4000.0, 11000.0),
    "leucocitos": (4000.0, 11000.0),
    "platelets": (150000.0, 450000.0),
    "plaquetas": (150000.0, 450000.0),
}


def _parse_reference_bounds(ref: Any) -> Optional[Tuple[float, float]]:
    if ref is None:
        return None
    if isinstance(ref, dict):
        low = ref.get("min")
        high = ref.get("max")
        if low is not None and high is not None:
            return (float(low), float(high))
    if isinstance(ref, (list, tuple)) and len(ref) == 2:
        return (float(ref[0]), float(ref[1]))
    if isinstance(ref, str):
        matches = re.findall(r"-?\d+(?:\.\d+)?", ref)
        if len(matches) >= 2:
            return (float(matches[0]), float(matches[1]))
    return None


def _stratify_risk(score: float) -> str:
    if score >= 75.0:
        return "critical"
    if score >= 50.0:
        return "high"
    if score >= 25.0:
        return "moderate"
    return "low"


def _build_differential_suggestions(
    attributions: List[Dict[str, Any]],
    exam_type: str,
) -> List[str]:
    abnormal = [item for item in attributions if item["status"] != "normal"]
    if not abnormal:
        return [f"No significant biomarker abnormalities detected in {exam_type} panel."]

    suggestions: List[str] = []
    for item in abnormal:
        name = item["biomarker"]
        direction = item["status"]
        suggestions.append(
            f"Evaluate {direction} {name} ({item['observed_value']} vs ref {item['reference_range']}) in clinical context."
        )
    return suggestions


def analyze_exam_advanced(
    exam_results: Dict[str, Any],
    reference_values: Optional[Dict[str, Any]] = None,
    exam_type: str = "laboratory",
) -> Dict[str, Any]:
    ref_map = reference_values or {}
    attributions: List[Dict[str, Any]] = []
    total_raw_risk = 0.0
    evaluated_count = 0

    for biomarker, raw_value in (exam_results or {}).items():
        if not isinstance(raw_value, (int, float)) or isinstance(raw_value, bool):
            attributions.append(
                {
                    "biomarker": str(biomarker),
                    "observed_value": raw_value,
                    "reference_range": None,
                    "deviation_percent": None,
                    "risk_contribution": 0.0,
                    "status": "non_numeric",
                }
            )
            continue

        value = float(raw_value)
        bounds = _parse_reference_bounds(ref_map.get(biomarker))
        if bounds is None:
            bounds = _DEFAULT_REFERENCES.get(str(biomarker).strip().lower())

        if bounds is None:
            attributions.append(
                {
                    "biomarker": str(biomarker),
                    "observed_value": value,
                    "reference_range": None,
                    "deviation_percent": None,
                    "risk_contribution": 0.0,
                    "status": "unreferenced",
                }
            )
            continue

        low, high = bounds
        evaluated_count += 1
        ref_range_str = f"{low} - {high}"

        if value < low:
            denom = abs(low) if low != 0 else 1.0
            deviation_pct = round(((low - value) / denom) * 100.0, 2)
            status = "low"
            contribution = min(100.0, round(deviation_pct * 0.8 + 10.0, 2))
        elif value > high:
            denom = abs(high) if high != 0 else 1.0
            deviation_pct = round(((value - high) / denom) * 100.0, 2)
            status = "high"
            contribution = min(100.0, round(deviation_pct * 0.8 + 10.0, 2))
        else:
            deviation_pct = 0.0
            status = "normal"
            contribution = 0.0

        total_raw_risk += contribution
        attributions.append(
            {
                "biomarker": str(biomarker),
                "observed_value": value,
                "reference_range": ref_range_str,
                "deviation_percent": deviation_pct,
                "risk_contribution": contribution,
                "status": status,
            }
        )

    if evaluated_count > 0:
        risk_score = round(min(100.0, total_raw_risk / evaluated_count), 2)
        margin = round(max(3.0, 15.0 / (evaluated_count ** 0.5)), 2)
    else:
        risk_score = 0.0
        margin = 15.0

    confidence_interval = [
        round(max(0.0, risk_score - margin), 2),
        round(min(100.0, risk_score + margin), 2),
    ]

    return {
        "exam_type": exam_type,
        "risk_level": _stratify_risk(risk_score),
        "risk_score": risk_score,
        "confidence_interval": confidence_interval,
        "attributions": attributions,
        "differential_suggestions": _build_differential_suggestions(attributions, exam_type),
        "requires_physician_review": True,
    }
