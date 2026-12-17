
from controller.logic import shortest_path, allowed

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import (
    CONFIG_DISPATCHER, MAIN_DISPATCHER,
    DEAD_DISPATCHER, set_ev_cls
)
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, arp
from ryu.lib.packet import ether_types
from ryu.topology.api import get_link
from ryu.topology import event


class FirewallSpineLeaf(app_manager.RyuApp):

    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    COOKIE = 0x53444E

    def __init__(self, *args, **kwargs):

        super(FirewallSpineLeaf, self).__init__(
            *args, **kwargs
        )

        self.datapaths = {}

        # Localizacion de los hosts: switch y puerto.
        self.hosts = {
            f"00:00:00:00:00:{i:02x}": ((i - 1) // 2 + 6, 6 + (i - 1) % 2)
            for i in range(1, 11)
        }

        self.ip_to_mac = {
            f"10.0.0.{i}": f"00:00:00:00:00:{i:02x}"
            for i in range(1, 11)
        }

    # Registrar los switches conectados.
    @set_ev_cls(
        ofp_event.EventOFPStateChange,
        [MAIN_DISPATCHER, DEAD_DISPATCHER]
    )
    def state_change(self, ev):

        dp = ev.datapath

        if ev.state == MAIN_DISPATCHER:
            self.datapaths[dp.id] = dp

        elif ev.state == DEAD_DISPATCHER:
            self.datapaths.pop(dp.id, None)

    # Instalar una regla OpenFlow.
    def add_flow(self, dp, priority, match,
                 actions, timeout=0):

        parser = dp.ofproto_parser
        ofp = dp.ofproto

        instructions = [
            parser.OFPInstructionActions(
                ofp.OFPIT_APPLY_ACTIONS,
                actions
            )
        ]

        mod = parser.OFPFlowMod(
            datapath=dp,
            cookie=self.COOKIE,
            priority=priority,
            match=match,
            instructions=instructions,
            idle_timeout=timeout
        )

        dp.send_msg(mod)

    # Regla table-miss.
    @set_ev_cls(
        ofp_event.EventOFPSwitchFeatures,
        CONFIG_DISPATCHER
    )
    def switch_features(self, ev):

        dp = ev.msg.datapath
        parser = dp.ofproto_parser
        ofp = dp.ofproto

        actions = [
            parser.OFPActionOutput(
                ofp.OFPP_CONTROLLER,
                ofp.OFPCML_NO_BUFFER
            )
        ]

        self.add_flow(
            dp, 0, parser.OFPMatch(), actions
        )

    # Construir el grafo de enlaces descubiertos.
    # Politica de seguridad del firewall
    def firewall_allows(self, src_mac, dst_mac):
        if src_mac not in self.hosts or dst_mac not in self.hosts:
            return False
        return allowed(int(src_mac.split(":")[-1], 16), int(dst_mac.split(":")[-1], 16))

    def build_graph(self):

        graph = {}

        for link in get_link(self, None):

            src = link.src.dpid
            dst = link.dst.dpid
            port = link.src.port_no

            graph.setdefault(src, {})[dst] = port

        return graph

    # Buscar el camino minimo mediante BFS.
    def shortest_path(self, graph, src, dst):
        return shortest_path(graph, src, dst)

    # Eliminar reglas de encaminamiento antiguas.
    def clear_routes(self):

        for dp in list(self.datapaths.values()):

            parser = dp.ofproto_parser
            ofp = dp.ofproto

            # Conservar table-miss y reglas LLDP.
            mod = parser.OFPFlowMod(
                datapath=dp,
                cookie=self.COOKIE,
                cookie_mask=0xffffffffffffffff,
                table_id=0,
                command=ofp.OFPFC_DELETE_STRICT,
                priority=10,
                match=parser.OFPMatch(),
                out_port=ofp.OFPP_ANY,
                out_group=ofp.OFPG_ANY
            )

            # Borrado no estricto de nuestras reglas.
            # La table-miss usa el mismo cookie,
            # por lo que se reinstala posteriormente.
            mod.command = ofp.OFPFC_DELETE

            dp.send_msg(mod)

            actions = [
                parser.OFPActionOutput(
                    ofp.OFPP_CONTROLLER,
                    ofp.OFPCML_NO_BUFFER
                )
            ]

            self.add_flow(
                dp, 0, parser.OFPMatch(), actions
            )

    # Reaccionar ante cambios de topologia.
    @set_ev_cls(event.EventLinkDelete)
    @set_ev_cls(event.EventLinkAdd)
    def topology_change(self, ev):

        self.logger.info(
            "Cambio de topologia detectado"
        )

        self.clear_routes()

    # Procesar los paquetes desconocidos.
    @set_ev_cls(
        ofp_event.EventOFPPacketIn,
        MAIN_DISPATCHER
    )
    def packet_in(self, ev):

        msg = ev.msg
        dp = msg.datapath
        parser = dp.ofproto_parser
        ofp = dp.ofproto

        in_port = msg.match["in_port"]

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        if eth is None:
            return

        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        dst_mac = eth.dst

        # Resolver el destino de las peticiones ARP
        # sin inundar todos los enlaces.
        arp_pkt = pkt.get_protocol(arp.arp)

        if arp_pkt is not None:

            dst_mac = self.ip_to_mac.get(
                arp_pkt.dst_ip
            )

        if dst_mac not in self.hosts:
            return

        # Aplicar las reglas de seguridad
        if arp_pkt is None:

            if not self.firewall_allows(eth.src, dst_mac):

                self.logger.info(
                    "FIREWALL DROP %s -> %s en S%s",
                    eth.src, dst_mac, dp.id
                )

                match = parser.OFPMatch(
                    in_port=in_port,
                    eth_type=eth.ethertype,
                    eth_src=eth.src,
                    eth_dst=eth.dst
                )

                self.add_flow(
                    dp, 20, match, [], timeout=15
                )

                return

            self.logger.info(
                "FIREWALL ALLOW %s -> %s en S%s",
                eth.src, dst_mac, dp.id
            )

        dst_switch, dst_port = self.hosts[dst_mac]

        graph = self.build_graph()

        path = self.shortest_path(
            graph, dp.id, dst_switch
        )

        if path is None:

            self.logger.warning(
                "No existe camino desde S%s a S%s",
                dp.id, dst_switch
            )

            return

        if len(path) == 1:
            out_port = dst_port
        else:
            out_port = graph[dp.id][path[1]]

        if out_port == in_port:
            return

        actions = [
            parser.OFPActionOutput(out_port)
        ]

        self.logger.info(
            "Ruta %s -> %s: %s, puerto %s",
            eth.src, dst_mac, path, out_port
        )

        # Instalar reglas para trafico IPv4.
        if eth.ethertype == ether_types.ETH_TYPE_IP:

            match = parser.OFPMatch(
                in_port=in_port,
                eth_type=eth.ethertype,
                eth_src=eth.src,
                eth_dst=eth.dst
            )

            self.add_flow(
                dp, 10, match, actions, timeout=15
            )

        # Reenviar el paquete actual.
        out = parser.OFPPacketOut(
            datapath=dp,
            buffer_id=ofp.OFP_NO_BUFFER,
            in_port=in_port,
            actions=actions,
            data=msg.data
        )

        dp.send_msg(out)


app_manager.require_app("ryu.app.rest_topology")
app_manager.require_app("ryu.app.ofctl_rest")
