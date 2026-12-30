"""LSTM (numpy, pooled) como sinal de entrada nas escolhas GB.

Sequências de 20 pregões com retorno, volatilidade e distância da
SMA20; rótulo retorno 5 pregões > 0,2%. Treino anual expansivo
com todos os papéis do universo, previsão diária no top 10 do ano.
"""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics

rng = np.random.default_rng(42)
H, SEQ = 16, 20

def sigmoid(x): return 1/(1+np.exp(-np.clip(x,-30,30)))

class LSTM:
    def __init__(self, d=3):
        s = lambda *shape: rng.normal(0, 0.1, shape)
        self.W = s(d, 4*H); self.U = s(H, 4*H); self.b = np.zeros(4*H)
        self.v = s(H); self.c0 = np.zeros(())
        self.params = [self.W, self.U, self.b, self.v]
    def forward(self, X):
        # X: (n, seq, d)
        n = X.shape[0]
        h = np.zeros((n, H)); c = np.zeros((n, H))
        cache = []
        for t in range(X.shape[1]):
            z = X[:, t] @ self.W + h @ self.U + self.b
            i, f, o, g = sigmoid(z[:,:H]), sigmoid(z[:,H:2*H]), sigmoid(z[:,2*H:3*H]), np.tanh(z[:,3*H:])
            c_new = f*c + i*g
            h_new = o*np.tanh(c_new)
            cache.append((X[:,t], h, c, i, f, o, g, c_new))
            h, c = h_new, c_new
        logit = h @ self.v + self.c0
        return sigmoid(logit), cache, h
    def treinar(self, X, y, epochs=8, lr=0.01, batch=256):
        m = [np.zeros_like(p) for p in self.params]
        v_ = [np.zeros_like(p) for p in self.params]
        passo = 0
        for ep in range(epochs):
            idx = rng.permutation(len(X))
            for ini in range(0, len(X), batch):
                sel = idx[ini:ini+batch]
                xb, yb = X[sel], y[sel]
                prob, cache, h = self.forward(xb)
                dlogit = (prob - yb) / len(sel)
                grads = [np.zeros_like(p) for p in self.params]
                grads[3] = h.T @ dlogit
                dh = np.outer(dlogit, self.v); dc = np.zeros_like(dh)
                for t in reversed(range(SEQ)):
                    x_t, h_prev, c_prev, i, f, o, g, c_t = cache[t]
                    tanh_c = np.tanh(c_t)
                    do = dh * tanh_c
                    dc_t = dc + dh * o * (1 - tanh_c**2)
                    df, di, dg = dc_t*c_prev, dc_t*g, dc_t*i
                    dc = dc_t * f
                    dz = np.hstack([di*i*(1-i), df*f*(1-f), do*o*(1-o), dg*(1-g**2)])
                    grads[0] += x_t.T @ dz
                    grads[1] += h_prev.T @ dz
                    grads[2] += dz.sum(axis=0)
                    dh = dz @ self.U.T
                passo += 1
                for k in range(4):
                    grads[k] = np.clip(grads[k], -1, 1)
                    m[k] = 0.9*m[k] + 0.1*grads[k]
                    v_[k] = 0.999*v_[k] + 0.001*grads[k]**2
                    self.params[k] -= lr * (m[k]/(1-0.9**passo)) / (np.sqrt(v_[k]/(1-0.999**passo)) + 1e-8)
            self.W, self.U, self.b, self.v = self.params

prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
esc = {a: g.nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
       for a, g in prev.groupby('ano') if 2020 <= a <= 2025}
universo = sorted({t for l in esc.values() for t in l})
bruto = yf.download([f'{t}.SA' for t in universo], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))

def features(c):
    ret = c.pct_change()
    vol = ret.rolling(20).std()
    dist = c/c.rolling(20).mean() - 1
    return pd.DataFrame({'ret': ret*10, 'vol': vol*10, 'dist': dist*5}).dropna()

def sequencias(ticker, ate=None, desde=None):
    c = close[ticker].dropna()
    f = features(c)
    futuro = c.shift(-5)/c - 1
    X, y, datas = [], [], []
    for i in range(SEQ, len(f)):
        data = f.index[i]
        if ate and data >= ate: break
        if desde and data < desde: continue
        X.append(f.iloc[i-SEQ:i].values)
        y.append(1.0 if futuro.loc[data] > 0.002 else 0.0)
        datas.append(data)
    return np.array(X, dtype=float), np.array(y), datas

CAIXA = 1.10 ** (1/252) - 1
series_anos = []
for ano, lista in esc.items():
    corte = pd.Timestamp(f'{ano}-04-15')
    Xtr, ytr = [], []
    for t in universo:
        X, y, _ = sequencias(t, ate=corte - pd.Timedelta(days=7))
        if len(X): Xtr.append(X); ytr.append(y)
    Xtr, ytr = np.vstack(Xtr), np.concatenate(ytr)
    modelo = LSTM(); modelo.treinar(Xtr, ytr)
    por_papel = []
    for t in lista:
        X, _, datas = sequencias(t, desde=corte)
        datas = [d for d in datas if d <= pd.Timestamp(f'{ano+1}-04-15')]
        X = X[:len(datas)]
        prob, _, _ = modelo.forward(X)
        pos = pd.Series((prob >= 0.55).astype(float), index=datas)
        # histerese simples
        estado, valores = 0, []
        for p in prob:
            if p >= 0.55: estado = 1
            elif p < 0.45: estado = 0
            valores.append(estado)
        pos = pd.Series(valores, index=datas, dtype=float)
        c = close[t].reindex(datas)
        serie = pos.shift(1).fillna(0)*c.pct_change() + (1-pos.shift(1).fillna(0))*CAIXA \
            - pos.diff().abs().fillna(0)*0.001
        por_papel.append(serie)
    total = pd.concat(por_papel, axis=1).mean(axis=1).dropna()
    series_anos.append(total)
    print(ano, 'retorno_%', round(100*((1+total).prod()-1),1), flush=True)
total = pd.concat(series_anos).sort_index()
m = portfolio_metrics(total)
print(f"LSTM: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} DD {m['max_drawdown_%']:.1f}%")
