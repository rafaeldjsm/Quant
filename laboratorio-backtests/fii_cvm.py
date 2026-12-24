"""Cruza CVM FII (ISIN -> ticker) com preços; feature selection retorno 12m."""
import glob
import numpy as np, pandas as pd, yfinance as yf
geral=pd.concat([pd.read_csv(f,sep=';',encoding='latin1',low_memory=False)
                 for f in sorted(glob.glob('/tmp/inf_mensal_fii_geral_*.csv'))])
comp=pd.concat([pd.read_csv(f,sep=';',encoding='latin1',low_memory=False)
                for f in sorted(glob.glob('/tmp/inf_mensal_fii_complemento_*.csv'))])
mapa=(geral.dropna(subset=['Codigo_ISIN']).drop_duplicates('CNPJ_Fundo_Classe')
      .assign(ticker=lambda d:d.Codigo_ISIN.str[2:6]+'11')
      .set_index('CNPJ_Fundo_Classe').ticker.to_dict())
comp['ticker']=comp.CNPJ_Fundo_Classe.map(mapa)
comp['data']=pd.to_datetime(comp.Data_Referencia)
print('fundos mapeados:',comp.ticker.nunique())
# cortes abril: usa março, DY anualizado, P/VP com preço abril
linhas=[]
tickers=sorted(comp.ticker.dropna().unique())
bruto=yf.download([f'{t}.SA' for t in tickers],start='2021-01-01',end='2026-04-16',
                  auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
volume=bruto['Volume'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change().clip(-0.2,0.2)
for ano in range(2021,2026):
    ref=pd.Timestamp(f'{ano}-03-01'); corte=pd.Timestamp(f'{ano}-04-15')
    sub=comp[comp.data==ref].drop_duplicates('ticker')
    for _,r in sub.iterrows():
        t=r.ticker
        if t not in close: continue
        preco=close[t].asof(corte)
        vol=volume[t].loc[corte-pd.Timedelta(days=90):corte].mean()
        if not (preco==preco and preco>0 and vol>50000): continue
        futuro=ret[t].loc[corte:pd.Timestamp(f'{ano+1}-04-15')]
        if len(futuro)<200: continue
        linhas.append(dict(ano=ano,ticker=t,dy_anual=r.Percentual_Dividend_Yield_Mes*12,
            p_vp=preco/r.Valor_Patrimonial_Cotas if r.Valor_Patrimonial_Cotas else np.nan,
            log_pl=np.log(r.Patrimonio_Liquido) if r.Patrimonio_Liquido>0 else np.nan,
            log_cotistas=np.log1p(r.Total_Numero_Cotistas),
            taxa_adm=r.Percentual_Despesas_Taxa_Administracao,
            rent_patrimonial=r.Percentual_Rentabilidade_Patrimonial_Mes*12,
            retorno_12m=(1+futuro).prod()-1))
df=pd.DataFrame(linhas).replace([np.inf,-np.inf],np.nan)
print(df.shape); print(df.groupby('ano').size())
df.to_csv('fii_dataset.csv',index=False)
# feature selection: correlação e GB importância walk-forward simples
feats=['dy_anual','p_vp','log_pl','log_cotistas','taxa_adm','rent_patrimonial']
for f in feats:
    print(f,'corr retorno',round(df[f].corr(df.retorno_12m),3))
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
treino=df[df.ano<=2023]; teste=df[df.ano>=2024]
modelo=HistGradientBoostingRegressor(random_state=0).fit(treino[feats],treino.retorno_12m)
imp=permutation_importance(modelo,teste[feats],teste.retorno_12m,random_state=0)
for f,i in sorted(zip(feats,imp.importances_mean),key=lambda x:-x[1]):
    print('importancia',f,round(i,4))
# carteira top10 previsto vs DY
from ema_crossover import portfolio_metrics
df['previsto']=np.nan
for ano in range(2022,2026):
    tr=df[df.ano<ano]; te=df[df.ano==ano]
    m=HistGradientBoostingRegressor(random_state=0).fit(tr[feats],tr.retorno_12m)
    df.loc[te.index,'previsto']=m.predict(te[feats])
for nome,col in [('GB previsto','previsto'),('DY puro','dy_anual')]:
    rets=[]
    for ano,g in df.dropna(subset=[col]).groupby('ano'):
        rets.append(g.nlargest(10,col).retorno_12m.mean())
    print(nome,'retorno medio anual top10',round(100*np.mean(rets),1),'anos',len(rets))
