import httpx
import pytest
from edutest.external import check_endpoint, run_api_suite
from edutest.core.models import TestStatus

def mock_transport(handler):
    return httpx.MockTransport(handler)

def test_external_endpoint_passes_on_expected_status():
    transport = mock_transport(lambda request: httpx.Response(200, json={"status":"ok"}))
    result = check_endpoint({"test_id":"A1","name":"Saúde","url":"https://example.org/health"}, transport=transport)
    assert result.status is TestStatus.PASS
    assert result.actual == 200

def test_external_json_field_is_validated():
    transport = mock_transport(lambda request: httpx.Response(200, json={"service":{"state":"ready"}}))
    result = check_endpoint({"test_id":"A2","name":"Estado","url":"https://example.org/health","json_path":"service.state","expected_value":"ready"}, transport=transport)
    assert result.status is TestStatus.PASS
    assert result.actual == "ready"

def test_wrong_http_status_fails():
    transport = mock_transport(lambda request: httpx.Response(503))
    result = check_endpoint({"test_id":"A3","name":"Status","url":"https://example.org","expected_status":200}, transport=transport)
    assert result.status is TestStatus.FAIL

def test_network_exception_is_blocked():
    def fail(request): raise httpx.ConnectError("offline", request=request)
    result = check_endpoint({"test_id":"A4","name":"Conexão","url":"https://example.org"}, transport=mock_transport(fail))
    assert result.status is TestStatus.BLOCKED

def test_only_get_and_head_are_allowed():
    with pytest.raises(ValueError):
        check_endpoint({"test_id":"A5","name":"Método","method":"POST","url":"https://example.org"})

def test_url_must_be_http_or_https():
    with pytest.raises(ValueError):
        check_endpoint({"test_id":"A6","name":"URL","url":"file:///etc/passwd"})

def test_suite_limits_number_of_checks():
    with pytest.raises(ValueError):
        run_api_suite({"tests":[{"test_id":str(i),"name":"x","url":"https://example.org"} for i in range(26)]})
