import csv, os, statistics as st
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados_web_B') + '/'
nomes = ['sem_ataque', 'sem_defesa', 'rtbh', 'flowspec_porta', 'flowspec_origem', 'flowspec_permitir']
rot = ['Sem ataque', 'Sem defesa', 'RTBH', 'Flowspec\nporta', 'Flowspec\norigem', 'Flowspec\npermitir']
rows = list(csv.DictReader(open(d + 'resumo_web_B.csv')))
grupos = defaultdict(dict)
for r in rows:
    grupos[(r['lote'], r['rodada'])][r['cenario']] = r
completas = [g for g in grupos.values() if all(n in g for n in nomes)]
print('condicoes no arquivo:', sorted(set(r['condicao'] for r in rows)))
print('rodadas completas:', len(completas), '| incompletas descartadas:', len(grupos) - len(completas))
res = {}
tab = []
for n in nomes:
    rs = [g[n] for g in completas]
    taxa = [float(r['taxa_sucesso_pct']) for r in rs]
    tmed = [float(r['tempo_mediano_ms']) for r in rs if r['tempo_mediano_ms'] != '']
    pps = [float(r['pps_vitima']) for r in rs]
    suc = sum(int(r['sucessos']) for r in rs)
    ac = sum(int(r['acessos']) for r in rs)
    res[n] = dict(taxa=taxa, pps=pps)
    sd = st.stdev(taxa) if len(taxa) > 1 else 0.0
    print('\n' + n + ' (rodadas: %d)' % len(rs))
    print('  taxa de sucesso por rodada: media %.1f%% | dp %.1f | min %.1f | max %.1f' % (st.mean(taxa), sd, min(taxa), max(taxa)))
    print('  acessos com sucesso no total: %d de %d' % (suc, ac))
    if tmed:
        print('  tempo mediano (rodadas com sucesso: %d): mediana %.2f ms | faixa %.2f a %.2f ms' % (len(tmed), st.median(tmed), min(tmed), max(tmed)))
    else:
        print('  tempo: nenhum acesso concluiu em nenhuma rodada')
    print('  pps na vitima: mediana %.0f | faixa %.0f a %.0f' % (st.median(pps), min(pps), max(pps)))
    tab.append([n, len(rs), round(st.mean(taxa), 1), round(sd, 1), suc, ac,
                round(st.median(tmed), 2) if tmed else '', round(st.median(pps)), round(min(pps)), round(max(pps))])
with open(d + 'tabela_resultados_B.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['cenario', 'rodadas', 'taxa_media_pct', 'taxa_dp', 'sucessos', 'acessos', 'tempo_mediano_ms', 'pps_mediana', 'pps_min', 'pps_max'])
    w.writerows(tab)
cores = ['#4c9be8', '#d9534f', '#f0ad4e', '#8e6bbf', '#e377c2', '#5cb85c']
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
for i, n in enumerate(nomes):
    v = res[n]['taxa']
    ax[0].bar(i, st.mean(v), color=cores[i], alpha=0.8)
    ax[0].scatter([i + (k - len(v) / 2) * 0.03 for k in range(len(v))], v, color='black', s=10, zorder=3)
    p = res[n]['pps']
    ax[1].bar(i, st.median(p), color=cores[i], alpha=0.8)
    ax[1].scatter([i + (k - len(p) / 2) * 0.03 for k in range(len(p))], p, color='black', s=10, zorder=3)
for a in ax:
    a.set_xticks(range(6))
    a.set_xticklabels(rot, fontsize=8)
ax[0].set_ylim(0, 115)
ax[0].set_ylabel('Acessos com sucesso (%)')
ax[0].set_title('Usuário legítimo (média e rodadas)')
ax[1].set_ylabel('Pacotes por segundo na vítima')
ax[1].set_title('Ataque que chega à vítima (mediana e rodadas)')
plt.tight_layout()
plt.savefig(d + 'analise_web_B.png', dpi=150)
