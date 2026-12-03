import subprocess, socket, urllib.request, time, json, os, re, hashlib, string, random, base64, ssl, uuid
import urllib.error
from zeroconf import Zeroconf, ServiceBrowser

DB_FILE = "devices.json"

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()

def udp_wakeup(ip):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        s.sendto(b'\x00', (ip, 53))
        s.close()
    except: pass

def fetch_vendor(mac):
    if mac in ["Unknown", "Private/Randomized", "00:00:00:00:00:00"]: return "Hidden"
    try:
        time.sleep(1.2)
        url = f"https://api.macvendors.com/{mac}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req, timeout=3)
        return response.read().decode('utf-8')
    except Exception: return "Hidden"

def guess_device_type(ip, vendor, name):
    if "tv" in name.lower() or "bravia" in name.lower(): return "Smart TV"
    if "iphone" in name.lower() or "ipad" in name.lower(): return "Apple Mobile"
    if "macbook" in name.lower() or "imac" in name.lower(): return "Apple Mac"
    if "Apple" in vendor: return "Apple Device"
    if "Sony" in vendor or "LG" in vendor or "Samsung" in vendor: return "Smart TV / Tech"
    if "DZS" in vendor or "TP-Link" in vendor or "Router" in name: return "Router"
    if "Vivo" in vendor or "Xiaomi" in vendor or "Oppo" in vendor: return "Android Phone"
    if vendor == "Hidden":
        try:
            output = subprocess.check_output(["nmap", "-p", "80,443,62078", "-T4", "--open", ip], text=True, timeout=5)
            if "62078/tcp" in output: return "iPhone"
            if "80/tcp" in output or "443/tcp" in output: return "Web Server"
        except Exception: pass
    return "Generic Device"

class MDNSListener:
    def __init__(self): self.names = {}
    def add_service(self, zc, type_, name):
        try:
            info = zc.get_service_info(type_, name)
            if info and info.addresses:
                ip = socket.inet_ntoa(info.addresses[0])
                self.names[ip] = name.split('.')[0]
        except Exception: pass
    def update_service(self, zc, type_, name): pass

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f: return json.load(f)
        except: return {}
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f: json.dump(db, f, indent=4)

def run_network_scan():
    local = get_local_ip()
    prefix = ".".join(local.split(".")[:3])
    subnet = f"{prefix}.0/24"
    print(f"\n📡 Your IP: {local}\n🔍 Scanning {subnet} ...\n")
    for i in range(1, 255): udp_wakeup(f"{prefix}.{i}")
    time.sleep(2)
    zc = Zeroconf()
    listener = MDNSListener()
    browser = ServiceBrowser(zc, "_services._dns-sd._udp.local.", listener)
    time.sleep(2)
    try:
        output = subprocess.check_output(["nmap", "-sn", "-PS53,80,443", subnet], text=True)
    except Exception as e:
        print(f"Error running Nmap: {e}"); zc.close(); return
    mac_map = {}
    try:
        tool_path = "/data/data/com.termux/files/home/ip4termux/mini_ip"
        c_out = subprocess.check_output([tool_path, "neigh"], text=True)
        for line in c_out.splitlines():
            parts = line.split()
            if len(parts) >= 5 and "lladdr" in parts:
                ip = parts[0]; mac_idx = parts.index("lladdr") + 1
                mac_map[ip] = parts[mac_idx].upper()
    except Exception: pass
    found_ips = re.findall(r'Nmap scan report for (\d+\.\d+\.\d+\.\d+)', output)
    zc.close()
    db = load_db()
    print(f"{'IP':<16}{'NAME':<18}{'TYPE':<18}{'VENDOR':<15}\n" + "-" * 75)
    unknown_devices = []
    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        mac = mac_map.get(ip, "Unknown")
        name = listener.names.get(ip) or "Unknown"
        vendor_name = fetch_vendor(mac)
        if mac == "Unknown" or mac == "00:00:00:00:00:00": mac = "Private/Randomized"
        if name == "Unknown": name = "Router / Gateway" if ip.endswith(".1") else "Generic"
        if vendor_name == "Unknown": vendor_name = "Hidden"
        if mac != "Private/Randomized" and mac in db: name = db[mac]
        elif ip in db: name = db[ip]
        elif ip != f"{prefix}.1": unknown_devices.append({"ip": ip, "mac": mac, "name": name})
        device_type = guess_device_type(ip, vendor_name, name)
        if len(name) > 16: name = name[:13] + "..."
        if len(device_type) > 16: device_type = device_type[:13] + "..."
        if len(vendor_name) > 14: vendor_name = vendor_name[:11] + "..."
        print(f"{ip:<16}{name:<18}{device_type:<18}{vendor_name:<15}")
    print(f"\n✅ {len(found_ips)} devices found.")
    if unknown_devices:
        ans = input("\n💡 Name new devices? (y/n): ").lower().strip()
        if ans == 'y':
            for dev in unknown_devices:
                new_name = input(f"Enter name for {dev['ip']} (MAC: {dev['mac']}): ")
                if new_name.strip():
                    save_key = dev['mac'] if dev['mac'] != "Private/Randomized" else dev['ip']
                    db[save_key] = new_name.strip()
            save_db(db)
            print("✅ Names saved!")

