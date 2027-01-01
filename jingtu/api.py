"""FastAPI 服务：把分类引擎暴露成 HTTP 接口，供任意平台适配器调用。

用法：
  uvicorn jingtu.api:app --host 127.0.0.1 --port 8000
"""
from typing import Annotated, Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

import config
from jingtu.classifier import Classifier, should_block
from jingtu.llm import DeepSeekLLM

app = FastAPI(
    title="净土 Jingtu",
    description="平台无关的负面内容过滤引擎（阴阳怪气/引战/对立/歧视/辱骂/带节奏）",
    version="0.3.0",
)

_classifier = None
_rule_classifier = None


def get_classifier(allow_llm: bool = True) -> Classifier:
    global _classifier, _rule_classifier
    if not allow_llm:
        if _rule_classifier is None:
            _rule_classifier = Classifier()
        return _rule_classifier
    if _classifier is None:
        llm = None
        if config.DEEPSEEK_API_KEY:
            llm = DeepSeekLLM(config.DEEPSEEK_API_KEY, config.DEEPSEEK_BASE_URL, config.DEEPSEEK_MODEL)
        _classifier = Classifier(llm=llm)
    return _classifier


Strength = Literal["mild", "standard", "strict"]
Text = Annotated[str, Field(min_length=1, max_length=10000)]


class ClassifyRequest(BaseModel):
    text: Text
    strength: Strength = "standard"
    threshold: float | None = Field(default=None, ge=0, le=1)
    allow_llm: bool = True  # 旧 API 客户端保持原行为；浏览器插件显式传入 False


class BatchRequest(BaseModel):
    texts: list[Text] = Field(min_length=1, max_length=50)
    strength: Strength = "standard"
    allow_llm: bool = True


@app.get("/health")
def health():
    return {"ok": True, "llm_enabled": get_classifier().llm is not None}


@app.post("/classify")
def classify(req: ClassifyRequest):
    result = get_classifier(req.allow_llm).classify(req.text)
    if req.threshold is not None:
        result["blocked"] = result["severity"] >= req.threshold
    else:
        result["blocked"] = should_block(result, req.strength)
    return result


@app.post("/classify_batch")
def classify_batch(req: BatchRequest):
    c = get_classifier(req.allow_llm)
    results = []
    for t in req.texts:
        r = c.classify(t)
        r["blocked"] = should_block(r, req.strength)
        results.append({"text": t, **r})
    return {"results": results}
