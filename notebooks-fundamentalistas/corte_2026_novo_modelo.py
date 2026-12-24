"""Top10 corte 2026 pelo GB+DY+divida/patrimonio (modelo evoluido)."""
import numpy as np, pandas as pd
import valor_intrinseco_backtest as valor
import gb_dy_liquidez as abl
painel=abl.preparar(valor.adicionar_retornos(valor.carregar_painel()))
treino=painel[painel.ano<2026]
teste=pd.read_csv('corte_2026_previsao.csv')
teste=abl.preparar(teste)
feats=valor.FEATURES_EV+['dy','div_bruta_patrimonio']
Xtr,Xte=valor.preparar_X(treino,teste,feats)
log_ev=valor.ajustar_prever('gradient_boosting',Xtr,treino['log_ev'],Xte)
equity=np.exp(log_ev)-teste['divida_liquida'].to_numpy()
teste['desconto_novo']=equity/teste['valor_mercado'].to_numpy()-1
top=teste.nlargest(15,'desconto_novo')
print(top[['stock','desconto','desconto_novo','dy','div_bruta_patrimonio']].round(3).to_string(index=False))
teste.to_csv('corte_2026_novo_modelo.csv',index=False)
