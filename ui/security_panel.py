
import sys
from pathlib import Path

# Allow imports from the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import psutil

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)


class SecurityPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        from core.threat_detector import ThreatDetector

        self.detector = ThreatDetector()
        self.init_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_security)
        self.timer.start(5000)

        self.refresh_security()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        title = QLabel("NETWORK SECURITY")
        title.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #e5e7eb;"
        )
        layout.addWidget(title)

        subtitle = QLabel(
            "Live observations from your network connections"
        )
        subtitle.setStyleSheet("color: #9ca3af; font-size: 12px;")
        layout.addWidget(subtitle)

        # Summary cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)

        self.total_value = self.create_card(
            cards_layout, "TOTAL OBSERVATIONS", "#38bdf8"
        )
        self.review_value = self.create_card(
            cards_layout, "NEEDS REVIEW", "#f59e0b"
        )
        self.info_value = self.create_card(
            cards_layout, "INFORMATIONAL", "#a78bfa"
        )

        layout.addLayout(cards_layout)

        # Alert table
        table_title = QLabel("Security observations")
        table_title.setStyleSheet(
            "font-size: 15px; font-weight: bold; color: #e5e7eb;"
        )
        layout.addWidget(table_title)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Time",
            "Severity",
            "Alert",
            "Process",
            "PID",
            "Port",
            "Address",
            "Details",
        ])

        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setWordWrap(True)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            7, QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.table)

        self.status_label = QLabel("Waiting for security scan...")
        self.status_label.setStyleSheet(
            "color: #9ca3af; font-size: 11px;"
        )
        layout.addWidget(self.status_label)

        self.setStyleSheet("""
            QWidget {
                background-color: #0b1220;
                color: #e5e7eb;
                font-family: Segoe UI;
            }

            QFrame#statCard {
                background-color: #151f30;
                border: 1px solid #263449;
                border-radius: 10px;
            }

            QTableWidget {
                background-color: #111b2b;
                alternate-background-color: #172235;
                color: #e5e7eb;
                border: 1px solid #263449;
                border-radius: 8px;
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

    def create_card(self, layout, title, accent):
        card = QFrame()
        card.setObjectName("statCard")
        card.setMinimumHeight(85)

        card_layout = QVBoxLayout(card)

        heading = QLabel(title)
        heading.setStyleSheet(
            "color: #9ca3af; font-size: 10px; font-weight: bold;"
        )

        value = QLabel("0")
        value.setStyleSheet(
            f"color: {accent}; font-size: 25px; font-weight: bold;"
        )

        card_layout.addWidget(heading)
        card_layout.addWidget(value)

        layout.addWidget(card)
        return value

    def refresh_security(self):
        try:
            connections = psutil.net_connections(kind="inet")
            alerts = self.detector.analyze_connections(connections)
            summary = self.detector.get_summary()

            self.total_value.setText(str(summary["total"]))
            self.review_value.setText(str(summary["review"]))
            self.info_value.setText(str(summary["info"]))

            self.table.setRowCount(len(alerts))

            severity_colors = {
                "REVIEW": "#fbbf24",
                "INFO": "#a78bfa",
            }

            for row, alert in enumerate(alerts):
                values = [
                    alert["time"],
                    alert["severity"],
                    alert["title"],
                    alert["process"],
                    str(alert["pid"] or "-"),
                    str(alert["port"] or "-"),
                    alert["address"] or "-",
                    alert["details"],
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setToolTip(value)

                    if column == 1:
                        item.setForeground(
                            Qt.GlobalColor.white
                        )
                        item.setBackground(
                            __import__(
                                "PySide6.QtGui",
                                fromlist=["QColor"]
                            ).QColor(
                                severity_colors.get(
                                    alert["severity"], "#64748b"
                                )
                            )
                        )

                    self.table.setItem(row, column, item)

            self.status_label.setText(
                f"Last scan: {psutil.datetime.datetime.now().strftime('%H:%M:%S')}"
                if hasattr(psutil, "datetime")
                else f"Security scan complete | {len(connections)} connections checked"
            )

        except psutil.AccessDenied:
            self.status_label.setText(
                "Some connection information requires administrator access."
            )
        except Exception as error:
            self.status_label.setText(f"Scan error: {error}")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = SecurityPanel()
    window.setWindowTitle("Network Intelligence - Security Monitor")
    window.resize(1200, 650)
    window.show()

    sys.exit(app.exec())
