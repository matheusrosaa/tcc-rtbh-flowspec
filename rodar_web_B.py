#!/usr/bin/env python3
import os, re, time, random, csv, argparse, statistics as st
from mininet.net import Mininet
from mininet.node import Node
from mininet.link import TCLink
from mininet.log import setLogLevel

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados_web_B') + '/'
V = '10.0.2.100'
CEN = {
    'sem_ataque': (False, None),
    'sem_defesa': (True, None),
    'rtbh': (True, ['ip route add blackhole ' + V + '/32']),
    'flowspec_porta': (True, ['iptables -A FORWARD -p tcp --syn --dport 80 -d ' + V + ' -j DROP']),
    'flowspec_origem': (True, ['iptables -A FORWARD -p tcp --syn --dport 80 -s 10.0.1.10 -d ' + V + ' -j DROP']),
    'flowspec_permitir': (True, ['iptables -A FORWARD -p tcp --syn --dport 80 -s 10.0.3.10 -d ' + V + ' -j ACCEPT',
                                 'iptables -A FORWARD -p tcp --syn --dport 80 -d ' + V + ' -j DROP']),
}

class LinuxRouter(Node):
    def config(self, **params):
        super().config(**params)
        self.cmd('sysctl -w net.ipv4.ip_forward=1')
    def terminate(self):
        self.cmd('sysctl -w net.ipv4.ip_forward=0')
        super().terminate()

def montar():
    net = Mininet(link=TCLink)
    r1, r2, r3 = [net.addHost(n, cls=LinuxRouter, ip=None) for n in ('r1', 'r2', 'r3')]
    at, vi, cl = [net.addHost(n, ip=None) for n in ('atacante', 'vitima', 'cliente')]
    net.addLink(at, r1, intfName1='at-eth0', intfName2='r1-eth0')
    net.addLink(r1, r2, intfName1='r1-eth1', intfName2='r2-eth0')
    net.addLink(r2, vi, intfName1='r2-eth1', intfName2='vi-eth0', bw=20)
    net.addLink(r1, r3, intfName1='r1-eth2', intfName2='r3-eth0')
    net.addLink(r2, r3, intfName1='r2-eth2', intfName2='r3-eth1')
    net.addLink(cl, r1, intfName1='cl-eth0', intfName2='r1-eth3')
    net.start()
    cfg = [(at, 'ip addr add 10.0.1.10/24 dev at-eth0'), (at, 'ip route add default via 10.0.1.1'),
           (r1, 'ip addr add 10.0.1.1/24 dev r1-eth0'), (r1, 'ip addr add 10.1.0.1/30 dev r1-eth1'),
           (r1, 'ip addr add 10.2.0.1/30 dev r1-eth2'), (r1, 'ip addr add 10.0.3.1/24 dev r1-eth3'),
           (r2, 'ip addr add 10.1.0.2/30 dev r2-eth0'), (r2, 'ip addr add 10.0.2.1/24 dev r2-eth1'),
           (r2, 'ip addr add 10.3.0.1/30 dev r2-eth2'), (vi, 'ip addr add 10.0.2.100/24 dev vi-eth0'),
           (vi, 'ip route add default via 10.0.2.1'), (r3, 'ip addr add 10.2.0.2/30 dev r3-eth0'),
           (r3, 'ip addr add 10.3.0.2/30 dev r3-eth1'), (cl, 'ip addr add 10.0.3.10/24 dev cl-eth0'),
           (cl, 'ip route add default via 10.0.3.1'), (r1, 'ip route add 10.0.2.0/24 via 10.1.0.2'),
           (r2, 'ip route add 10.0.1.0/24 via 10.1.0.1'), (r2, 'ip route add 10.0.3.0/24 via 10.1.0.1')]
    for h, c in cfg:
        h.cmd(c)
    return net

def rx(vi):
    return int(vi.cmd('cat /sys/class/net/vi-eth0/statistics/rx_packets').strip())

