"""Pure Python PDF 1.4 generator for diagnostic reports."""
from datetime import datetime
import textwrap
from typing import Any, Optional


def _escape_pdf_text(text: str) -> str:
    """Escape special PDF literal string characters and encode to latin-1."""
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_lines(text: str, width: int = 85) -> list[str]:
    lines: list[str] = []
    for raw_line in str(text).splitlines() or [""]:
        wrapped = textwrap.wrap(raw_line, width=width) or [""]
        lines.extend(wrapped)
    return lines


def generate_diagnostic_report_pdf(
    diagnostic: Any,
    patient: Any,
    exam: Optional[Any] = None,
) -> bytes:
    """Generate a valid PDF 1.4 diagnostic report without external dependencies."""
    lines: list[str] = [
        "MedAI - Relatorio de Diagnostico Medico",
        f"Diagnostico ID: {getattr(diagnostic, 'id', 'N/A')} | Gerado em: {datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')}",
        "-" * 85,
        "DADOS DO PACIENTE",
        f"Nome: {getattr(patient, 'name', 'N/A')}",
        f"CPF: {getattr(patient, 'cpf', 'N/A')} | Sexo: {getattr(patient, 'gender', 'N/A') or 'N/A'}",
        f"Data de Nascimento: {getattr(patient, 'birth_date', 'N/A') or 'N/A'}",
        "",
    ]

    if exam is not None:
        lines.extend([
            "DADOS DO EXAME",
            f"Tipo de Exame: {getattr(exam, 'exam_type', 'N/A')}",
            f"Data do Exame: {getattr(exam, 'exam_date', 'N/A')} | Status: {getattr(exam, 'status', 'N/A')}",
            "",
        ])

    severity = getattr(diagnostic, "severity", None) or "N/A"
    diag_text = getattr(diagnostic, "diagnostic_text", None) or ""
    ai_analysis = getattr(diagnostic, "ai_analysis", None)

    if isinstance(ai_analysis, dict):
        ai_summary = ai_analysis.get("summary") or ai_analysis.get("analysis") or str(ai_analysis)
    elif ai_analysis is not None:
        ai_summary = str(ai_analysis)
    else:
        ai_summary = "Nenhuma analise de IA disponivel."

    lines.append("DIAGNOSTICO")
    lines.append(f"Severidade: {severity}")
    lines.extend(_wrap_lines(diag_text))
    lines.append("")
    lines.append("RESUMO DA ANALISE DE IA")
    lines.extend(_wrap_lines(ai_summary))
    lines.append("")
    lines.append("-" * 85)
    lines.extend(_wrap_lines(
        "AVISO: Este documento e um auxilio diagnostico gerado com apoio de IA e requer revisao medica obrigatoria."
    ))

    # Build PDF content stream (Helvetica 10pt, top-down starting at y=760)
    stream_cmds = ["BT", "/F1 10 Tf", "50 760 Td", "14 TL"]
    for idx, line in enumerate(lines[:48]):
        escaped = _escape_pdf_text(line)
        if idx == 0:
            stream_cmds.append(f"({escaped}) Tj")
        else:
            stream_cmds.append(f"T* ({escaped}) Tj")
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1", "replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)
