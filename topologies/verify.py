"""Privileged integration check: directed UDP reachability on emulated hosts."""
import argparse
import csv
import os
import socket
import subprocess
import time
from pathlib import Path

from mininet.net import Mininet
from mininet.node import OVSKernelSwitch, RemoteController
from topologies.Topologia_arbol import TopologiaArbol
from topologies.Topologia_spine_leaf import TopologiaSpineLeaf

# Independent expected policy: do not call the controller policy implementation.
DENIED = {1: {2,3,4,5,6,9,10}, 2: {1,4,5,6,7,8,9,10},
          4: {1,2,3,6,8,9,10}, 6: {5}}
RECEIVE = """import socket
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
s.bind(('0.0.0.0',9999)); s.settimeout(3)
print('READY',flush=True)
try:
    data,addr=s.recvfrom(1024)
    print(addr[0]+' '+data.decode())
except socket.timeout:
    print('TIMEOUT')
finally:
    s.close()
"""
SEND = """import socket,sys,time
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
for _ in range(3):
    s.sendto(b'SDN_TEST',(sys.argv[1],9999))
    time.sleep(.2)
s.close()
"""

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--topology',choices=['tree','spineleaf'],required=True)
    parser.add_argument('--mode',choices=['firewall','router'],default='firewall')
    args=parser.parse_args()
    topo=TopologiaArbol() if args.topology=='tree' else TopologiaSpineLeaf()
    net=Mininet(topo=topo,controller=None,switch=OVSKernelSwitch)
    net.addController('c1',controller=RemoteController,
                      ip=socket.gethostbyname(os.getenv('CONTROLLER_IP','127.0.0.1')),
                      port=int(os.getenv('CONTROLLER_PORT','6653')))
    rows=[]
    try:
        net.start()
        if not net.waitConnected(timeout=30):
            raise RuntimeError('Switches did not connect')
        time.sleep(15)  # allow LLDP link discovery
        for i in range(1,11):
            for j in range(1,11):
                if i==j:
                    continue
                expected='DROP' if args.mode=='firewall' and j in DENIED.get(i,set()) else 'ALLOW'
                proc=net.get(f'h{j}').popen(['python3','-u','-c',RECEIVE],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                try:
                    if proc.stdout.readline().strip()!='READY':
                        raise RuntimeError('Receiver failed')
                    _,err,rc=net.get(f'h{i}').pexec(['python3','-c',SEND,f'10.0.0.{j}'])
                    out,_=proc.communicate(timeout=6)
                    observed='ERROR'
                    if rc==0 and proc.returncode==0:
                        if out.strip()==f'10.0.0.{i} SDN_TEST':
                            observed='ALLOW'
                        elif out.strip()=='TIMEOUT':
                            observed='DROP'
                    rows.append((f'H{i}',f'H{j}',expected,observed,expected==observed))
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.communicate()
        path=Path(f'results/generated/{args.topology}-{args.mode}.csv')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['source','destination','expected','observed','correct'])
            writer.writerows(rows)
        correct=sum(r[-1] for r in rows)
        print(f'{correct}/{len(rows)} matched; {path}')
        return 0 if len(rows)==90 and correct==90 else 1
    finally:
        net.stop()

if __name__=='__main__':
    raise SystemExit(main())
