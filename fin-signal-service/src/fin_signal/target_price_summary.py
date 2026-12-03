"""已確認報價的教學用彙整；不負責從新聞判斷來源或語意。"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class VerifiedQuote:
    # report_id 識別同一份報告的同一版本；轉載必須沿用此 ID。
    report_id: str
    analyst_firm: str
    security_id: str
    currency: str
    published_at: datetime
    price: Decimal


@dataclass(frozen=True)
class TargetPriceSummary:
    selected: tuple[VerifiedQuote, ...]
    average: Decimal | None


def summarize_target_prices(
    quotes: list[VerifiedQuote],
    *,
    security_id: str,
    currency: str,
    as_of: datetime,
    lookback_days: int = 30,
) -> TargetPriceSummary:
    """對同一證券、幣別取每家券商最新報告，視窗為 [起點, as_of]。

    呼叫端須先確認來源、有效狀態及版本時間；不猜測 ID、不換匯。
    同時間多份不同報告無法判斷先後時，拒絕任意挑選。
    """
    if as_of.utcoffset() is None or lookback_days < 0:
        raise ValueError("需提供含時區的 as_of 與非負 lookback_days")
    unique: dict[str, VerifiedQuote] = {}
    for quote in quotes:
        if not all(
            (quote.report_id, quote.analyst_firm, quote.security_id, quote.currency)
        ):
            raise ValueError("報告、券商、證券及幣別識別不可為空")
        if quote.published_at.utcoffset() is None:
            raise ValueError("報告時間必須包含時區")
        if not quote.price.is_finite() or quote.price <= 0:
            raise ValueError("報價必須為有限正數")
        if quote.report_id in unique and unique[quote.report_id] != quote:
            raise ValueError("同一報告版本出現矛盾資料，需人工確認")
        unique[quote.report_id] = quote

    latest: dict[str, VerifiedQuote] = {}
    for quote in unique.values():
        if (
            quote.security_id != security_id
            or quote.currency != currency
            or quote.published_at > as_of
        ):
            continue
        previous = latest.get(quote.analyst_firm)
        if previous is None or quote.published_at > previous.published_at:
            latest[quote.analyst_firm] = quote

    # 先找最新版本，避免最新版本不明確時退回舊版本。
    for quote in unique.values():
        chosen = latest.get(quote.analyst_firm)
        if (
            chosen is not None
            and quote.security_id == security_id
            and quote.currency == currency
            and quote.published_at == chosen.published_at
            and quote.report_id != chosen.report_id
        ):
            raise ValueError("同一券商最新報告時間相同，需人工確認版本")
    cutoff = as_of - timedelta(days=lookback_days)
    selected = tuple(
        quote for _, quote in sorted(latest.items()) if quote.published_at >= cutoff
    )
    average = (
        sum((quote.price for quote in selected), Decimal(0)) / len(selected)
        if selected
        else None
    )
    return TargetPriceSummary(selected=selected, average=average)
