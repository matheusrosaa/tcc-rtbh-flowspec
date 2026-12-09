# Desempenho do RTBH e do BGP Flowspec na mitigação de ataques DDoS

Scripts e dados brutos do artigo **"Desempenho do RTBH e do BGP Flowspec na Mitigação de Ataques DDoS: Efeito sobre o Tráfego Legítimo em Ambiente Emulado"**, Trabalho de Conclusão de Curso em Sistemas de Informação, Univille, 2026.

- Autor: Matheus Teixeira da Rosa
- Orientador: Gustavo Andrade do Nascimento

O estudo emula, no Mininet, um ataque SYN Flood contra um servidor web e compara o efeito do RTBH (rota *blackhole*) e de três regras do BGP Flowspec (emuladas com `iptables`) sobre o acesso de um usuário legítimo.

## Ambiente

- Ubuntu 22.04 (kernel 6.8.0-138) em uma máquina virtual VirtualBox
- Mininet, Python 3.10, hping3, curl e iptables
- matplotlib, apenas para os gráficos

Os scripts de execução precisam de `sudo`, porque o Mininet cria interfaces e *namespaces* de rede.

## Conteúdo

| Arquivo ou pasta | O que é | No artigo |
|---|---|---|
| `rodar_web_B.py` | Experimento principal: monta a topologia, aplica o ataque e a regra de cada cenário e mede 20 acessos web por rodada | Seções 3.1 a 3.4 |
| `rodar_experimento.py` | Experimento complementar com `ping` (perda e latência) | Seção 4.1 |
| `analise_condicoes.py` | Junta as quatro condições e calcula acessos concluídos, pacotes por segundo e tempos medianos | Tabela 2 e Seção 4.2 |
| `analise_tcc2.py` | Calcula média e intervalo de confiança de 95% do experimento com `ping` | Tabela 1 |
| `analise_web_B.py` | Análise de uma condição por vez, usada durante a coleta | — |
| `resultados_cond_A` a `resultados_cond_D` | Dados brutos do experimento principal: um arquivo por cenário e rodada, com o código HTTP e o tempo de cada acesso, e o resumo `resumo_web_B.csv` | Tabela 2 |
| `resultados_auto` | Dados brutos do experimento com `ping`: a saída de cada `ping` e o resumo `resumo.csv` | Tabela 1 |
| `resultados_comparacao` | Tabela e gráfico gerados por `analise_condicoes.py` | Tabela 2 |
| `saida_analise_*.txt` | Saída de texto de cada script de análise | Tabelas 1 e 2 |
| `bgp_teste_evidencias` | Configurações e saídas do teste com BGP Flowspec real (ExaBGP 4.2.25 e FRR 8.1), em que a regra foi recebida, mas ficou como `not installed in PBR` | Seções 3.5 e 4.4 |

## Condições e cenários

| Condição | SYN cookies na vítima | Origem do ataque | Comando |
|---|---|---|---|
| A | ligados | IP fixo | `sudo python3 rodar_web_B.py -n 10` |
| B | desligados | IPs falsificados | `sudo python3 rodar_web_B.py -n 10 --sem-cookies --rand` |
| C | ligados | IPs falsificados | `sudo python3 rodar_web_B.py -n 10 --rand` |
| D | desligados | IP fixo | `sudo python3 rodar_web_B.py -n 10 --sem-cookies` |

Cada rodada executa os seis cenários (`sem_ataque`, `sem_defesa`, `rtbh`, `flowspec_porta`, `flowspec_origem` e `flowspec_permitir`) em ordem sorteada, com a topologia recriada do zero a cada cenário. As regras de cada cenário estão no dicionário `CEN`, no início de `rodar_web_B.py`.

O script grava em `resultados_web_B/`. Depois de cada condição, essa pasta foi renomeada para `resultados_cond_A`, `resultados_cond_B`, `resultados_cond_C` ou `resultados_cond_D`.

O experimento com `ping` foi feito na condição A, em quatro lotes de `sudo python3 rodar_experimento.py`. O primeiro foi interrompido durante a segunda rodada, e os outros três tiveram 3 rodadas cada (`-n 3`). A rodada incompleta é descartada pela análise, e restam 10 rodadas completas.

## Como refazer as análises

Não precisa de `sudo` nem do Mininet:

```
python3 analise_condicoes.py
python3 analise_tcc2.py
```

As saídas devem ser iguais às dos arquivos `saida_analise_condicoes.txt` e `saida_analise_tcc2.txt`.

## Cálculo do intervalo de confiança

Cada rodada é uma observação. O intervalo de confiança de 95% da média das *n* rodadas é

```
IC = média ± t(0,975; n−1) × s / √n
```

em que *s* é o desvio padrão amostral das rodadas e *t* vem da tabela da distribuição t de Student. Com *n* = 10, *t* = 2,262. No código, isso está na função `resumo` de `analise_tcc2.py`:

```python
def resumo(v):
    n = len(v)
    m = st.mean(v)
    sd = st.stdev(v) if n > 1 else 0.0
    ic = T.get(n - 1, 2.0) * sd / math.sqrt(n) if n > 1 else 0.0
    return m, sd, ic
```

A média, o desvio padrão e a mediana usam o módulo `statistics` da biblioteca padrão do Python.

## Alterações em relação aos scripts usados no experimento

Os caminhos absolutos da máquina do autor foram trocados por caminhos relativos à pasta do repositório. Nada mais foi alterado nos scripts nem nos dados.

## Uso de inteligência artificial

A topologia e os scripts foram escritos com apoio do Claude (Opus 5.5), da Anthropic, e foram revisados, testados e ajustados pelo autor, conforme declarado na Seção 3.7 do artigo.
