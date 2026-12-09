#!/usr/bin/env python3
import os, re, time, random, csv, argparse, statistics as st
from mininet.net import Mininet
from mininet.node import Node
from mininet.link import TCLink
from mininet.log import setLogLevel

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados_auto') + '/'
V = '10.0.2.100'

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

def ler(vi):
    s = vi.cmd('ip -s link show vi-eth0').splitlines()
    for i, l in enumerate(s):
        if 'RX:' in l:
            v = s[i + 1].split()
            return int(v[1]), int(v[0])
    raise RuntimeError('contadores nao encontrados')

def rodar(cen, rod, dur, inten, lote):
    net = montar()
    at, vi, cl, r1 = net.get('atacante', 'vitima', 'cliente', 'r1')
    arq = '%sping_%s_%s_%02d.txt' % (SAIDA, lote, cen, rod)
    pps, mbps = [], []
    try:
        if '1 received' not in cl.cmd('ping -c1 -W2 ' + V):
            print('  sem conectividade; rodada ignorada')
            return None
        if cen != 'baseline':
            a = '--flood' if inten == 'flood' else '-i ' + inten
            at.cmd('hping3 -S %s -p 80 %s > /dev/null 2>&1 &' % (a, V))
        if cen == 'rtbh':
            r1.cmd('ip route add blackhole %s/32' % V)
        if cen == 'flowspec':
            r1.cmd('iptables -A FORWARD -p tcp --syn --dport 80 -d %s -j DROP' % V)
        cl.cmd('ping -i 0.2 -w %d %s > %s 2>&1 &' % (dur, V, arq))
        p0, b0 = ler(vi)
        t0 = time.time()
        for _ in range(dur):
            time.sleep(1)
            p1, b1 = ler(vi)
            t1 = time.time()
            dt = t1 - t0
            pps.append((p1 - p0) / dt)
            mbps.append((b1 - b0) * 8 / dt / 1e6)
            p0, b0, t0 = p1, b1, t1
        print('   serie pps:', [round(x) for x in pps])
        time.sleep(3)
    finally:
        os.system('pkill hping3')
        net.stop()
    t = open(arq).read()
    m = re.search(r'(\d+) packets transmitted, (\d+) received', t)
    if not m:
        print('  ping sem resumo; rodada ignorada')
        return None
    env, rec = int(m.group(1)), int(m.group(2))
    r = re.search(r'= ([\d.]+)/([\d.]+)/([\d.]+)/', t)
    return dict(cenario=cen, rodada=rod, intensidade=inten, enviados=env, recebidos=rec,
                perda_pct=round(100.0 * (env - rec) / env, 2),
                lat_media_ms=r.group(2) if r else '', lat_max_ms=r.group(3) if r else '',
                pps_mediana=round(st.median(pps)), mbps_mediana=round(st.median(mbps), 2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=1)
    ap.add_argument('-d', type=int, default=60)
    ap.add_argument('-i', default='flood')
    ap.add_argument('-c', nargs='+', default=['baseline', 'sem_mitigacao', 'rtbh', 'flowspec'])
    a = ap.parse_args()
    setLogLevel('warning')
    os.makedirs(SAIDA, exist_ok=True)
    os.system('mn -c > /dev/null 2>&1')
    lote = time.strftime('%Y%m%d_%H%M%S')
    csvf = SAIDA + 'resumo.csv'
    novo = not os.path.exists(csvf)
    campos = ['lote', 'cenario', 'rodada', 'intensidade', 'enviados', 'recebidos', 'perda_pct',
              'lat_media_ms', 'lat_max_ms', 'pps_mediana', 'mbps_mediana']
    for rod in range(1, a.n + 1):
        ordem = a.c[:]
        random.shuffle(ordem)
        for cen in ordem:
            print('[rodada %d/%d] %s' % (rod, a.n, cen), flush=True)
            res = rodar(cen, rod, a.d, a.i, lote)
            if res is None:
                continue
            res['lote'] = lote
            with open(csvf, 'a', newline='') as f:
                w = csv.DictWriter(f, fieldnames=campos)
                if novo:
                    w.writeheader()
                    novo = False
                w.writerow(res)
            print('   perda %s%% | lat media %s ms | pps %s' % (res['perda_pct'], res['lat_media_ms'], res['pps_mediana']), flush=True)

if __name__ == '__main__':
    main()
