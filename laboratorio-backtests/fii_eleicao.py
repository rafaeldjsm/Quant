"""Eleição de variáveis FII: 12 eleitores votam nas 3 melhores."""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor, ExtraTreesRegressor
from sklearn.linear_model import LassoCV, RidgeCV, ElasticNetCV, LinearRegression
from sklearn.feature_selection import mutual_info_regression, f_regression, RFE
from sklearn.preprocessing import StandardScaler
from sklearn.inspection import permutation_importance
from scipy.stats import spearmanr
df=pd.read_csv('fii_dataset.csv')
feats=['dy_anual','p_vp','log_pl','log_cotistas','taxa_adm','rent_patrimonial']
X=df[feats].fillna(df[feats].median()); y=df.retorno_12m
Xs=StandardScaler().fit_transform(X)
eleitores={}
eleitores['pearson']=[abs(X[f].corr(y)) for f in feats]
eleitores['spearman']=[abs(spearmanr(X[f],y).statistic) for f in feats]
eleitores['f_regression']=list(f_regression(X,y)[0])
eleitores['mutual_info']=list(mutual_info_regression(X,y,random_state=0))
eleitores['lasso']=list(abs(LassoCV(cv=5).fit(Xs,y).coef_))
eleitores['ridge']=list(abs(RidgeCV().fit(Xs,y).coef_))
eleitores['elastic_net']=list(abs(ElasticNetCV(cv=5).fit(Xs,y).coef_))
eleitores['ols']=list(abs(LinearRegression().fit(Xs,y).coef_))
for nome,modelo in [('random_forest',RandomForestRegressor(300,random_state=0)),
                    ('extra_trees',ExtraTreesRegressor(300,random_state=0)),
                    ('gradient_boosting',HistGradientBoostingRegressor(random_state=0))]:
    modelo.fit(X,y)
    eleitores[nome]=list(permutation_importance(modelo,X,y,random_state=0).importances_mean)
rfe=RFE(RandomForestRegressor(200,random_state=0),n_features_to_select=3).fit(X,y)
eleitores['rfe']=[1.0 if s else 0.0 for s in rfe.support_]
votos=pd.Series(0,index=feats,dtype=float)
for nome,scores in eleitores.items():
    ordem=pd.Series(scores,index=feats).sort_values(ascending=False)
    top=ordem.head(3).index
    votos[top]+=1
    print(nome,'->',list(top))
print('\nVOTOS (de 12):')
print((votos.sort_values(ascending=False)).to_string())
votos.to_csv('fii_votos.csv')

# Modelo fundamentalista com eleitas >60%: p_vp, log_pl, dy_anual
from sklearn.ensemble import HistGradientBoostingRegressor as GB
for nome,cols in [('eleitas 3',['p_vp','log_pl','dy_anual']),('todas 6',feats),
                  ('so DY',['dy_anual']),('so P/VP',['p_vp'])]:
    rets=[]
    for ano in range(2022,2026):
        tr=df[df.ano<ano]; te=df[df.ano==ano].copy()
        m=GB(random_state=0).fit(tr[cols].fillna(tr[cols].median()),tr.retorno_12m)
        te['prev']=m.predict(te[cols].fillna(tr[cols].median()))
        rets.append(te.nlargest(10,'prev').retorno_12m.mean())
    print(nome,'retorno medio anual top10',round(100*np.mean(rets),1),'por ano',[round(100*r,1) for r in rets])
