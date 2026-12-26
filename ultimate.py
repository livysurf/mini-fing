#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MINI-FING ULTIMATE v2 — 31-Tool Maxed Edition"""
import subprocess, socket, urllib.request, urllib.error, urllib.parse, time, json, os, re, hashlib, string, random, base64, ssl, uuid, datetime, shutil
from concurrent.futures import ThreadPoolExecutor
try:
    from zeroconf import Zeroconf, ServiceBrowser
    HAS_ZEROCONF = True
except Exception:
    HAS_ZEROCONF = False

DB_FILE = "devices.json"
MINI_IP = "/data/data/com.termux/files/home/ip4termux/mini_ip"
IPV4_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")
C_RESET="\033[0m"; C_RED="\033[91m"; C_GREEN="\033[92m"; C_YELLOW="\033[93m"; C_CYAN="\033[96m"; C_BOLD="\033[1m"

VENDOR_CACHE = {}
OUI_OFFLINE = {
    "A4:5E:60":"Apple", "F0:18:98":"Apple", "BC:C7:46":"Sony",
    "3C:A8:0A":"Vivo/BBK", "64:B8:1E":"Vivo/BBK",
    "0C:88:FD":"DZS/Network", "B8:27:EB":"Raspberry Pi",
    "DC:A6:32":"Raspberry Pi", "44:65:0D":"Amazon",
    "3C:5A:B4":"Google", "F4:F5:D8":"Google", "00:1A:11":"Google"
}
PORT_SERVICES = {
    21:"FTP", 22:"SSH", 23:"Telnet", 25:"SMTP", 53:"DNS", 80:"HTTP",
    110:"POP3", 111:"RPC", 135:"MSRPC", 139:"NetBIOS", 143:"IMAP",
    443:"HTTPS", 445:"SMB", 993:"IMAPS", 995:"POP3S", 1433:"MSSQL",
    1521:"Oracle", 1723:"PPTP", 1883:"MQTT", 2049:"NFS", 2375:"Docker",
    2376:"Docker TLS", 3000:"Node/Dev", 3306:"MySQL", 3389:"RDP",
    4444:"Metasploit", 5000:"UPnP/Web", 5432:"PostgreSQL", 5900:"VNC",
    6379:"Redis", 8000:"HTTP Alt", 8008:"HTTP Alt", 8080:"HTTP Proxy",
    8443:"HTTPS Alt", 8888:"Jupyter", 9000:"Portainer/PHP",
    9090:"Prometheus", 9100:"Printer", 9200:"Elasticsearch",
    11211:"Memcached", 25565:"Minecraft", 27015:"Steam/CS",
    3074:"Xbox/COD", 3478:"PSN", 5353:"mDNS", 62078:"iPhone Sync"
}
DIR_WORDLIST = [
    "admin", "administrator", "login", "signin", "logout", "register",
    "dashboard", "panel", "controlpanel", "cpanel", "webadmin",
    "wp-admin", "wp-login.php", "phpmyadmin", "pma", "db", "database",
    "backup", "backups", "backup.zip", "backup.tar.gz", "db.sql",
    "dump.sql", "site.zip", "www.zip", ".env", ".env.local",
    ".env.production", ".git/HEAD", ".git/config", ".git/index",
    "config.php", "configuration.php", "wp-config.php", "settings.py",
    "robots.txt", "sitemap.xml", "security.txt",
    ".well-known/security.txt", "api", "api/v1", "api/docs",
    "swagger-ui.html", "swagger-ui", "openapi.json", "graphql",
    "graphiql", "health", "healthz", "status", "metrics", "server-status",
    "server-info", "uploads", "files", "images", "assets", "static",
    "public", "test", "dev", "staging", "old", "temp", "tmp", "debug",
    "console", "actuator", "actuator/env", "actuator/health", "vendor",
    "node_modules", "composer.json", "package.json"
]

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return None
    finally:
        s.close()

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=4)

def normalize_mac(mac):
    clean = re.sub(r"[^a-fA-F0-9]", "", mac or "").upper()
    return clean if len(clean) == 12 else ""

def format_mac(clean):
    return ":".join(clean[i:i+2] for i in range(0, 12, 2))

def is_local_mac(clean):
    try:
        return (int(clean[:2], 16) & 2) != 0
    except Exception:
        return False

def fetch_vendor(mac):
    clean = normalize_mac(mac)
    if not clean or clean == "000000000000":
        return "Hidden"
    if clean in VENDOR_CACHE:
        return VENDOR_CACHE[clean]
    pretty = format_mac(clean)
    pref = pretty[:8]
    if pref in OUI_OFFLINE:
        VENDOR_CACHE[clean] = OUI_OFFLINE[pref]
        return VENDOR_CACHE[clean]
    if is_local_mac(clean):
        VENDOR_CACHE[clean] = "Private/Randomized"
        return VENDOR_CACHE[clean]
    try:
        time.sleep(1.0)
        req = urllib.request.Request(
            f"https://api.macvendors.com/{pretty}",
            headers={"User-Agent": "MiniFing/2.0"}
        )
        data = urllib.request.urlopen(req, timeout=3).read().decode("utf-8", "ignore").strip()
        res = data if data else "Hidden"
    except Exception:
        res = "Hidden"
    VENDOR_CACHE[clean] = res
    return res

def udp_wakeup(ip):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        s.sendto(b"\x00", (ip, 53))
        s.close()
    except Exception:
        pass

def ping_once(ip):
    try:
        r = subprocess.run(
            ["ping", "-c", "1", "-W", "1", ip],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1.6
        )
        return ip if r.returncode == 0 else None
    except Exception:
        return None

