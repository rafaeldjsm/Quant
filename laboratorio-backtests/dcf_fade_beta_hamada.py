"""DCF fade 6-15 com WACC só-beta (beta setorial Hamada) — 27/12/2026.

Variante que faltava, pedido de Rafael: fazer o que a literatura
recomenda (Damodaran/Póvoa). Fade anos 6-15, ROIC terminal = WACC,
com WACC só-beta: Ke = 10% + beta setorial Hamada x 5% (beta medido
no próprio universo, ver dcf_wacc_empresa.py: beta de mercado contra
BOVA11 em 504 pregões, desalavancado por Hamada, mediana setorial do
desalavancado, realavancado pela estrutura da empresa), Kd presumido
8% pós-imposto, pesos a mercado. Sem Kd contábil da despesa
financeira, peça suspeita das rodadas anteriores.

Mesma régua 26-27/12: walk-forward cortes abril 2020-2025, top10
equiponderado por desconto equity, exposição total sem caixa, custo
25 bps giro, sem IR, CAGR geométrico, excesso vs BOVA11 e universo,
completo e sem 2020. Comparadores reproduzidos na rodada: fade WACC
atual, fade WACC completo, só-beta sem fade (DCF vigente), GB log(EV).

Pesquisa, sem dinheiro real; não altera paper sem aprovação.
Uso: ~/workspace/.venv-ml/bin/python dcf_fade_beta_hamada.py
"""
from __future__ import annotations
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
AQUI=Path(__file__).parent; NB=Path.home()/"workspace/your_files/notebooks-check"
sys.path.insert(0,str(NB)); sys.path.insert(0,str(AQUI))
import gb_dy_liquidez as abl
from dcf_wacc_empresa import componentes_wacc
from dcf_fade_10anos import dcf_fade, dcf_controle
from eleicao_logev import avaliar, cagr, retorno_carteira
from reexecutar_cadeia_corrigida import carregar_corrigido

