#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EXIF PHOTO SPY & CLEANER — OSINT Metadata Analyzer"""
import os, sys
from PIL import Image, ExifTags

C_RESET="\033[0m"; C_CYAN="\033[96m"; C_GREEN="\033[92m"; C_YELLOW="\033[93m"; C_RED="\033[91m"; C_BOLD="\033[1m"

def to_deg(value):
    try:
        d, m, s = value
        return float(d) + float(m)/60.0 + float(s)/3600.0
    except Exception:
        return None

def get_exif(img):
    exif = img.getexif()
    if not exif:
        return {}
    data = {}
    for tag_id, val in exif.items():
        tag = ExifTags.TAGS.get(tag_id, tag_id)
        data[tag] = val
    # GPS block
    try:
        gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
        if gps_ifd:
            data["GPSInfoRaw"] = gps_ifd
    except Exception:
        pass
    return data

def parse_gps(gps_raw):
    if not gps_raw:
        return None, None
    lat = lon = None
    lat_ref = gps_raw.get(1)
    lon_ref = gps_raw.get(3)
    if 2 in gps_raw:
        lat = to_deg(gps_raw[2])
        if lat_ref == "S" and lat is not None:
            lat = -lat
    if 4 in gps_raw:
        lon = to_deg(gps_raw[4])
        if lon_ref == "W" and lon is not None:
            lon = -lon
    return lat, lon

def clean_image(src, dst):
    img = Image.open(src)
    data = list(img.getdata())
    clean = Image.new(img.mode, img.size)
    clean.putdata(data)
    clean.save(dst)
    return dst

def main():
    print("\n" + "="*55)
    print("📸 EXIF PHOTO SPY & METADATA CLEANER")
    print("="*55)

    path = input("Enter photo path (e.g., /sdcard/DCIM/Camera/IMG_001.jpg): ").strip()
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        print("❌ File not found. Tip: run `termux-setup-storage` first if accessing /sdcard.")
        return

    try:
        img = Image.open(path)
    except Exception as e:
        print(f"❌ Could not open image: {e}")
        return

    print(f"\nFile:   {path}")
    print(f"Format: {img.format}")
    print(f"Size:   {img.size[0]} x {img.size[1]} | Mode: {img.mode}")
    print(f"File Size: {os.path.getsize(path)/1024:.1f} KB")

    exif = get_exif(img)
    if not exif:
        print("\n⚠️ No EXIF metadata found (or already stripped).")
    else:
        print("\n🕵️‍♂️ Exposed EXIF Metadata:")
        interesting = [
            "Make", "Model", "Software", "DateTime", "DateTimeOriginal",
            "LensModel", "FNumber", "ExposureTime", "ISOSpeedRatings",
            "FocalLength", "Orientation", "Artist", "Copyright"
        ]
        for k in interesting:
            if k in exif and exif[k]:
                print(f"  {k:<18}: {exif[k]}")

        gps_raw = exif.get("GPSInfoRaw")
        lat, lon = parse_gps(gps_raw)
        if lat is not None and lon is not None:
            print(f"\n🚨 GPS LOCATION LEAKED:")
            print(f"  Latitude : {lat:.6f}")
            print(f"  Longitude: {lon:.6f}")
            print(f"  Maps URL : https://www.google.com/maps?q={lat},{lon}")
        else:
            print("\n📍 GPS: not present")

    ans = input("\n🧹 Strip metadata and save clean copy? (y/n): ").strip().lower()
    if ans == "y":
        base, ext = os.path.splitext(path)
        out = base + "_clean" + (ext if ext else ".jpg")
        try:
            clean_image(path, out)
            print(f"✅ Clean photo saved: {out}")
            print("   Share this one safely — GPS/EXIF removed.")
        except Exception as e:
            print(f"❌ Clean failed: {e}")

if __name__ == "__main__":
    main()