def guess_device_type(ip, vendor, name):
    n = (name or "").lower()
    v = (vendor or "").lower()
    if ip.endswith(".1") or "router" in n or "gateway" in n:
        return "Router"
    if "tv" in n or "bravia" in n or "webos" in n:
        return "Smart TV"
    if "iphone" in n or "ipad" in n or "apple" in v:
        return "Apple Device"
    if "macbook" in n or "imac" in n:
        return "Apple Mac"
    if "vivo" in v or "xiaomi" in v or "oppo" in v or "samsung" in v:
        return "Android Phone"
    if "sony" in v or "lg" in v:
        return "Smart TV / Tech"
    if "raspberry" in v:
        return "Raspberry Pi"
    if "amazon" in v or "google" in v:
        return "Smart Home / IoT"
    if "private/randomized" in v or "hidden" in v:
        try:
            out = subprocess.check_output(
                ["nmap", "-p", "80,443,62078", "-T4", "--open", "--host-timeout", "2s", ip],
                text=True, stderr=subprocess.DEVNULL, timeout=4
            )
            if "62078/tcp" in out:
                return "iPhone (62078)"
            if "80/tcp" in out or "443/tcp" in out:
                return "Web / Smart Device"
        except Exception:
            pass
        return "Generic Mobile / IoT"
    return "Generic Device"

class MDNSListener:
    def __init__(self):
        self.names = {}
    def add_service(self, zc, type_, name):
        try:
            info = zc.get_service_info(type_, name)
            if info and info.addresses:
                ip = socket.inet_ntoa(info.addresses[0])
                self.names[ip] = name.split(".")[0]
        except Exception:
            pass
    def update_service(self, zc, type_, name):
        pass

def run_network_scan():
    local = get_local_ip()
    if not local:
        print("❌ Could not get local IP. Connect to Wi-Fi.")
        return
    prefix = local.rsplit(".", 1)[0]
    subnet = f"{prefix}.0/24"
    print(f"\n📡 Your IP: {C_CYAN}{local}{C_RESET}")
    print(f"🔍 Scanning {subnet} ...\n")

    with ThreadPoolExecutor(max_workers=80) as ex:
        list(ex.map(udp_wakeup, [f"{prefix}.{i}" for i in range(1, 255)]))
    time.sleep(1.5)

    listener = MDNSListener()
    zc = None
    if HAS_ZEROCONF:
        try:
            zc = Zeroconf()
            ServiceBrowser(zc, "_services._dns-sd._udp.local.", listener)
            time.sleep(1.5)
        except Exception:
            pass

    try:
        output = subprocess.check_output(
            ["nmap", "-sn", "-PS22,53,80,443", "-T4", subnet],
            text=True, stderr=subprocess.DEVNULL, timeout=35
        )
    except Exception as e:
        print(f"⚠️ Nmap error: {e}. Using ARP table only.")
        output = ""

    mac_map = {}
    try:
        c_out = subprocess.check_output(
            [MINI_IP, "neigh"], text=True, stderr=subprocess.DEVNULL, timeout=5
        )
        for line in c_out.splitlines():
            parts = line.split()
            if len(parts) >= 5 and "lladdr" in parts:
                ip = parts[0]
                mac = parts[parts.index("lladdr") + 1].upper()
                if IPV4_RE.match(ip) and mac != "00:00:00:00:00:00":
                    mac_map[ip] = mac
    except Exception:
        pass

    if not mac_map:
        try:
            with open("/proc/net/arp") as f:
                for line in f.readlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 4 and parts[3] != "00:00:00:00:00:00":
                        mac_map[parts[0]] = parts[3].upper()
        except Exception:
            pass

    found_ips = set(re.findall(r"Nmap scan report for (\d+\.\d+\.\d+\.\d+)", output))
    found_ips.update(mac_map.keys())
    found_ips.add(local)
    if zc:
        try:
            zc.close()
        except Exception:
            pass

    db = load_db()
    print(f"{C_CYAN}{'=' * 48}{C_RESET}")
    print(f"{C_BOLD} IP              NAME                 TYPE{C_RESET}")
    print(f"{C_CYAN}{'-' * 48}{C_RESET}")

    unknown_devices = []
    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        raw_mac = mac_map.get(ip, "Unknown")
        mac = raw_mac if raw_mac not in ("Unknown", "", "00:00:00:00:00:00") else "Private/Randomized"
        name = listener.names.get(ip) or ("Router / Gateway" if ip.endswith(".1") else "Generic")
        vendor = fetch_vendor(mac)
        dtype = guess_device_type(ip, vendor, name)

        if mac != "Private/Randomized" and mac in db:
            name = db[mac]
        elif ip in db:
            name = db[ip]
        elif ip != f"{prefix}.1":
            unknown_devices.append({"ip": ip, "mac": mac, "name": name})

        print(f" {ip:<15} {name[:20]:<20} {dtype[:20]}")
        print(f"    {C_YELLOW}MAC:{C_RESET} {mac:<19} {C_YELLOW}Vendor:{C_RESET} {vendor}")

    print(f"\n✅ {len(found_ips)} devices found.")

    if unknown_devices:
        ans = input("\n💡 Name new devices? (y/n): ").strip().lower()
        if ans == "y":
            for dev in unknown_devices:
                new_name = input(f"Enter name for {dev['ip']} (MAC: {dev['mac']}): ").strip()
                if new_name:
                    key = dev["ip"] if dev["mac"] in ("Private/Randomized", "Unknown") else dev["mac"]
                    db[key] = new_name
            save_db(db)
            print("✅ Names saved!")

def run_wifi_analyzer():
    print("\n📶 --- WI-FI SIGNAL ANALYZER ---")
    try:
        d = json.loads(subprocess.check_output(
            ["termux-wifi-connectioninfo"], text=True, stderr=subprocess.DEVNULL, timeout=5
        ))
        ssid = d.get("SSID", "Unknown")
        rssi = d.get("rssi", 0)
        speed = d.get("link_speed_mbps", "Unknown")
        freq = d.get("frequency", "Unknown")
        print(f"SSID:        {ssid}")
        print(f"RSSI:        {rssi} dBm")
        print(f"Link Speed:  {speed} Mbps")
        print(f"Frequency:   {freq} MHz")
        if isinstance(rssi, (int, float)):
            if rssi >= -50: print("Status: 🟢 Excellent")
            elif rssi >= -65: print("Status: 🟡 Good")
            elif rssi >= -75: print("Status: 🟠 Fair")
            else: print("Status: 🔴 Weak")
    except Exception:
        print("❌ Error: Install Termux:API app & termux-api package.")

