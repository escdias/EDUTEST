from fastapi.testclient import TestClient

from edutest.dashboard import app


def test_dashboard_home_is_mobile_web_page(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "dashboard.sqlite3"))
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "EDUTEST" in response.text
    assert "Executar autoteste" in response.text


def test_health_endpoint(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "health.sqlite3"))
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "0.3.0"


def test_self_test_persists_history_and_report(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "runs.sqlite3"))
    client = TestClient(app)

    created = client.post("/api/runs/self-test")
    assert created.status_code == 201
    run = created.json()
    assert run["status"] == "PASS"
    assert run["summary"]["TOTAL"] == 5
    assert run["summary"]["PASS"] == 5
    assert len(run["results"]) == 5

    history = client.get("/api/runs")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["run_id"] == run["run_id"]

    detail = client.get(f"/api/runs/{run['run_id']}")
    assert detail.status_code == 200
    assert len(detail.json()["results"]) == 5

    report = client.get(f"/api/runs/{run['run_id']}/report.json")
    assert report.status_code == 200
    assert report.json()["summary"]["PASS"] == 5
    assert "attachment" in report.headers.get("content-disposition", "")


def test_missing_run_returns_404(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "missing.sqlite3"))
    response = TestClient(app).get("/api/runs/not-a-run")
    assert response.status_code == 404


def test_production_requires_credentials(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "prod.sqlite3"))
    monkeypatch.setenv("EDUTEST_ENV", "production")
    monkeypatch.delenv("EDUTEST_USERNAME", raising=False)
    monkeypatch.delenv("EDUTEST_PASSWORD", raising=False)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 503


def test_basic_auth_when_configured(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUTEST_DB_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.setenv("EDUTEST_ENV", "development")
    monkeypatch.setenv("EDUTEST_USERNAME", "edu")
    monkeypatch.setenv("EDUTEST_PASSWORD", "correct-horse-battery")

    client = TestClient(app)
    assert client.get("/api/health").status_code == 401
    assert client.get("/api/health", auth=("edu", "wrong")).status_code == 401
    assert client.get("/api/health", auth=("edu", "correct-horse-battery")).status_code == 200
