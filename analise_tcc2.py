import csv, math, os, statistics as st
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados_auto') + '/'
nomes = ['baseline', 'sem_mitigacao', 'rtbh', 'flowspec']
rot = ['Baseline', 'Sem mitigação', 'RTBH', 'Flowspec']
T = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
     10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110,
     18: 2.101, 19: 2.093, 20: 2.086}
rows = [r for r in csv.DictReader(open(d + 'resumo.csv')) if r['intensidade'] == 'flood']
grupos = defaultdict(dict)
for r in rows:
    grupos[(r['lote'], r['rodada'])][r['cenario']] = r
completas = [g for g in grupos.values() if all(n in g for n in nomes)]
print('rodadas completas:', len(completas), '| incompletas descartadas:', len(grupos) - len(completas))

def resumo(v):
    n = len(v)
    m = st.mean(v)
    sd = st.stdev(v) if n > 1 else 0.0
    ic = T.get(n - 1, 2.0) * sd / math.sqrt(n) if n > 1 else 0.0
    return m, sd, ic

res = {}
for n in nomes:
    rs = [g[n] for g in completas]
    perda = [float(r['perda_pct']) for r in rs]
    lat = [float(r['lat_media_ms']) for r in rs if r['lat_media_ms'] != '']
    pps = [float(r['pps_mediana']) for r in rs]
    res[n] = dict(perda=perda, lat=lat)
    pm, ps, pi = resumo(perda)
    print('\n' + n + ' (n=%d)' % len(rs))
    print('  perda: media %.1f%% | dp %.1f | IC95%% +-%.1f | min %.1f | max %.1f' % (pm, ps, pi, min(perda), max(perda)))
    if lat:
        lm, ls, li = resumo(lat)
        print('  latencia media: %.3f ms | dp %.3f | IC95%% +-%.3f | min %.3f | max %.3f' % (lm, ls, li, min(lat), max(lat)))
    else:
        print('  latencia: sem resposta em todas as rodadas')
    print('  pps (mediana de cada rodada): media %.0f | min %.0f | max %.0f' % (st.mean(pps), min(pps), max(pps)))

cores = ['#4c9be8', '#d9534f', '#f0ad4e', '#5cb85c']
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
for i, n in enumerate(nomes):
    v = res[n]['perda']
    pm, ps, pi = resumo(v)
    ax[0].bar(i, pm, yerr=pi, capsize=5, color=cores[i], alpha=0.8)
    ax[0].scatter([i + (k - len(v) / 2) * 0.03 for k in range(len(v))], v, color='black', s=10, zorder=3)
    l = res[n]['lat']
    if l:
        lm, ls, li = resumo(l)
        ax[1].bar(i, lm, yerr=li, capsize=5, color=cores[i], alpha=0.8)
        ax[1].scatter([i + (k - len(l) / 2) * 0.03 for k in range(len(l))], l, color='black', s=10, zorder=3)
    else:
        ax[1].text(i, 0.5, 'sem resposta', ha='center')
for a in ax:
    a.set_xticks(range(4))
    a.set_xticklabels(rot)
ax[0].set_ylabel('Perda de pacotes (%)')
ax[0].set_title('Perda do tráfego legítimo (média, IC 95% e rodadas)')
ax[1].set_ylabel('Latência média (ms)')
ax[1].set_title('Latência do tráfego legítimo (média, IC 95% e rodadas)')
plt.tight_layout()
plt.savefig(d + 'analise_tcc2.png', dpi=150)
