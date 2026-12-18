import argparse
import httpx

def smoke(url, transport=None):
    with httpx.Client(base_url=url, timeout=5, transport=transport) as client:
        health = client.get("/health")
        health.raise_for_status()
        if health.json() != {"status": "ok"}:
            raise RuntimeError("Unexpected health response")
        devices = client.get("/devices")
        devices.raise_for_status()
        if not isinstance(devices.json(), list):
            raise RuntimeError("Expected inventory list")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("url", nargs="?", default="http://127.0.0.1:8000")
    smoke(p.parse_args().url)
    print("Smoke checks passed")