def run_wifi_analyzer():
    print("\n📶 --- WIFI SIGNAL ANALYZER ---")
    try:
        data = json.loads(subprocess.check_output(["termux-wifi-connectioninfo"], text=True))
        print(f"Network: {data.get('SSID')}\nStrength: {data.get('rssi')} dBm\nSpeed: {data.get('link_speed_mbps')} Mbps\nFreq: {data.get('frequency')} MHz")
    except Exception: print("❌ Error: Install Termux:API app.")

def run_speed_test():
    print("\n⚡ --- INTERNET SPEED TEST ---\nDownloading 5MB...")
    try:
        start = time.time()
        req = urllib.request.Request("https://speed.cloudflare.com/__down?bytes=5000000", headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req).read()
        speed = ((len(data) / (1024 * 1024)) * 8) / (time.time() - start)
        print(f"✅ Downloaded 5MB.\n🚀 Speed: {speed:.2f} Mbps")
    except Exception as e: print(f"❌ Failed: {e}")

def run_traceroute():
    target = input("\n🗺️ Enter website to trace: ")
    if not target: return
    try: print(subprocess.check_output(["traceroute", "-m", "15", target], text=True))
    except Exception as e: print(f"❌ Failed: {e}")

def run_http_headers():
    target = input("\n🕵️‍♂️ Enter website: ")
    if not target: return
    if not target.startswith("http"): target = "http://" + target
    try:
        response = urllib.request.urlopen(urllib.request.Request(target, headers={'User-Agent': 'Mozilla/5.0'}), timeout=5)
        for key, value in response.info().items(): print(f"{key}: {value}")
    except Exception as e: print(f"❌ Failed: {e}")

def run_banner_grab():
    ip = input("\n🔍 Enter IP/Domain: ")
    port = input("Enter Port (e.g., 22, 80): ")
    if not ip or not port: return
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(4); s.connect((ip, int(port)))
        if int(port) in [80, 8080, 443]: s.send(f"GET / HTTP/1.1\r\nHost: {ip}\r\nConnection: close\r\n\r\n".encode())
        else: s.send(b'\r\n')
        banner = s.recv(4096).decode('utf-8', errors='ignore').strip()
        s.close()
        if banner:
            print(f"\n✅ SUCCESS! Banner:\n" + "-"*40)
            for line in banner.split('\n')[:15]: print(line)
            print("-"*40)
        else: print("✅ Connected, no banner sent.")
    except Exception as e: print(f"❌ Failed: {e}")

def send_wol():
    mac = input("\n⚡ Enter MAC address to wake: ")
    mac_clean = re.sub(r'[^a-fA-F0-9]', '', mac)
    if len(mac_clean) != 12: print("❌ Invalid MAC."); return
    payload = b'\xff' * 6 + bytes.fromhex(mac_clean) * 16
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        s.sendto(payload, ('255.255.255.255', 9)); s.sendto(payload, ('255.255.255.255', 7))
        print(f"🚀 Magic Packet sent to {mac_clean}!")
    except Exception as e: print(f"❌ Failed: {e}")
    finally: s.close()

