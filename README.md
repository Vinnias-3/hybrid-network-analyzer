# Hybrid Network Analyzer

Advanced Network Mapping and Analysis Tool with PyQt5 GUI.

## Features
- Multi-threaded network scanning
- Device discovery and identification
- Real-time network mapping
- Local IP detection
- Professional PyQt5 graphical interface
- Dark-themed UI optimized for network monitoring
- Exportable reports and logs

## Requirements
- Python 3.6+
- Linux-based OS (tested on Parrot OS, Kali, Ubuntu, Debian)
- sudo privileges (for system tool installation)

## Quick Install

### Option 1: One-Command Install
```bash
git clone https://github.com/Vinnias-3/hybrid-network-analyzer.git
cd hybrid-network-analyzer
chmod +x install.sh
./install.sh
Option 2: Manual Install
# Clone the repo
git clone https://github.com/Vinnias-3/hybrid-network-analyzer.git
cd hybrid-network-analyzer

# Install Python dependencies
pip3 install PyQt5 psutil netifaces scapy requests --break-system-packages

# Install system tools
sudo apt install net-tools wireless-tools -y

# Run the analyzer
python3 main.py

What the Installer Does
Installs all Python dependencies (PyQt5, psutil, netifaces, scapy, requests)

Installs required system tools (net-tools, wireless-tools)

Creates a desktop entry so the tool appears in your Applications menu under Internet

Generates an uninstaller script

How to Run
After installation:

bash
python3 main.py
Or find Hybrid Network Analyzer in your Applications → Internet menu.

Uninstall
bash
chmod +x uninstall.sh
./uninstall.sh
This removes the desktop entry and deletes the tool folder.

Project Structure
text
hybrid-network-analyzer/
├── main.py          # Main application with PyQt5 GUI
├── modules/         # Additional analysis modules
├── icons/           # Application icons
├── logs/            # Scan logs
├── reports/         # Generated reports
├── install.sh       # Automated installer
└── uninstall.sh     # Clean removal script
Tech Stack
Python 3 — Core language

PyQt5 — Professional GUI framework

Scapy — Packet manipulation

psutil — System and network information

netifaces — Network interface detection

Author
Vinnius Mbuthia

GitHub: Vinnias-3

Portfolio: vinnius-portfolio-4bcd.vercel.app

Email: techglobal824@gmail.com

License
MIT — Free to use, modify, and distribute.
