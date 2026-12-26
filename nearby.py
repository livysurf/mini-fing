#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MINI-FING NEARBY RADAR — fixed for Android 15"""
import subprocess, json, re, socket
from concurrent.futures import ThreadPoolExecutor

C_RESET="\033[0m"; C_CYAN="\033[96m"; C_GREEN="\033[92m"; C_YELLOW="\033[93m"; C_RED="\033[91m"; C_BOLD="\033[1m"

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return None
    finally:
        s.close()

def freq_to_channel(freq):
    if not freq:
        return None
    try:
        f = int(freq)
        if 2412 <= f <= 2484:
            return 14 if f == 2484 else (f - 2407) // 5
        if 5000 <= f <= 5900:
            return (f - 5000) // 5
    except Exception:
        pass
    return None

def rssi_bar(rssi):
    if rssi is None: return "⚪ Hidden by Android"
    if rssi >= -50: return "🟢 Excellent"
    if rssi >= -65: return "🟡 Good"
    if rssi >= -75: return "🟠 Fair"
    return "🔴 Weak"

def wifi_radar():
    print(f"\n{C_CYAN}{C_BOLD}📡 NEARBY WI-FI AIRWAVE RADAR{C_RESET}")
    try:
        aps = json.loads(subprocess.check_output(["termux-wifi-scaninfo"], text=True, stderr=subprocess.DEVNULL, timeout=15))
    except Exception:
        print("❌ Could not scan Wi-Fi. Check Termux:API + Location permission.")
        return
    if not aps:
        print("No nearby Wi-Fi networks found.")
        return

    def get_rssi(ap):
        v = ap.get("level")
        if v is None: v = ap.get("rssi")
        try: return int(v)
        except Exception: return None

    aps = sorted(aps, key=lambda x: (get_rssi(x) is not None, get_rssi(x) or -999), reverse=True)

    channel_count = {}
    for ap in aps:
        ch = freq_to_channel(ap.get("frequency"))
        if ch is not None:
            channel_count[ch] = channel_count.get(ch, 0) + 1

    try:
        info = json.loads(subprocess.check_output(["termux-wifi-connectioninfo"], text=True, stderr=subprocess.DEVNULL, timeout=5))
        my_ssid = info.get("SSID") or "?"
        my_rssi = info.get("rssi") if info.get("rssi") is not None else "?"
        my_freq = info.get("frequency")
        my_ch = freq_to_channel(my_freq)
    except Exception:
        my_ssid, my_rssi, my_ch = "?", "?", None

    print(f"{C_BOLD}Your Wi-Fi:{C_RESET} {my_ssid} | Signal: {my_rssi} dBm | Channel: {my_ch or '?'}")
    print(f"{C_BOLD}Total Wi-Fi signals nearby:{C_RESET} {C_GREEN}{len(aps)}{C_RESET}")
    print("\nTop nearby networks:")
    print("-" * 68)
    print(f"{'SSID':<25}{'CH':<6}{'RSSI':<9}{'QUALITY'}")
    print("-" * 68)

    for ap in aps[:15]:
        ssid = (ap.get("ssid") or "<hidden>")[:24]
        ch = freq_to_channel(ap.get("frequency"))
        rssi = get_rssi(ap)
        print(f"{ssid:<25}{str(ch or '?'):<6}{str(rssi if rssi is not None else '?'):<9}{rssi_bar(rssi)}")

    print(f"\n{C_CYAN}{C_BOLD}📊 Channel Congestion:{C_RESET}")
    if not channel_count:
        print("  ⚠️ Android hid frequency/channel data.")
        print("  💡 Turn ON Location/GPS and allow Termux:API location permission to see real channels.")
    else:
        for ch, count in sorted(channel_count.items(), key=lambda x: -x[1])[:8]:
            mark = "  <-- YOUR CHANNEL ⚠️" if str(ch) == str(my_ch) else ""
            print(f"  Channel {str(ch):<4}: {C_YELLOW}{'█' * count}{C_RESET} ({count} networks){mark}")
        if my_ch is not None and channel_count.get(my_ch, 0) >= 4:
            print(f"\n{C_RED}🚨 Your channel ({my_ch}) is crowded. This can slow Wi-Fi!{C_RESET}")
        elif my_ch is not None:
            print(f"\n{C_GREEN}✅ Your channel ({my_ch}) looks decent.{C_RESET}")

def ping_latency(ip):
    try:
        r = subprocess.run(["ping", "-c", "2", "-W", "1", ip], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=4)
        if r.returncode != 0: return None
        m = re.search(r"=\s*[\d\.]+/([\d\.]+)/", r.stdout)
        return float(m.group(1)) if m else None
    except Exception:
        return None

def lan_proximity():
    print(f"\n{C_CYAN}{C_BOLD}📶 LAN DEVICE PROXIMITY MAP{C_RESET}")
    local = get_local_ip()
    if not local:
        print("❌ No local IP."); return
    prefix = local.rsplit(".", 1)[0]
    print(f"Your IP: {C_GREEN}{local}{C_RESET} | Scanning {prefix}.0/24...\n")
    ips = [f"{prefix}.{i}" for i in range(1, 255)]
    with ThreadPoolExecutor(max_workers=60) as ex:
        results = list(ex.map(ping_latency, ips))
    active = [(ip, lat) for ip, lat in zip(ips, results) if lat is not None]
    active.sort(key=lambda x: int(x[0].split(".")[-1]))
    if not active:
        print("No responding devices found."); return
    print(f"Found {C_GREEN}{len(active)}{C_RESET} active devices:\n")
    print(f"{'IP':<16}{'LATENCY':<12}{'EST. LOCATION'}")
    print("-" * 55)
    for ip, lat in active:
        if ip == local: zone = "🔵 THIS PHONE"
        elif ip.endswith(".1"): zone = "⚪ ROUTER / GATEWAY"
        elif lat <= 5: zone = "🟢 Same room / Wired"
        elif lat <= 30: zone = "🟡 Nearby in house"
        elif lat <= 80: zone = "🟠 Far / Busy / Weak"
        else: zone = "🔴 Very far / Sleepy IoT"
        print(f"{ip:<16}{lat:<10.1f}ms{zone}")
    print("\n💡 Note: Locked iPhones/Android phones often ignore ping to save battery.")

def main():
    print("\n" + "=" * 50 + "\n🔥 MINI-FING NEARBY RADAR 🔥\n" + "=" * 50)
    wifi_radar()
    lan_proximity()
    print("\n✅ Radar complete.")

if __name__ == "__main__":
    try:
        main()
        input("\nPress Enter to exit...")
    except KeyboardInterrupt:
        print("\nStopped.")