def run_dns_lookup():
    target = input("\n🌐 Enter domain: ")
    if target:
        try: print(f"✅ {target} -> {socket.gethostbyname(target)}")
        except Exception as e: print(f"❌ Failed: {e}")

def run_whois():
    target = input("\n👤 Enter domain: ")
    if not target: return
    try:
        output = subprocess.check_output(["whois", target], text=True)
        for line in output.splitlines():
            if any(k in line.lower() for k in ["domain name:", "registrar:", "creation date:", "expiry", "name server:"]): print(line.strip())
    except Exception as e: print(f"❌ Failed: {e}")

def run_hash_generator():
    text = input("\n🔐 Enter text: ")
    if text: print(f"MD5: {hashlib.md5(text.encode()).hexdigest()}\nSHA256: {hashlib.sha256(text.encode()).hexdigest()}")

def run_ip_geo():
    ip = input("\n🌍 Enter IP: ")
    if not ip: return
    try:
        data = json.loads(urllib.request.urlopen(f"http://ip-api.com/json/{ip}").read().decode())
        if data['status'] == 'success': print(f"📍 {data.get('country')}, {data.get('city')} | ISP: {data.get('isp')}")
        else: print("❌ Invalid IP.")
    except Exception as e: print(f"❌ Failed: {e}")

def run_subdomain_finder():
    domain = input("\n🔎 Enter domain: ")
    if not domain: return
    print("Searching...")
    try:
        data = json.loads(urllib.request.urlopen(f"https://crt.sh/?q=%25.{domain}&output=json").read().decode())
        subs = set()
        for entry in data:
            for sub in entry.get('name_value', '').split('\n'): subs.add(sub.strip())
        print(f"✅ Found {len(subs)}:\n" + "\n".join([f"- {s}" for s in sorted(subs)]))
    except Exception as e: print(f"❌ Failed: {e}")

def run_password_gen():
    length = input("\n🔑 Enter length (default 16): ")
    length = int(length) if length.isdigit() else 16
    chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|;:,.<>?"
    print(f"\n✅ Password: {''.join(random.SystemRandom().choice(chars) for _ in range(length))}")

def run_port_scanner():
    target = input("\n🚪 Enter IP/Domain: ")
    if not target: return
    print(f"Scanning {target}...\n")
    for port in [21, 22, 23, 53, 80, 443, 3306, 8080]:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(1.5)
            if s.connect_ex((target, port)) == 0: print(f"✅ Port {port} OPEN")
            s.close()
        except: pass

def run_mac_lookup():
    mac = input("\n🏢 Enter MAC address: ")
    if mac: print(f"✅ Manufacturer: {fetch_vendor(mac.upper())}")

def run_url_expander():
    url = input("\n🔗 Enter short URL: ")
    if not url: return
    if not url.startswith("http"): url = "http://" + url
    try:
        response = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=5)
        print(f"✅ Real Destination:\n{response.geturl()}")
    except Exception as e: print(f"❌ Failed: {e}")

def run_base64_tool():
    choice = input("\n🔤 1. Encode\n2. Decode\nChoose (1/2): ").strip()
    text = input("Enter text: ")
    if not text: return
    try:
        if choice == '1': print(f"\n✅ Encoded: {base64.b64encode(text.encode()).decode()}")
        elif choice == '2': print(f"\n✅ Decoded: {base64.b64decode(text.encode()).decode()}")
    except Exception as e: print(f"❌ Error: {e}")

def run_ssl_checker():
    domain = input("\n🔒 Enter domain: ")
    if not domain: return
    try:
        with socket.create_connection((domain, 443), timeout=5) as sock:
            with ssl.create_default_context().wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                print(f"✅ Issued To: {dict(x[0] for x in cert['subject']).get('commonName')}")
                print(f"🏢 By: {dict(x[0] for x in cert['issuer']).get('organizationName')}")
                print(f"📅 Expiry: {cert['notAfter']}")
    except Exception as e: print(f"❌ Failed: {e}")

