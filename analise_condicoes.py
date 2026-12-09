import csv, os, statistics as st
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
base = os.path.dirname(os.path.abspath(__file__)) + '/'
conds = [('A', 'resultados_cond_A', 'SYN cookies ligados\norigem única'),
         ('B', 'resultados_cond_B', 'sem SYN cookies\norigens falsas'),
         ('C', 'resultados_cond_C', 'SYN cookies ligados\norigens falsas'),
         ('D', 'resultados_cond_D', 'sem SYN cookies\norigem única')]
nomes = ['sem_ataque', 'sem_defesa', 'rtbh', 'flowspec_porta', 'flowspec_origem', 'flowspec_permitir']
rot = ['Sem\nataque', 'Sem\ndefesa', 'RTBH', 'Flowspec\nporta', 'Flowspec\norigem', 'Flowspec\npermitir']
cores = ['#4c9be8', '#d9534f', '#f0ad4e', '#8e6bbf', '#e377c2', '#5cb85c']
dados = {}
for letra, pasta, desc in conds:
    f = base + pasta + '/resumo_web_B.csv'
    if not os.path.exists(f):
        print('condicao', letra, ': pasta nao encontrada, ignorada')
        continue
    rows = list(csv.DictReader(open(f)))
    grupos = defaultdict(dict)
    for r in rows:
        grupos[(r['lote'], r['rodada'])][r['cenario']] = r
    comp = [g for g in grupos.values() if all(n in g for n in nomes)]
    dados[letra] = dict(desc=desc, comp=comp, nome=sorted(set(r['condicao'] for r in rows)))
    print('condicao', letra, dados[letra]['nome'], '| rodadas completas:', len(comp), '| descartadas:', len(grupos) - len(comp))
res = {}
for letra, dd in dados.items():
    for n in nomes:
        rs = [g[n] for g in dd['comp']]
        taxa = [float(r['taxa_sucesso_pct']) for r in rs]
        tmed = [float(r['tempo_mediano_ms']) for r in rs if r['tempo_mediano_ms'] != '']
        pps = [float(r['pps_vitima']) for r in rs]
        res[(letra, n)] = dict(taxa=taxa, pps=pps, suc=sum(int(r['sucessos']) for r in rs),
                               ac=sum(int(r['acessos']) for r in rs), tmed=(st.median(tmed) if tmed else None))
letras = list(dados.keys())
print('\nACESSOS COM SUCESSO (total de acessos, 10 rodadas x 20)')
print('%-18s' % 'cenario' + ''.join('%-14s' % l for l in letras))
for n in nomes:
    print('%-18s' % n + ''.join('%-14s' % ('%d/%d' % (res[(l, n)]['suc'], res[(l, n)]['ac'])) for l in letras))
print('\nPPS NA VITIMA (mediana das rodadas)')
print('%-18s' % 'cenario' + ''.join('%-14s' % l for l in letras))
for n in nomes:
    print('%-18s' % n + ''.join('%-14.0f' % st.median(res[(l, n)]['pps']) for l in letras))
print('\nTEMPO MEDIANO DO ACESSO (ms; mediana das rodadas com sucesso)')
print('%-18s' % 'cenario' + ''.join('%-14s' % l for l in letras))
for n in nomes:
    print('%-18s' % n + ''.join('%-14s' % ('-' if res[(l, n)]['tmed'] is None else '%.2f' % res[(l, n)]['tmed']) for l in letras))
out = base + 'resultados_comparacao/'
os.makedirs(out, exist_ok=True)
with open(out + 'tabela_comparacao.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['condicao', 'cenario', 'sucessos', 'acessos', 'taxa_media_pct', 'pps_mediana', 'tempo_mediano_ms'])
    for l in letras:
        for n in nomes:
            x = res[(l, n)]
            w.writerow([l, n, x['suc'], x['ac'], round(st.mean(x['taxa']), 1), round(st.median(x['pps'])),
                        '' if x['tmed'] is None else round(x['tmed'], 2)])
fig, ax = plt.subplots(1, len(letras), figsize=(4.6 * len(letras), 4.6), sharey=True, squeeze=False)
for j, l in enumerate(letras):
    a = ax[0][j]
    for i, n in enumerate(nomes):
        v = res[(l, n)]['taxa']
        a.bar(i, st.mean(v), color=cores[i], alpha=0.8)
        a.scatter([i + (k - len(v) / 2) * 0.03 for k in range(len(v))], v, color='black', s=8, zorder=3)
    a.set_xticks(range(6))
    a.set_xticklabels(rot, fontsize=7)
    a.set_ylim(0, 115)
    a.set_title('Condição ' + l + '\n' + dados[l]['desc'], fontsize=9)
ax[0][0].set_ylabel('Acessos com sucesso (%)')
plt.tight_layout()
plt.savefig(out + 'comparacao_condicoes.png', dpi=150)
print('\narquivos gravados em', out)
