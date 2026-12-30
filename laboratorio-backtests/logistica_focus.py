"""Logística base vs +variáveis Focus (revisão câmbio e Selic)."""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from ml_classifier import build_features, hysteresis_signal
from ema_crossover import portfolio_metrics
prev=pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/gb_dy_liquidez_previsoes.csv')
selecoes={ano:g.nlargest(10,'desconto_dy_div_patrimonio').stock.tolist()
          for ano,g in prev.groupby('ano') if 2020<=ano<=2025}
tickers=sorted({t for v in selecoes.values() for t in v})
bruto=yf.download([f'{t}.SA' for t in tickers],start='2015-01-01',end='2026-04-16',
                  auto_adjust=True,progress=False,threads=True)
bruto.index=bruto.index.tz_localize(None)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
volume=bruto['Volume'].rename(columns=lambda c:c.replace('.SA',''))
macro=pd.read_csv('focus_regime.csv',index_col=0,parse_dates=True)
macro_feats=pd.DataFrame(index=macro.index)
macro_feats['focus_cambio_var3m']=macro['Câmbio'].diff(3)
macro_feats['focus_selic_var3m']=macro['Selic'].diff(3)
# disponível no mês seguinte ao fechamento do mês
macro_feats.index=macro_feats.index+pd.offsets.MonthBegin(1)
dados={}
for t in tickers:
    f=build_features(close[t].dropna(),volume[t])
    f=f.join(macro_feats.reindex(f.index,method='ffill'))
    f['ret_fut5']=close[t].shift(-5)/close[t]-1
    dados[t]=f
base_cols=[c for c in dados[tickers[0]].columns if not c.startswith('focus') and c!='ret_fut5']
for nome,cols in [('base',base_cols),('base+focus',base_cols+list(macro_feats.columns))]:
    prob={t:pd.Series(index=close.index,dtype=float) for t in tickers}
    aucs=[]
    for ano in range(2020,2026):
        treino=pd.concat([dados[t][dados[t].index.year<ano] for t in tickers]).dropna(subset=cols+['ret_fut5'])
        scaler=StandardScaler().fit(treino[cols])
        modelo=LogisticRegression(C=0.1,max_iter=1000).fit(
            scaler.transform(treino[cols]),(treino.ret_fut5>0.002).astype(int))
        teste=pd.concat([dados[t][dados[t].index.year==ano] for t in tickers]).dropna(subset=cols+['ret_fut5'])
        if len(teste)>100:
            aucs.append(roc_auc_score((teste.ret_fut5>0.002).astype(int),
                        modelo.predict_proba(scaler.transform(teste[cols]))[:,1]))
        for t in tickers:
            janela=dados[t][dados[t].index.year==ano]
            ok=janela[cols].notna().all(axis=1)
            if ok.sum():
                prob[t].loc[janela.index[ok]]=modelo.predict_proba(scaler.transform(janela.loc[ok,cols]))[:,1]
    CAIXA=1.10**(1/252)-1; serie=pd.Series(dtype=float)
    for ano,top in selecoes.items():
        janela=close[top].pct_change().loc[f'{ano}-04-15':f'{ano+1}-04-14']
        sinais=pd.DataFrame({t:hysteresis_signal(prob[t].dropna()).shift(1) for t in top}).reindex(janela.index).fillna(0)
        diaria=(janela*sinais*0.1).sum(axis=1)+(1-sinais.sum(axis=1)*0.1)*CAIXA
        serie=pd.concat([serie,diaria])
    m=portfolio_metrics(serie.dropna())
    sem=serie.loc['2021-04-15':].dropna()
    cagr_sem=(1+sem).prod()**(252/len(sem))-1
    print(nome,'AUC medio',round(np.mean(aucs),3),'CAGR',round(m['cagr_%'],1),
          'sem2020',round(100*cagr_sem,1),'DD',round(m['max_drawdown_%'],1))

# Versão por ação, comparável à logística oficial do paper
for nome,cols in [('por acao base',base_cols),('por acao +focus',base_cols+list(macro_feats.columns))]:
    prob={t:pd.Series(index=close.index,dtype=float) for t in tickers}
    for t in tickers:
        for ano in range(2020,2026):
            treino=dados[t][dados[t].index.year<ano].dropna(subset=cols+['ret_fut5'])
            if len(treino)<300: continue
            scaler=StandardScaler().fit(treino[cols])
            modelo=LogisticRegression(C=0.1,max_iter=1000).fit(
                scaler.transform(treino[cols]),(treino.ret_fut5>0.002).astype(int))
            janela=dados[t][dados[t].index.year==ano]
            ok=janela[cols].notna().all(axis=1)
            if ok.sum():
                prob[t].loc[janela.index[ok]]=modelo.predict_proba(scaler.transform(janela.loc[ok,cols]))[:,1]
    CAIXA=1.10**(1/252)-1; serie=pd.Series(dtype=float)
    for ano,top in selecoes.items():
        janela=close[top].pct_change().loc[f'{ano}-04-15':f'{ano+1}-04-14']
        sinais=pd.DataFrame({t:hysteresis_signal(prob[t].dropna()).shift(1) for t in top}).reindex(janela.index).fillna(0)
        diaria=(janela*sinais*0.1).sum(axis=1)+(1-sinais.sum(axis=1)*0.1)*CAIXA
        serie=pd.concat([serie,diaria])
    m=portfolio_metrics(serie.dropna())
    sem=serie.loc['2021-04-15':].dropna()
    print(nome,'CAGR',round(m['cagr_%'],1),'sem2020',round(100*((1+sem).prod()**(252/len(sem))-1),1),'DD',round(m['max_drawdown_%'],1))
