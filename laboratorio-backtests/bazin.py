"""Método Bazin: DY trailing 12m >=6%, top10 por DY, cortes abril, equiponderado."""
import numpy as np, pandas as pd, yfinance as yf
prev=pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
stocks=sorted(prev.stock.unique())
divs={}
for t in stocks:
    try:
        d=yf.Ticker(f'{t}.SA').dividends
        if len(d): divs[t]=d.tz_localize(None)
    except Exception: pass
print('com dividendos:',len(divs))
bruto=yf.download([f'{t}.SA' for t in stocks]+['BOVA11.SA'],start='2020-04-15',
                  end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change()
from ema_crossover import portfolio_metrics
for corte in [0.06,0.0]:
    pesos=pd.DataFrame(0.0,index=ret.index,columns=stocks)
    for ano in range(2020,2026):
        data=pd.Timestamp(f'{ano}-04-15')
        dys={}
        for t,d in divs.items():
            janela=d[(d.index>data-pd.Timedelta(days=365))&(d.index<=data)].sum()
            preco=close[t].asof(data)
            if preco and preco==preco: dys[t]=janela/preco
        elegiveis={t:v for t,v in dys.items() if v>=corte}
        top=sorted(elegiveis,key=elegiveis.get,reverse=True)[:10]
        fim=pd.Timestamp(f'{ano+1}-04-15')
        pesos.loc[data:fim,top]=1/len(top) if top else 0
        print('corte',corte,ano,'elegiveis',len(elegiveis),'top',top[:5])
    serie=(ret[stocks]*pesos).sum(axis=1).dropna()
    for nome,s in [('Bazin',serie),('BOVA11',ret['BOVA11'].loc[serie.index])]:
        m=portfolio_metrics(s); print(corte,nome,'CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1))