def run_speed_test():
    print("\n⚡ --- INTERNET SPEED TEST ---")
    try:
        p = subprocess.check_output(
            ["ping", "-c", "3", "-W", "1", "1.1.1.1"],
            text=True, stderr=subprocess.DEVNULL, timeout=8
        )
        m = re.search(r"=\s*([\d\.]+)/([\d\.]+)/([\d\.]+)", p)
        if m:
            print(f"📡 Latency: avg {m.group(2)} ms")
    except Exception:
        pass
    print("Downloading 5MB from Cloudflare...")
    try:
        t0 = time.time()
        req = urllib.request.Request(
            "https://speed.cloudflare.com/__down?bytes=5000000",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        data = urllib.request.urlopen(req, timeout=15).read()
        dt = time.time() - t0
        mbps = (len(data) / (1024 * 1024) * 8) / dt
        print(f"✅ Downloaded {len(data)/(1024*1024):.2f} MB in {dt:.2f}s")
        print(f"🚀 Download Speed: {C_GREEN}{mbps:.2f} Mbps{C_RESET}")
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_traceroute():
    print("\n🗺️ --- TRACEROUTE ---")
    target = input("Enter website (e.g., google.com): ").strip()
    if not target:
        return
    if not shutil.which("traceroute"):
        print("❌ traceroute missing. Run: pkg install traceroute -y")
        return
    try:
        print("Tracing...\n")
        print(subprocess.check_output(
            ["traceroute", "-m", "20", "-w", "2", "-q", "1", target],
            text=True, stderr=subprocess.DEVNULL, timeout=25
        ))
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_http_headers():
    print("\n🕵️‍♂️ --- HTTP HEADER GRABBER + SECURITY AUDIT ---")
    target = input("Enter URL/domain: ").strip()
    if not target:
        return
    urls = [target] if target.startswith(("http://", "https://")) else ["https://" + target, "http://" + target]
    for url in urls:
        try:
            t0 = time.time()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 MiniFing/2.0"})
            resp = urllib.request.urlopen(req, timeout=8)
            dt = (time.time() - t0) * 1000
            print(f"\n✅ {resp.status} {resp.reason}  ({dt:.0f} ms)")
            print(f"Final URL: {resp.geturl()}")
            hdrs = {k.lower(): v for k, v in resp.info().items()}
            print("\n--- Headers ---")
            for k, v in resp.info().items():
                print(f"{k}: {v}")
            print("\n🛡️ Security Header Audit:")
            checks = [
                ("HSTS", "strict-transport-security"),
                ("Content-Security-Policy", "content-security-policy"),
                ("X-Frame-Options", "x-frame-options"),
                ("X-Content-Type-Options", "x-content-type-options"),
                ("Referrer-Policy", "referrer-policy"),
                ("Permissions-Policy", "permissions-policy")
            ]
            for label, key in checks:
                print(f"  {'✅' if key in hdrs else '❌'} {label}")
            break
        except Exception as e:
            if url == urls[-1]:
                print(f"❌ Failed: {e}")

def run_banner_grab():
    print("\n🔍 --- SMART BANNER GRABBER (HTTP/SSL/SSH/FTP/SMTP) ---")
    host = input("Enter IP or Domain: ").strip()
    port_s = input("Enter Port (e.g., 22, 80, 443): ").strip()
    if not host or not port_s:
        return
    try:
        port = int(port_s)
    except Exception:
        print("❌ Invalid port.")
        return
    try:
        raw = socket.create_connection((host, port), timeout=4)
        if port in (443, 8443):
            ctx = ssl._create_unverified_context()
            sock = ctx.wrap_socket(raw, server_hostname=host)
        else:
            sock = raw
        sock.settimeout(2)

        if port in (80, 8080, 8000, 8008, 8888, 443, 8443):
            req = f"GET / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: MiniFing/2.0\r\nConnection: close\r\n\r\n"
            sock.send(req.encode())
        elif port in (21, 25, 587, 110, 143):
            sock.send(b"\r\n")

        data = b""
        while len(data) < 8192:
            try:
                chunk = sock.recv(1024)
                if not chunk:
                    break
                data += chunk
            except socket.timeout:
                break
        sock.close()

        banner = data.decode("utf-8", "ignore").strip()
        if banner:
            print(f"\n✅ SUCCESS! Banner from {host}:{port}\n" + "-" * 45)
            for line in banner.splitlines()[:25]:
                print(line)
            print("-" * 45)
        else:
            print("✅ Connected, but no banner was sent.")
    except Exception as e:
        print(f"❌ Failed: {e}")
def send_wol():
    print("\n⚡ --- WAKE-ON-LAN ---")
    mac_input = input("Enter MAC address to wake: ").strip()
    clean = normalize_mac(mac_input)
    if not clean:
        print("❌ Invalid MAC. Expected 12 hex chars, e.g. BC:C7:46:DA:F6:0D")
        return
    payload = b"\xff" * 6 + bytes.fromhex(clean) * 16
    local = get_local_ip()
    targets = [("255.255.255.255", 9), ("255.255.255.255", 7)]
    if local:
        prefix = local.rsplit(".", 1)[0]
        targets += [(f"{prefix}.255", 9), (f"{prefix}.255", 7)]
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sent = 0
    try:
        for host, port in targets:
            try:
                s.sendto(payload, (host, port))
                sent += 1
            except Exception:
                pass
        print(f"🚀 Magic Packet sent to {format_mac(clean)} ({sent} broadcasts)!")
    finally:
        s.close()

def run_dns_lookup():
    print("\n🌐 --- DNS LOOKUP ---")
    target = input("Enter domain: ").strip()
    if not target:
        return
    try:
        hostname, aliases, ips = socket.gethostbyname_ex(target)
        print(f"✅ Host:    {hostname}")
        if aliases:
            print(f"   Aliases: {', '.join(aliases)}")
        for ip in ips:
            print(f"   A:       {ip}")
        try:
            infos = socket.getaddrinfo(target, None)
            v6 = sorted({i[4][0] for i in infos if ":" in i[4][0]})
            for ip in v6[:5]:
                print(f"   AAAA:    {ip}")
        except Exception:
            pass
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_whois():
    print("\n👤 --- WHOIS LOOKUP ---")
    target = input("Enter domain: ").strip()
    if not target:
        return
    if not shutil.which("whois"):
        print("❌ whois missing. Run: pkg install whois -y")
        return
    try:
        res = subprocess.run(["whois", target], capture_output=True, text=True, timeout=20)
        out = res.stdout or res.stderr
        keys = ("domain name:", "registrar:", "registrar url:", "creation date:", "updated date:", "registry expiry", "expiry", "name server:", "dnssec:", "status:")
        printed = 0
        for line in out.splitlines():
            low = line.lower().strip()
            if any(k in low for k in keys):
                print(line.strip())
                printed += 1
        if printed == 0:
            print("\n".join(out.splitlines()[:25]))
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_hash_generator():
    print("\n🔐 --- MULTI-HASH GENERATOR ---")
    text = input("Enter text: ")
    if not text:
        return
    salt = input("Salt (optional, press Enter to skip): ")
    data = (text + salt).encode()
    print(f"\nInput: {text}" + (f" + salt '{salt}'" if salt else ""))
    for name, fn in [
        ("MD5", hashlib.md5), ("SHA1", hashlib.sha1), ("SHA224", hashlib.sha224),
        ("SHA256", hashlib.sha256), ("SHA384", hashlib.sha384), ("SHA512", hashlib.sha512)
    ]:
        print(f"{name + ':':<8} {fn(data).hexdigest()}")

def run_ip_geo():
    print("\n🌍 --- IP GEOLOCATION ---")
    ip = input("Enter public IP (blank = auto-detect): ").strip()

    def is_private(s):
        return (s.startswith(("10.", "127.", "192.168.", "169.254.")) or
                re.match(r"^172\.(1[6-9]|2\d|3[0-1])\.", s) is not None)

    if not ip or is_private(ip):
        if ip:
            print("🏠 Private IP detected. Fetching your public IP instead...")
        try:
            ip = urllib.request.urlopen("https://api.ipify.org", timeout=6).read().decode().strip()
            print(f"🌍 Public IP: {ip}")
        except Exception as e:
            print(f"❌ Could not detect public IP: {e}")
            return
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,zip,lat,lon,timezone,isp,org,as,query,mobile,proxy,hosting"
        data = json.loads(urllib.request.urlopen(url, timeout=6).read().decode())
        if data.get("status") != "success":
            print(f"❌ Lookup failed: {data.get('message')}")
            return
        print(f"📍 IP:        {data.get('query')}")
        print(f"🏳️ Country:   {data.get('country')}")
        print(f"🏙️ City:      {data.get('city')}, {data.get('regionName')} {data.get('zip','')}")
        print(f"🛰️ Coords:    {data.get('lat')}, {data.get('lon')}")
        print(f"🗺️ Map:       https://www.google.com/maps?q={data.get('lat')},{data.get('lon')}")
        print(f"🏢 ISP:       {data.get('isp')}")
        print(f"📡 Org/AS:    {data.get('org')} | {data.get('as')}")
        print(f"🕒 Timezone:  {data.get('timezone')}")
        print(f"📱 Mobile:    {data.get('mobile')} | Proxy: {data.get('proxy')} | Hosting: {data.get('hosting')}")
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_subdomain_finder():
    print("\n🔎 --- SUBDOMAIN FINDER (crt.sh OSINT) ---")
    domain = input("Enter domain (e.g., example.com): ").strip().lower()
    if not domain:
        return
    print("Querying certificate transparency logs...")
    try:
        url = f"https://crt.sh/?q=%25.{domain}&output=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
        subs = set()
        for entry in data:
            for sub in entry.get("name_value", "").splitlines():
                sub = sub.strip().lower().lstrip("*.")
                if sub and domain in sub:
                    subs.add(sub)
        subs = sorted(subs)
        print(f"✅ Found {len(subs)} unique subdomains:\n")
        for s in subs[:100]:
            print(f"  - {s}")
        if len(subs) > 100:
            print(f"... and {len(subs) - 100} more")
        if subs and input("\nSave to file? (y/n): ").strip().lower() == "y":
            out_path = os.path.expanduser(f"~/mini-fing/subdomains_{domain}.txt")
            with open(out_path, "w") as f:
                f.write("\n".join(subs))
            print(f"✅ Saved to {out_path}")
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_password_gen():
    print("\n🔑 --- STRONG PASSWORD GENERATOR ---")
    len_s = input("Length (default 20): ").strip()
    length = int(len_s) if len_s.isdigit() and 8 <= int(len_s) <= 128 else 20
    chars = string.ascii_lowercase + string.ascii_uppercase + string.digits + "!@#$%^&*()-_=+[]{};:,.?/"
    while True:
        pwd = "".join(random.SystemRandom().choice(chars) for _ in range(length))
        if (any(c.islower() for c in pwd) and any(c.isupper() for c in pwd)
                and any(c.isdigit() for c in pwd) and any(c in "!@#$%^&*()-_=+[]{};:,.?/" for c in pwd)):
            break
    entropy = length * (len(chars).bit_length() - 1)
    print(f"\n✅ Password: {C_GREEN}{pwd}{C_RESET}")
    print(f"🔐 Entropy:  ~{entropy} bits | Length: {length}")

def parse_port_spec(spec):
    if not spec.strip():
        return sorted(PORT_SERVICES.keys())
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            a, b = int(a), int(b)
            if a > b or (b - a) > 1000:
                raise ValueError("Range too large")
            ports.update(range(a, b + 1))
        elif part.isdigit():
            p = int(part)
            if not 1 <= p <= 65535:
                raise ValueError("Invalid port")
            ports.add(p)
        else:
            raise ValueError("Bad port spec")
    return sorted(ports)

def run_port_scanner():
    print("\n🚪 --- ENHANCED PORT SCANNER ---")
    target = input("Enter IP or Domain: ").strip()
    if not target:
        return
    try:
        ip = socket.gethostbyname(target)
    except Exception:
        print("❌ Could not resolve target.")
        return
    spec = input("Ports [blank=top50] or CSV/range (e.g. 1-100,443): ").strip()
    try:
        ports = parse_port_spec(spec)
    except Exception as e:
        print(f"❌ Bad port spec: {e}")
        return
    print(f"Scanning {ip} ({len(ports)} ports)...\n")

    def scan_one(p):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.8)
        t0 = time.time()
        rc = s.connect_ex((ip, p))
        dt = (time.time() - t0) * 1000
        s.close()
        if rc == 0:
            return p, dt
        return None

    open_ports = []
    with ThreadPoolExecutor(max_workers=100) as ex:
        for res in ex.map(scan_one, ports):
            if res:
                open_ports.append(res)

    if not open_ports:
        print("❌ No open ports found (or host firewalled/down).")
        return
    for p, dt in sorted(open_ports):
        service = PORT_SERVICES.get(p, "Unknown")
        print(f"✅ {p:<5}/tcp OPEN  {service:<16} ({dt:.0f} ms)")
    print(f"\n✅ Found {len(open_ports)} open ports.")