def run_web_tech_detector():
    target = input("\n💻 Enter website: ")
    if not target: return
    if not target.startswith("http"): target = "http://" + target
    try:
        html = urllib.request.urlopen(urllib.request.Request(target, headers={'User-Agent': 'Mozilla/5.0'}), timeout=5).read().decode('utf-8', errors='ignore').lower()
        techs = [tech for tech, sig in [("WordPress", "wp-content"), ("Shopify", "shopify"), ("React.js", "react"), ("Next.js", "_next/"), ("jQuery", "jquery"), ("Cloudflare", "cloudflare")] if sig in html]
        print("✅ Tech Detected: " + (", ".join(techs) if techs else "None"))
    except Exception as e: print(f"❌ Failed: {e}")

def run_hash_cracker():
    target_hash = input("\n🔨 Enter MD5 hash: ").strip().lower()
    if not target_hash: return
    wordlist = ["123456", "password", "12345678", "qwerty", "123456789", "12345", "1234", "111111", "1234567", "dragon", "123123", "baseball", "abc123", "football", "monkey", "letmein", "shadow", "master", "696969", "mustang", "admin", "password123", "root", "toor"]
    print("Cracking...")
    for word in wordlist:
        if hashlib.md5(word.encode()).hexdigest() == target_hash:
            print(f"✅ PASSWORD FOUND: {word}"); return
    print("❌ Not in local dictionary.")

def run_dir_buster():
    target = input("\n🚪 Enter website: ")
    if not target: return
    if not target.startswith("http"): target = "http://" + target
    paths = ["admin", "login", "robots.txt", ".env", "api", "backup", "config.php", "wp-admin"]
    print(f"Fuzzing {target}...\n")
    for path in paths:
        url = f"{target.rstrip('/')}/{path}"
        try:
            response = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=3)
            if response.status == 200: print(f"✅ FOUND: {url} (200 OK)")
        except urllib.error.HTTPError as e:
            if e.code != 404: print(f"⚠️ POTENTIAL: {url} ({e.code})")
        except: pass

def run_arp_spoof_detector():
    print("\n🛡️ --- ARP SPOOF DETECTOR ---\nChecking for duplicate MACs...")
    mac_map = {}; spoofed = False
    try:
        tool_path = "/data/data/com.termux/files/home/ip4termux/mini_ip"
        c_out = subprocess.check_output([tool_path, "neigh"], text=True)
        for line in c_out.splitlines():
            parts = line.split()
            if len(parts) >= 5 and "lladdr" in parts:
                ip = parts[0]
                mac = parts[parts.index("lladdr") + 1].upper()
                # THE FIX: Ignore IPv6 addresses, multicast MACs, and empty MACs
                if ip.startswith("fe80") or mac.startswith("33:33") or mac == "00:00:00:00:00:00":
                    continue
                if mac in mac_map:
                    print(f"🚨 WARNING: IP {ip} and {mac_map[mac]} share MAC {mac}!")
                    spoofed = True
                mac_map[mac] = ip
        if not spoofed: print("✅ Network looks clean.")
    except Exception as e: print(f"❌ Failed: {e}")

def run_port_ping():
    target = input("\n🎯 Enter IP: ")
    if not target: return
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(2)
        if s.connect_ex((target, 80)) == 0 or s.connect_ex((target, 443)) == 0: print(f"✅ {target} is ALIVE.")
        else: print(f"❌ {target} is DEAD or firewalled.")
        s.close()
    except Exception as e: print(f"❌ Error: {e}")

