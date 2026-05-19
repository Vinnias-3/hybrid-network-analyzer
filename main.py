#!/usr/bin/env python3
"""
HYBRID NETWORK ANALYZER - Complete Network Mapping Tool
"""

import sys
import os
import subprocess
import socket
import netifaces
import psutil
import requests
import threading
import time
from datetime import datetime

try:
    from PyQt5.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QLabel, QTextEdit, QGroupBox, QMessageBox, QStatusBar,
        QProgressBar, QSplitter
    )
    from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize
    from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QPainter, QPen, QBrush
    HAS_PYQT = True
except:
    HAS_PYQT = False
    print("PyQt5 not installed")


class NetworkScanner(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    device_found = pyqtSignal(dict)
    finished = pyqtSignal(list)
    
    def __init__(self):
        super().__init__()
        self.stop_flag = False
    
    def stop(self):
        self.stop_flag = True
    
    def get_local_ip(self):
        """Get the local IP address"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def get_network_info(self):
        """Get complete system network information"""
        info = {}
        
        # Hostname
        info['hostname'] = socket.gethostname()
        
        # IP Addresses
        info['ips'] = []
        for interface in netifaces.interfaces():
            addrs = netifaces.ifaddresses(interface)
            if netifaces.AF_INET in addrs:
                for addr in addrs[netifaces.AF_INET]:
                    if not addr['addr'].startswith('127.'):
                        info['ips'].append({
                            'interface': interface,
                            'ip': addr['addr']
                        })
        
        # MAC Addresses
        info['macs'] = []
        for interface in netifaces.interfaces():
            addrs = netifaces.ifaddresses(interface)
            if netifaces.AF_LINK in addrs:
                for addr in addrs[netifaces.AF_LINK]:
                    if addr.get('addr') != '00:00:00:00:00:00':
                        info['macs'].append({
                            'interface': interface,
                            'mac': addr.get('addr', '')
                        })
        
        # CPU
        info['cpu'] = {
            'cores': psutil.cpu_count(),
            'usage': psutil.cpu_percent()
        }
        
        # RAM
        mem = psutil.virtual_memory()
        info['ram'] = {
            'total': round(mem.total / (1024**3), 2),
            'available': round(mem.available / (1024**3), 2),
            'percent': mem.percent
        }
        
        # Gateway
        gateways = netifaces.gateways()
        info['gateway'] = gateways.get('default', {}).get(netifaces.AF_INET, [None])[0]
        
        # Local IP
        info['local_ip'] = self.get_local_ip()
        
        return info
    
    def get_isp_info(self):
        """Get ISP information"""
        try:
            response = requests.get('https://ipapi.co/json/', timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {
                    'ip': data.get('ip', 'Unknown'),
                    'isp': data.get('org', 'Unknown'),
                    'country': data.get('country_name', 'Unknown'),
                    'city': data.get('city', 'Unknown'),
                    'asn': data.get('asn', 'Unknown')
                }
        except:
            pass
        return {'ip': 'Unknown', 'isp': 'Unknown', 'country': 'Unknown', 'city': 'Unknown', 'asn': 'Unknown'}
    
    def get_connection_type(self):
        """Determine if connection is WiFi or Ethernet"""
        try:
            result = subprocess.run(['iwgetid'], capture_output=True, text=True)
            if result.returncode == 0 and result.stdout.strip():
                return 'wifi'
        except:
            pass
        return 'ethernet'
    
    def get_router_info(self):
        """Get router information"""
        gateway = self.get_network_info().get('gateway', 'Unknown')
        router_info = {'ip': gateway, 'name': 'Router', 'mac': 'Unknown'}
        
        try:
            # Try to get router hostname
            import subprocess
            result = subprocess.run(['arp', '-n', gateway], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            for line in lines:
                if gateway in line:
                    parts = line.split()
                    if len(parts) >= 3:
                        router_info['mac'] = parts[2]
                    break
        except:
            pass
        
        return router_info
    
    def scan_network(self):
        """Scan network for devices"""
        devices = []
        local_ip = self.get_local_ip()
        ip_parts = local_ip.split('.')
        subnet = f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}."
        
        for i in range(1, 255):
            if self.stop_flag:
                break
            target_ip = subnet + str(i)
            self.status.emit(f"Scanning: {target_ip}")
            self.progress.emit(int((i / 254) * 100))
            
            result = subprocess.run(['ping', '-c', '1', '-W', '1', target_ip], 
                                   capture_output=True, text=True, timeout=2)
            
            if result.returncode == 0:
                try:
                    hostname = socket.gethostbyaddr(target_ip)[0]
                except:
                    hostname = target_ip
                
                device = {
                    'ip': target_ip,
                    'hostname': hostname,
                    'type': self.guess_device_type(hostname)
                }
                devices.append(device)
                self.device_found.emit(device)
            
            time.sleep(0.03)
        
        return devices
    
    def guess_device_type(self, hostname):
        hostname_lower = hostname.lower()
        if 'phone' in hostname_lower or 'iphone' in hostname_lower:
            return 'phone'
        elif 'tv' in hostname_lower:
            return 'tv'
        elif 'tablet' in hostname_lower or 'ipad' in hostname_lower:
            return 'tablet'
        else:
            return 'computer'
    
    def run(self):
        # System info
        self.status.emit("Getting system information...")
        self.progress.emit(10)
        system_info = self.get_network_info()
        self.device_found.emit({'type': 'system', 'data': system_info})
        
        # ISP info
        self.status.emit("Getting ISP information...")
        self.progress.emit(20)
        isp_info = self.get_isp_info()
        self.device_found.emit({'type': 'isp', 'data': isp_info})
        
        # Router info
        self.status.emit("Identifying router...")
        self.progress.emit(30)
        router_info = self.get_router_info()
        self.device_found.emit({'type': 'router', 'data': router_info})
        
        # Connection type
        self.status.emit("Detecting connection type...")
        self.progress.emit(40)
        conn_type = self.get_connection_type()
        self.device_found.emit({'type': 'connection', 'data': conn_type})
        
        # Scan network
        self.status.emit("Scanning network for devices...")
        self.progress.emit(50)
        devices = self.scan_network()
        
        self.status.emit("Analysis complete!")
        self.progress.emit(100)
        self.finished.emit(devices)


class NetworkCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(500)
        self.devices = []
        self.connection_type = 'ethernet'
        self.setAutoFillBackground(True)
    
    def update_network(self, devices, connection_type):
        self.devices = devices
        self.connection_type = connection_type
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Background
        painter.fillRect(self.rect(), QColor(10, 10, 25))
        
        # Grid
        grid_pen = QPen(QColor(0, 80, 120, 60))
        grid_pen.setWidth(1)
        painter.setPen(grid_pen)
        for y in range(0, self.height(), 40):
            painter.drawLine(0, y, self.width(), y)
        for x in range(0, self.width(), 40):
            painter.drawLine(x, 0, x, self.height())
        
        # Draw connection lines between devices
        for i, dev1 in enumerate(self.devices):
            for j, dev2 in enumerate(self.devices):
                if i < j:
                    x1 = dev1.get('x', 100)
                    y1 = dev1.get('y', 100)
                    x2 = dev2.get('x', 100)
                    y2 = dev2.get('y', 100)
                    
                    if self.connection_type == 'wifi':
                        line_pen = QPen(QColor(0, 200, 255), 2)
                        line_pen.setStyle(Qt.DashLine)
                    else:
                        line_pen = QPen(QColor(255, 80, 80), 3)
                        line_pen.setStyle(Qt.SolidLine)
                    
                    painter.setPen(line_pen)
                    painter.drawLine(x1, y1, x2, y2)
        
        # Draw devices
        for device in self.devices:
            x = device.get('x', 100)
            y = device.get('y', 100)
            dtype = device.get('type', 'computer')
            name = device.get('name', 'Device')[:18]
            
            # Shadow
            painter.setBrush(QBrush(QColor(0, 0, 0, 80)))
            painter.drawEllipse(x-22, y-22, 44, 44)
            
            if dtype == 'computer' or dtype == 'laptop':
                painter.setBrush(QBrush(QColor(35, 35, 55)))
                painter.drawRoundedRect(x-22, y-16, 44, 32, 6, 6)
                painter.setBrush(QBrush(QColor(0, 180, 255)))
                painter.drawRect(x-18, y-8, 36, 5)
                painter.setBrush(QBrush(QColor(200, 200, 200)))
                painter.drawRect(x-6, y-2, 12, 3)
                
            elif dtype == 'router':
                painter.setBrush(QBrush(QColor(60, 40, 40)))
                painter.drawEllipse(x-18, y-18, 36, 36)
                painter.setBrush(QBrush(QColor(255, 100, 100)))
                painter.drawEllipse(x-9, y-9, 18, 18)
                painter.drawLine(x-12, y-22, x-18, y-32)
                painter.drawLine(x+12, y-22, x+18, y-32)
                
            elif dtype == 'isp':
                painter.setBrush(QBrush(QColor(40, 70, 100)))
                painter.drawEllipse(x-22, y-18, 44, 36)
                painter.drawEllipse(x-15, y-25, 30, 25)
                painter.setBrush(QBrush(QColor(100, 180, 255)))
                painter.drawEllipse(x-12, y-15, 24, 20)
                
            elif dtype == 'phone':
                painter.setBrush(QBrush(QColor(40, 60, 40)))
                painter.drawRoundedRect(x-10, y-22, 20, 44, 6, 6)
                painter.setBrush(QBrush(QColor(0, 200, 100)))
                painter.drawEllipse(x-3, y-2, 6, 6)
                
            elif dtype == 'tv':
                painter.setBrush(QBrush(QColor(50, 50, 50)))
                painter.drawRect(x-22, y-16, 44, 32)
                painter.setBrush(QBrush(QColor(0, 150, 150)))
                painter.drawRect(x-18, y-10, 36, 20)
                
            else:
                painter.setBrush(QBrush(QColor(45, 45, 65)))
                painter.drawRoundedRect(x-18, y-14, 36, 28, 5, 5)
                painter.setBrush(QBrush(QColor(0, 180, 255)))
                painter.drawRect(x-14, y-6, 28, 4)
            
            # White text for name
            painter.setPen(QPen(QColor(255, 255, 255), 1))
            painter.setFont(QFont("Arial", 9, QFont.Bold))
            painter.drawText(x-50, y-32, 100, 18, Qt.AlignCenter, name)
            
            # Gray text for IP
            if device.get('ip'):
                painter.setPen(QPen(QColor(150, 150, 150), 1))
                painter.setFont(QFont("Arial", 7))
                painter.drawText(x-50, y+22, 100, 14, Qt.AlignCenter, device.get('ip')[:14])
        
        # Connection type indicator
        if self.connection_type == 'wifi':
            painter.setBrush(QBrush(QColor(0, 200, 255, 180)))
            painter.drawRoundedRect(10, 10, 130, 35, 10, 10)
            painter.setPen(QPen(QColor(0, 0, 0), 1))
            painter.setFont(QFont("Arial", 11, QFont.Bold))
            painter.drawText(15, 33, "📡 WIRELESS")
        else:
            painter.setBrush(QBrush(QColor(255, 80, 80, 180)))
            painter.drawRoundedRect(10, 10, 130, 35, 10, 10)
            painter.setPen(QPen(QColor(0, 0, 0), 1))
            painter.setFont(QFont("Arial", 11, QFont.Bold))
            painter.drawText(15, 33, "🔌 ETHERNET")


class HybridNetworkAnalyzer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.scanner = None
        self.system_info = {}
        self.isp_info = {}
        self.router_info = {}
        self.network_devices = []
        self.connection_type = 'ethernet'
        self.setup_ui()
        self.apply_theme()
    
    def setup_ui(self):
        self.setWindowTitle("HYBRID NETWORK ANALYZER")
        
        screen = QApplication.primaryScreen()
        if screen:
            screen_size = screen.availableGeometry()
            width = int(screen_size.width() * 0.9)
            height = int(screen_size.height() * 0.85)
            x = int((screen_size.width() - width) / 2)
            y = int((screen_size.height() - height) / 2)
            self.setGeometry(x, y, width, height)
        else:
            self.setGeometry(100, 100, 1400, 800)
        
        self.setMinimumSize(1100, 700)
        
        icon_path = os.path.join(os.path.dirname(__file__), 'icons', 'wolf_icon.png')
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Header
        title = QLabel("🐺 HYBRID NETWORK ANALYZER 🐺")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet("color: #00aaff;")
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        
        # Splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left Panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # System Info
        self.system_group = QGroupBox("🖥️ LOCAL SYSTEM")
        system_layout = QVBoxLayout(self.system_group)
        self.system_text = QTextEdit()
        self.system_text.setReadOnly(True)
        self.system_text.setMaximumHeight(220)
        system_layout.addWidget(self.system_text)
        left_layout.addWidget(self.system_group)
        
        # ISP Info
        self.isp_group = QGroupBox("🌐 INTERNET SERVICE PROVIDER")
        isp_layout = QVBoxLayout(self.isp_group)
        self.isp_text = QTextEdit()
        self.isp_text.setReadOnly(True)
        self.isp_text.setMaximumHeight(140)
        isp_layout.addWidget(self.isp_text)
        left_layout.addWidget(self.isp_group)
        
        # Router Info
        self.router_group = QGroupBox("📡 ROUTER")
        router_layout = QVBoxLayout(self.router_group)
        self.router_text = QTextEdit()
        self.router_text.setReadOnly(True)
        self.router_text.setMaximumHeight(100)
        router_layout.addWidget(self.router_text)
        left_layout.addWidget(self.router_group)
        
        # Devices
        self.devices_group = QGroupBox("📱 NETWORK DEVICES")
        devices_layout = QVBoxLayout(self.devices_group)
        self.devices_text = QTextEdit()
        self.devices_text.setReadOnly(True)
        devices_layout.addWidget(self.devices_text)
        left_layout.addWidget(self.devices_group)
        
        splitter.addWidget(left_panel)
        
        # Right Panel - Canvas
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        self.canvas = NetworkCanvas()
        right_layout.addWidget(self.canvas)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([int(self.width() * 0.35), int(self.width() * 0.65)])
        main_layout.addWidget(splitter)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("")
        main_layout.addWidget(self.status_label)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.scan_btn = QPushButton("▶ START NETWORK ANALYSIS")
        self.scan_btn.clicked.connect(self.start_analysis)
        self.scan_btn.setMinimumHeight(45)
        self.stop_btn = QPushButton("■ STOP")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_analysis)
        self.stop_btn.setMinimumHeight(45)
        btn_layout.addWidget(self.scan_btn)
        btn_layout.addWidget(self.stop_btn)
        main_layout.addLayout(btn_layout)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready - Click 'Start Analysis'")
    
    def start_analysis(self):
        self.scan_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        self.scanner = NetworkScanner()
        self.scanner.progress.connect(self.update_progress)
        self.scanner.status.connect(self.status_label.setText)
        self.scanner.device_found.connect(self.add_info)
        self.scanner.finished.connect(self.analysis_complete)
        self.scanner.start()
    
    def stop_analysis(self):
        if self.scanner:
            self.scanner.stop()
        self.status_label.setText("Stopped")
        self.scan_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
    
    def update_progress(self, value):
        self.progress_bar.setValue(value)
    
    def add_info(self, info):
        if info.get('type') == 'system':
            self.system_info = info.get('data', {})
            self.display_system_info()
        elif info.get('type') == 'isp':
            self.isp_info = info.get('data', {})
            self.display_isp_info()
        elif info.get('type') == 'router':
            self.router_info = info.get('data', {})
            self.display_router_info()
        elif info.get('type') == 'connection':
            self.connection_type = info.get('data', 'ethernet')
        else:
            self.network_devices.append(info)
            self.display_network_devices()
    
    def display_system_info(self):
        info = self.system_info
        text = f"""Hostname: {info.get('hostname', 'Unknown')}

IP Addresses:
"""
        for ip in info.get('ips', []):
            text += f"  • {ip.get('interface')}: {ip.get('ip')}\n"
        
        text += f"""
MAC Addresses:
"""
        for mac in info.get('macs', []):
            text += f"  • {mac.get('interface')}: {mac.get('mac')}\n"
        
        text += f"""
CPU Cores: {info.get('cpu', {}).get('cores', 'N/A')}
CPU Usage: {info.get('cpu', {}).get('usage', 0)}%

RAM Total: {info.get('ram', {}).get('total', 0)} GB
RAM Available: {info.get('ram', {}).get('available', 0)} GB
RAM Usage: {info.get('ram', {}).get('percent', 0)}%

Gateway: {info.get('gateway', 'Unknown')}
Local IP: {info.get('local_ip', 'Unknown')}
"""
        self.system_text.setText(text)
    
    def display_isp_info(self):
        info = self.isp_info
        text = f"""ISP: {info.get('isp', 'Unknown')}
Public IP: {info.get('ip', 'Unknown')}
Country: {info.get('country', 'Unknown')}
City: {info.get('city', 'Unknown')}
ASN: {info.get('asn', 'Unknown')}
"""
        self.isp_text.setText(text)
    
    def display_router_info(self):
        info = self.router_info
        text = f"""Router IP: {info.get('ip', 'Unknown')}
MAC Address: {info.get('mac', 'Unknown')}
Name: {info.get('name', 'Unknown')}
"""
        self.router_text.setText(text)
    
    def display_network_devices(self):
        text = f"Found {len(self.network_devices)} device(s):\n\n"
        for device in self.network_devices[:30]:
            text += f"  • {device.get('hostname', device.get('ip', 'Unknown'))}\n"
            text += f"    IP: {device.get('ip', 'Unknown')}\n"
            text += f"    Type: {device.get('type', 'Unknown')}\n\n"
        self.devices_text.setText(text)
        
        # Update canvas
        canvas_devices = []
        
        # Local computer
        canvas_devices.append({
            'type': 'computer',
            'name': self.system_info.get('hostname', 'My Computer'),
            'ip': self.system_info.get('local_ip', ''),
            'x': 150,
            'y': 350
        })
        
        # Router
        canvas_devices.append({
            'type': 'router',
            'name': 'Router',
            'ip': self.router_info.get('ip', '192.168.1.1'),
            'x': 350,
            'y': 250
        })
        
        # ISP
        canvas_devices.append({
            'type': 'isp',
            'name': self.isp_info.get('isp', 'ISP')[:15],
            'ip': self.isp_info.get('ip', ''),
            'x': 600,
            'y': 150
        })
        
        # Other devices
        for i, device in enumerate(self.network_devices[:12]):
            canvas_devices.append({
                'type': device.get('type', 'computer'),
                'name': device.get('hostname', device.get('ip', 'Device'))[:12],
                'ip': device.get('ip', ''),
                'x': 120 + ((i % 4) * 110),
                'y': 480 + ((i // 4) * 70)
            })
        
        self.canvas.update_network(canvas_devices, self.connection_type)
    
    def analysis_complete(self, devices):
        self.scan_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("Analysis complete!")
        self.status_bar.showMessage(f"Complete - Found {len(devices)} devices")
    
    def apply_theme(self):
        dark = QPalette()
        dark.setColor(QPalette.Window, QColor(10, 10, 20))
        dark.setColor(QPalette.WindowText, QColor(255, 255, 255))
        dark.setColor(QPalette.Base, QColor(15, 15, 25))
        dark.setColor(QPalette.Text, QColor(255, 255, 255))
        dark.setColor(QPalette.Button, QColor(25, 25, 40))
        dark.setColor(QPalette.ButtonText, QColor(255, 255, 255))
        dark.setColor(QPalette.Highlight, QColor(0, 170, 255))
        dark.setColor(QPalette.HighlightedText, QColor(0, 0, 0))
        self.setPalette(dark)
        
        self.setStyleSheet("""
            QPushButton {
                background-color: #2a2a3a;
                border: 2px solid #00aaff;
                border-radius: 8px;
                padding: 10px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #00aaff;
                color: #000;
            }
            QGroupBox {
                border: 2px solid #00aaff;
                border-radius: 10px;
                margin-top: 15px;
                font-weight: bold;
                font-size: 13px;
            }
            QGroupBox::title {
                left: 10px;
                padding: 0 10px;
            }
            QTextEdit {
                background-color: #1a1a2e;
                border: 1px solid #00aaff;
                border-radius: 5px;
                font-family: monospace;
                font-size: 11px;
            }
            QProgressBar {
                border: 1px solid #00aaff;
                border-radius: 5px;
                height: 25px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #00aaff;
            }
        """)


def main():
    if not HAS_PYQT:
        print("PyQt5 not installed")
        sys.exit(1)
    
    app = QApplication(sys.argv)
    window = HybridNetworkAnalyzer()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
