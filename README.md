
# 📡 Mini-Fing: Ultimate Network Toolkit

**A custom-built, 29-tool network scanning and cybersecurity suite built entirely from scratch on an Android phone using Termux and Python.**

## 📥 Download

[⬇️ **Click here to view the code**](https://raw.githubusercontent.com/livysurf/mini-fing/master/ultimate.py)

*Note: If the link opens as a text page, just tap the three dots in your browser and hit **"Download"** or **"Save Page"** to save it to your phone as `ultimate.py`.*
## 🚀 Features (29 Tools)

### 🕸️ Network Tools
1. **Network Scanner:** Maps all devices on your Wi-Fi, detects vendors, and remembers device names.
2. **Wi-Fi Info:** Analyzes signal strength (dBm), link speed, and frequency.
3. **Speed Test:** Checks your internet download speed using Cloudflare.
4. **Traceroute:** Maps the path your data takes across the internet.
5. **Header Grabber:** Fetches HTTP headers to identify web servers and tech stacks.
6. **Banner Grabber:** Connects to open ports to read the software banner (e.g., SSH, Telnet).
7. **Wake-on-LAN:** Turn on smart TVs or PCs remotely using Magic Packets.
8. **DNS Lookup:** Resolves domain names to IP addresses.
9. **WHOIS:** Finds public registration details for a domain.
10. **IP Geolocation:** Finds the city, country, and ISP of any IP address.
11. **Subdomain Finder:** Uses OSINT (crt.sh) to find hidden subdomains.
12. **Port Scan:** Scans common ports (21, 22, 80, 443, etc.) for open doors.
13. **MAC Lookup:** Identifies the manufacturer of a MAC address.
14. **URL Expander:** Unshortens bit.ly and other short links to reveal the real destination.
15. **SSL Checker:** Verifies SSL certificates and expiration dates.
16. **Tech Detector:** Guesses the framework a website uses (WordPress, React, Next.js).
17. **Dir Buster:** Scans for hidden web directories (`/admin`, `/.env`, etc.).
18. **ARP Spoof Detector:** Defends against MITM attacks by checking for duplicate MACs.
19. **Port Ping:** Checks if a device is alive by pinging specific web ports.
20. **Advanced DNS:** Pulls MX, TXT, NS, and A records.
21. **Web Status:** Checks if a website is online (200 OK) or broken (404/500).
22. **File Hasher:** Generates MD5 and SHA256 checksums for files.
23. **UUID Gen:** Generates unique identifiers for development.
24. **QR Code:** Generates scannable QR codes directly in the terminal.

### 🔐 Cryptography & Hacking
25. **Hash Gen:** Converts text to MD5 or SHA256.
26. **Hash Cracker:** Brute-forces MD5 hashes using a local dictionary.
27. **Base64:** Encodes and decodes text.
28. **Pass Gen:** Generates strong, random passwords.
29. **Exit:** Closes the toolkit safely.

---

## ⚙️ Installation (Termux)

If you want to run this on your own Android phone, follow these steps:

1. Install **Termux** (from F-Droid, not the Play Store).
2. Install the **Termux:API** app (for Wi-Fi signal analysis).
3. Open Termux and run these commands:

```bash
pkg update && pkg upgrade -y
pkg install python git nano nmap whois termux-api clang inetutils qrencode -y
python -m pip install zeroconf flask


4. Clone the MAC address bypass tool (required for Android 10+):

bash
git clone https://github.com/thangnhox/ip4termux.git
cd ip4termux
clang -O2 -Wall ip.c -o mini_ip
cd ~


5. Clone this repository and run the toolkit:

bash
git clone https://github.com/livysurf/mini-fing.git
cd mini-fing
python ultimate.py
```

---

⚠️ Disclaimer

This tool is built for educational purposes and White Hat hacking only. Do not use this against networks or websites you do not own or have explicit permission to test. The developer assumes no liability for misuse.



### Step 3: Save and Push
1. Save (`CTRL + O`, `Enter`).
2. Exit (`CTRL + X`).
3. Push it:
```bash
cd ~/mini-fing
git add README.md
git commit -m "Finalized README with disclaimer"
git push

---

## 📡 Nearby Radar (`nearby.py`)

- Shows how many Wi-Fi networks/routers are around you (RSSI + quality)
- Detects crowded channels (when Android exposes channel data)
- Maps LAN device proximity via ping latency

Run:
```bash
python ~/mini-fing/nearby.py
```
