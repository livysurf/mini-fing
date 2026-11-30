#!/usr/bin/env python3
"""Mini-Fing: Interactive Namer Edition (Vivo Optimized)"""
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

def main():
    local = get_local_ip()
    prefix = ".".join(local.split(".")[:3])
    subnet = f"{prefix}.0/24"
    
    print(f"📡 Your IP: {local}")
    print(f"🔍 Scanning {subnet} ...\n")

    # 1. Wake up devices
    for i in range(1, 255):
        udp_wakeup(f"{prefix}.{i}")
    time.sleep(2)

    # 2. mDNS Listener
    zc = Zeroconf()
    listener = MDNSListener()
    browser = ServiceBrowser(zc, "_services._dns-sd._udp.local.", listener)
    time.sleep(2)

    # 3. LIGHTER Nmap Scan (Only 3 ports to stop Vivo from crashing it)
    ports = "53,80,443"
    try:
        output = subprocess.check_output(["nmap", "-sn", f"-PS{ports}", subnet], text=True)
    except Exception as e:
        print(f"Error running Nmap (Vivo network block): {e}")
        return

    # 4. Get MACs from C-tool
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
    
    print(f"{'IP':<16}{'NAME':<22}{'MAC':<20}{'VENDOR'}")
    print("-" * 80)
    
    unknown_devices = []

    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        mac = mac_map.get(ip, "Unknown")
        name = listener.names.get(ip) or "Unknown"
        vendor_name = fetch_vendor(mac)
        
        if mac == "Unknown" or mac == "00:00:00:00:00:00":
            mac = "Private/Randomized"
        
        if name == "Unknown":
            name = "Router / Gateway" if ip.endswith(".1") else "Generic Device"
            
        if vendor_name == "Unknown":
            vendor_name = "Hidden"

        # --- THE FIX: Naming by IP, not MAC ---
        if ip in db:
            name = db[ip]
        elif ip != f"{prefix}.1":
            unknown_devices.append({"ip": ip, "mac": mac, "name": name})
            
        if len(name) > 20:
            name = name[:17] + "..."
            
        print(f"{ip:<16}{name:<22}{mac:<20}{vendor_name}")
        
    print(f"\n✅ {len(found_ips)} devices found.")

    if unknown_devices:
        print("\n💡 We found devices we haven't named yet!")
        ans = input("Do you want to name them now? (y/n): ").lower().strip()
        
        if ans == 'y':
            for dev in unknown_devices:
                new_name = input(f"\nEnter name for {dev['ip']} (MAC: {dev['mac']}): ")
                if new_name.strip():
                    db[dev['ip']] = new_name.strip() # Saves by IP!
            
            save_db(db)
            print("\n✅ Names saved to devices.json! Run the scan again to see them.")

if __name__ == "__main__":
    main()

