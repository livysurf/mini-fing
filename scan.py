#!/usr/bin/env python3
"""Mini-Fing: Cyberpunk Edition"""
import subprocess, socket, re, urllib.request, time, json, os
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
    except:
        pass

def fetch_vendor(mac):
    if mac in ["Unknown", "Private/Randomized", "00:00:00:00:00:00"]: 
        return "Hidden"
    try:
        time.sleep(1.2)
        url = f"https://api.macvendors.com/{mac}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req, timeout=3)
        return response.read().decode('utf-8')
    except Exception:
        return "Hidden"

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
            if "62078/tcp" in output: return "iPhone (Port 62078)"
            if "80/tcp" in output or "443/tcp" in output: return "Web Server / Smart Device"
        except Exception:
            pass
    return "Generic Device"

def send_wol(mac):
    mac_clean = mac.replace(":", "").replace("-", "").replace(" ", "")
    if len(mac_clean) != 12:
        print("❌ Invalid MAC address format.")
        return
    mac_bytes = bytes.fromhex(mac_clean)
    payload = b'\xff' * 6 + mac_bytes * 16
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        s.sendto(payload, ('255.255.255.255', 9))
        s.sendto(payload, ('255.255.255.255', 7))
        print(f"🚀 Magic Packet sent to {mac}!")
    except Exception as e:
        print(f"❌ Failed to send WoL: {e}")
    finally:
        s.close()

class MDNSListener:
    def __init__(self):
        self.names = {}
    def add_service(self, zc, type_, name):
        try:
            info = zc.get_service_info(type_, name)
            if info and info.addresses:
                ip = socket.inet_ntoa(info.addresses[0])
                self.names[ip] = name.split('.')[0]
        except Exception:
            pass
    def update_service(self, zc, type_, name):
        pass

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=4)

def run_wifi_analyzer():
    print("\n📶 --- WIFI SIGNAL ANALYZER ---")
    try:
        output = subprocess.check_output(["termux-wifi-connectioninfo"], text=True)
        data = json.loads(output)
        print(f"Network Name (SSID): {data.get('SSID', 'Unknown')}")
        print(f"Signal Strength:     {data.get('rssi', 'Unknown')} dBm")
        print(f"Link Speed:          {data.get('link_speed_mbps', 'Unknown')} Mbps")
        print(f"Frequency:           {data.get('frequency', 'Unknown')} MHz")
    except Exception:
        print("❌ Error: Make sure you installed the Termux:API app.")

def run_speed_test():
    print("\n⚡ --- INTERNET SPEED TEST ---")
    print("Downloading 5MB test file...")
    url = "https://speed.cloudflare.com/__down?bytes=5000000"
    try:
        start_time = time.time()
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req)
        data = response.read()
        duration = time.time() - start_time
        speed_mbps = ((len(data) / (1024 * 1024)) * 8) / duration
        print(f"✅ Downloaded 5MB in {duration:.2f}s.")
        print(f"🚀 Download Speed: {speed_mbps:.2f} Mbps")
    except Exception as e:
        print(f"❌ Speed test failed: {e}")

def run_traceroute():
    print("\n🗺️ --- TRACEROUTE ---")
    target = input("Enter a website to trace (e.g., google.com): ")
    if not target: return
    try:
        print(subprocess.check_output(["traceroute", "-m", "15", target], text=True))
    except Exception as e:
        print(f"❌ Traceroute failed: {e}")

# --- NEW: HTTP HEADER GRABBER ---
def run_http_headers():
    print("\n🕵️‍♂️ --- HTTP HEADER GRABBER ---")
    target = input("Enter website (e.g., example.com): ")
    if not target: return
    if not target.startswith("http"): target = "http://" + target
    
    print(f"Fetching headers for {target}...\n")
    try:
        req = urllib.request.Request(target, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req, timeout=5)
        headers = response.info()
        for key, value in headers.items():
            print(f"{key}: {value}")
    except Exception as e:
        print(f"❌ Failed to fetch headers: {e}")

# --- NEW: BANNER GRABBER ---
def run_banner_grab():
    print("\n🔍 --- BANNER GRABBER (DEEP PORT SCAN) ---")
    ip = input("Enter IP address (e.g., 192.168.1.1): ")
    port = input("Enter Port (e.g., 21, 22, 80): ")
    if not ip or not port: return
    
    try:
        port = int(port)
        print(f"Connecting to {ip}:{port} to steal the banner...")
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        s.connect((ip, port))
        
        # Some services need a newline to send their banner
        s.send(b'\r\n')
        banner = s.recv(1024).decode('utf-8', errors='ignore').strip()
        s.close()
        
        if banner:
            print(f"\n✅ SUCCESS! Banner from {ip}:{port}:\n")
            print("--------------------------------------------------")
            print(banner)
            print("--------------------------------------------------")
        else:
            print(f"✅ Connected, but no banner was sent by the service on port {port}.")
    except Exception as e:
        print(f"❌ Failed to grab banner: {e}")


