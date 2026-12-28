# 📡 Mini-Fing: Ultimate Network Toolkit

[![Python](https://img.shields.io/badge/Python-3.14-555?style=for-the-badge&labelColor=3670A0&logo=python&logoColor=ffdd54)](https://python.org)
[![Termux](https://img.shields.io/badge/Termux-Android-000000?style=for-the-badge&logo=termux&logoColor=white)](https://termux.dev)
[![Stars](https://img.shields.io/github/stars/livysurf/mini-fing?style=for-the-badge&logo=github&color=121011)](https://github.com/livysurf/mini-fing/stargazers)
[![Last Commit](https://img.shields.io/github/last-commit/livysurf/mini-fing?style=for-the-badge&logo=git&logoColor=white)](https://github.com/livysurf/mini-fing/commits)
[![Cybersecurity](https://img.shields.io/badge/Cybersecurity-Toolkit-00e5ff?style=for-the-badge&logo=kalilinux&logoColor=white)](https://github.com/livysurf/mini-fing)

**A custom-built, 32-tool network scanning, OSINT, and cybersecurity suite built entirely from scratch on an Android phone using Termux and Python.**

---

## 📥 Download

[⬇️ **View / Download `ultimate.py`**](https://raw.githubusercontent.com/livysurf/mini-fing/master/ultimate.py)

> *Note: If the link opens as a text page, tap the three dots in your browser and select **Download** or **Save Page** to save it as `ultimate.py`.*

---

## 🚀 Features (32 Tools)

### 🕸️ Network & Recon
1. **Network Scanner:** Maps all devices on your Wi-Fi, detects vendors, guesses device types, and remembers names.
2. **Wi-Fi Analyzer:** Signal strength (dBm), link speed, frequency, and quality rating.
3. **Speed Test:** Latency + Cloudflare 5 MB download speed test.
4. **Traceroute:** Maps the network hops to a target.
5. **Header Grab + Audit:** Fetches HTTP headers and checks 6 major security headers.
6. **Banner Grabber:** Reads service banners on HTTP, HTTPS, SSH, FTP, SMTP, POP3, IMAP.
7. **Wake-on-LAN:** Sends Magic Packets to wake TVs/PCs (global + local broadcast).
8. **DNS Lookup:** Resolves A, AAAA, and aliases.
9. **WHOIS:** Public domain registration & expiry info.
10. **Multi-Hash Gen:** MD5, SHA1, SHA224, SHA256, SHA384, SHA512 (+ optional salt).
11. **IP Geolocation:** City, ISP, coordinates, maps link, mobile/proxy/hosting flags.
12. **Subdomain Finder:** OSINT via crt.sh certificate logs + save to file.
13. **Password Gen:** Cryptographically strong passwords with entropy calculation.
14. **Enhanced Port Scan:** Custom ports/ranges, threaded scan, service names & latency.
15. **MAC Lookup:** Vendor lookup + randomized/local MAC detection.
16. **URL Expander:** Follows redirect chain up to 10 hops.
17. **Base64 Tool:** Encode / decode with auto padding fix.
18. **SSL Checker:** Certificate issuer, validity, days left, TLS version, cipher, SANs.
19. **Web Tech Detect:** Detects WordPress, React, Next.js, Cloudflare, AWS, Vercel, etc.
20. **Multi-Hash Cracker:** MD5 / SHA1 / SHA256 dictionary crack + custom wordlist.
21. **Enhanced Dir Buster:** 65+ hidden paths, threaded, color-coded, custom wordlist.
22. **ARP Spoof Detector:** Detects duplicate IP↔MAC conflicts (ignores IPv6/multicast noise).
23. **Port Ping:** Checks host liveness via common TCP ports.
24. **Advanced DNS:** A, AAAA, MX, TXT, NS, CNAME, SOA.
25. **Web Status:** Status code, final URL, response time, server, content type.
26. **File Hasher:** MD5, SHA1, SHA256 for any local file.
27. **UUID Gen:** Generate 1–100 UUID v4 values.
28. **QR Code:** Terminal ANSI QR + saves `~/qr_code.png`.
29. **Live Radar:** Real-time monitor for devices joining/leaving Wi-Fi.
30. **Activity Profiler:** Ping jitter + game/streaming port guesses (Xbox, PSN, Steam, etc.).
31. **Nearby Radar:** Scans surrounding Wi-Fi airwaves + LAN proximity (auto-skips on 5G/CGNAT).
32. **EXIF Photo Spy:** Reads photo metadata (camera, date, GPS leak check) + strips metadata to save clean copy.
33. **Exit:** Closes the toolkit safely.

---

## ⚙️ Installation (Termux)

1. Install **Termux** (F-Droid recommended) and **Termux:API** app.
2. Open Termux and run:

```bash
pkg update && pkg upgrade -y
pkg install python git nano nmap whois dnsutils traceroute termux-api clang inetutils qrencode libqrencode python-pillow -y
python -m pip install zeroconf flask

Compile the MAC address bypass C-tool (for Android 10+):

cd ~
git clone https://github.com/thangnhox/ip4termux.git
cd ip4termux
clang -O2 -Wall ip.c -o mini_ip
cd ~

Clone this repo and run:

git clone https://github.com/livysurf/mini-fing.git
cd mini-fing
python ultimate.py

Give storage permission (for EXIF Photo Spy):

termux-setup-storage

📌 Notes

· Some Android 13–15 devices hide Wi-Fi channel/frequency and /proc CPU stats due to OS privacy limits—tools handle this safely.
· Always scan only networks, devices, and websites you own or have permission to test.

⚠️ Disclaimer

This tool is built for educational purposes and White Hat hacking only. Do not use this against networks, devices, or websites you do not own or have explicit permission to test. The developer assumes no liability for misuse.
