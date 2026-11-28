from fastapi.testclient import TestClient


def test_register_admin_role_ignored(client: TestClient):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@medai.com",
            "username": "attacker",
            "password": "securepassword123",
            "full_name": "Attacker User",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "user"


def test_login_with_email_and_username(client: TestClient, test_user):
    resp_email = client.post(
        "/api/v1/auth/token",
        data={"username": test_user.email, "password": "testpassword123"},
    )
    assert resp_email.status_code == 200
    assert "access_token" in resp_email.json()

    resp_username = client.post(
        "/api/v1/auth/token",
        data={"username": test_user.username, "password": "testpassword123"},
    )
    assert resp_username.status_code == 200
    assert "access_token" in resp_username.json()


def test_refresh_token_rejected_on_auth_me(client: TestClient, test_user):
    token_resp = client.post(
        "/api/v1/auth/token",
        data={"username": test_user.email, "password": "testpassword123"},
    )
    assert token_resp.status_code == 200
    refresh_token = token_resp.json()["refresh_token"]

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert me_resp.status_code == 401


def test_create_diagnostic_with_other_patient_exam_returns_400(
    client: TestClient, auth_headers, test_patient
):
    p2_resp = client.post(
        "/api/v1/patients",
        json={"name": "Maria Souza", "cpf": "98765432100"},
        headers=auth_headers,
    )
    assert p2_resp.status_code == 201
    patient2_id = p2_resp.json()["id"]

    exam_resp = client.post(
        "/api/v1/exams",
        json={"patient_id": patient2_id, "exam_type": "Hemograma"},
        headers=auth_headers,
    )
    assert exam_resp.status_code == 201
    exam2_id = exam_resp.json()["id"]

    diag_resp = client.post(
        "/api/v1/diagnostics",
        json={
            "patient_id": test_patient.id,
            "exam_id": exam2_id,
            "diagnostic_text": "Tentativa com exame de outro paciente",
            "severity": "normal",
        },
        headers=auth_headers,
    )
    assert diag_resp.status_code == 400


def test_notifications_and_web_push_flow(client: TestClient, auth_headers):
    create_resp = client.post(
        "/api/v1/notifications/",
        json={
            "title": "Novo Exame",
            "message": "Resultado disponível para análise",
            "notification_type": "info",
            "priority": "normal",
        },
        headers=auth_headers,
    )
    assert create_resp.status_code == 201
    notif_id = create_resp.json()["id"]

    list_resp = client.get("/api/v1/notifications/", headers=auth_headers)
    assert list_resp.status_code == 200
    assert notif_id in [n["id"] for n in list_resp.json()["notifications"]]

    count_resp = client.get("/api/v1/notifications/unread-count", headers=auth_headers)
    assert count_resp.status_code == 200
    assert count_resp.json()["unread_count"] >= 1

    read_resp = client.post(
        f"/api/v1/notifications/{notif_id}/read", headers=auth_headers
    )
    assert read_resp.status_code == 200
    assert read_resp.json()["isRead"] is True

    count_after = client.get(
        "/api/v1/notifications/unread-count", headers=auth_headers
    )
    assert count_after.status_code == 200
    assert count_after.json()["unread_count"] == 0

    endpoint_url = "https://" + "localhost/push/subscription/test-123"
    sub_resp = client.post(
        "/api/v1/notifications/push/subscribe",
        json={
            "endpoint": endpoint_url,
            "keys": {"p256dh": "test-p256dh-key", "auth": "test-auth-key"},
        },
        headers=auth_headers,
    )
    assert sub_resp.status_code == 201

    subs_resp = client.get(
        "/api/v1/notifications/push/subscriptions", headers=auth_headers
    )
    assert subs_resp.status_code == 200
    assert endpoint_url in [s["endpoint"] for s in subs_resp.json()]

    unsub_resp = client.delete(
        "/api/v1/notifications/push/unsubscribe",
        params={"endpoint": endpoint_url},
        headers=auth_headers,
    )
    assert unsub_resp.status_code == 200

    subs_after = client.get(
        "/api/v1/notifications/push/subscriptions", headers=auth_headers
    )
    assert subs_after.status_code == 200
    assert endpoint_url not in [s["endpoint"] for s in subs_after.json()]


def test_diagnostic_report_pdf_export(client: TestClient, auth_headers, test_patient):
    diag_resp = client.post(
        "/api/v1/diagnostics",
        json={
            "patient_id": test_patient.id,
            "diagnostic_text": "Avaliação clínica normal.",
            "severity": "normal",
        },
        headers=auth_headers,
    )
    assert diag_resp.status_code == 201
    diag_id = diag_resp.json()["id"]

    pdf_resp = client.get(
        f"/api/v1/diagnostics/{diag_id}/report.pdf", headers=auth_headers
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"].startswith("application/pdf")
    assert pdf_resp.content.startswith(b"%PDF-1.4")
    assert pdf_resp.content.rstrip().endswith(b"%%EOF")
