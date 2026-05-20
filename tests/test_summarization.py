"""Tests for local summarization behavior."""

from __future__ import annotations

from types import SimpleNamespace

import torch

from src.nlp.summarization import summarize_article, summarize_with_local_model


class FakeTokenizer:
    def __init__(self) -> None:
        self.call_kwargs = {}

    def __call__(self, text, **kwargs):
        self.call_kwargs = kwargs
        return {
            "input_ids": torch.tensor([[1, 2, 3]]),
            "attention_mask": torch.tensor([[1, 1, 1]]),
        }

    def decode(self, output_ids, skip_special_tokens=True):
        return "Generated concise summary."


class FakeModel:
    def __init__(self) -> None:
        self.generate_kwargs = {}

    def generate(self, **kwargs):
        self.generate_kwargs = kwargs
        return torch.tensor([[4, 5, 6]])


def test_summarize_with_local_model_uses_generate_and_cpu_tensors():
    tokenizer = FakeTokenizer()
    model = FakeModel()

    summary = summarize_with_local_model(
        "Long finance article text " * 40,
        {"tokenizer": tokenizer, "model": model},
        max_length=42,
        min_length=7,
    )

    assert summary == "Generated concise summary."
    assert tokenizer.call_kwargs["truncation"] is True
    assert tokenizer.call_kwargs["max_length"] == 512
    assert model.generate_kwargs["max_new_tokens"] == 42
    assert model.generate_kwargs["min_new_tokens"] == 7
    assert model.generate_kwargs["input_ids"].device.type == "cpu"


def test_summarize_article_falls_back_when_local_inference_fails(tmp_path):
    settings = SimpleNamespace(
        cache_dir=tmp_path,
        cache_enabled=True,
        min_text_chars_for_model=1,
        summary_method="local",
        max_summary_input_chars=4000,
        summary_max_length=90,
        summary_min_length=25,
    )
    article = {
        "article_id": "article-1",
        "title": "Market update",
        "description": "First sentence has enough detail for fallback. Second sentence adds context.",
    }
    cache = {}

    summarized = summarize_article(
        article,
        settings,
        summarizer={"tokenizer": object(), "model": object()},
        cache=cache,
    )

    assert summarized["summary"].startswith("First sentence")
    assert summarized["_summary_method_used"] == "fallback"
    assert cache
