"""Local-first summarization with cache-backed extractive fallback."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


logger = logging.getLogger("finance_news_pipeline")

_LOCAL_SUMMARIZER: Any | None = None
_LOCAL_SUMMARIZER_MODEL: str | None = None


def get_summary_text(article: dict[str, Any]) -> str:
    """Select the best available article text for summarization."""
    if not isinstance(article, dict):
        return ""

    for field in ["clean_text", "raw_text", "description", "summary", "title"]:
        value = article.get(field)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def make_cache_key(article: dict[str, Any]) -> str:
    """Create a stable summary cache key from article identity fields."""
    if not isinstance(article, dict):
        identifier = ""
    else:
        identifier = (
            str(article.get("article_id") or "").strip()
            or str(article.get("url") or "").strip()
            or str(article.get("title") or "").strip()
        )

    digest = hashlib.sha256(identifier.encode("utf-8")).hexdigest()
    return digest[:24]


def load_summary_cache(cache_path: Path) -> dict[str, str]:
    """Load a JSON summary cache, returning an empty cache on errors."""
    if not cache_path.exists():
        return {}

    try:
        with cache_path.open("r", encoding="utf-8") as file:
            cache = json.load(file)
    except json.JSONDecodeError as exc:
        logger.warning("Summary cache is corrupted and will be ignored: %s", exc)
        return {}
    except OSError as exc:
        logger.warning("Could not load summary cache %s: %s", cache_path, exc)
        return {}

    if not isinstance(cache, dict):
        logger.warning("Summary cache did not contain a JSON object: %s", cache_path)
        return {}

    return {str(key): str(value) for key, value in cache.items() if value}


def save_summary_cache(cache: dict[str, str], cache_path: Path) -> None:
    """Save the summary cache to JSON without crashing the pipeline."""
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with cache_path.open("w", encoding="utf-8") as file:
            json.dump(cache, file, indent=2, ensure_ascii=False)
    except OSError as exc:
        logger.warning("Could not save summary cache %s: %s", cache_path, exc)


def simple_extractive_summary(
    text: str,
    max_sentences: int = 2,
    max_chars: int = 500,
) -> str:
    """Create a short extractive summary without ML or invented facts."""
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if not value:
        return ""
    if len(value) <= max_chars:
        return value

    sentences = re.split(r"(?<=[.!?])\s+", value)
    selected: list[str] = []
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) < 20:
            continue
        selected.append(sentence)
        if len(selected) >= max_sentences:
            break

    summary = " ".join(selected).strip() if selected else value[:max_chars].strip()
    if len(summary) > max_chars:
        summary = summary[:max_chars].rsplit(" ", 1)[0].strip()
    return summary


def truncate_input_text(text: str, max_chars: int = 4000) -> str:
    """Limit text length for local model inference."""
    value = str(text or "").strip()
    if len(value) <= max_chars:
        return value

    truncated = value[:max_chars].rsplit(" ", 1)[0].strip()
    return truncated or value[:max_chars].strip()


def load_local_summarizer(model_name: str):
    """Load a Hugging Face seq2seq summarizer once, using CPU only."""
    global _LOCAL_SUMMARIZER, _LOCAL_SUMMARIZER_MODEL

    if _LOCAL_SUMMARIZER is not None and _LOCAL_SUMMARIZER_MODEL == model_name:
        return _LOCAL_SUMMARIZER

    if not Path(model_name).exists():
        try:
            from huggingface_hub import try_to_load_from_cache

            if try_to_load_from_cache(model_name, "config.json") is None:
                logger.warning(
                    "Local summarization model is not cached; using fallback summaries. "
                    "Model: %s",
                    model_name,
                )
                return None
        except Exception as exc:
            logger.warning(
                "Could not check local model cache; using fallback summaries. "
                "Model: %s. Reason: %s",
                model_name,
                exc,
            )
            return None

    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name, local_files_only=True)
        model.to("cpu")
        model.eval()
        _LOCAL_SUMMARIZER = {"tokenizer": tokenizer, "model": model}
        _LOCAL_SUMMARIZER_MODEL = model_name
        logger.info("Loaded local summarization model: %s", model_name)
        return _LOCAL_SUMMARIZER
    except Exception as exc:
        logger.warning(
            "Local summarization model unavailable; using fallback summaries. "
            "Model: %s. Reason: %s",
            model_name,
            exc,
        )
        _LOCAL_SUMMARIZER = None
        _LOCAL_SUMMARIZER_MODEL = None
        return None


def summarize_with_local_model(
    text: str,
    summarizer,
    max_length: int = 90,
    min_length: int = 25,
) -> str:
    """Summarize text with a loaded local seq2seq model, returning blank on failure."""
    value = str(text or "").strip()
    if not value or summarizer is None:
        return ""

    try:
        tokenizer = summarizer["tokenizer"]
        model = summarizer["model"]
        input_text = truncate_input_text(value)
        inputs = tokenizer(
            input_text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        inputs = {key: tensor.to("cpu") for key, tensor in inputs.items()}

        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=max_length,
                min_new_tokens=min_length,
                do_sample=False,
                num_beams=4,
            )
    except Exception as exc:
        logger.warning("Local summarization inference failed: %s", exc)
        return ""

    try:
        return str(tokenizer.decode(output_ids[0], skip_special_tokens=True)).strip()
    except Exception as exc:
        logger.warning("Local summarization decoding failed: %s", exc)
        return ""


def _summary_cache_path(settings: Any) -> Path:
    """Return the configured summary cache path."""
    return Path(settings.cache_dir) / "summary_cache.json"


def summarize_article(
    article: dict[str, Any],
    settings: Any,
    summarizer=None,
    cache: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Populate `article["summary"]` using cache, local model, or fallback."""
    if not isinstance(article, dict):
        return {}

    text = get_summary_text(article)
    title = str(article.get("title") or "").strip()
    cache_enabled = bool(getattr(settings, "cache_enabled", True))
    cache_key = make_cache_key(article)

    if cache_enabled and cache is not None and cache_key in cache:
        article["summary"] = cache[cache_key]
        article["_summary_from_cache"] = True
        article["_summary_method_used"] = "cache"
        return article

    if not text:
        summary = title
        method_used = "title"
    elif len(text) < int(getattr(settings, "min_text_chars_for_model", 300)):
        summary = simple_extractive_summary(text)
        method_used = "fallback"
    else:
        summary = ""
        method_used = "fallback"
        if str(getattr(settings, "summary_method", "local")).lower() == "local" and summarizer:
            summary = summarize_with_local_model(
                text=truncate_input_text(
                    text,
                    max_chars=int(getattr(settings, "max_summary_input_chars", 4000)),
                ),
                summarizer=summarizer,
                max_length=int(getattr(settings, "summary_max_length", 90)),
                min_length=int(getattr(settings, "summary_min_length", 25)),
            )
            if summary:
                method_used = "local"

        if not summary:
            summary = simple_extractive_summary(text)

    summary = simple_extractive_summary(summary, max_sentences=2, max_chars=500)
    article["summary"] = summary
    article["_summary_from_cache"] = False
    article["_summary_method_used"] = method_used

    if cache_enabled and cache is not None and summary:
        cache[cache_key] = summary

    return article


