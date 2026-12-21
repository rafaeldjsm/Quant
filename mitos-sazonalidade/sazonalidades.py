"""Estratégias sazonais conhecidas no BOVA11."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
d=yf.download('BOVA11.SA',start='2009-01-01',end='2026-04-16',auto_adjust=True,progress=False)['Close']
ret=d.pct_change().dropna()
if isinstance(ret,pd.DataFrame): ret=ret.iloc[:,0]
CAIXA=1.10**(1/252)-1
def testa(nome,dentro):
 dentro=pd.Series(dentro,index=ret.index)
 serie=pd.Series(np.where(dentro,ret,CAIXA),index=ret.index)
 m=portfolio_metrics(serie)
 print(f"{nome}: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} DD {m['max_drawdown_%']:.1f}% exposicao {dentro.mean():.0%}")
mes=ret.index.month
testa('buy and hold',np.ones(len(ret),bool))
testa('sell in May (nov-abr)',mes.isin([11,12,1,2,3,4]))
testa('efeito janeiro',mes==1)
testa('Santa rally dez',mes==12)
testa('turn of month ult3+prim3',ret.index.day.isin([1,2,3,28,29,30,31]))
testa('segundas fora',ret.index.dayofweek!=0)
testa('so segundas',ret.index.dayofweek==0)
testa('efeito outubro fora',mes!=10)
# retorno medio por mes
print(ret.groupby(mes).apply(lambda s:(1+s).prod()**(21/len(s))-1).mul(100).round(2).to_dict())
