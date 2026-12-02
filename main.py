
import sys

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QTabWidget,
)

from ui.dashboard import Dashboard
from ui.security_panel import SecurityPanel
from ui.device_panel import DevicePanel


class NetworkIntelligencePlatform(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Network Intelligence Platform")
        self.resize(1400, 900)
        self.setMinimumSize(1100, 700)

        self.tabs = QTabWidget()

        self.tabs.addTab(Dashboard(), "Network Overview")
        self.tabs.addTab(SecurityPanel(), "Security Center")
        self.tabs.addTab(DevicePanel(), "Device Discovery")

        self.setCentralWidget(self.tabs)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #0b1120;
            }

            QTabWidget::pane {
                border: 1px solid #263449;
                background-color: #0b1120;
            }

            QTabBar::tab {
                background-color: #172338;
                color: #a9b8cc;
                padding: 13px 24px;
                margin-right: 4px;
                font-size: 13px;
                font-weight: bold;
            }

            QTabBar::tab:selected {
                background-color: #087fbd;
                color: white;
            }

            QTabBar::tab:hover {
                background-color: #24405e;
            }
        """)


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = NetworkIntelligencePlatform()
    window.show()

    sys.exit(app.exec())