def rodar(cen, rod, n, tmax, inten, lote, cond, semck, rand):
    ataque, mit = CEN[cen]
    net = montar()
    at, vi, cl, r1, r2 = net.get('atacante', 'vitima', 'cliente', 'r1', 'r2')
    arq = SAIDA + 'web_' + lote + '_' + cen + '_' + str(rod).zfill(2) + '.txt'
    curl = 'curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" --max-time ' + str(tmax) + ' http://' + V + '/'
    try:
        if semck:
            vi.cmd('sysctl -w net.ipv4.tcp_syncookies=0')
        if rand:
            r1.cmd('sysctl -w net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.r1-eth0.rp_filter=0')
            r2.cmd('sysctl -w net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.r2-eth0.rp_filter=0')
        vi.cmd('python3 -m http.server 80 > /dev/null 2>&1 &')
        ok = False
        for _ in range(10):
            time.sleep(0.5)
            if cl.cmd('curl -s -o /dev/null -w "%{http_code}" --max-time 2 http://' + V + '/').strip() == '200':
                ok = True
                break
        if not ok:
            print('  servidor web nao respondeu; rodada ignorada')
            return None
        if ataque:
            a = '--flood' if inten == 'flood' else '-i ' + inten
            if rand:
                a += ' --rand-source'
            at.cmd('hping3 -S ' + a + ' -p 80 ' + V + ' > /dev/null 2>&1 &')
        for c in (mit or []):
            r1.cmd(c)
        time.sleep(3)
        p0, t0 = rx(vi), time.time()
        time.sleep(2)
        p1, t1 = rx(vi), time.time()
        pps = (p1 - p0) / (t1 - t0)
        out = cl.cmd('for i in $(seq 1 ' + str(n) + '); do ' + curl + '; done')
    finally:
        os.system('pkill hping3')
        os.system("pkill -f 'http.server 80'")
        net.stop()
    linhas = [l.split() for l in out.splitlines() if re.match(r'^\d{3} [\d.]+$', l.strip())]
    open(arq, 'w').write('\n'.join(' '.join(x) for x in linhas) + '\n')
    if not linhas:
        print('  sem saida do curl; rodada ignorada')
        return None
    suc = [float(t) * 1000 for c, t in linhas if c == '200']
    return dict(cenario=cen, rodada=rod, condicao=cond, intensidade=inten, acessos=len(linhas), sucessos=len(suc),
                taxa_sucesso_pct=round(100.0 * len(suc) / len(linhas), 1),
                tempo_mediano_ms=round(st.median(suc), 2) if suc else '',
                tempo_max_ms=round(max(suc), 2) if suc else '', pps_vitima=round(pps))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=1)
    ap.add_argument('-a', type=int, default=20)
    ap.add_argument('-t', type=int, default=3)
    ap.add_argument('-i', default='flood')
    ap.add_argument('--sem-cookies', action='store_true')
    ap.add_argument('--rand', action='store_true')
    ap.add_argument('-c', nargs='+', default=list(CEN.keys()))
    a = ap.parse_args()
    cond = ('semcookies' if a.sem_cookies else 'comcookies') + '_' + ('rand' if a.rand else 'unica')
    setLogLevel('warning')
    os.makedirs(SAIDA, exist_ok=True)
    os.system('mn -c > /dev/null 2>&1')
    lote = time.strftime('%Y%m%d_%H%M%S')
    csvf = SAIDA + 'resumo_web_B.csv'
    novo = not os.path.exists(csvf)
    campos = ['lote', 'cenario', 'rodada', 'condicao', 'intensidade', 'acessos', 'sucessos', 'taxa_sucesso_pct',
              'tempo_mediano_ms', 'tempo_max_ms', 'pps_vitima']
    print('condicao:', cond, flush=True)
    try:
        for rod in range(1, a.n + 1):
            ordem = a.c[:]
            random.shuffle(ordem)
            for cen in ordem:
                print('[rodada %d/%d] %s' % (rod, a.n, cen), flush=True)
                res = rodar(cen, rod, a.a, a.t, a.i, lote, cond, a.sem_cookies, a.rand)
                if res is None:
                    continue
                res['lote'] = lote
                with open(csvf, 'a', newline='') as f:
                    w = csv.DictWriter(f, fieldnames=campos)
                    if novo:
                        w.writeheader()
                        novo = False
                    w.writerow(res)
                print('   sucessos %s/%s | mediana %s ms | pps na vitima %s' % (res['sucessos'], res['acessos'], res['tempo_mediano_ms'], res['pps_vitima']), flush=True)
    finally:
        os.system('chown -R ' + os.environ.get('SUDO_USER', 'root') + ': ' + SAIDA)

if __name__ == '__main__':
    main()