def run_mac_lookup():
    print("\n🏢 --- MAC VENDOR LOOKUP ---")
    mac = input("Enter MAC address: ").strip()
    clean = normalize_mac(mac)
    if not clean:
        print("❌ Invalid MAC format.")
        return
    pretty = format_mac(clean)
    print(f"Normalized: {pretty}")
    if is_local_mac(clean):
        print("⚠️ Locally administered/randomized MAC — likely a phone using Private MAC.")
    vendor = fetch_vendor(pretty)
    print(f"✅ Vendor: {vendor}")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def run_url_expander():
    print("\n🔗 --- URL EXPANDER (REDIRECT CHAIN) ---")
    url = input("Enter short URL: ").strip()
    if not url:
        return
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    opener = urllib.request.build_opener(NoRedirect)
    print("\nRedirect chain:")
    for hop in range(10):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            resp = opener.open(req, timeout=6)
            print(f"  {hop + 1}. {url} -> {resp.status} (Final)")
            break
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location")
            print(f"  {hop + 1}. {url} -> {e.code}" + (f" -> {loc}" if loc else ""))
            if e.code in (301, 302, 303, 307, 308) and loc:
                url = urllib.parse.urljoin(url, loc)
                continue
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            break

def run_base64_tool():
    print("\n🔤 --- BASE64 ENCODER / DECODER ---")
    print("1. Encode\n2. Decode")
    choice = input("Choose (1/2): ").strip()
    text = input("Enter text: ").strip()
    if not text:
        return
    try:
        if choice == "1":
            print(f"\n✅ Encoded:\n{base64.b64encode(text.encode()).decode()}")
        elif choice == "2":
            padded = text + "=" * (-len(text) % 4)
            raw = base64.b64decode(padded)
            print(f"\n✅ Decoded:\n{raw.decode('utf-8', 'ignore')}")
        else:
            print("❌ Invalid choice.")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_ssl_checker():
    print("\n🔒 --- SSL CERTIFICATE CHECKER ---")
    domain = input("Enter domain (e.g., github.com): ").strip()
    if not domain:
        return
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=6) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                ver = ssock.version()
                cipher = ssock.cipher()
                subject = {k: v for k, v in [x[0] for x in cert.get("subject", [])]}
                issuer = {k: v for k, v in [x[0] for x in cert.get("issuer", [])]}
                print(f"✅ Subject CN: {subject.get('commonName')}")
                print(f"🏢 Issuer:     {issuer.get('organizationName')} ({issuer.get('commonName')})")
                print(f"📅 Valid From: {cert.get('notBefore')}")
                print(f"📅 Expiry:     {cert.get('notAfter')}")
                try:
                    exp_ts = ssl.cert_time_to_seconds(cert["notAfter"])
                    days = (datetime.datetime.fromtimestamp(exp_ts) - datetime.datetime.now()).days
                    print(f"⏳ Days Left:  {days} days" + (" 🚨 EXPIRED" if days < 0 else ""))
                except Exception:
                    pass
                print(f"🔐 TLS:        {ver} | {cipher}")
                sans = cert.get("subjectAltName", [])
                names = [v for k, v in sans if k == "DNS"][:8]
                if names:
                    print(f"🌐 SANs:       {', '.join(names)}")
    except Exception as e:
        print(f"❌ SSL check failed: {e}")

