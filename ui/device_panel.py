
import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox
)

from core.device_discovery import DeviceDiscovery


class ScanWorker(QThread):
    finished_scan = Signal(dict)
    failed_scan = Signal(str)

    def run(self):
        try:
            scanner = DeviceDiscovery()
            result = scanner.scan_network()
            self.finished_scan.emit(result)
        except Exception as error:
            self.failed_scan.emit(str(error))


class MetricCard(QFrame):
    def __init__(self, heading, value="--"):
        super().__init__()

        self.setObjectName("metricCard")

        layout = QVBoxLayout(self)

        self.heading = QLabel(heading)
        self.heading.setObjectName("metricHeading")

        self.value = QLabel(value)
        self.value.setObjectName("metricValue")

        layout.addWidget(self.heading)
        layout.addWidget(self.value)


class DevicePanel(QWidget):

    def __init__(self):
        super().__init__()

        self.worker = None

        self.setStyleSheet("""
            QWidget {
                background-color: #0b1120;
                color: #e5edf8;
                font-family: Segoe UI;
            }

            QFrame#metricCard {
                background-color: #172338;
                border: 1px solid #263b55;
                border-radius: 12px;
                padding: 10px;
            }

            QLabel#metricHeading {
                color: #91a5bf;
                font-size: 12px;
            }

            QLabel#metricValue {
                color: #38bdf8;
                font-size: 23px;
                font-weight: bold;
            }

            QPushButton {
                background-color: #087fbd;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 12px 22px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #0b9de5;
            }

            QPushButton:disabled {
                background-color: #334155;
                color: #94a3b8;
            }

            QTableWidget {
                background-color: #111c2e;
                alternate-background-color: #172338;
                color: #e5edf8;
                border: 1px solid #263b55;
                gridline-color: #263b55;
                border-radius: 8px;
            }

            QHeaderView::section {
                background-color: #1e3048;
                color: #b9cbe0;
                padding: 10px;
                border: none;
                font-weight: bold;
            }
        """)

        self.build_ui()

    def build_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 22, 24, 22)
        main_layout.setSpacing(18)

        title = QLabel("Network Device Discovery")
        title.setStyleSheet(
            "font-size: 25px; font-weight: bold; color: white;"
        )

        subtitle = QLabel(
            "Discover devices connected to your local network."
        )
        subtitle.setStyleSheet("color: #91a5bf; font-size: 13px;")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        cards_layout = QHBoxLayout()

        self.device_card = MetricCard("DEVICES DISCOVERED", "0")
        self.ip_card = MetricCard("YOUR LOCAL IP", "--")
        self.network_card = MetricCard("NETWORK", "--")

        cards_layout.addWidget(self.device_card)
        cards_layout.addWidget(self.ip_card)
        cards_layout.addWidget(self.network_card)

        main_layout.addLayout(cards_layout)

        action_layout = QHBoxLayout()

        self.scan_button = QPushButton("SCAN NETWORK")
        self.scan_button.clicked.connect(self.start_scan)

        self.status_label = QLabel("Ready to scan")
        self.status_label.setStyleSheet(
            "color: #91a5bf; font-size: 13px;"
        )

        action_layout.addWidget(self.scan_button)
        action_layout.addWidget(self.status_label)
        action_layout.addStretch()

        main_layout.addLayout(action_layout)

        self.table = QTableWidget(0, 4)

        self.table.setHorizontalHeaderLabels([
            "IP ADDRESS",
            "MAC ADDRESS",
            "HOSTNAME",
            "STATUS"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        self.table.verticalHeader().setVisible(False)

        main_layout.addWidget(self.table)

        footer = QLabel(
            "Network Intelligence Platform  |  Device Discovery"
        )
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet(
            "color: #64748b; padding: 8px; font-size: 11px;"
        )

        main_layout.addWidget(footer)

    def start_scan(self):

        self.scan_button.setDisabled(True)
        self.scan_button.setText("SCANNING...")
        self.status_label.setText("Discovering network devices...")

        self.worker = ScanWorker()
        self.worker.finished_scan.connect(self.display_results)
        self.worker.failed_scan.connect(self.show_error)
        self.worker.start()

    def display_results(self, result):

        self.table.setRowCount(0)

        for device in result["devices"]:

            row = self.table.rowCount()
            self.table.insertRow(row)

            values = [
                device["ip"],
                device["mac"],
                device["hostname"],
                device["status"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignCenter)

                if column == 3:
                    if value == "Online":
                        item.setForeground(Qt.green)
                    else:
                        item.setForeground(Qt.yellow)

                self.table.setItem(row, column, item)

        self.device_card.value.setText(str(result["total"]))
        self.ip_card.value.setText(result["local_ip"])
        self.network_card.value.setText(result["network"])

        self.status_label.setText(
            f"Scan completed | Interface: {result['interface']}"
        )

        self.scan_button.setDisabled(False)
        self.scan_button.setText("SCAN AGAIN")

    def show_error(self, message):

        self.status_label.setText("Scan failed")
        self.scan_button.setDisabled(False)
        self.scan_button.setText("RETRY SCAN")

        QMessageBox.warning(
            self,
            "Device Discovery Error",
            message
        )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = DevicePanel()
    window.resize(1100, 700)
    window.show()

    sys.exit(app.exec())