def run_advanced_dns():
    domain = input("\n🌐 Enter domain: ")
    if not domain: return
    print("\n--- DNS Records ---")
    for rtype in ["A", "MX", "TXT", "NS"]:
        try:
            out = subprocess.check_output(["nslookup", f"-type={rtype}", domain], text=True, stderr=subprocess.DEVNULL)
            lines = [l for l in out.splitlines() if not l.startswith("Server:") and not l.startswith("Address:") and l.strip()]
            if lines: print(f"[{rtype}] " + " | ".join([l.strip() for l in lines if "Name:" not in l][:2]))
        except: pass

def run_status_check():
    url = input("\n🌐 Enter URL: ")
    if not url: return
    if not url.startswith("http"): url = "http://" + url
    try:
        response = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=5)
        print(f"✅ Status: {response.status} OK")
    except urllib.error.HTTPError as e: print(f"⚠️ Status: {e.code} {e.reason}")
    except Exception as e: print(f"❌ Error: {e}")

def run_file_hasher():
    filepath = input("\n📂 Enter file path (e.g., ~/ultimate.py): ")
    filepath = os.path.expanduser(filepath)
    if not os.path.exists(filepath): print("❌ File not found."); return
    try:
        h_md5 = hashlib.md5(); h_sha = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                h_md5.update(chunk); h_sha.update(chunk)
        print(f"✅ MD5:    {h_md5.hexdigest()}\n✅ SHA256: {h_sha.hexdigest()}")
    except Exception as e: print(f"❌ Error: {e}")

def run_uuid_gen():
    print(f"\n✅ Generated UUID: {uuid.uuid4()}")

def run_qr_gen():
    text = input("\n🔳 Enter text/URL for QR: ")
    if not text: return
    try:
        out = subprocess.check_output(["qrencode", "-t", "ANSIUTF8", text], text=True)
        print(out)
    except Exception: print("❌ Failed. Did you run 'pkg install qrencode'?")

def main():
    while True:
        print("\n" + "="*35 + "\n🔥 MINI-FING: ULTIMATE 🔥\n" + "="*35)
        print("1. Network Scanner\n2. Wi-Fi Info\n3. Speed Test\n4. Traceroute\n5. Header Grab\n6. Banner Grab")
        print("7. Wake-on-LAN\n8. DNS Lookup\n9. WHOIS\n10. Hash Gen\n11. IP Geo\n12. Subdomains")
        print("13. Pass Gen\n14. Port Scan\n15. MAC Lookup\n16. URL Expand\n17. Base64\n18. SSL Check")
        print("19. Tech Detect\n20. Hash Cracker\n21. Dir Buster\n22. ARP Detect\n23. Port Ping")
        print("24. Advanced DNS\n25. Web Status\n26. File Hasher\n27. UUID Gen\n28. QR Code\n29. Exit")
        print("="*35)
        choice = input("Choose (1-29): ").strip()
        if choice == '1': run_network_scan()
        elif choice == '2': run_wifi_analyzer()
        elif choice == '3': run_speed_test()
        elif choice == '4': run_traceroute()
        elif choice == '5': run_http_headers()
        elif choice == '6': run_banner_grab()
        elif choice == '7': send_wol()
        elif choice == '8': run_dns_lookup()
        elif choice == '9': run_whois()
        elif choice == '10': run_hash_generator()
        elif choice == '11': run_ip_geo()
        elif choice == '12': run_subdomain_finder()
        elif choice == '13': run_password_gen()
        elif choice == '14': run_port_scanner()
        elif choice == '15': run_mac_lookup()
        elif choice == '16': run_url_expander()
        elif choice == '17': run_base64_tool()
        elif choice == '18': run_ssl_checker()
        elif choice == '19': run_web_tech_detector()
        elif choice == '20': run_hash_cracker()
        elif choice == '21': run_dir_buster()
        elif choice == '22': run_arp_spoof_detector()
        elif choice == '23': run_port_ping()
        elif choice == '24': run_advanced_dns()
        elif choice == '25': run_status_check()
        elif choice == '26': run_file_hasher()
        elif choice == '27': run_uuid_gen()
        elif choice == '28': run_qr_gen()
        elif choice == '29': print("Exiting. Stay stealthy! 🕵️‍♂️"); break

if __name__ == "__main__": main()
