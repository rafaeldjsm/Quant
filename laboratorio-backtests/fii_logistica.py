"""Logística de entrada em FII top10 P/VP, mesma receita das ações."""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from ema_crossover import portfolio_metrics
df=pd.read_csv('fii_dataset.csv')
selecoes={ano:g.nsmallest(10,'p_vp').ticker.tolist() for ano,g in df.groupby('ano') if ano>=2021}
tickers=sorted({t for v in selecoes.values() for t in v})
bruto=yf.download([f'{t}.SA' for t in tickers],start='2019-01-01',end='2026-04-16',
                  auto_adjust=True,progress=False,threads=True)
bruto.index=bruto.index.tz_localize(None)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
volume=bruto['Volume'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change().clip(-0.2,0.2)
def features(t):
    p=close[t]; r=ret[t]
    f=pd.DataFrame(index=p.index)
    f['ret5']=p.pct_change(5); f['ret21']=p.pct_change(21)
    f['dist_sma20']=p/p.rolling(20).mean()-1
    f['dist_sma100']=p/p.rolling(100).mean()-1
    f['vol21']=r.rolling(21).std()
    delta=p.diff(); ganho=delta.clip(lower=0).rolling(14).mean()
    perda=(-delta.clip(upper=0)).rolling(14).mean()
    f['rsi']=100-100/(1+ganho/perda)
    f['vol_rel']=volume[t]/volume[t].rolling(60).mean()
    f['ret_fut5']=p.shift(-5)/p-1
    return f
dados={t:features(t) for t in tickers}
cols=['ret5','ret21','dist_sma20','dist_sma100','vol21','rsi']
# walk-forward anual: treina ate ano-1, preve ano
prob=pd.DataFrame(index=close.index,columns=tickers,dtype=float)
for ano in range(2022,2026):
    treino=pd.concat([dados[t][dados[t].index.year<ano] for t in tickers]).dropna(subset=cols+['ret_fut5'])
    print('debug',ano,treino.shape, dados[tickers[0]].shape, dados[tickers[0]].notna().sum().to_dict())
    scaler=StandardScaler().fit(treino[cols])
    modelo=LogisticRegression(C=0.1,max_iter=1000).fit(
        scaler.transform(treino[cols]),(treino.ret_fut5>0.002).astype(int))
    for t in tickers:
        janela=dados[t][dados[t].index.year==ano]
        ok=janela[cols].notna().all(axis=1)
        if ok.sum()==0: continue
        prob.loc[janela.index[ok],t]=modelo.predict_proba(scaler.transform(janela.loc[ok,cols]))[:,1]
CAIXA=1.10**(1/252)-1
for nome,limiar in [('logistica 0.55/0.45',(0.55,0.45)),('logistica 0.50',(0.50,0.50))]:
    serie=pd.Series(dtype=float)
    estado={t:0 for t in tickers}
    for ano,top in selecoes.items():
        if ano<2022: continue
        janela=ret.loc[f'{ano}-04-15':f'{ano+1}-04-14',top]
        diaria=[]
        for data in janela.index:
            total=0; dentro=0
            for t in top:
                p=prob.shift(1).at[data,t] if data in prob.index else np.nan
                if p==p:
                    if estado[t]==0 and p>=limiar[0]: estado[t]=1
                    elif estado[t]==1 and p<limiar[1]: estado[t]=0
                if estado[t]: total+=janela.at[data,t]*0.1; dentro+=1
            diaria.append(total+(1-dentro*0.1)*CAIXA)
        serie=pd.concat([serie,pd.Series(diaria,index=janela.index)])
    m=portfolio_metrics(serie.dropna())
    print(nome,'CAGR',round(m['cagr_%'],1),'DD',round(m['max_drawdown_%'],1))