def main():
    base=componentes_wacc(abl.preparar(carregar_corrigido()))
    variantes={
      "fade_beta":("wacc_so_beta",lambda e,g,r,w:dcf_fade(e,g,r,w,0.0),"DCF fade 6-15 WACC só-beta Hamada ROICterm=WACC"),
      "fade_atual":("wacc_atual",lambda e,g,r,w:dcf_fade(e,g,r,w,0.0),"DCF fade 6-15 WACC atual ROICterm=WACC"),
      "fade_completo":("wacc_completo",lambda e,g,r,w:dcf_fade(e,g,r,w,0.0),"DCF fade 6-15 WACC completo ROICterm=WACC"),
      "so_beta_sem_fade":("wacc_so_beta",dcf_controle,"DCF só-beta Hamada sem fade (vigente)"),
    }
    for nome,(col,fun,_) in variantes.items():
        pares=[fun(e,g,r,w) for e,g,r,w in zip(base["ebit"],base["cresc_lucro_exp"],base["roc"],base[col])]
        ev=np.array([p[0] for p in pares],float); vp=np.array([p[1] for p in pares],float)
        base[f"desc_{nome}"]=(ev-base["divida_liquida"].to_numpy())/base["valor_mercado"].to_numpy()-1
        base[f"fatia_terminal_{nome}"]=np.where(ev>0,vp/ev,np.nan)
    ret=pd.read_csv(NB/"valor_intrinseco_previsoes_corrigido.csv")[["stock","ano","retorno_12m","retorno_bova11","desconto_gb_dy_divpat"]]
    prev=base[base["ano"].between(2020,2025)].merge(ret,on=["stock","ano"],how="inner").dropna(subset=["retorno_12m","retorno_bova11"])
    prev["desc_ev_gb_evoluido"]=prev["desconto_gb_dy_divpat"]*prev["valor_mercado"]/prev["ev"]
    universo=prev.groupby("ano")["retorno_12m"].mean(); bova=prev.groupby("ano")["retorno_bova11"].first()
    print(f"BOVA11 {100*cagr(bova):.2f}% sem2020 {100*cagr(bova.loc[2021:]):.2f}% | universo {100*cagr(universo):.2f}% sem2020 {100*cagr(universo.loc[2021:]):.2f}% n={prev.groupby('ano').size().to_dict()}")
    # beta stats test period
    for c in ["beta_mercado","beta_desalavancado","beta_u_setor","beta_hamada","ke_beta","wacc_so_beta","wacc_atual"]:
        s=prev[c]; print(c, f"mediana {s.median():.3f} p10 {s.quantile(.1):.3f} p90 {s.quantile(.9):.3f} n {s.notna().sum()}")
    linhas=[]
    for nome,(_,_,rot) in variantes.items():
        linha=avaliar(prev,f"desc_{nome}",rot,universo,bova)
        fatias=[]
        for ano,g in prev.groupby("ano"):
            fatias.extend(g.dropna(subset=[f"desc_{nome}"]).nlargest(10,f"desc_{nome}")[f"fatia_terminal_{nome}"].dropna())
        linha["fatia_terminal_mediana_universo_%"]=100*prev[f"fatia_terminal_{nome}"].median()
        linha["fatia_terminal_mediana_top10_%"]=100*float(np.median(fatias))
        rc,cart=retorno_carteira(prev,f"desc_{nome}"); giros=[]; ant=set()
        for ano in sorted(cart):
            atual=set(cart[ano]); giros.append(len(atual^ant)/10 if ant else 1.0); ant=atual
        linha["giro_medio_anual"]=float(np.mean(giros[1:]))
        linha["sharpe_caixa10_anual"]=float((rc.mean()-0.10)/rc.std(ddof=1))
        linhas.append(linha)
    gb=avaliar(prev,"desc_ev_gb_evoluido","GB evoluído vigente log(EV)",universo,bova)
    gb["fatia_terminal_mediana_universo_%"]=np.nan; gb["fatia_terminal_mediana_top10_%"]=np.nan
    rc,cart=retorno_carteira(prev,"desc_ev_gb_evoluido"); giros=[]; ant=set()
    for ano in sorted(cart):
        atual=set(cart[ano]); giros.append(len(atual^ant)/10 if ant else 1.0); ant=atual
    gb["giro_medio_anual"]=float(np.mean(giros[1:])); gb["sharpe_caixa10_anual"]=float((rc.mean()-0.10)/rc.std(ddof=1))
    linhas.append(gb)
    res=pd.DataFrame(linhas); res.to_csv(AQUI/"dcf_fade_beta_hamada.csv",index=False)
    cols=["stock","ano","setor","valor_mercado","ev","roc","cresc_lucro_exp","beta_mercado","beta_desalavancado","beta_u_setor","beta_hamada","ke_beta","wacc_so_beta","wacc_atual","wacc_completo"]+[f"desc_{n}" for n in variantes]+[f"fatia_terminal_{n}" for n in variantes]+["desc_ev_gb_evoluido","retorno_12m"]
    prev[cols].to_csv(AQUI/"dcf_fade_beta_hamada_previsoes.csv",index=False)
    fig,ax=plt.subplots(figsize=(10,5.5))
    series={}
    for nome,rot in [("fade_beta","Fade só-beta Hamada"),("fade_atual","Fade WACC atual"),("fade_completo","Fade WACC completo"),("so_beta_sem_fade","Só-beta sem fade")]:
        series[rot]=retorno_carteira(prev,f"desc_{nome}")[0]
    series["GB vigente"]=retorno_carteira(prev,"desc_ev_gb_evoluido")[0]; series["BOVA11"]=bova; series["Universo"]=universo
    for rot,r in series.items():
        curva=pd.concat([pd.Series({2019:100.0}),100*(1+r).cumprod()])
        ax.plot(curva.index,curva.values,"--" if rot in("BOVA11","Universo") else "-",marker="o",ms=3,label=f"{rot} (CAGR {100*cagr(r):.1f}%)")
    ax.set_yscale("log"); ax.set_title("Fade 6-15 só-beta Hamada vs comparadores, top10 abr/2020-2025, base 100 (log)\nExposição total, sem caixa; custo 25 bps sobre o giro")
    ax.set_ylabel("Capital (base 100)"); ax.grid(True,which="both",alpha=.3); ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(AQUI/"dcf_fade_beta_hamada.png",dpi=150)
    print(res.drop(columns=["retornos_anuais_%","top10_por_ano"]).round(2).to_string(index=False))
    for l in linhas: print(f"\n{l['modelo']}\n retornos {l['retornos_anuais_%']}\n top10 {l['top10_por_ano']}")
if __name__=="__main__": main()
