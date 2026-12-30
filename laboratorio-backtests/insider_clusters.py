"""Insider clusters CVM VLMO: compras de administradores por mês-empresa.
Data pública assumida: dia 10 do mês seguinte ao mês de referência.
Cluster: 2+ tipos de cargo comprando no mesmo mês."""
import glob, subprocess
import numpy as np, pandas as pd, yfinance as yf
for a in range(2021, 2027):
    subprocess.run(['unzip','-o','-q',f'/tmp/vlmo_{a}.zip',f'vlmo_cia_aberta_con_{a}.csv'],cwd='/tmp')
partes=[]
for f in sorted(glob.glob('/tmp/vlmo_cia_aberta_con_*.csv')):
    df=pd.read_csv(f,sep=';',encoding='latin1',low_memory=False)
    partes.append(df)
vlmo=pd.concat(partes)
prev=pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
# mapa CNPJ -> stock
mapa=prev.drop_duplicates('CNPJ_CIA').set_index('CNPJ_CIA').stock.to_dict()
vlmo['stock']=vlmo.CNPJ_Companhia.map(mapa)
compras=vlmo[vlmo.stock.notna() & vlmo.Tipo_Movimentacao.str.contains('Compra',na=False)].copy()
print('compras universo:',len(compras))
compras['mes']=pd.to_datetime(compras.Data_Referencia).dt.to_period('M')
grupo=compras.groupby(['stock','mes']).agg(cargos=('Tipo_Cargo','nunique'),
        volume=('Volume','sum')).reset_index()
grupo['data_publica']=(grupo.mes.dt.to_timestamp()+pd.offsets.MonthBegin(1)+pd.Timedelta(days=9))
universo=sorted(grupo.stock.unique())
bruto=yf.download([f'{t}.SA' for t in universo]+['BOVA11.SA'],start='2021-01-01',
                  end='2026-04-16',auto_adjust=True,progress=False,threads=True)
close=bruto['Close'].rename(columns=lambda c:c.replace('.SA',''))
ret=close.pct_change(); excesso=ret.sub(ret['BOVA11'],axis=0)
for nome,sub in [('compra isolada 1 cargo',grupo[grupo.cargos==1]),
                 ('cluster 2+ cargos',grupo[grupo.cargos>=2])]:
    for horizonte in [21,63,126]:
        vals=[]
        for _,ev in sub.iterrows():
            serie=excesso[ev.stock].dropna()
            pos=serie.index[serie.index>=ev.data_publica]
            if len(pos)==0: continue
            i=serie.index.get_loc(pos[0])
            if i+horizonte>=len(serie): continue
            vals.append(serie.iloc[i:i+horizonte].sum())
        arr=np.array(vals)
        print(nome,horizonte,'pregoes: excesso medio',round(100*arr.mean(),2),
              'mediana',round(100*np.median(arr),2),'positivos',round(100*(arr>0).mean()),'n',len(arr))

# Passo natural: cluster dentro do top 10 anual do GB
top10 = {a: set(g.nlargest(10, 'desconto_ev_gradient_boosting').stock)
         for a, g in prev.groupby('ano') if 2021 <= a <= 2026}
def no_top10(linha):
    data = linha.data_publica
    ano = data.year if data >= pd.Timestamp(f'{data.year}-04-15') else data.year - 1
    return linha.stock in top10.get(ano, set())
grupo['top10'] = grupo.apply(no_top10, axis=1)
for nome, sub in [('cluster no top10', grupo[(grupo.cargos>=2) & grupo.top10]),
                  ('cluster fora top10', grupo[(grupo.cargos>=2) & ~grupo.top10])]:
    for horizonte in [21, 63, 126]:
        vals = []
        for _, ev in sub.iterrows():
            serie = excesso[ev.stock].dropna()
            pos = serie.index[serie.index >= ev.data_publica]
            if len(pos) == 0: continue
            i = serie.index.get_loc(pos[0])
            if i + horizonte >= len(serie): continue
            vals.append(serie.iloc[i:i+horizonte].sum())
        arr = np.array(vals)
        if len(arr):
            print(nome, horizonte, 'excesso medio', round(100*arr.mean(),2),
                  'mediana', round(100*np.median(arr),2),
                  'positivos', round(100*(arr>0).mean()), 'n', len(arr))
