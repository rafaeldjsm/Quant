"""Buy-and-hold top10 DCF fim de 2020 — pedido de Rafael 26/12/2026.

Modelo 'mais tecnicamente adequado': WACC especifico (beta Hamada +
Kd despesa financeira + aliquota efetiva), ROC convergindo p/ WACC
em 10 anos, crescimento regressao exponencial fade p/ 4%
(desc_dcf_completo_conv10). Sensibilidade: conv10 WACC atual.
Selecao: descontos do corte ano=2020 (DFP 2019, disponivel em 2020,
sem lookahead); compra no fechamento de 30/12/2020, equiponderado,
sem rebalancear, precos ajustados yfinance (proventos reinvestidos
implicitamente), custo inicial 25 bps. Benchmarks: BOVA11 e
universo do corte 2020 equiponderado buy-and-hold (vies de
sobrevivencia declarado). Um unico ponto de entrada: sem
significancia estatistica.
"""
import numpy as np, pandas as pd, yfinance as yf
from pathlib import Path
AQUI=Path(__file__).parent
prev=pd.read_csv(AQUI/'dcf_roc_convergencia_previsoes.csv')
corte=prev[prev.ano==2020].copy()
print('universo corte 2020:',len(corte))
sel={}
for nome,col in [('completo_conv10','desc_dcf_completo_conv10'),
                 ('atual_conv10','desc_dcf_atual_conv10')]:
    top=corte.nlargest(10,col)[['stock',col]]
    sel[nome]=top; print(nome); print(top.to_string(index=False))
tickers=sorted(set(corte.stock)|{'BOVA11'})
px=yf.download([t+'.SA' for t in tickers],start='2020-12-28',auto_adjust=True,progress=False)['Close']
px.columns=[c.replace('.SA','') for c in px.columns]
px=px.dropna(how='all')
ini=px.index[px.index<='2020-12-31'][-1]; fim=px.index[-1]
print('compra',ini.date(),'fim',fim.date())
base=px.loc[ini]; serie=px.loc[ini:]/base
anos=(fim-ini).days/365.25
def stats(s,nome):
    s=s.dropna(); tot=s.iloc[-1]*(1-0.0025)-1
    cagr=(1+tot)**(1/anos)-1
    dd=(s/s.cummax()-1).min()
    return {'carteira':nome,'retorno_total_%':100*tot,'cagr_%':100*cagr,'drawdown_%':100*dd}
linhas=[]; comp=[]
for nome,top in sel.items():
    cols=[t for t in top.stock if t in serie and np.isfinite(base[t])]
    port=serie[cols].mean(axis=1)
    linhas.append(stats(port,nome))
    for _,r in top.iterrows():
        t=r.stock
        comp.append({'carteira':nome,'stock':t,'desconto_%':100*r.iloc[1],'retorno_%':100*(serie[t].iloc[-1]-1) if t in serie else np.nan})
uni=[t for t in corte.stock if t in serie and np.isfinite(base[t])]
linhas.append(stats(serie[uni].mean(axis=1),f'universo2020_n{len(uni)}'))
linhas.append(stats(serie['BOVA11'],'BOVA11'))
res=pd.DataFrame(linhas); comp=pd.DataFrame(comp)
print(res.to_string(index=False)); print(comp.to_string(index=False))
res.to_csv(AQUI/'dcf_buyhold_2020.csv',index=False)
comp.to_csv(AQUI/'dcf_buyhold_2020_composicao.csv',index=False)
