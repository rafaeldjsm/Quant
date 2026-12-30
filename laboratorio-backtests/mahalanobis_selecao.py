"""Seleção top10 com penalidade de redundância (Mahalanobis) vs top10 puro."""
import numpy as np, pandas as pd, yfinance as yf
from scipy.spatial.distance import mahalanobis
prev=pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/gb_dy_liquidez_previsoes.csv')
feats=['roe','div_liq_ebit','log_receita','log_liquidez','mrg_ebit','cresc_receita','dy','div_bruta_patrimonio','earnings_yield']
def selecionar(df,lam):
    X=df[feats].replace([np.inf,-np.inf],np.nan)
    X=X.clip(X.quantile(.01),X.quantile(.99),axis=1).fillna(X.mean())
    cov=np.cov(X.T); cov=cov+np.eye(len(feats))*np.trace(cov)/len(feats)*0.1
    inv=np.linalg.inv(cov)
    cand=df.sort_values('desconto_dy_div_patrimonio',ascending=False).head(30)
    # refaz greedy propriamente por score iterativo
    escolhidos=[]; restantes=cand.copy()
    while len(escolhidos)<10 and len(restantes):
        melhor=None
        for _,row in restantes.iterrows():
            if escolhidos:
                dists=[mahalanobis(X.loc[row.name],X.loc[df[df.stock==e].index[0]],inv) for e in escolhidos]
                pen=lam*max(0,2.3-np.mean(dists))
            else: pen=0
            score=row.desconto_dy_div_patrimonio-pen
            if melhor is None or score>melhor[1]: melhor=(row.stock,score)
        escolhidos.append(melhor[0])
        restantes=restantes[restantes.stock!=melhor[0]]
    return escolhidos
selecoes={}
for lam in [0,0.2,0.5,1.0]:
    selecoes[lam]={ano:selecionar(g,lam) for ano,g in prev.groupby('ano') if 2020<=ano<=2025}
tickers=sorted({t for v in selecoes.values() for s in v.values() for t in s})
bruto=yf.download([f'{t}.SA' for t in tickers],start='2020-04-01',end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA','')); close.index=close.index.tz_localize(None)
for lam,sels in selecoes.items():
    serie=pd.Series(dtype=float)
    for ano,top in sels.items():
        janela=close[top].pct_change().loc[f'{ano}-04-15':f'{ano+1}-04-14']
        serie=pd.concat([serie,janela.mean(axis=1)])
    serie=serie.dropna()
    cagr=(1+serie).prod()**(252/len(serie))-1
    sem=serie.loc['2021-04-15':]
    cagr_sem=(1+sem).prod()**(252/len(sem))-1
    dd=((1+serie).cumprod()/(1+serie).cumprod().cummax()-1).min()
    print('lambda',lam,'CAGR',round(100*cagr,1),'sem2020',round(100*cagr_sem,1),'DD',round(100*dd,1))
    print(' 2025:',sels[2025])
