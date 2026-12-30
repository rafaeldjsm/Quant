"""Distância de Mahalanobis entre as 10 do paper, covariância do universo 2026."""
import numpy as np, pandas as pd
from scipy.spatial.distance import mahalanobis
df=pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026_novo_modelo.csv')
top=['ALLD3','RAIZ55','LJQQ3','HAPV3','JALL3','POSI3','JSLG3','RIAA3','BRAV3','BRST3']
feats=['roe','div_liq_ebit','log_receita','log_liquidez','mrg_ebit','cresc_receita','dy','div_bruta_patrimonio','earnings_yield']
X=df[feats].replace([np.inf,-np.inf],np.nan)
X=X.clip(X.quantile(.01),X.quantile(.99),axis=1)
media=X.mean(); X=X.fillna(media)
cov=np.cov(X.T)
cov_reg=cov+np.eye(len(feats))*np.trace(cov)/len(feats)*0.1
inv=np.linalg.inv(cov_reg)
sel=df.set_index('stock').loc[top]
Xs=sel[feats].replace([np.inf,-np.inf],np.nan).fillna(media)
D=pd.DataFrame(index=top,columns=top,dtype=float)
for a in top:
    for b in top:
        D.loc[a,b]=mahalanobis(Xs.loc[a],Xs.loc[b],inv)
D.round(2).to_csv('mahalanobis_top10.csv')
pares=[]
for i,a in enumerate(top):
    for b in top[i+1:]: pares.append((D.loc[a,b],a,b))
print('pares mais proximos'); [print(f'{a}-{b} {d:.2f}') for d,a,b in sorted(pares)[:10]]
print('pares mais distantes'); [print(f'{a}-{b} {d:.2f}') for d,a,b in sorted(pares)[-5:]]
print('distancia media por empresa')
print(D.mean(axis=1).sort_values().round(2).to_string())
# referência: distância típica entre duas empresas quaisquer do universo
rng=np.random.default_rng(42); amostra=X.sample(70,random_state=42).to_numpy()
dists=[mahalanobis(amostra[i],amostra[j],inv) for i in range(70) for j in range(i+1,70)]
print('universo mediana',round(float(np.median(dists)),2),'p10',round(float(np.quantile(dists,.1)),2))
print(sel[['setor']].to_string())