def run_web_tech_detector():
    print("\n💻 --- ENHANCED WEB TECH DETECTOR ---")
    target = input("Enter website (e.g., example.com): ").strip()
    if not target:
        return
    urls = [target] if target.startswith(("http://", "https://")) else ["https://" + target, "http://" + target]
    resp = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            resp = urllib.request.urlopen(req, timeout=8)
            break
        except urllib.error.HTTPError as e:
            resp = e
            break
        except Exception:
            continue
    if not resp:
        print("❌ Could not connect.")
        return
    try:
        html = resp.read(300000).decode("utf-8", "ignore").lower()
        hdrs = {k.lower(): v for k, v in resp.info().items()}
        server = hdrs.get("server", "")
        powered = hdrs.get("x-powered-by", "")
        via = hdrs.get("via", "")
        checks = [
            ("WordPress", "wp-content" in html or "wp-json" in html),
            ("Shopify", "shopify" in html),
            ("React", "react" in html or "data-reactroot" in html),
            ("Next.js", "_next/" in html or "next.js" in html),
            ("Vue.js", "vue" in html or "__vue__" in html),
            ("Angular", "ng-version" in html or "angular" in html),
            ("jQuery", "jquery" in html),
            ("Bootstrap", "bootstrap" in html),
            ("Tailwind CSS", "tailwind" in html),
            ("Cloudflare", "cloudflare" in server.lower() or "cf-ray" in hdrs),
            ("AWS CloudFront", "cloudfront" in via.lower() or "x-amz-cf-id" in hdrs),
            ("Amazon S3", "amazons3" in server.lower() or "x-amz-request-id" in hdrs),
            ("Nginx", "nginx" in server.lower()),
            ("Apache", "apache" in server.lower()),
            ("LiteSpeed", "litespeed" in server.lower()),
            ("Vercel", "vercel" in server.lower() or "x-vercel-id" in hdrs),
            ("Netlify", "netlify" in server.lower()),
            ("PHP", "php" in powered.lower()),
            ("Laravel", "laravel" in html),
            ("Django", "csrfmiddlewaretoken" in html or "django" in html),
            ("Flask", "flask" in server.lower()),
            ("Google Analytics", "google-analytics" in html or "gtag(" in html),
            ("Google Tag Manager", "googletagmanager" in html),
            ("Font Awesome", "fontawesome" in html)
        ]
        print(f"Final URL: {resp.geturl()}")
        print(f"Server: {server or 'Unknown'} | X-Powered-By: {powered or 'Unknown'}")
        print("\n✅ Detected:")
        found = False
        for name, ok in checks:
            if ok:
                print(f"  - {name}")
                found = True
        if not found:
            print("  - No major signatures found")
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_hash_cracker():
    print("\n🔨 --- MULTI-HASH CRACKER (WORDLIST) ---")
    target = input("Enter hash (MD5/SHA1/SHA256): ").strip().lower()
    if not re.fullmatch(r"[a-f0-9]+", target):
        print("❌ Invalid hex hash.")
        return
    if len(target) == 32:
        algo, fn = "MD5", hashlib.md5
    elif len(target) == 40:
        algo, fn = "SHA1", hashlib.sha1
    elif len(target) == 64:
        algo, fn = "SHA256", hashlib.sha256
    else:
        print("❌ Unsupported hash length.")
        return
    print(f"Detected: {algo}")
    wordlist = [
        "123456","password","12345678","qwerty","123456789","12345","1234","111111",
        "1234567","dragon","123123","baseball","abc123","football","monkey","letmein",
        "shadow","master","696969","mustang","666666","888888","admin","admin123",
        "root","toor","password123","password1","passw0rd","welcome","login","user",
        "guest","test","test123","iloveyou","princess","sunshine","trustno1","whatever",
        "qazwsx","159753","987654321","1234567890","112233","123321","654321","7777777",
        "555555","000000","121212","1q2w3e4r","1qaz2wsx","zxcvbnm","asdfghjkl",
        "qwertyuiop","letmein123","changeme","default","secret","hunter","buster",
        "soccer","jordan","michael","superman","batman","freedom","hello","charlie",
        "donald","football1","baseball1","starwars","computer","internet","samsung",
        "google","apple","android","iphone","vivo","oppo","xiaomi","airtel","jio"
    ]
    custom = input("Custom wordlist path (optional): ").strip()
    if custom:
        p = os.path.expanduser(custom)
        if os.path.exists(p):
            try:
                with open(p, "r", errors="ignore") as f:
                    wordlist.extend([w.strip() for w in f if w.strip()])
                print(f"Loaded {len(wordlist)} words.")
            except Exception as e:
                print(f"⚠️ Could not read wordlist: {e}")
        else:
            print("⚠️ Custom wordlist not found; using built-in.")
    print("Cracking...")
    for word in wordlist:
        if fn(word.encode()).hexdigest() == target:
            print(f"✅ PASSWORD FOUND: {C_GREEN}{word}{C_RESET}")
            return
    print("❌ Not found in wordlist.")

