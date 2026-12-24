"""Variáveis Focus (BCB Olinda) como regime: expectativa Selic/IPCA vs retorno."""
import requests, numpy as np, pandas as pd, yfinance as yf
base="https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
series={}
for indicador in ['Selic','IPCA','PIB Total','Câmbio']:
    from urllib.parse import quote
    filtro=quote(f"Indicador eq '{indicador}' and Data ge '2015-01-01'")
    r=requests.get(f"{base}?$top=10000&$format=json&$filter={filtro}",timeout=60).json()['value']
    df=pd.DataFrame(r)
    df['Data']=pd.to_datetime(df['Data'])
    # expectativa para o ano corrente, última de cada mês
    df=df[df.DataReferencia.astype(int)==df.Data.dt.year]
    mensal=df.sort_values('Data').groupby(df.Data.dt.to_period('M')).Mediana.last()
    series[indicador]=mensal
    print(indicador,len(mensal))
macro=pd.DataFrame(series)
macro.index=macro.index.to_timestamp()
bova=yf.download('BOVA11.SA',start='2015-01-01',end='2026-04-16',auto_adjust=True,progress=False)['Close']
if isinstance(bova,pd.DataFrame): bova=bova.iloc[:,0]
bova.index=bova.index.tz_localize(None)
ret_mensal=bova.resample('ME').last().pct_change()
macro.index=macro.index+pd.offsets.MonthEnd(0)
dados=macro.join(ret_mensal.rename('ret_bova'),how='inner')
dados['ret_futuro_3m']=dados.ret_bova.shift(-3)
for col in macro.columns:
    dados[f'd_{col}']=dados[col].diff(3)
    print(col,'nivel corr ret3m',round(dados[col].corr(dados.ret_futuro_3m),3),
          'variacao3m corr',round(dados[f'd_{col}'].corr(dados.ret_futuro_3m),3))
dados.to_csv('focus_regime.csv')
