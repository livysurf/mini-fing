from flask import Flask, render_template_string, jsonify, request
import subprocess, socket, re, urllib.request, time, json, os

app = Flask(__name__)
DB_FILE = "devices.json"

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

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

def run_scan():
    local = get_local_ip() 
    prefix = ".".join(local.split(".")[:3])
    subnet = f"{prefix}.0/24"
    db = load_db()
    
    ports = "53,80,443"
    try:
        output = subprocess.check_output(["nmap", "-sn", f"-PS{ports}", subnet], text=True)
    except Exception:
        return []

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
    devices = []
    
    for ip in sorted(found_ips, key=lambda x: tuple(map(int, x.split(".")))):
        mac = mac_map.get(ip, "Unknown")
        if mac == "Unknown" or mac == "00:00:00:00:00:00":
            mac = "Private/Randomized"
            
        vendor_name = fetch_vendor(mac)
        name = db.get(ip, "Router / Gateway" if ip.endswith(".1") else "Unknown Device")
            
        devices.append({"ip": ip, "name": name, "mac": mac, "vendor": vendor_name})
        
    return devices

# --- NEW TOOLS LOGIC ---
def run_ping(target):
    try:
        output = subprocess.check_output(["ping", "-c", "4", target], text=True, stderr=subprocess.STDOUT)
        return output
    except subprocess.CalledProcessError as e:
        return e.output
    except Exception as e:
        return str(e)

def run_port_scan(ip, port):
    try:
        port = int(port)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        result = s.connect_ex((ip, port))
        s.close()
        if result == 0:
            return f"✅ Port {port} on {ip} is OPEN!"
        else:
            return f"❌ Port {port} on {ip} is CLOSED or Filtered."
    except Exception as e:
        return f"Error: {str(e)}"

HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mini-Fing</title>
    <style>
        body { background-color: #121212; color: white; font-family: 'Segoe UI', sans-serif; margin: 0; display: flex; flex-direction: column; align-items: center; min-height: 100vh; }
        .container { width: 90%; max-width: 400px; padding: 20px 0;}
        
        .tabs { display: flex; justify-content: space-around; margin-bottom: 20px; background: #1e1e1e; border-radius: 30px; padding: 5px; }
        .tab { flex: 1; text-align: center; padding: 10px; cursor: pointer; border-radius: 25px; font-weight: bold; color: #aaa; transition: 0.3s; }
        .tab.active { background-color: #00e5ff; color: black; }
        
        .page { display: none; text-align: center; }
        .page.active { display: block; }
        
        h1 { color: #00e5ff; margin-bottom: 20px; letter-spacing: 1px;}
        
        button { background-color: #00e5ff; color: black; border: none; padding: 15px; font-size: 16px; font-weight: bold; border-radius: 30px; cursor: pointer; width: 100%; box-shadow: 0 4px 15px rgba(0, 229, 255, 0.3); }
        button:active { transform: scale(0.95); }
        
        input[type="text"] { width: 90%; padding: 15px; margin-bottom: 15px; border-radius: 10px; border: 1px solid #333; background: #1e1e1e; color: white; font-size: 16px; outline: none; }
        
        .spinner { display: none; width: 30px; height: 30px; border: 3px solid rgba(255, 255, 255, 0.1); border-left-color: #00e5ff; border-radius: 50%; animation: spin 1s linear infinite; margin: 20px auto; }
        @keyframes spin { to { transform: rotate(360deg); } }
        
        #results, #tool-output { margin-top: 20px; text-align: left; }
        .device { background-color: #1e1e1e; padding: 15px; margin: 12px 0; border-radius: 12px; border-left: 5px solid #00e5ff; animation: slideIn 0.4s ease-out; }
        .ip { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px;}
        .info { font-size: 14px; color: #aaa; margin-bottom: 3px;}
        @keyframes slideIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
        
        pre { background: #000; padding: 15px; border-radius: 10px; color: #00ff00; font-family: monospace; overflow-x: auto; white-space: pre-wrap; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="tabs">
            <div class="tab active" onclick="switchTab('scanner', event)">Devices</div>
            <div class="tab" onclick="switchTab('tools', event)">Tools</div>
        </div>

        <div id="scanner-page" class="page active">
            <button id="scanBtn" onclick="scan()">SCAN NETWORK</button>
            <div id="spinner" class="spinner"></div>
            <div id="results"></div>
        </div>

        <div id="tools-page" class="page">
            <input type="text" id="pingInput" placeholder="Enter IP or Website (e.g., google.com)">
            <button onclick="doPing()">PING TEST</button>
            
            <br><br><hr style="border-color:#333"><br>
            
            <input type="text" id="ipInput" placeholder="Enter IP (e.g., 192.168.1.1)">
            <input type="text" id="portInput" placeholder="Enter Port (e.g., 80)">
            <button onclick="doPortScan()">PORT SCAN</button>
            
            <div class="spinner" id="toolSpinner"></div>
            <pre id="tool-output" style="display:none;"></pre>
        </div>
    </div>

    <script>
        function switchTab(tab, evt) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            evt.target.classList.add('active');
            document.getElementById(tab + '-page').classList.add('active');
        }

        async function scan() {
            let btn = document.getElementById('scanBtn');
            let spinner = document.getElementById('spinner');
            let results = document.getElementById('results');
            
            btn.style.display = 'none';
            spinner.style.display = 'block';
            results.innerHTML = '<div style="text-align:center; color:#00e5ff;">Scanning... Wait 15s</div>';
            
            try {
                let response = await fetch('/scan_data');
                let devices = await response.json();
                
                spinner.style.display = 'none';
                btn.style.display = 'block';
                results.innerHTML = '';
                
                if (devices.length === 0) {
                    results.innerHTML = '<div style="text-align:center; color:#ff5252;">No devices found.</div>';
                    return;
                }
                devices.forEach(d => {
                    results.innerHTML += `
                        <div class="device">
                            <div class="ip">${d.name}</div>
                            <div class="info">IP: ${d.ip}</div>
                            <div class="info">MAC: ${d.mac}</div>
                            <div class="info">Brand: ${d.vendor}</div>
                        </div>`;
                });
            } catch (error) {
                spinner.style.display = 'none';
                btn.style.display = 'block';
                results.innerHTML = '<div style="text-align:center; color:#ff5252;">Error.</div>';
            }
        }

        async function doPing() {
            let target = document.getElementById('pingInput').value;
            if(!target) return;
            
            let spinner = document.getElementById('toolSpinner');
            let output = document.getElementById('tool-output');
            
            spinner.style.display = 'block';
            output.style.display = 'none';
            
            let response = await fetch(`/ping?target=${target}`);
            let text = await response.text();
            
            spinner.style.display = 'none';
            output.style.display = 'block';
            output.innerText = text;
        }

        async function doPortScan() {
            let ip = document.getElementById('ipInput').value;
            let port = document.getElementById('portInput').value;
            if(!ip || !port) return;
            
            let spinner = document.getElementById('toolSpinner');
            let output = document.getElementById('tool-output');
            
            spinner.style.display = 'block';
            output.style.display = 'none';
            
            let response = await fetch(`/port_scan?ip=${ip}&port=${port}`);
            let text = await response.text();
            
            spinner.style.display = 'none';
            output.style.display = 'block';
            output.innerText = text;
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

@app.route('/ping')
def ping_route():
    target = request.args.get('target', '')
    return run_ping(target) if target else "No target provided"

@app.route('/port_scan')
def port_scan_route():
    ip = request.args.get('ip', '')
    port = request.args.get('port', '')
    return run_port_scan(ip, port) if ip and port else "Missing IP or Port"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, threaded=True)
