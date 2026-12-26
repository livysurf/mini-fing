#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EXIF PHOTO SPY & CLEANER — Auto Photo Picker"""
import os, glob
from PIL import Image, ExifTags

C_RESET="\033[0m"; C_CYAN="\033[96m"; C_GREEN="\033[92m"; C_YELLOW="\033[93m"; C_RED="\033[91m"; C_BOLD="\033[1m"

def find_photos(limit=15):
    dirs = [
        "/sdcard/DCIM/Camera",
        "/sdcard/DCIM/Screenshots",
        "/sdcard/Pictures",
        "/sdcard/Download",
        "/sdcard/DCIM/Facebook",
    ]
    found = []
    for d in dirs:
        if os.path.isdir(d):
            for ext in ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"):
                found.extend(glob.glob(os.path.join(d, ext)))
    found.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return found[:limit]

def to_deg(value):
    try:
        d, m, s = value
        return float(d) + float(m)/60.0 + float(s)/3600.0
    except Exception:
        return None

def parse_gps(gps_raw):
    if not gps_raw: return None, None
    lat = lon = None
    try:
        if 2 in gps_raw and gps_raw[2]:
            lat = to_deg(gps_raw[2])
            if gps_raw.get(1) == "S" and lat: lat = -lat
        if 4 in gps_raw and gps_raw[4]:
            lon = to_deg(gps_raw[4])
            if gps_raw.get(3) == "W" and lon: lon = -lon
    except Exception:
        pass
    return lat, lon

def main():
    print("\n" + "="*55)
    print("📸 EXIF PHOTO SPY & METADATA CLEANER")
    print("="*55)

    photos = find_photos(15)
    if not photos:
        print("❌ No photos found in /sdcard/DCIM, Pictures, Download.")
        print("💡 Run: termux-setup-storage  (and allow storage permission)")
        return

    print("\n📂 Recent photos found:")
    for i, p in enumerate(photos, 1):
        print(f"  [{i}] {p}")

    pick = input("\nEnter photo number (or press Enter to cancel): ").strip()
    if not pick.isdigit() or not (1 <= int(pick) <= len(photos)):
        print("Cancelled.")
        return

    path = photos[int(pick) - 1]
    try:
        img = Image.open(path)
    except Exception as e:
        print(f"❌ Could not open image: {e}")
        return

    print(f"\nFile:   {path}")
    print(f"Format: {img.format} | Size: {img.size[0]}x{img.size[1]} | Mode: {img.mode}")
    print(f"KB:     {os.path.getsize(path)/1024:.1f} KB")

    exif = img.getexif()
    if not exif:
        print("\n⚠️ No EXIF metadata found (already clean or stripped).")
    else:
        data = {}
        for tag_id, val in exif.items():
            tag = ExifTags.TAGS.get(tag_id, tag_id)
            data[tag] = val
        try:
            gps_raw = exif.get_ifd(ExifTags.IFD.GPSInfo)
        except Exception:
            gps_raw = None

        print("\n🕵️‍♂️ Exposed EXIF Metadata:")
        keys = [
            "Make", "Model", "Software", "DateTime", "DateTimeOriginal",
            "LensModel", "FNumber", "ExposureTime", "ISOSpeedRatings",
            "FocalLength", "Orientation", "Artist", "Copyright"
        ]
        printed = False
        for k in keys:
            if k in data and data[k]:
                print(f"  {k:<18}: {data[k]}")
                printed = True
        if not printed:
            print("  (No common camera tags; raw tags exist.)")

        lat, lon = parse_gps(gps_raw)
        if lat is not None and lon is not None:
            print("\n🚨 GPS LOCATION LEAKED:")
            print(f"  Latitude : {lat:.6f}")
            print(f"  Longitude: {lon:.6f}")
            print(f"  Maps URL : https://www.google.com/maps?q={lat},{lon}")
        else:
            print("\n📍 GPS: not present")

    if input("\n🧹 Strip metadata and save clean copy? (y/n): ").strip().lower() == "y":
        base, ext = os.path.splitext(path)
        out = base + "_clean" + (ext if ext else ".jpg")
        try:
            clean = Image.new(img.mode, img.size)
            clean.putdata(list(img.getdata()))
            clean.save(out)
            print(f"✅ Clean photo saved: {out}")
        except Exception as e:
            print(f"❌ Clean failed: {e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
