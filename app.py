from flask import Flask, render_template_string, jsonify
import subprocess, socket, re, urllib.request, time

app = Flask(__name__)

# --- AUTO-DETECT LOCAL IP ---
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()

# --- FETCH VENDOR (WITH SAFE DELAY) ---
def fetch_vendor(mac):
    if mac in ["Unknown", "Private/Randomized", "00:00:00:00:00:00"]: 
        return "Hidden"
    try:
        time.sleep(1.2) # Wait BEFORE calling the API so we don't get banned
        url = f"https://api.macvendors.com/{mac}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req, timeout=3)
        return response.read().decode('utf-8')
    except Exception:
        return "Hidden"

# --- THE SCANNER ENGINE ---
def run_scan():
    local = get_local_ip() # Auto-detect!
    prefix = ".".join(local.split(".")[:3])
    subnet = f"{prefix}.0/24"
    
    ports = "53,80,443,22,23,8080,8008,9100,445,139,135,62078"
    try:
        # Removed -PR (requires root), relying on our C-tool for MACs
        output = subprocess.check_output(["nmap", "-sn", f"-PS{ports}", subnet], text=True)
    except Exception as e:
        print(f"Nmap error: {e}")
        return []

    # Get MACs from our C-tool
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
    except Exception as e:
        print(f"C-tool error: {e}")

    found_ips = re.findall(r'Nmap scan report for (\d+\.\d+\.\d+\.\d+)', output)
    devices = []
    
    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        mac = mac_map.get(ip, "Unknown")
        
        name = "Router / Gateway" if ip.endswith(".1") else "Generic Device"
        if mac == "Unknown" or mac == "00:00:00:00:00:00":
            mac = "Private/Randomized"
            
        vendor = fetch_vendor(mac)
        
        devices.append({
            "ip": ip,
            "name": name,
            "mac": mac,
            "vendor": vendor
        })
        
    return devices

# --- THE UI (CENTERED + SPINNER) ---
HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mini-Fing</title>
    <style>
        body { 
            background-color: #121212; color: white; 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            margin: 0; display: flex; flex-direction: column;
            align-items: center; justify-content: center;
            min-height: 100vh; overflow-x: hidden;
        }
        .container { width: 90%; max-width: 400px; text-align: center; padding: 20px 0;}
        h1 { color: #00e5ff; margin-bottom: 30px; letter-spacing: 1px;}
        
        button { 
            background-color: #00e5ff; color: black; border: none; 
            padding: 15px 40px; font-size: 18px; font-weight: bold; 
            border-radius: 30px; cursor: pointer; transition: 0.3s;
            box-shadow: 0 4px 15px rgba(0, 229, 255, 0.3);
        }
        button:active { transform: scale(0.95); }

        .spinner {
            display: none; width: 40px; height: 40px;
            border: 4px solid rgba(255, 255, 255, 0.1);
            border-left-color: #00e5ff; border-radius: 50%;
            animation: spin 1s linear infinite; margin: 30px auto;
        }
        @keyframes spin { to { transform: rotate(360deg); } }

        #results { margin-top: 30px; text-align: left; }
        .device { 
            background-color: #1e1e1e; padding: 15px; margin: 12px 0; 
            border-radius: 12px; border-left: 5px solid #00e5ff; 
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
            animation: slideIn 0.4s ease-out;
        }
        @keyframes slideIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .ip { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px;}
        .info { font-size: 14px; color: #aaa; margin-bottom: 3px;}
    </style>
</head>
<body>
    <div class="container">
        <h1>📡 Mini-Fing</h1>
        
        <button id="scanBtn" onclick="scan()">SCAN NETWORK</button>
        <div id="spinner" class="spinner"></div>
        
        <div id="results"></div>
    </div>

    <script>
        async function scan() {
            let btn = document.getElementById('scanBtn');
            let spinner = document.getElementById('spinner');
            let results = document.getElementById('results');
            
            btn.style.display = 'none';
            spinner.style.display = 'block';
            results.innerHTML = '';
            
            try {
                let response = await fetch('/scan_data');
                let devices = await response.json();
                
                spinner.style.display = 'none';
                btn.style.display = 'inline-block';
                
                if (devices.length === 0) {
                    results.innerHTML = '<div style="text-align:center; color:#ff5252;">No devices found. Try again.</div>';
                    return;
                }

                devices.forEach(d => {
                    let html = `
                        <div class="device">
                            <div class="ip">${d.ip} - ${d.name}</div>
                            <div class="info">MAC: ${d.mac}</div>
                            <div class="info">Brand: ${d.vendor}</div>
                        </div>
                    `;
                    results.innerHTML += html;
                });
            } catch (error) {
                spinner.style.display = 'none';
                btn.style.display = 'inline-block';
                results.innerHTML = '<div style="text-align:center; color:#ff5252;">Error. Check Termux.</div>';
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/scan_data')
def scan_data():
    return jsonify(run_scan())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
