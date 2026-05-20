"""Tests for the centralized source registry."""

from src.connectors.source_registry import (
    VALID_SOURCE_GROUPS,
    get_all_sources,
    get_rss_sources,
    validate_source_definition,
)


def test_get_all_sources_returns_non_empty_list():
    assert get_all_sources()


def test_every_source_definition_is_valid():
    assert all(validate_source_definition(source) for source in get_all_sources())


def test_cautious_publishers_are_disabled_by_default():
    cautious_sources = [
        source for source in get_all_sources() if source["group"] == "cautious_publisher"
    ]

    assert cautious_sources
    assert all(not source["enabled_by_default"] for source in cautious_sources)


def test_financial_times_is_present_and_disabled_by_default():
    ft_sources = [
        source
        for source in get_all_sources()
        if "financial times" in source["name"].lower() or "myft" in source["name"].lower()
    ]

    assert ft_sources
    assert all(not source["enabled_by_default"] for source in ft_sources)


def test_sources_requiring_accounts_are_disabled_by_default():
    account_sources = [source for source in get_all_sources() if source.get("requires_account")]

    assert account_sources
    assert all(not source["enabled_by_default"] for source in account_sources)


def test_required_central_bank_sources_are_present():
    names = {source["name"] for source in get_all_sources() if source["group"] == "central_bank"}
    required = {
        "Federal Reserve",
        "European Central Bank",
        "Bank of England",
        "Bank of Japan",
        "Bank of Canada",
        "Swiss National Bank",
        "Reserve Bank of Australia",
        "Norges Bank",
    }

    assert required.issubset(names)


def test_bis_is_present_as_international_institution():
    names = {
        source["name"]
        for source in get_all_sources()
        if source["group"] == "international_institution"
    }

    assert "Bank for International Settlements" in names


def test_every_source_has_legal_note():
    assert all(str(source["legal_note"]).strip() for source in get_all_sources())


def test_every_enabled_rss_source_has_url():
    assert all(str(source["url"]).strip() for source in get_rss_sources(enabled_only=True))


def test_source_groups_are_valid():
    assert all(source["group"] in VALID_SOURCE_GROUPS for source in get_all_sources())
