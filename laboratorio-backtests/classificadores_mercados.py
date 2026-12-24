"""Logística, RF e GB como filtro em dólar, ouro, petróleo, BTC, S&P."""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ema_crossover import portfolio_metrics
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {
    'logistica_C0.1': make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)),
    'random_forest': RandomForestClassifier(n_estimators=200, max_depth=4, random_state=42, n_jobs=-1),
    'grad_boosting': HistGradientBoostingClassifier(max_depth=2, learning_rate=0.05, max_iter=200, random_state=42)}
ativos = {'USD/BRL':'BRL=X','Ouro':'GC=F','Petroleo':'CL=F','Bitcoin':'BTC-USD','S&P 500':'^GSPC','BOVA11':'BOVA11.SA'}
CAIXA = 1.10 ** (1/252) - 1
for nome, ticker in ativos.items():
    bruto = yf.download(ticker, start='2012-01-01', end='2026-04-16', auto_adjust=True, progress=False)
    close = bruto['Close'].iloc[:,0] if isinstance(bruto['Close'], pd.DataFrame) else bruto['Close']
    vol = bruto['Volume'].iloc[:,0] if isinstance(bruto['Volume'], pd.DataFrame) else bruto['Volume']
    close, vol = close.dropna(), vol.reindex(close.index).fillna(1).replace(0,1)
    wf = walk_forward_ml(close, vol)
    print(f"\n{nome}")
    for modelo, prob in wf['probs'].items():
        prob = prob.loc['2019-01-01':].dropna()
        pos = hysteresis_signal(prob).shift(1).fillna(0)
        c = close.loc[pos.index]
        serie = pos*c.pct_change() + (1-pos)*CAIXA - pos.diff().abs().fillna(0)*0.001
        m = portfolio_metrics(serie.dropna())
        print(f"  {modelo}: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
              f"DD {m['max_drawdown_%']:.0f}% exposicao {pos.mean():.0%}")