def run_dir_buster():
    print("\n🚪 --- ENHANCED DIR BUSTER ---")
    print("⚠️ Only scan sites you own or have written permission to test.")
    if input("Continue? (y/n): ").strip().lower() != "y":
        return
    target = input("Enter website (e.g., https://example.com): ").strip()
    if not target:
        return
    if not target.startswith(("http://", "https://")):
        target = "https://" + target
    base = target.rstrip("/")
    custom = input("Custom wordlist path (optional): ").strip()
    paths = list(DIR_WORDLIST)
    if custom:
        p = os.path.expanduser(custom)
        if os.path.exists(p):
            try:
                with open(p, "r", errors="ignore") as f:
                    paths = [line.strip().lstrip("/") for line in f if line.strip()]
                print(f"Loaded {len(paths)} custom paths.")
            except Exception as e:
                print(f"⚠️ Could not read wordlist: {e}")
        else:
            print("⚠️ Custom wordlist not found; using built-in.")
    print(f"\nFuzzing {base} with {len(paths)} paths...\n")

    def check_path(path):
        url = f"{base}/{path.lstrip('/')}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 15) MiniFing/2.0"})
            resp = urllib.request.urlopen(req, timeout=3)
            code = resp.status
            resp.close()
            return path, code, url
        except urllib.error.HTTPError as e:
            code = e.code
            e.close()
            return path, code, url
        except Exception:
            return None

    interesting = {200, 201, 204, 301, 302, 307, 308, 401, 403, 405, 500}
    results = []
    with ThreadPoolExecutor(max_workers=20) as ex:
        for res in ex.map(check_path, paths):
            if res and res[1] in interesting:
                results.append(res)

    if not results:
        print("❌ No interesting paths found.")
        return
    for path, code, url in sorted(results):
      
        if code == 200:
            print(f"{C_GREEN}[200] {url}{C_RESET}")
        elif code in (301, 302, 307, 308):
            print(f"{C_YELLOW}[{code}] {url}{C_RESET} (redirect)")
        elif code in (401, 403):
            print(f"{C_CYAN}[{code}] {url}{C_RESET} (exists, forbidden)")
        else:
            print(f"[{code}] {url}")
    print(f"\n✅ Found {len(results)} interesting paths.")

