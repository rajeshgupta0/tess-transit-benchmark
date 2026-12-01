"""Phase B2 — Independent MAST Network Connectivity and Reachability Test.

Tests DNS resolution, HTTPS handshake, and file download reachability with
bounded retries and exponential backoff per Rule 4.
"""
from __future__ import annotations

import datetime
import socket
import sys
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def check_dns(host: str) -> tuple[bool, str]:
    try:
        ip = socket.gethostbyname(host)
        return True, ip
    except Exception as e:
        return False, str(e)


def main():
    print("=" * 80)
    print("PHASE B2 INDEPENDENT MAST CONNECTIVITY DIAGNOSTIC")
    print(f"Timestamp: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    print("=" * 80)

    # 1. DNS Resolution Check
    host = "mast.stsci.edu"
    dns_ok, dns_info = check_dns(host)
    print(f"1. DNS Resolution for {host}: {'OK -> ' + dns_info if dns_ok else 'FAILED -> ' + dns_info}")

    # 2. HTTPS Connection & Download Test with Bounded Backoff
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=2.0,
        status_forcelist=[500, 502, 503, 504, 429],
        raise_on_status=False,
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))

    test_uri = "mast:TESS/product/tess2019226182529-s0015-0000000084076929-0151-s_lc.fits"
    url = f"https://mast.stsci.edu/api/v0.1/Download/file?uri={test_uri}"

    print(f"\n2. Testing HTTP HEAD request (timeout=30s): {url}")
    t0 = time.time()
    try:
        resp = session.head(url, allow_redirects=True, timeout=30)
        elapsed = time.time() - t0
        print(f"   Status Code: {resp.status_code}")
        print(f"   Final URL:   {resp.url[:70]}...")
        print(f"   Elapsed:     {elapsed:.2f}s")
        head_ok = (resp.status_code == 200)
    except Exception as e:
        print(f"   HEAD Request Error: {type(e).__name__} - {e}")
        head_ok = False

    print(f"\n3. Testing Byte Stream GET request (range 0-1023, timeout=30s)")
    t0 = time.time()
    try:
        resp_get = session.get(url, headers={"Range": "bytes=0-1023"}, allow_redirects=True, timeout=30)
        elapsed = time.time() - t0
        print(f"   Status Code: {resp_get.status_code}")
        print(f"   Bytes Received: {len(resp_get.content)}")
        print(f"   Elapsed: {elapsed:.2f}s")
        get_ok = (resp_get.status_code in (200, 206) and len(resp_get.content) > 0)
    except Exception as e:
        print(f"   GET Request Error: {type(e).__name__} - {e}")
        get_ok = False

    print("\n" + "=" * 80)
    reachable = dns_ok and (head_ok or get_ok)
    print(f"DIAGNOSTIC RESULT: {'MAST IS REACHABLE' if reachable else 'MAST IS UNREACHABLE'}")
    print("=" * 80)
    sys.exit(0 if reachable else 1)


if __name__ == "__main__":
    main()

