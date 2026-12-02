
import sys
from collections import deque

import psutil

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QScrollArea,
    QSizePolicy,
)

from core.network_monitor import NetworkMonitor


# ---------------------------------------------------------
# TRAFFIC GRAPH
# ---------------------------------------------------------

class TrafficGraph(QWidget):

    def __init__(self):
        super().__init__()

        self.download_history = deque([0] * 40, maxlen=40)
        self.upload_history = deque([0] * 40, maxlen=40)

        self.setMinimumHeight(300)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

    def add_data(self, download, upload):
        self.download_history.append(download)
        self.upload_history.append(upload)
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor("#111b2b"))

        width = self.width()
        height = self.height()

        left = 65
        right = width - 25
        top = 35
        bottom = height - 45

        graph_width = right - left
        graph_height = bottom - top

        painter.setPen(QColor("#263449"))
        painter.setFont(QFont("Segoe UI", 9))

        # Graph title
        painter.setPen(QColor("#e5e7eb"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 23, "LIVE NETWORK TRAFFIC")

        # Grid lines
        painter.setPen(QPen(QColor("#263449"), 1))

        for i in range(5):
            y = top + (graph_height * i / 4)
            painter.drawLine(
                int(left), int(y),
                int(right), int(y)
            )

        # Determine graph scale
        max_value = max(
            max(self.download_history),
            max(self.upload_history),
            1024
        )

        max_value *= 1.2

        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 8))

        for i in range(5):
            value = max_value * (4 - i) / 4
            y = top + (graph_height * i / 4)

            label = self.format_speed(value)
            painter.drawText(
                5, int(y + 4), 55, 15,
                Qt.AlignmentFlag.AlignRight,
                label
            )

        # Draw traffic lines
        def draw_line(history, color):

            points = []

            for i, value in enumerate(history):
                x = left + (
                    graph_width * i / (len(history) - 1)
                )

                y = bottom - (
                    (value / max_value) * graph_height
                )

                points.append(QPoint(int(x), int(y)))

            painter.setPen(
                QPen(QColor(color), 2.5)
            )

            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i + 1])

        draw_line(
            self.download_history,
            "#38bdf8"
        )

        draw_line(
            self.upload_history,
            "#a78bfa"
        )

        # Legend
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(25, height - 12, "● Download")

        painter.setPen(QColor("#a78bfa"))
        painter.drawText(125, height - 12, "● Upload")

    @staticmethod
    def format_speed(value):

        if value >= 1024 * 1024:
            return f"{value / (1024 * 1024):.1f} MB/s"

        if value >= 1024:
            return f"{value / 1024:.1f} KB/s"

        return f"{value:.0f} B/s"


# ---------------------------------------------------------
# STAT CARD
# ---------------------------------------------------------

class StatCard(QFrame):

    def __init__(self, title, color):

        super().__init__()

        self.setObjectName("statCard")
        self.setMinimumHeight(105)

        layout = QVBoxLayout(self)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            "color: #94a3b8; font-size: 11px; font-weight: bold;"
        )

        self.value_label = QLabel("0")
        self.value_label.setStyleSheet(
            f"color: {color}; font-size: 25px; font-weight: bold;"
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value):
        self.value_label.setText(str(value))


# ---------------------------------------------------------
# MAIN NETWORK DASHBOARD
# ---------------------------------------------------------