def run_arp_spoof_detector():
    print("\n🛡️ --- ARP SPOOF DETECTOR ---")
    ip_to_mac = {}
    mac_to_ips = {}
    problems = []
    try:
        out = subprocess.check_output([MINI_IP, "neigh"], text=True, stderr=subprocess.DEVNULL, timeout=5)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 5 and "lladdr" in parts:
                ip = parts[0]
                mac = parts[parts.index("lladdr") + 1].upper()
                if not IPV4_RE.match(ip): continue
                if mac in ("00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF") or mac.startswith("33:33"): continue
                if ip in ip_to_mac and ip_to_mac[ip] != mac:
                    problems.append(f"IP {ip} has multiple MACs: {ip_to_mac[ip]} & {mac}")
                ip_to_mac[ip] = mac
                mac_to_ips.setdefault(mac, set()).add(ip)
        if problems:
            for p in problems: print(f"🚨 WARNING: {p}")
        else:
            print("✅ No duplicate IP/MAC conflicts detected. Network looks clean.")
    except Exception as e:
        print(f"❌ Failed: {e}")

def run_port_ping():
    print("\n🎯 --- PORT PING ---")
    target = input("Enter IP: ").strip()
    if not target: return
    ports = [80, 443, 22, 53, 8080, 8443, 3389]
    def check(p):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1.0)
        rc = s.connect_ex((target, p))
        s.close()
        return p if rc == 0 else None
    with ThreadPoolExecutor(max_workers=10) as ex:
        open_ports = [p for p in ex.map(check, ports) if p]
    if open_ports:
        print(f"✅ {target} is ALIVE. Open ports: {', '.join(map(str, open_ports))}")
    else:
        print(f"❌ {target} is DEAD or firewalled.")

def run_advanced_dns():
    print("\n🌐 --- ADVANCED DNS RECORDS ---")
    domain = input("Enter domain: ").strip()
    if not domain: return
    if not shutil.which("nslookup"):
        print("❌ nslookup missing. Run: pkg install dnsutils -y")
        try: print("A (fallback):", socket.gethostbyname_ex(domain))
        except Exception as e: print(f"❌ {e}")
        return
    for rtype in ["A", "AAAA", "MX", "TXT", "NS", "CNAME", "SOA"]:
        try:
            out = subprocess.check_output(["nslookup", f"-type={rtype}", domain], text=True, stderr=subprocess.DEVNULL, timeout=6)
            lines = [l.strip() for l in out.splitlines() if l.strip() and not l.strip().startswith(("Server:", "Address:"))]
            print(f"\n[{rtype}]")
            for l in lines[:8]: print(f"  {l}")
        except Exception: pass

def run_status_check():
    print("\n🌐 --- WEBSITE STATUS CHECKER ---")
    url = input("Enter URL: ").strip()
    if not url: return
    if not url.startswith(("http://", "https://")): url = "https://" + url
    try:
        t0 = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req, timeout=8)
        body = resp.read(200000)
        dt = (time.time() - t0) * 1000
        print(f"✅ Status: {resp.status} {resp.reason}")
        print(f"Final URL: {resp.geturl()}")
        print(f"Response Time: {dt:.0f} ms")
        print(f"Content-Type: {resp.headers.get('Content-Type')}")
        print(f"Server: {resp.headers.get('Server', 'Unknown')}")
        print(f"Read: {len(body)} bytes")
    except urllib.error.HTTPError as e:
        print(f"⚠️ HTTP {e.code} {e.reason}")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_file_hasher():
    print("\n📂 --- FILE HASHER ---")
    path = input("Enter file path: ").strip()
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        print("❌ File not found."); return
    size = os.path.getsize(path)
    try:
        h_md5 = hashlib.md5(); h_sha1 = hashlib.sha1(); h_sha256 = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h_md5.update(chunk); h_sha1.update(chunk); h_sha256.update(chunk)
        print(f"File:   {path}\nSize:   {size} bytes")
        print(f"MD5:    {h_md5.hexdigest()}")
        print(f"SHA1:   {h_sha1.hexdigest()}")
        print(f"SHA256: {h_sha256.hexdigest()}")
    except Exception as e: print(f"❌ Error: {e}")
def run_uuid_gen():
    print("\n🆔 --- UUID GENERATOR ---")
    n_s = input("How many? (default 1): ").strip()
    n = int(n_s) if n_s.isdigit() and 1 <= int(n_s) <= 100 else 1
    for _ in range(n): print(uuid.uuid4())

