"""Top10 menor P/VP anual + filtro tecnico tendencia diaria."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
df=pd.read_csv('fii_dataset.csv')
selecoes={ano:g.nsmallest(10,'p_vp').ticker.tolist() for ano,g in df.groupby('ano') if ano>=2021}
tickers=sorted({t for v in selecoes.values() for t in v})
bruto=yf.download([f'{t}.SA' for t in tickers]+['BOVA11.SA'],start='2020-10-01',
                  end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change().clip(-0.2,0.2)
sinal=(close[tickers].rolling(20).mean()>close[tickers].rolling(100).mean()).astype(float)
CAIXA=1.10**(1/252)-1
for nome,usar_sinal in [('P/VP puro',False),('P/VP + tendencia',True)]:
    serie=pd.Series(dtype=float)
    for ano,top in selecoes.items():
        janela=ret.loc[f'{ano}-04-15':f'{ano+1}-04-14',top]
        if usar_sinal:
            s=sinal.shift(1).loc[janela.index,top]
            diaria=(janela*s*0.1).sum(axis=1)+(1-s.sum(axis=1)*0.1)*CAIXA
        else:
            diaria=janela.mean(axis=1)
        serie=pd.concat([serie,diaria])
    m=portfolio_metrics(serie.dropna())
    print(nome,'CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1),
          'exposicao',round(100*sinal.mean().mean()) if usar_sinal else 100)
    print(' por ano',[round(100*((1+serie.loc[f"{a}-04-15":f"{a+1}-04-14"]).prod()-1),1) for a in selecoes])
bova=ret['BOVA11'].loc['2021-04-15':'2026-04-14']
m=portfolio_metrics(bova); print('BOVA11 CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1))