class Dashboard(QWidget):

    def __init__(self):

        super().__init__()

        self.monitor = NetworkMonitor()

        self.init_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_dashboard)
        self.timer.start(1000)

        self.refresh_dashboard()

    # -----------------------------------------------------
    # UI SETUP
    # -----------------------------------------------------

    def init_ui(self):

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        root_layout.addWidget(scroll)

        content = QWidget()
        main_layout = QVBoxLayout(content)

        main_layout.setContentsMargins(22, 20, 22, 25)
        main_layout.setSpacing(18)

        scroll.setWidget(content)

        # Header
        header = QHBoxLayout()

        title = QLabel("NETWORK OVERVIEW")
        title.setStyleSheet(
            "font-size: 23px; font-weight: bold; color: #e5e7eb;"
        )

        self.connection_status = QLabel("● MONITORING")
        self.connection_status.setStyleSheet(
            "color: #34d399; font-weight: bold;"
        )

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.connection_status)

        main_layout.addLayout(header)

        self.device_label = QLabel("Loading system information...")
        self.device_label.setStyleSheet(
            "color: #94a3b8; font-size: 12px;"
        )

        main_layout.addWidget(self.device_label)

        # Network statistics cards
        cards = QGridLayout()
        cards.setSpacing(14)

        self.download_card = StatCard(
            "DOWNLOAD SPEED", "#38bdf8"
        )

        self.upload_card = StatCard(
            "UPLOAD SPEED", "#a78bfa"
        )

        self.total_download_card = StatCard(
            "TOTAL DOWNLOADED", "#34d399"
        )

        self.total_upload_card = StatCard(
            "TOTAL UPLOADED", "#fbbf24"
        )

        cards.addWidget(self.download_card, 0, 0)
        cards.addWidget(self.upload_card, 0, 1)
        cards.addWidget(self.total_download_card, 0, 2)
        cards.addWidget(self.total_upload_card, 0, 3)

        main_layout.addLayout(cards)

        # Large graph
        graph_frame = QFrame()
        graph_frame.setObjectName("panel")

        graph_layout = QVBoxLayout(graph_frame)
        graph_layout.setContentsMargins(12, 12, 12, 12)

        self.graph = TrafficGraph()

        graph_layout.addWidget(self.graph)

        main_layout.addWidget(graph_frame)

        # CPU and RAM
        resource_frame = QFrame()
        resource_frame.setObjectName("panel")

        resource_layout = QVBoxLayout(resource_frame)

        resource_title = QLabel("SYSTEM PERFORMANCE")
        resource_title.setStyleSheet(
            "font-size: 15px; font-weight: bold;"
        )

        resource_layout.addWidget(resource_title)

        self.cpu_label = QLabel("CPU Usage: 0%")
        self.cpu_bar = QProgressBar()
        self.cpu_bar.setRange(0, 100)
        self.cpu_bar.setValue(0)

        self.ram_label = QLabel("RAM Usage: 0%")
        self.ram_bar = QProgressBar()
        self.ram_bar.setRange(0, 100)
        self.ram_bar.setValue(0)

        resource_layout.addWidget(self.cpu_label)
        resource_layout.addWidget(self.cpu_bar)
        resource_layout.addWidget(self.ram_label)
        resource_layout.addWidget(self.ram_bar)

        main_layout.addWidget(resource_frame)

        # Network interfaces
        interface_frame = QFrame()
        interface_frame.setObjectName("panel")

        interface_layout = QVBoxLayout(interface_frame)

        interface_title = QLabel("NETWORK INTERFACES")
        interface_title.setStyleSheet(
            "font-size: 15px; font-weight: bold;"
        )

        interface_layout.addWidget(interface_title)

        self.interface_table = QTableWidget()
        self.interface_table.setColumnCount(4)

        self.interface_table.setHorizontalHeaderLabels([
            "Interface",
            "IPv4 Address",
            "IPv6 Address",
            "Status"
        ])

        self.configure_table(self.interface_table)
        interface_layout.addWidget(self.interface_table)

        main_layout.addWidget(interface_frame)

        # Active connections
        connection_frame = QFrame()
        connection_frame.setObjectName("panel")

        connection_layout = QVBoxLayout(connection_frame)

        connection_title = QLabel("ACTIVE NETWORK CONNECTIONS")
        connection_title.setStyleSheet(
            "font-size: 15px; font-weight: bold;"
        )

        connection_layout.addWidget(connection_title)

        self.connection_table = QTableWidget()
        self.connection_table.setColumnCount(6)

        self.connection_table.setHorizontalHeaderLabels([
            "Protocol",
            "Local Address",
            "Local Port",
            "Remote Address",
            "Remote Port",
            "Status"
        ])

        self.configure_table(self.connection_table)

        connection_layout.addWidget(self.connection_table)

        main_layout.addWidget(connection_frame)

        # Footer
        self.footer = QLabel("Initializing network monitor...")
        self.footer.setStyleSheet(
            "color: #64748b; font-size: 11px;"
        )

        main_layout.addWidget(self.footer)

        self.setStyleSheet("""
            QWidget {
                background-color: #0b1220;
                color: #e5e7eb;
                font-family: Segoe UI;
            }

            QFrame#panel {
                background-color: #111b2b;
                border: 1px solid #263449;
                border-radius: 10px;
            }

            QFrame#statCard {
                background-color: #151f30;
                border: 1px solid #263449;
                border-radius: 10px;
            }

            QProgressBar {
                background-color: #263449;
                border: none;
                border-radius: 5px;
                height: 12px;
                text-align: center;
            }

            QProgressBar::chunk {
                background-color: #38bdf8;
                border-radius: 5px;
            }

            QTableWidget {
                background-color: #111b2b;
                alternate-background-color: #172235;
                color: #e5e7eb;
                border: 1px solid #263449;
                gridline-color: #263449;
                selection-background-color: #263e5c;
            }

            QHeaderView::section {
                background-color: #1b2a40;
                color: #cbd5e1;
                padding: 9px;
                border: none;
                font-weight: bold;
            }
        """)

    # -----------------------------------------------------
    # TABLE CONFIGURATION
    # -----------------------------------------------------

    @staticmethod
    def configure_table(table):

        table.setAlternatingRowColors(True)

        table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        table.verticalHeader().setVisible(False)

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        table.setMinimumHeight(180)

    # -----------------------------------------------------
    # FORMATTING
    # -----------------------------------------------------

    @staticmethod
    def format_bytes(value):

        value = float(value or 0)

        for unit in ["B", "KB", "MB", "GB", "TB"]:

            if value < 1024:
                return f"{value:.2f} {unit}"

            value /= 1024

        return f"{value:.2f} PB"

    @staticmethod
    def format_speed(value):

        value = float(value or 0)

        if value >= 1024 * 1024:
            return f"{value / (1024 * 1024):.2f} MB/s"

        if value >= 1024:
            return f"{value / 1024:.2f} KB/s"

        return f"{value:.0f} B/s"

    @staticmethod
    def get_field(item, field, default=""):

        if isinstance(item, dict):
            return item.get(field, default)

        return getattr(item, field, default)

    # -----------------------------------------------------
    # REFRESH DASHBOARD
    # -----------------------------------------------------

    def refresh_dashboard(self):

        try:

            info = self.monitor.get_system_info()
            stats = self.monitor.get_network_stats()
            interfaces = self.monitor.get_interfaces()
            connections = self.monitor.get_connections()

            hostname = info.get("hostname", "Unknown")
            local_ip = info.get("local_ip", "Unknown")

            self.device_label.setText(
                f"DEVICE: {hostname}     |     LOCAL IP: {local_ip}"
            )

            # Network speeds
            download = stats.get("download_speed", 0)
            upload = stats.get("upload_speed", 0)

            self.download_card.set_value(
                self.format_speed(download)
            )

            self.upload_card.set_value(
                self.format_speed(upload)
            )

            self.total_download_card.set_value(
                self.format_bytes(stats.get("total_downloaded", 0))
            )

            self.total_upload_card.set_value(
                self.format_bytes(stats.get("total_uploaded", 0))
            )

            # Graph
            self.graph.add_data(download, upload)

            # CPU and RAM
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent

            self.cpu_label.setText(f"CPU Usage: {cpu:.1f}%")
            self.cpu_bar.setValue(int(cpu))

            self.ram_label.setText(f"RAM Usage: {ram:.1f}%")
            self.ram_bar.setValue(int(ram))

            # Network interfaces
            self.interface_table.setRowCount(len(interfaces))

            for row, interface in enumerate(interfaces):

                values = [
                    self.get_field(interface, "name", "Unknown"),
                    self.get_field(interface, "ipv4", "-"),
                    self.get_field(interface, "ipv6", "-"),
                    (
                        "CONNECTED"
                        if self.get_field(interface, "is_up", False)
                        else "DISCONNECTED"
                    )
                ]

                for column, value in enumerate(values):

                    item = QTableWidgetItem(str(value))
                    self.interface_table.setItem(
                        row, column, item
                    )

            # Active connections
            visible_connections = connections[:30]

            self.connection_table.setRowCount(
                len(visible_connections)
            )

            for row, connection in enumerate(visible_connections):

                values = [
                    self.get_field(connection, "protocol", "-"),
                    self.get_field(connection, "local_address", "-"),
                    self.get_field(connection, "local_port", "-"),
                    self.get_field(connection, "remote_address", "-"),
                    self.get_field(connection, "remote_port", "-"),
                    self.get_field(connection, "status", "-")
                ]

                for column, value in enumerate(values):

                    item = QTableWidgetItem(str(value))
                    self.connection_table.setItem(
                        row, column, item
                    )

            self.footer.setText(
                f"Monitoring active | "
                f"{len(interfaces)} interfaces | "
                f"{len(connections)} connections | "
                f"Showing up to 30 connections"
            )

            self.connection_status.setText("● MONITORING")

        except Exception as error:

            self.connection_status.setText("● MONITOR ERROR")
            self.connection_status.setStyleSheet(
                "color: #f87171; font-weight: bold;"
            )

            self.footer.setText(
                f"Dashboard error: {error}"
            )


# ---------------------------------------------------------
# STANDALONE TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = QMainWindow()
    window.setWindowTitle("Network Intelligence - Network Overview")
    window.resize(1450, 950)

    dashboard = Dashboard()

    window.setCentralWidget(dashboard)
    window.show()

    sys.exit(app.exec())
