
# Network Intelligence Platform

A Python-based desktop application for real-time network monitoring, device discovery, and basic security observation.

## Features

- Live network upload and download monitoring
- Network traffic visualization
- CPU and RAM monitoring
- Active network connection monitoring
- Suspicious connection observations
- Local network device discovery
- Dark-themed desktop interface
- Multiple dashboard panels

## Technologies Used

- Python
- PySide6
- psutil
- Matplotlib
- Pandas

## Project Structure

```text
network-intelligence-platform/
├── core/
│   ├── network_monitor.py
│   ├── threat_detector.py
│   └── device_discovery.py
├── ui/
│   ├── dashboard.py
│   ├── security_panel.py
│   └── device_panel.py
├── main.py
├── requirements.txt
└── .gitignore
```

## Installation

1. Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/network-intelligence-platform.git
```

2. Open the project directory:

```bash
cd network-intelligence-platform
```

3. Create a virtual environment:

```bash
python -m venv .venv
```

4. Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
python main.py
```

## Important Notes

- Device discovery is designed for local networks you own or are authorized to monitor.
- Some devices may not respond to ping.
- Security observations are indicators for investigation, not proof of malicious activity.

## Future Improvements

- Network security reports
- Device history and tracking
- Connection search and filtering
- Traffic analytics and exportable reports
- Improved threat detection

## Author

Developed as a Python networking and cybersecurity learning project.
