import httpx
import pytest
import erp_help_ai as H


@pytest.fixture(autouse=True)
def clean():
    H.ask_gemini.clear()
    H._GOOD.clear()
    H._DEAD.clear()
    H._REPLACEMENTS.clear()


def test_timeout_recovers_using_different_fast_model(monkeypatch):
    calls = []
    def post(key, model, body, timeout):
        calls.append(model)
        if len(calls) == 1: raise httpx.ReadTimeout('slow')
        return '1. Chọn khách.\nMỤC: Làm báo giá cho khách\nTAB: Báo giá'
    monkeypatch.setattr(H, '_post', post)
    assert H.ask_gemini('báo giá', '', 'guide', 'fake')[1] == 'Báo giá'
    assert len(calls) == 2 and 'lite' in calls[-1]
    assert H._GOOD == [calls[-1]]


def test_repeated_timeout_stops_after_one_recovery(monkeypatch):
    calls = []
    def post(*a):
        calls.append(a)
        raise httpx.ReadTimeout('slow')
    monkeypatch.setattr(H, '_post', post)
    with pytest.raises(httpx.TimeoutException): H.ask_gemini('slow twice', '', 'guide', 'fake')
    assert len(calls) == 2


def test_auth_error_not_retried_as_timeout(monkeypatch):
    calls = []
    def post(*a):
        calls.append(a)
        raise RuntimeError('403 API forbidden')
    monkeypatch.setattr(H, '_post', post)
    with pytest.raises(RuntimeError, match='403'): H.ask_gemini('auth', '', 'guide', 'fake')
    assert len(calls) == 1


def test_timeout_classification():
    assert 'thời gian' in H.why(httpx.ReadTimeout('slow'))


def test_read_deadline_prevents_further_attempts(monkeypatch):
    from types import SimpleNamespace
    times = iter([0, 0, 65])
    monkeypatch.setattr(H, 'time', SimpleNamespace(monotonic=lambda: next(times, 65)))
    calls = []
    def post(*a):
        calls.append(a)
        return None
    monkeypatch.setattr(H, '_post', post)
    with pytest.raises(httpx.TimeoutException): H.ask_gemini('budget', '', 'guide', 'fake')
    assert len(calls) == 1


def test_thinking_compatibility_retry_still_works(monkeypatch):
    bodies = []
    class Response:
        def __init__(self, status, data):
            self.status_code, self.data, self.text = status, data, str(data)
        def json(self): return self.data
    def post(url, **kwargs):
        bodies.append(kwargs['json'])
        if len(bodies) == 1: return Response(400, {'error': {'message': 'thinking_level is not supported'}})
        return Response(200, {'candidates': [{'content': {'parts': [{'text': '1. Bấm nút'}]}}]})
    monkeypatch.setattr(H.httpx, 'post', post)
    result = H._post('fake', 'gemini-flash-latest', {'generationConfig': {'maxOutputTokens': 1024}}, 20)
    assert result == '1. Bấm nút' and len(bodies) == 2
    assert 'thinkingConfig' in bodies[0]['generationConfig']
    assert 'thinkingConfig' not in bodies[1]['generationConfig']


def test_success_keeps_section_for_existing_photos(monkeypatch):
    monkeypatch.setattr(H, '_post', lambda *a: '1. Tick PO.\nMỤC: Đặt hàng nhà cung cấp (PO NCC)\nTAB: Quản lý PO')
    text, page, section = H.ask_gemini('đặt NCC', '', 'guide', 'fake')
    assert page == 'Quản lý PO' and section == 'Đặt hàng nhà cung cấp (PO NCC)'
    assert 'MỤC:' not in text and 'TAB:' not in text


def test_discovery_accepts_text_models_without_flash_in_name(monkeypatch):
    H.flash_models.clear()
    class Response:
        status_code = 200
        def json(self):
            return {'models': [{'name': 'models/gemini-current-text', 'supportedGenerationMethods': ['generateContent']}]}
    monkeypatch.setattr(H.httpx, 'get', lambda *a, **kw: Response())
    assert H.flash_models('fake', 'nonflash') == ['gemini-current-text']


def test_admin_diagnostics_redact_key_in_provider_error(monkeypatch):
    key = 'SECRET-test-only'
    monkeypatch.setattr(H, '_secret', lambda name: key)
    class Response:
        def __init__(self, code, body): self.status_code, self.body = code, body
        def json(self): return self.body
    monkeypatch.setattr(H.httpx, 'get', lambda *a, **kw: Response(200, {'models': []}))
    monkeypatch.setattr(H.httpx, 'post', lambda *a, **kw: Response(403, {'error': {'message': key + ' not permitted'}}))
    result = H.model_diagnostics()
    assert result['status'] == 200 and result['generate_status'] == 403
    assert key not in str(result) and '<REDACTED>' in result['generate_error']


def test_retired_model_follows_google_replacement_even_if_not_in_listing(monkeypatch):
    calls = []
    class Response:
        def __init__(self, status, body): self.status_code, self.body, self.text = status, body, str(body)
        def json(self): return self.body
    def post(url, **kwargs):
        calls.append(url)
        if 'gemini-3.5-flash-lite:' in url:
            return Response(200, {'candidates': [{'content': {'parts': [{'text': '1. Bấm\nMỤC: -\nTAB: -'}]}}]})
        return Response(404, {'error': {'message': 'This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite for the latest features.'}})
    monkeypatch.setattr(H.httpx, 'post', post)
    monkeypatch.setattr(H, 'flash_models', lambda *a: [])
    assert H.ask_gemini('retired model', '', 'guide', 'fake', model='gemini-2.5-flash')[0] == '1. Bấm'
    assert len(calls) == 2 and 'gemini-3.5-flash-lite:' in calls[-1]


def test_old_404_cache_cannot_disable_later_questions(monkeypatch):
    H._DEAD.update([*H.MODELS, 'gemini-3.5-flash-lite'])
    monkeypatch.setattr(H, 'flash_models', lambda *a: ['gemini-3.5-flash-lite'])
    calls = []
    def post(key, model, body, timeout):
        calls.append(model)
        return '1. Mở Thanh toán & xuất HĐ.\nMỤC: Xuất hóa đơn và thu tiền khách\nTAB: Hóa đơn & Chứng từ'
    monkeypatch.setattr(H, '_post', post)
    result = H.ask_gemini('quá hạn thanh toán cần làm gì?', '', 'guide', 'fake')
    assert result[1] == 'Hóa đơn & Chứng từ' and calls


def test_overdue_payment_does_not_return_header_instructions(monkeypatch):
    monkeypatch.setattr(H, '_secret', lambda name: '')
    result = H.answer('quá hạn thanh toán cần làm gì?')
    assert result['page'] in ('Hóa đơn & Chứng từ', 'Việc hôm nay')
    assert 'Thanh đầu app' not in result['text']

