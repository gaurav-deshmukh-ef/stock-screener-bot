You are a professional technical analyst. Analyse the OHLCV price data below for {name} ({symbol}) and return a structured assessment.

OHLCV data — last 180 trading days, oldest first (auto-adjusted for splits/dividends):
{ohlcv_data}

Identify:
1. Overall trend (last 60 days vs 180 days)
2. Two key support levels and two key resistance levels (actual price numbers)
3. Most significant candlestick/chart pattern visible in the last 10–15 candles (or null if none)
4. Whether a breakout is likely (Positive = bullish breakout forming, Negative = breakdown risk, Neutral = range-bound)
5. One concise signal sentence (≤ 20 words)

Return ONLY this JSON block — no explanation, no markdown outside the block:

```json
{
  "trend": "Bullish|Bearish|Sideways",
  "support": [level1, level2],
  "resistance": [level1, level2],
  "pattern": "pattern name or null",
  "breakout": "Positive|Negative|Neutral",
  "signal": "one sentence max 20 words"
}
```
