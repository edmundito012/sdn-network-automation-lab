
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
import os
import socket


class TopologiaSpineLeaf(Topo):

    def build(self):

        spines = []
        leafs = []

        # Crear los cinco switches Spine
        for i in range(1, 6):

            spine = self.addSwitch(
                f"s{i}",
                dpid=f"{i:016x}",
                protocols="OpenFlow13"
            )

            spines.append(spine)

        # Crear los cinco switches Leaf
        for i in range(6, 11):

            leaf = self.addSwitch(
                f"s{i}",
                dpid=f"{i:016x}",
                protocols="OpenFlow13"
            )

            leafs.append(leaf)

        # Conectar cada Spine con todos los Leaf
        for spine in spines:
            for leaf in leafs:
                self.addLink(spine, leaf)

        # Crear dos hosts por cada Leaf
        for i in range(1, 11):

            host = self.addHost(
                f"h{i}",
                ip=f"10.0.0.{i}/24",
                mac=f"00:00:00:00:00:{i:02x}"
            )

            leaf_index = (i - 1) // 2

            self.addLink(host, leafs[leaf_index])


def main():

    setLogLevel("info")

    topo = TopologiaSpineLeaf()

    net = Mininet(
        topo=topo,
        controller=None,
        switch=OVSKernelSwitch
    )

    net.addController(
        "c1",
        controller=RemoteController,
        ip=os.environ.get(
            "CONTROLLER_IP", "172.30.0.10"
        ),
        port=int(os.environ.get(
            "CONTROLLER_PORT", "6653"
        ))
    )

    try:
        net.start()
        net.waitConnected(timeout=15)
        CLI(net)

    finally:
        net.stop()


if __name__ == "__main__":
    main()
