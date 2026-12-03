from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from fin_signal.target_price_summary import VerifiedQuote, summarize_target_prices

NOW = datetime(2026, 12, 3, 18, tzinfo=timezone(timedelta(hours=8)))


def quote(report_id, firm, price, hour):
    return VerifiedQuote(
        report_id=report_id,
        analyst_firm=firm,
        security_id="DEMO.TW",
        currency="TWD",
        published_at=NOW.replace(hour=hour),
        price=Decimal(price),
    )


def summarize(quotes):
    return summarize_target_prices(
        quotes, security_id="DEMO.TW", currency="TWD", as_of=NOW
    )


def test_selects_latest_revision_and_counts_reprints_once():
    old = quote("yi-v1", "乙證券", "1400", 9)
    revised = quote("yi-v2", "乙證券", "1350", 14)
    bing = quote("bing-v1", "丙證券", "1250", 10)
    result = summarize([bing, old, bing, revised, bing])
    assert {q.report_id for q in result.selected} == {"yi-v2", "bing-v1"}
    assert {q.analyst_firm: q.price for q in result.selected} == {
        "乙證券": Decimal("1350"),
        "丙證券": Decimal("1250"),
    }
    assert len(result.selected) == 2
    assert result.average == Decimal("1300")
    assert old.price == Decimal("1400")  # 原紀錄仍保留


def test_same_price_different_firms_are_independent():
    result = summarize(
        [quote("a", "乙證券", "1400", 9), quote("b", "丙證券", "1400", 9)]
    )
    assert len(result.selected) == 2


def test_excludes_other_security_currency_future_and_stale_reports():
    base = quote("valid", "乙證券", "1350", 9)
    excluded = [
        replace(base, report_id="adr", security_id="DEMO.ADR"),
        replace(base, report_id="usd", currency="USD"),
        replace(base, report_id="future", published_at=NOW + timedelta(days=1)),
        replace(
            base,
            report_id="stale",
            analyst_firm="舊券商",
            published_at=NOW - timedelta(days=31),
        ),
    ]
    assert summarize([base, *excluded]).selected == (base,)
    assert summarize(excluded).average is None


def test_conflicting_reprints_and_ambiguous_revisions_need_review():
    base = quote("a", "乙證券", "1350", 9)
    with pytest.raises(ValueError, match="矛盾"):
        summarize([base, replace(base, price=Decimal("1400"))])
    with pytest.raises(ValueError, match="時間相同"):
        summarize([base, replace(base, report_id="b")])