def run_qr_gen():
    print("\n🔳 --- QR CODE GENERATOR ---")
    text = input("Enter text/URL: ").strip()
    if not text: return
    if not shutil.which("qrencode"):
        print("❌ qrencode missing. Run: pkg install libqrencode -y"); return
    try:
        out = subprocess.check_output(["qrencode", "-t", "ANSIUTF8", "-m", "2", text], text=True, timeout=5)
        print(out)
        png_path = os.path.expanduser("~/qr_code.png")
        subprocess.run(["qrencode", "-o", png_path, text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(png_path): print(f"✅ Saved PNG: {png_path}")
    except Exception as e: print(f"❌ Failed: {e}")

def run_live_network():
    local = get_local_ip()
    if not local: print("❌ No local IP."); return
    prefix = local.rsplit(".", 1)[0]
    known = set()
    print(f"\n📡 --- LIVE NETWORK RADAR ({prefix}.x) ---\nPress CTRL+C to stop.")
    time.sleep(1)
    try:
        while True:
            active = []
            with ThreadPoolExecutor(max_workers=60) as ex:
                for res in ex.map(ping_once, [f"{prefix}.{i}" for i in range(1, 255)]):
                    if res: active.append(res)
            current = set(active)
            new = current - known; left = known - current
            print("\033[2J\033[H" + "="*50)
            print("📡 LIVE NETWORK COMMAND CENTER (CTRL+C to stop)")
            print("="*50 + f"\n🔄 {prefix}.0/24\n")
            print(f"🟢 ACTIVE DEVICES ({len(current)}):")
            for ip in sorted(active, key=lambda x: int(x.split(".")[-1])):
                tag = " [JUST CONNECTED!]" if ip in new else (" (Router)" if ip.endswith(".1") else "")
                print(f"  -> {ip}{tag}")
            if left:
                print("\n🔴 DISCONNECTED:")
                for ip in sorted(left, key=lambda x: int(x.split(".")[-1])): print(f"  -> {ip} (offline)")
            print("\nWaiting 4 seconds...")
            known = current
            time.sleep(4)
    except KeyboardInterrupt:
        print("\n⏹️ Live radar stopped.")

def run_activity_profiler():
    print("\n🕵️‍♂️ --- ACTIVITY PROFILER ---")
    ip = input("Enter IP address: ").strip()
    if not ip: return
    print(f"\nProfiling {ip}...")
    try:
        out = subprocess.check_output(["ping", "-c", "5", "-W", "1", ip], text=True, stderr=subprocess.STDOUT, timeout=10)
        m = re.search(r"=\s*([\d\.]+)/([\d\.]+)/([\d\.]+)/([\d\.]+)", out)
        if m:
            mn, avg, mx, jit = map(float, m.groups())
            print(f"Latency: min {mn:.1f} ms | avg {avg:.1f} ms | max {mx:.1f} ms | jitter {jit:.1f} ms")
            if avg > 100: print("Traffic: 🔴 HEAVY (4K streaming/downloading)")
            elif avg > 30: print("Traffic: 🟡 MODERATE (HD video/browsing)")
            else: print("Traffic: 🟢 LIGHT / IDLE")
    except Exception:
        print("❌ Device offline or blocking pings."); return
    guess_ports = {3074:"Xbox/COD", 3478:"PlayStation", 25565:"Minecraft", 27015:"Steam/CS", 1935:"Live Stream", 8080:"Web/Proxy", 445:"SMB Share", 139:"NetBIOS", 62078:"iPhone Sync", 9100:"Printer"}
    def check(p):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(0.5)
        rc = s.connect_ex((ip, p)); s.close()
        return p if rc == 0 else None
    with ThreadPoolExecutor(max_workers=10) as ex:
        opened = [p for p in ex.map(check, guess_ports.keys()) if p]
    print("\nPort activity:")
    if opened:
        for p in opened: print(f"  ✅ {p} -> {guess_ports[p]}")
        if any(p in (3074, 3478, 25565, 27015) for p in opened): print("🎮 Likely GAMING device.")
        if 1935 in opened: print("🎥 Likely LIVE STREAMING.")
    else: print("  - No specific game/streaming ports detected.")

def main():
    while True:
        print("\n" + "="*35 + "\n🔥 MINI-FING: ULTIMATE v2 🔥\n" + "="*35)
        print("1.  Network Scanner\n2.  Wi-Fi Analyzer\n3.  Speed Test\n4.  Traceroute\n5.  Header Grab + Audit\n6.  Banner Grabber\n7.  Wake-on-LAN\n8.  DNS Lookup\n9.  WHOIS\n10. Multi-Hash Gen\n11. IP Geolocation\n12. Subdomain Finder\n13. Password Gen\n14. Enhanced Port Scan\n15. MAC Lookup\n16. URL Expander\n17. Base64 Tool\n18. SSL Checker\n19. Web Tech Detect\n20. Multi-Hash Cracker\n21. Enhanced Dir Buster\n22. ARP Spoof Detector\n23. Port Ping\n24. Advanced DNS\n25. Web Status\n26. File Hasher\n27. UUID Gen\n28. QR Code\n29. Live Radar\n30. Activity Profiler\n31. Nearby Radar\n32. EXIF Photo Spy\n33. Exit")
        print("="*35)
        try: choice = input("Choose (1-33): ").strip()
        except (KeyboardInterrupt, EOFError): print("\nExiting. Stay stealthy! 🕵️‍♂️"); break
        if choice == "33": print("Exiting. Stay stealthy! 🕵️‍♂️"); break
        try:
            if choice == "1": run_network_scan()
            elif choice == "2": run_wifi_analyzer()
            elif choice == "3": run_speed_test()
            elif choice == "4": run_traceroute()
            elif choice == "5": run_http_headers()
            elif choice == "6": run_banner_grab()
            elif choice == "7": send_wol()
            elif choice == "8": run_dns_lookup()
            elif choice == "9": run_whois()
            elif choice == "10": run_hash_generator()
            elif choice == "11": run_ip_geo()
            elif choice == "12": run_subdomain_finder()
            elif choice == "13": run_password_gen()
            elif choice == "14": run_port_scanner()
            elif choice == "15": run_mac_lookup()
            elif choice == "16": run_url_expander()
            elif choice == "17": run_base64_tool()
            elif choice == "18": run_ssl_checker()
            elif choice == "19": run_web_tech_detector()
            elif choice == "20": run_hash_cracker()
            elif choice == "21": run_dir_buster()
            elif choice == "22": run_arp_spoof_detector()
            elif choice == "23": run_port_ping()
            elif choice == "24": run_advanced_dns()
            elif choice == "25": run_status_check()
            elif choice == "26": run_file_hasher()
            elif choice == "27": run_uuid_gen()
            elif choice == "28": run_qr_gen()
            elif choice == "29": run_live_network()
            elif choice == "30": run_activity_profiler()
            elif choice == "31":
                from nearby import main as nearby_main
                nearby_main()
            elif choice == "32":
                from exif_spy import main as exif_main
                exif_main()
            else: print("❌ Invalid choice.")
        except KeyboardInterrupt:
            print("\n⏹️ Tool stopped. Returning to menu..."); time.sleep(0.4)
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
