
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
import os
import socket


class TopologiaArbol(Topo):

    def build(self):

        switches = {}

        # Crear 10 switches y 10 hosts
        for i in range(1, 11):

            switches[i] = self.addSwitch(
                f"s{i}",
                dpid=f"{i:016x}",
                protocols="OpenFlow13"
            )

            host = self.addHost(
                f"h{i}",
                ip=f"10.0.0.{i}/24",
                mac=f"00:00:00:00:00:{i:02x}"
            )

            # Conectar cada host a su switch
            self.addLink(host, switches[i])

        # Interconectar los switches formando un árbol
        for i in range(2, 11):

            padre = i // 2

            self.addLink(
                switches[padre],
                switches[i]
            )


def main():

    setLogLevel("info")

    topo = TopologiaArbol()

    net = Mininet(
        topo=topo,
        controller=None,
        switch=OVSKernelSwitch
    )

    net.addController(
        "c1",
        controller=RemoteController,
        ip=socket.gethostbyname(os.environ.get("CONTROLLER_IP", "172.30.0.10")),
        port=int(os.environ.get("CONTROLLER_PORT", "6653"))
    )

    try:
        net.start()
        net.waitConnected(timeout=15)
        CLI(net)

    finally:
        net.stop()


if __name__ == "__main__":
    main()
