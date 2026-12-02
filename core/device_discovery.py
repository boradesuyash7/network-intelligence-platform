
import ipaddress
import socket
import subprocess
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import psutil


class DeviceDiscovery:

    def get_local_network(self):
        """Find the active private IPv4 network."""

        for interface_name, addresses in psutil.net_if_addrs().items():

            stats = psutil.net_if_stats().get(interface_name)

            if not stats or not stats.isup:
                continue

            for address in addresses:

                if address.family != socket.AF_INET:
                    continue

                ip = address.address

                try:
                    network = ipaddress.IPv4Network(
                        f"{ip}/{address.netmask}",
                        strict=False
                    )

                    if network.is_private and not network.is_loopback:
                        return {
                            "interface": interface_name,
                            "ip": ip,
                            "network": network
                        }

                except (ValueError, TypeError):
                    continue

        return None

    def ping_device(self, ip):
        """Check whether a device responds to ping."""

        try:
            result = subprocess.run(
                ["ping", "-n", "1", "-w", "700", ip],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            return result.returncode == 0

        except (subprocess.TimeoutExpired, OSError):
            return False

    def get_arp_table(self):
        """Read the Windows ARP cache."""

        devices = {}

        try:
            result = subprocess.run(
                ["arp", "-a"],
                capture_output=True,
                text=True,
                timeout=5
            )

            pattern = (
                r"(\d{1,3}(?:\.\d{1,3}){3})\s+"
                r"([0-9a-fA-F-]{17})\s+"
                r"(\w+)"
            )

            for line in result.stdout.splitlines():

                match = re.search(pattern, line)

                if match:
                    ip, mac, entry_type = match.groups()

                    try:
                        ipaddress.IPv4Address(ip)
                    except ValueError:
                        continue

                    devices[ip] = {
                        "mac": mac.replace("-", ":").upper(),
                        "arp_type": entry_type
                    }

        except (subprocess.TimeoutExpired, OSError):
            pass

        return devices

    def get_hostname(self, ip):
        """Try to resolve a device hostname."""

        try:
            return socket.gethostbyaddr(ip)[0]
        except (socket.herror, socket.gaierror, OSError):
            return "Unknown"

    def scan_network(self):
        """Discover devices on the local network."""

        network_info = self.get_local_network()

        if not network_info:
            raise RuntimeError(
                "Could not find an active private IPv4 network."
            )

        network = network_info["network"]
        local_ip = network_info["ip"]

        # Limit large networks to a /24 scan.
        if network.num_addresses > 256:
            network = ipaddress.IPv4Network(
                f"{local_ip}/24",
                strict=False
            )

        print(f"Scanning network: {network}")
        print("Please wait...\n")

        # Ping all usable addresses except our own.
        hosts = [
            str(ip)
            for ip in network.hosts()
            if str(ip) != local_ip
        ]

        online_devices = set()

        with ThreadPoolExecutor(max_workers=64) as executor:

            futures = {
                executor.submit(self.ping_device, ip): ip
                for ip in hosts
            }

            for future in as_completed(futures):

                ip = futures[future]

                try:
                    if future.result():
                        online_devices.add(ip)
                except Exception:
                    continue

        # Read ARP cache after pinging.
        arp_devices = self.get_arp_table()

        discovered = set(online_devices)

        # Add only valid host addresses from the ARP cache.
        for ip in arp_devices:

            try:
                address = ipaddress.IPv4Address(ip)

                if (
                    address in network
                    and address != network.network_address
                    and address != network.broadcast_address
                ):
                    discovered.add(ip)

            except ValueError:
                continue

        # Always include this computer.
        discovered.add(local_ip)

        devices = []

        for ip in sorted(
            discovered,
            key=lambda item: int(ipaddress.IPv4Address(item))
        ):

            arp_info = arp_devices.get(ip, {})

            mac = arp_info.get("mac", "Unknown")

            if ip == local_ip:
                hostname = socket.gethostname()
                status = "Online"

            else:
                hostname = self.get_hostname(ip)

                if ip in online_devices:
                    status = "Online"
                else:
                    status = "ARP discovered"

            devices.append({
                "ip": ip,
                "mac": mac,
                "hostname": hostname,
                "status": status
            })

        return {
            "network": str(network),
            "interface": network_info["interface"],
            "local_ip": local_ip,
            "total": len(devices),
            "devices": devices
        }


if __name__ == "__main__":

    scanner = DeviceDiscovery()

    try:
        result = scanner.scan_network()

        print("=" * 85)
        print("NETWORK DEVICE DISCOVERY")
        print("=" * 85)

        print(f"Local IP: {result['local_ip']}")
        print(f"Interface: {result['interface']}")
        print(f"Network: {result['network']}")
        print(f"Actual devices discovered: {result['total']}")

        print("\nDISCOVERED DEVICES")
        print("-" * 85)

        print(
            f"{'IP ADDRESS':<19}"
            f"{'MAC ADDRESS':<20}"
            f"{'HOSTNAME':<27}"
            f"{'STATUS'}"
        )

        print("-" * 85)

        for device in result["devices"]:

            print(
                f"{device['ip']:<19}"
                f"{device['mac']:<20}"
                f"{device['hostname']:<27}"
                f"{device['status']}"
            )

        print("-" * 85)

    except Exception as error:
        print(f"\n[ERROR] {error}")
