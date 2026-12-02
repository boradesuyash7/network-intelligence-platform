
import psutil
import socket
import time
from datetime import datetime


class NetworkMonitor:

    def __init__(self):

        self.previous_counters = None
        self.previous_time = None

    # Get computer information
    def get_system_info(self):

        hostname = socket.gethostname()

        try:
            local_ip = socket.gethostbyname(hostname)
        except socket.gaierror:
            local_ip = "Unavailable"

        return {
            "hostname": hostname,
            "local_ip": local_ip,
            "platform": "Windows" if socket.sys.platform == "win32" else socket.sys.platform
        }

    # Get network interfaces and their IP addresses
    def get_interfaces(self):

        interfaces = []

        addresses = psutil.net_if_addrs()
        interface_stats = psutil.net_if_stats()

        for interface, address_list in addresses.items():

            interface_info = {
                "name": interface,
                "ipv4": [],
                "ipv6": [],
                "is_up": False
            }

            if interface in interface_stats:
                interface_info["is_up"] = interface_stats[interface].isup

            for address in address_list:

                if address.family == socket.AF_INET:
                    interface_info["ipv4"].append(address.address)

                elif address.family == socket.AF_INET6:
                    interface_info["ipv6"].append(address.address)

            interfaces.append(interface_info)

        return interfaces

    # Calculate upload and download speeds
    def get_network_stats(self):

        counters = psutil.net_io_counters()

        current_time = time.time()

        uploaded = counters.bytes_sent
        downloaded = counters.bytes_recv

        upload_speed = 0
        download_speed = 0

        if self.previous_counters is not None:

            elapsed = current_time - self.previous_time

            if elapsed > 0:

                upload_speed = (
                    uploaded - self.previous_counters.bytes_sent
                ) / elapsed

                download_speed = (
                    downloaded - self.previous_counters.bytes_recv
                ) / elapsed

        self.previous_counters = counters
        self.previous_time = current_time

        return {
            "upload_total": uploaded,
            "download_total": downloaded,
            "upload_speed": max(0, upload_speed),
            "download_speed": max(0, download_speed),
            "packets_sent": counters.packets_sent,
            "packets_received": counters.packets_recv,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }

    # Get active network connections
    def get_connections(self):

        connections = []

        try:

            connection_list = psutil.net_connections(kind="inet")

            for connection in connection_list:

                if not connection.laddr:
                    continue

                local_address = connection.laddr.ip
                local_port = connection.laddr.port

                remote_address = ""
                remote_port = ""

                if connection.raddr:
                    remote_address = connection.raddr.ip
                    remote_port = connection.raddr.port

                if connection.type == socket.SOCK_STREAM:
                    protocol = "TCP"

                elif connection.type == socket.SOCK_DGRAM:
                    protocol = "UDP"

                else:
                    protocol = "Other"

                connections.append({
                    "protocol": protocol,
                    "local_address": local_address,
                    "local_port": local_port,
                    "remote_address": remote_address,
                    "remote_port": remote_port,
                    "status": connection.status,
                    "pid": connection.pid
                })

        except (psutil.AccessDenied, PermissionError) as error:

            print("Connection access restricted:", error)

        return connections

    # Get complete monitoring snapshot
    def get_snapshot(self):

        return {
            "system": self.get_system_info(),
            "interfaces": self.get_interfaces(),
            "network": self.get_network_stats(),
            "connections": self.get_connections()
        }


if __name__ == "__main__":

    monitor = NetworkMonitor()

    print("=" * 60)
    print("       NETWORK INTELLIGENCE - MONITORING ENGINE")
    print("=" * 60)

    snapshot = monitor.get_snapshot()

    print("\nSYSTEM INFORMATION")
    print("-" * 40)

    for key, value in snapshot["system"].items():
        print(f"{key}: {value}")

    print("\nNETWORK INTERFACES")
    print("-" * 40)

    for interface in snapshot["interfaces"]:

        print("Interface:", interface["name"])
        print("Status:", "Connected" if interface["is_up"] else "Disconnected")
        print("IPv4:", interface["ipv4"])
        print("IPv6:", interface["ipv6"])
        print()

    print("\nNETWORK STATISTICS")
    print("-" * 40)

    network = snapshot["network"]

    print(f"Total uploaded: {network['upload_total']:,} bytes")
    print(f"Total downloaded: {network['download_total']:,} bytes")
    print(f"Packets sent: {network['packets_sent']:,}")
    print(f"Packets received: {network['packets_received']:,}")

    print("\nACTIVE CONNECTIONS")
    print("-" * 40)

    for connection in snapshot["connections"][:15]:

        print(
            f"{connection['protocol']} | "
            f"{connection['local_address']}:{connection['local_port']} "
            f"-> "
            f"{connection['remote_address']}:{connection['remote_port']} "
            f"| {connection['status']}"
        )

    print("\nMonitoring engine test completed!")
