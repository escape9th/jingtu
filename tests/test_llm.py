from jingtu.llm import extract_json


def test_extract_json_object():
    assert extract_json('{"labels": ["abuse"], "severity": 0.9}') == {"labels": ["abuse"], "severity": 0.9}


def test_extract_with_fence():
    assert extract_json('```json\n{"labels": ["normal"], "severity": 0}\n```') == {"labels": ["normal"], "severity": 0}


def test_extract_none():
    assert extract_json("没有 json") is None


def test_provider_timeout_falls_back_to_rules(monkeypatch):
    import requests
    from jingtu.classifier import Classifier
    from jingtu.llm import DeepSeekLLM

    def timeout(*args, **kwargs):
        raise requests.Timeout("unavailable")

    model = DeepSeekLLM("test-key", "https://example.invalid", "test-model")
    monkeypatch.setattr(model, "_chat", timeout)
    result = Classifier(llm=model).classify("今天天气不错")
    assert result["labels"] == ["normal"]
    assert result["method"] == "rule"


def test_provider_malformed_labels_cannot_block_normal_text(monkeypatch):
    from jingtu.llm import DeepSeekLLM

    model = DeepSeekLLM("test-key", "https://example.invalid", "test-model")
    monkeypatch.setattr(model, "_chat", lambda _: '{"labels": ["normal", "invented"], "severity": 1}')
    result = model.classify("example")
    assert result["labels"] == ["normal"]
    assert result["severity"] == 0


def test_nonfinite_model_score_rejected(monkeypatch):
    from jingtu.llm import DeepSeekLLM

    model = DeepSeekLLM("test-key", "https://example.invalid", "test-model")
    monkeypatch.setattr(model, "_chat", lambda _: '{"labels": ["abuse"], "severity": "nan"}')
    assert model.classify("example") == {}
