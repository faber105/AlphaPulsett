from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

import pandas as pd

from config import get_settings

logger = logging.getLogger(__name__)

PO_ASSET_MAP: dict[str, str] = {
    "EUR/USD": "EURUSD", "GBP/USD": "GBPUSD", "USD/JPY": "USDJPY", "USD/CHF": "USDCHF",
    "USD/CAD": "USDCAD", "AUD/USD": "AUDUSD", "NZD/USD": "NZDUSD", "EUR/GBP": "EURGBP",
    "EUR/JPY": "EURJPY", "EUR/CHF": "EURCHF", "EUR/NZD": "EURNZD", "GBP/JPY": "GBPJPY",
    "GBP/AUD": "GBPAUD", "AUD/JPY": "AUDJPY", "AUD/CAD": "AUDCAD", "AUD/CHF": "AUDCHF",
    "AUD/NZD": "AUDNZD", "CAD/JPY": "CADJPY", "CAD/CHF": "CADCHF", "CHF/JPY": "CHFJPY",
    "NZD/JPY": "NZDJPY", "XAU/USD": "XAUUSD", "XAG/USD": "XAGUSD", "BRENT": "UKBrent",
    "WTI": "USCrude", "NGAS": "XNGUSD", "PLAT": "XPTUSD", "PALL": "XPDUSD",
    "SP500": "SP500", "US100": "NASUSD", "DJI30": "DJI30", "D30EUR": "D30EUR",
    "F40EUR": "F40EUR", "E35EUR": "E35EUR", "E50EUR": "E50EUR", "100GBP": "100GBP",
    "JPN225": "JPN225", "AUS200": "AUS200", "BTC/USD": "BTCUSD", "ETH/USD": "ETHUSD",
    "DOT/USD": "DOTUSD", "LINK/USD": "LNKUSD",
}

TIMEFRAME_SECONDS = {"15s": 15, "1m": 60, "3m": 180, "5m": 300, "15m": 900, "1h": 3600}


class PocketOptionMarketData:
    """Thin adapter around the unofficial pocket-option 0.4.x async SDK.

    The adapter is data-only: it does not place trades. It requests Pocket Option
    history and builds the same OHLCV dataframe expected by the signal engine.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = None
        self._lock = asyncio.Lock()
        self._initialized = False

    async def _ensure_client(self) -> None:
        if self._initialized and self.client is not None:
            return
        if not self.settings.po_session or not self.settings.po_uid:
            raise RuntimeError("PO_SESSION and PO_UID are required for Pocket Option data")

        from pocket_option import PocketOptionClient
        from pocket_option.constants import Regions
        from pocket_option.contrib.default_init import default_init
        from pocket_option.models import AuthorizationData

        client = PocketOptionClient(logger=False)
        auth = AuthorizationData.model_validate({
            "session": self.settings.po_session,
            "isDemo": 1 if self.settings.po_demo else 0,
            "uid": int(self.settings.po_uid),
            "platform": self.settings.po_platform,
            "isFastHistory": True,
            "isOptimized": True,
        })
        default_init(client, authorization=auth, sub_assets=[], sub_period=30)
        region_name = self.settings.po_region.upper()
        region = getattr(Regions, region_name)
        await client.connect(region)
        await client.wait_for_authorization(timeout=20)
        self.client = client
        self._initialized = True
        logger.info("Pocket Option market data connected: region=%s demo=%s", region_name, self.settings.po_demo)

    async def _reset(self) -> None:
        if self.client is not None:
            try:
                await self.client.disconnect()
            except Exception:
                logger.exception("Pocket Option disconnect failed")
        self.client = None
        self._initialized = False

    async def fetch_candles(self, asset: str, timeframe: str, limit: int = 250) -> pd.DataFrame:
        if asset not in PO_ASSET_MAP:
            raise ValueError(f"Asset is not mapped to Pocket Option: {asset}")
        seconds = TIMEFRAME_SECONDS[timeframe]
        po_symbol = PO_ASSET_MAP[asset]
        if self.settings.po_otc:
            po_symbol = f"{po_symbol}_otc"
        async with self._lock:
            for attempt in range(2):
                try:
                    await self._ensure_client()
                    from pocket_option.models import Asset, LoadHistoryPeriodRequest
                    po_asset = Asset(po_symbol)
                    request = LoadHistoryPeriodRequest(
                        asset=po_asset,
                        index=None,
                        time=datetime.now(timezone.utc).timestamp(),
                        offset=limit,
                        period=seconds,
                    )
                    await self.client.emit.load_history_period(request)
                    await asyncio.sleep(0.7)
                    candles = await self.client.candles.get_candles(po_asset, timeframe=seconds, count=limit)
                    rows = []
                    for candle in candles:
                        rows.append({
                            "timestamp": pd.Timestamp(candle.timestamp).tz_convert(None) if pd.Timestamp(candle.timestamp).tzinfo else pd.Timestamp(candle.timestamp),
                            "open": float(candle.open),
                            "high": float(candle.high),
                            "low": float(candle.low),
                            "close": float(candle.close),
                            "volume": 0.0,
                        })
                    frame = pd.DataFrame(rows).drop_duplicates("timestamp").sort_values("timestamp").tail(limit)
                    if len(frame) < 30:
                        raise RuntimeError(f"Pocket Option returned only {len(frame)} candles for {po_symbol}/{seconds}s")
                    return frame.reset_index(drop=True)
                except Exception:
                    logger.exception("Pocket Option fetch failed (%s/%s), attempt %s", asset, timeframe, attempt + 1)
                    await self._reset()
                    if attempt == 1:
                        raise
        raise RuntimeError("Pocket Option fetch failed")


_pocket = PocketOptionMarketData()
