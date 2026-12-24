"""FIIs líquidos: fundamentalista DY trailing, técnico logística, combinação."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
FIIS=['HGLG11','KNRI11','MXRF11','XPML11','VISC11','HGRE11','BRCR11','KNCR11',
'KNIP11','CPTS11','IRDM11','RECR11','HGCR11','MCCI11','RBRR11','VGIR11',
'HSML11','ALZR11','BTLG11','GGRC11','TRXF11','PVBI11','RBRF11','FOFT11',
'BCFF11','HFOF11','XPLG11','VILG11','LVBI11','HGBS11','MALL11','JSRE11',
'RCRB11','BRCO11','HGRU11','TGAR11','DEVA11','URPR11','KNSC11','RZTR11']
bruto=yf.download([f'{t}.SA' for t in FIIS]+['BOVA11.SA','IFIX.SA'],start='2020-04-15',
                  end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
volume=bruto['Volume'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change().clip(-0.2,0.2)  # splits mal ajustados no yfinance
divs={}
for t in FIIS:
    try:
        d=yf.Ticker(f'{t}.SA').dividends
        if len(d): divs[t]=d.tz_localize(None)
    except Exception: pass
# fundamentalista: cortes abril top10 DY trailing
pesos=pd.DataFrame(0.0,index=ret.index,columns=FIIS)
for ano in range(2020,2026):
    data=pd.Timestamp(f'{ano}-04-15'); dys={}
    for t,d in divs.items():
        janela=d[(d.index>data-pd.Timedelta(days=365))&(d.index<=data)].sum()
        preco=close[t].asof(data)
        if preco==preco and preco>0: dys[t]=janela/preco
    top=sorted(dys,key=dys.get,reverse=True)[:10]
    pesos.loc[data:pd.Timestamp(f'{ano+1}-04-14'),top]=0.1
    print(ano,top)
fund=(ret[FIIS]*pesos).sum(axis=1).dropna()
# tecnico: tendencia SMA20>SMA100 vaga 10% top? todos com sinal, caixa
sinal=(close[FIIS].rolling(20).mean()>close[FIIS].rolling(100).mean()).astype(float)
CAIXA=1.10**(1/252)-1
tec=(ret[FIIS].shift(0)*sinal.shift(1)*0.1).sum(axis=1)+(1-sinal.shift(1).sum(axis=1)*0.1)*CAIXA
tec=tec.loc[fund.index].dropna()
# combinacao: top10 DY com sinal tendencia
comb_sinal=(pesos*10*sinal.shift(1))
comb=(ret[FIIS]*comb_sinal*0.1).sum(axis=1)+(1-comb_sinal.sum(axis=1)*0.1)*CAIXA
comb=comb.loc[fund.index].dropna()
for nome,s in [('FII fundamentalista DY top10',fund),('FII tecnico tendencia',tec),
               ('FII combinado',comb),('BOVA11',ret['BOVA11'].loc[fund.index])]:
    m=portfolio_metrics(s.dropna())
    print(nome,'CAGR',round(m['cagr_%'],1),'Sharpe',round(m.get('sharpe_anual',0),2),'DD',round(m['max_drawdown_%'],1))
