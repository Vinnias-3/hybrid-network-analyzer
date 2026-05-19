#!/bin/bash

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}     HYBRID NETWORK ANALYZER - INSTALLER                    ${NC}"
echo -e "${BLUE}============================================================${NC}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo -e "${YELLOW}[1/4] Installing Python dependencies...${NC}"
pip3 install PyQt5 psutil netifaces scapy requests --break-system-packages 2>/dev/null || pip3 install PyQt5 psutil netifaces scapy requests --user

echo -e "${YELLOW}[2/4] Installing system tools...${NC}"
sudo apt install net-tools wireless-tools -y 2>/dev/null

echo -e "${YELLOW}[3/4] Creating desktop entry...${NC}"
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/hybrid-network-analyzer.desktop << DESKTOP
[Desktop Entry]
Version=1.0
Name=Hybrid Network Analyzer
Comment=Advanced Network Mapping and Analysis Tool
Exec=python3 $SCRIPT_DIR/main.py
Icon=$SCRIPT_DIR/icons/wolf_icon.png
Terminal=false
Type=Application
Categories=Network;System;
DESKTOP
chmod +x ~/.local/share/applications/hybrid-network-analyzer.desktop

echo -e "${YELLOW}[4/4] Creating uninstall.sh...${NC}"
cat > $SCRIPT_DIR/uninstall.sh << UNINSTALL
#!/bin/bash
rm -f ~/.local/share/applications/hybrid-network-analyzer.desktop
rm -rf $SCRIPT_DIR
echo "Hybrid Network Analyzer uninstalled."
UNINSTALL
chmod +x $SCRIPT_DIR/uninstall.sh

echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}     HYBRID NETWORK ANALYZER INSTALLED!                     ${NC}"
echo -e "${GREEN}============================================================${NC}"
echo -e "${BLUE}Run: python3 main.py to start the Network Analyzer${NC}"
