"""Métodos técnicos em dólar, ouro, petróleo, bitcoin e S&P 500."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
ativos = {'USD/BRL':'BRL=X','Ouro':'GC=F','Petroleo WTI':'CL=F',
          'Bitcoin':'BTC-USD','S&P 500':'^GSPC','BOVA11':'BOVA11.SA'}
CAIXA = 1.10 ** (1/252) - 1
for nome, ticker in ativos.items():
    bruto = yf.download(ticker, start='2015-01-01', end='2026-04-16',
                        auto_adjust=True, progress=False)
    c = bruto['Close'].iloc[:, 0].dropna() if isinstance(bruto['Close'], pd.DataFrame) else bruto['Close'].dropna()
    c = c.loc['2019-01-01':]
    bh = portfolio_metrics(c.pct_change().dropna())
    sinais = {
        'EMA 9/21': (c.ewm(span=9, adjust=False).mean() > c.ewm(span=21, adjust=False).mean()).astype(float),
        'Tendencia 20/100': (c.rolling(20).mean() > c.rolling(100).mean()).astype(float),
        'Reversao z20': (((c-c.rolling(20).mean())/c.rolling(20).std()) < -1).astype(float)}
    print(f"\n{nome}: B&H CAGR {bh['cagr_%']:.1f}% DD {bh['max_drawdown_%']:.0f}%")
    for metodo, sinal in sinais.items():
        pos = sinal.shift(1).fillna(0)
        serie = pos*c.pct_change() + (1-pos)*CAIXA - pos.diff().abs().fillna(0)*0.001
        m = portfolio_metrics(serie.dropna())
        print(f"  {metodo}: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
              f"DD {m['max_drawdown_%']:.0f}% exposicao {pos.mean():.0%}")
