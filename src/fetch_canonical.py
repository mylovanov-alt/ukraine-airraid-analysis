#!/usr/bin/env python3
"""Download the canonical Vadimkin official air-raid dataset into data/canonical/."""
import urllib.request, os
URL="https://raw.githubusercontent.com/Vadimkin/ukrainian-air-raid-sirens-dataset/main/datasets/official_data_en.csv"
os.makedirs("data/canonical", exist_ok=True)
out="data/canonical/official_data_en.csv"
print("downloading", URL)
urllib.request.urlretrieve(URL, out)
print("saved", out, os.path.getsize(out)//1024, "KB")