def main():
    local = get_local_ip()
    prefix = ".".join(local.split(".")[:3])
    subnet = f"{prefix}.0/24"
    
    print(f"📡 Your IP: {local}")
    print(f"🔍 Scanning {subnet} ...\n")

    for i in range(1, 255):
        udp_wakeup(f"{prefix}.{i}")
    time.sleep(2)

    zc = Zeroconf()
    listener = MDNSListener()
    browser = ServiceBrowser(zc, "_services._dns-sd._udp.local.", listener)
    time.sleep(2)

    ports = "53,80,443"
    try:
        output = subprocess.check_output(["nmap", "-sn", f"-PS{ports}", subnet], text=True)
    except Exception as e:
        print(f"Error running Nmap: {e}")
        return

    mac_map = {}
    try:
        tool_path = "/data/data/com.termux/files/home/ip4termux/mini_ip"
        c_out = subprocess.check_output([tool_path, "neigh"], text=True)
        for line in c_out.splitlines():
            parts = line.split()
            if len(parts) >= 5 and "lladdr" in parts:
                ip = parts[0]
                mac_idx = parts.index("lladdr") + 1
                mac_map[ip] = parts[mac_idx].upper()
    except Exception:
        pass

    found_ips = re.findall(r'Nmap scan report for (\d+\.\d+\.\d+\.\d+)', output)
    zc.close()

    db = load_db()
    
    print(f"{'IP':<16}{'NAME':<18}{'TYPE':<18}{'VENDOR':<15}")
    print("-" * 75)
    
    unknown_devices = []

    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        mac = mac_map.get(ip, "Unknown")
        name = listener.names.get(ip) or "Unknown"
        vendor_name = fetch_vendor(mac)
        
        if mac == "Unknown" or mac == "00:00:00:00:00:00":
            mac = "Private/Randomized"
        
        if name == "Unknown":
            name = "Router / Gateway" if ip.endswith(".1") else "Generic"
            
        if vendor_name == "Unknown":
            vendor_name = "Hidden"

        if mac != "Private/Randomized" and mac in db:
            name = db[mac]
        elif ip in db:
            name = db[ip]
        elif ip != f"{prefix}.1":
            unknown_devices.append({"ip": ip, "mac": mac, "name": name})
            
        device_type = guess_device_type(ip, vendor_name, name)
            
        if len(name) > 16: name = name[:13] + "..."
        if len(device_type) > 16: device_type = device_type[:13] + "..."
        if len(vendor_name) > 14: vendor_name = vendor_name[:11] + "..."
            
        print(f"{ip:<16}{name:<18}{device_type:<18}{vendor_name:<15}")
        
    print(f"\n✅ {len(found_ips)} devices found.")

    if unknown_devices:
        print("\n💡 We found devices we haven't named yet!")
        ans = input("Do you want to name them now? (y/n): ").lower().strip()
        
        if ans == 'y':
            for dev in unknown_devices:
                new_name = input(f"\nEnter name for {dev['ip']} (MAC: {dev['mac']}): ")
                if new_name.strip():
                    save_key = dev['mac'] if dev['mac'] != "Private/Randomized" else dev['ip']
                    db[save_key] = new_name.strip()
            
            save_db(db)
            print("\n✅ Names saved!")

    print("\n" + "="*30)
    wol_ans = input("⚡ Do you want to wake a sleeping device? (y/n): ").lower().strip()
    if wol_ans == 'y':
        target_mac = input("Enter the MAC address to wake: ")
        send_wol(target_mac)

    # --- CYBERPUNK TOOLS MENU ---
    print("\n" + "="*30)
    print("🛠️  EXTRA TOOLS")
    print("1. Wi-Fi Signal Analyzer")
    print("2. Internet Speed Test")
    print("3. Traceroute (Map connection path)")
    print("4. HTTP Header Grabber (Site Recon)")
    print("5. Banner Grabber (Deep Port Scan)")
    print("6. Exit")
    tool_choice = input("Choose a tool (1-6): ").strip()
    
    if tool_choice == '1': run_wifi_analyzer()
    elif tool_choice == '2': run_speed_test()
    elif tool_choice == '3': run_traceroute()
    elif tool_choice == '4': run_http_headers()
    elif tool_choice == '5': run_banner_grab()
    else: print("Exiting. Stay stealthy! 🕵️‍♂️")

if __name__ == "__main__":
    main()