def summarize_articles(articles: list[dict[str, Any]], settings: Any) -> list[dict[str, Any]]:
    """Summarize articles one by one with cache and graceful fallback."""
    cache_path = _summary_cache_path(settings)
    cache_enabled = bool(getattr(settings, "cache_enabled", True))
    cache = load_summary_cache(cache_path) if cache_enabled else {}

    summarizer = None
    summary_method = str(getattr(settings, "summary_method", "local")).lower()
    if summary_method == "local":
        summarizer = load_local_summarizer(str(getattr(settings, "local_summarization_model", "")))

    try:
        from tqdm import tqdm

        iterator = tqdm(articles or [], desc="Summarizing articles", leave=False)
    except Exception:
        iterator = articles or []

    summarized_articles: list[dict[str, Any]] = []
    for article in iterator:
        try:
            summarized = summarize_article(article, settings, summarizer=summarizer, cache=cache)
            if summarized:
                summarized_articles.append(summarized)
        except Exception as exc:
            logger.warning("Skipping article after summarization error: %s", exc)

    if cache_enabled:
        save_summary_cache(cache, cache_path)
        logger.info("Summary cache path: %s", cache_path)

    generated = sum(1 for article in summarized_articles if not article.get("_summary_from_cache"))
    from_cache = sum(1 for article in summarized_articles if article.get("_summary_from_cache"))
    fallback_count = sum(
        1 for article in summarized_articles if article.get("_summary_method_used") == "fallback"
    )
    local_count = sum(
        1 for article in summarized_articles if article.get("_summary_method_used") == "local"
    )

    logger.info("Articles sent to summarization: %s", len(articles or []))
    logger.info("Summaries generated: %s", generated)
    logger.info("Summaries loaded from cache: %s", from_cache)
    logger.info("Local model summaries: %s", local_count)
    logger.info("Fallback summaries: %s", fallback_count)
    logger.info("Summary method configured: %s", summary_method)

    return summarized_articles
