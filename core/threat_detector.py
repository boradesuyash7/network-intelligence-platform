
import ipaddress
import psutil
from datetime import datetime


class ThreatDetector:
    """
    Basic network security detector.

    Identifies unusual listening ports and unusual remote connections.
    Alerts are observations, not proof of malicious activity.
    """

    COMMON_REMOTE_PORTS = {
        20, 21, 22, 25, 53, 80, 110, 123, 143,
        443, 465, 587, 993, 995, 5228, 8080, 8443
    }

    COMMON_LISTENING_PORTS = {
        53, 80, 135, 139, 443, 445, 3389,
        3306, 33060, 5432, 8080, 8443
    }

    DYNAMIC_PORT_START = 49152
    DYNAMIC_PORT_END = 65535

    def __init__(self):
        self.alerts = []

    @staticmethod
    def get_process_name(pid):
        if not pid:
            return "Unknown"

        try:
            return psutil.Process(pid).name()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return "Unknown"

    @staticmethod
    def is_public_ip(address):
        try:
            ip = ipaddress.ip_address(address)
            return ip.is_global
        except ValueError:
            return False

    def create_alert(self, severity, title, details,
                     process, pid, port, address):
        # Avoid duplicate alerts for the same process and endpoint.
        key = (severity, title, pid, port, address)

        if any(alert["_key"] == key for alert in self.alerts):
            return

        self.alerts.append({
            "_key": key,
            "time": datetime.now().strftime("%H:%M:%S"),
            "severity": severity,
            "title": title,
            "details": details,
            "process": process,
            "pid": pid,
            "port": port,
            "address": address
        })

    def analyze_connections(self, connections=None):
        self.alerts = []

        if connections is None:
            try:
                connections = psutil.net_connections(kind="inet")
            except psutil.AccessDenied:
                return []

        for conn in connections:
            pid = conn.pid
            process = self.get_process_name(pid)

            local_address = (
                conn.laddr.ip if conn.laddr else ""
            )
            local_port = (
                conn.laddr.port if conn.laddr else 0
            )

            remote_address = (
                conn.raddr.ip if conn.raddr else ""
            )
            remote_port = (
                conn.raddr.port if conn.raddr else 0
            )

            # Check listening services.
            if conn.status == psutil.CONN_LISTEN:
                wildcard = local_address in {"0.0.0.0", "::", "::0"}

                dynamic_port = (
                    self.DYNAMIC_PORT_START
                    <= local_port
                    <= self.DYNAMIC_PORT_END
                )

                if (
                    wildcard
                    and local_port not in self.COMMON_LISTENING_PORTS
                    and not dynamic_port
                ):
                    self.create_alert(
                        "REVIEW",
                        "Unusual listening port",
                        (
                            f"{process} is listening on "
                            f"{local_address}:{local_port}. "
                            "Verify whether this service needs "
                            "network access."
                        ),
                        process,
                        pid,
                        local_port,
                        local_address
                    )

            # Check connections to public IP addresses.
            if remote_address and self.is_public_ip(remote_address):
                if remote_port not in self.COMMON_REMOTE_PORTS:
                    self.create_alert(
                        "INFO",
                        "Uncommon remote port",
                        (
                            f"{process} has a connection to "
                            f"{remote_address}:{remote_port}."
                        ),
                        process,
                        pid,
                        remote_port,
                        remote_address
                    )

        return self.alerts

    def get_summary(self):
        return {
            "total": len(self.alerts),
            "review": sum(
                1 for a in self.alerts
                if a["severity"] == "REVIEW"
            ),
            "info": sum(
                1 for a in self.alerts
                if a["severity"] == "INFO"
            )
        }


if __name__ == "__main__":
    detector = ThreatDetector()
    alerts = detector.analyze_connections()

    print("\nNETWORK SECURITY SCAN")
    print("=" * 55)

    summary = detector.get_summary()

    print(f"Connections analyzed: {len(psutil.net_connections(kind='inet'))}")
    print(f"Total observations: {summary['total']}")
    print(f"Review alerts: {summary['review']}")
    print(f"Informational alerts: {summary['info']}")

    for alert in alerts:
        print(f"\n[{alert['severity']}] {alert['title']}")
        print(f"Process: {alert['process']}")
        print(f"PID: {alert['pid']}")
        print(f"Details: {alert['details']}")

    print("\nScan complete.")
