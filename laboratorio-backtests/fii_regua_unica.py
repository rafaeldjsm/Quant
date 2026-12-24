"""Régua única CAGR diário 2021-2026: fundamentalistas puros e combinados."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
df=pd.read_csv('fii_dataset.csv')
criterios={'menor P/VP':('p_vp',True),'maior DY':('dy_anual',False),
           'eleitas GB':(None,None)}
selecoes={}
for nome,(col,asc) in criterios.items():
    selecoes[nome]={}
    for ano,g in df.groupby('ano'):
        if ano<2021: continue
        if col: top=g.sort_values(col,ascending=asc).head(10).ticker.tolist()
        else:
            from sklearn.ensemble import HistGradientBoostingRegressor as GB
            cols=['p_vp','log_pl','dy_anual']; tr=df[df.ano<ano]
            if len(tr)<20: top=g.nsmallest(10,'p_vp').ticker.tolist()
            else:
                m=GB(random_state=0).fit(tr[cols].fillna(tr[cols].median()),tr.retorno_12m)
                g=g.assign(prev=m.predict(g[cols].fillna(tr[cols].median())))
                top=g.nlargest(10,'prev').ticker.tolist()
        selecoes[nome][ano]=top
tickers=sorted({t for s in selecoes.values() for v in s.values() for t in v})
bruto=yf.download([f'{t}.SA' for t in tickers]+['BOVA11.SA'],start='2020-10-01',
                  end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change().clip(-0.2,0.2)
sinal=(close[tickers].rolling(20).mean()>close[tickers].rolling(100).mean()).astype(float)
CAIXA=1.10**(1/252)-1
for nome,sel in selecoes.items():
    for rot,usar in [('puro',False),('+ tendencia',True)]:
        serie=pd.Series(dtype=float)
        for ano,top in sel.items():
            janela=ret.loc[f'{ano}-04-15':f'{ano+1}-04-14',top]
            if usar:
                s=sinal.shift(1).loc[janela.index,top]
                diaria=(janela*s*0.1).sum(axis=1)+(1-s.sum(axis=1)*0.1)*CAIXA
            else: diaria=janela.mean(axis=1)
            serie=pd.concat([serie,diaria])
        m=portfolio_metrics(serie.dropna())
        print(nome,rot,'CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1))
bova=ret['BOVA11'].loc['2021-04-15':'2026-04-14']
m=portfolio_metrics(bova); print('BOVA11 CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1))
