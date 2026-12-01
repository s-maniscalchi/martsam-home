from flask import Flask, render_template, jsonify
from datetime import datetime
import subprocess
import threading
import time
import re
import shutil

from config import PHONES, NETWORK

app = Flask(__name__)

CHECK_INTERVAL = 30
PERIOD_LENGTH = 30 * 60

MAC_PATTERN = re.compile(
    r'(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b'
)

IP_PATTERN = re.compile(
    r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
)

lock = threading.Lock()

# Senaste färdiga halvtimmens resultat.
published_status = {
    mac.upper(): None for mac in PHONES.values()
}


def get_arp_devices():
    """Hämtar MAC-adresser med arp-scan."""

    if not shutil.which("arp-scan"):
        print("arp-scan är inte installerat.")
        return set()

    try:
        result = subprocess.run(
            [
                "arp-scan",
                "--localnet",
                "--retry=1",
                "--timeout=1000"
            ],
            capture_output=True,
            text=True,
            timeout=20
        )

        if result.returncode != 0:
            print("ARP-fel:", result.stderr.strip())

        return {
            mac.upper()
            for mac in MAC_PATTERN.findall(result.stdout)
        }

    except Exception as error:
        print("ARP-skanning misslyckades:", error)
        return set()


def get_nmap_devices():
    """Hämtar upptäckta enheter med Nmap."""

    if not shutil.which("nmap"):
        print("Nmap är inte installerat.")
        return set()

    try:
        result = subprocess.run(
            [
                "nmap",
                "-sn",
                "-PR",
                "-n",
                NETWORK
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        output = result.stdout

        if result.returncode != 0:
            print("Nmap-fel:", result.stderr.strip())

        found_macs = {
            mac.upper()
            for mac in MAC_PATTERN.findall(output)
        }

        found_ips = set(IP_PATTERN.findall(output))

        try:
            neighbors = subprocess.run(
                ["ip", "neigh", "show"],
                capture_output=True,
                text=True,
                timeout=5
            )

            for line in neighbors.stdout.splitlines():
                parts = line.split()

                if len(parts) >= 5 and "lladdr" in parts:
                    ip = parts[0]
                    mac_index = parts.index("lladdr") + 1

                    if ip in found_ips and mac_index < len(parts):
                        found_macs.add(parts[mac_index].upper())

        except Exception as error:
            print("Kunde inte läsa ARP-cache:", error)

        return found_macs

    except Exception as error:
        print("Nmap-skanning misslyckades:", error)
        return set()


def scan_network():
    """Skannar nätverket och registrerar träffar."""

    global published_status

    period_start = int(time.time() // PERIOD_LENGTH) * PERIOD_LENGTH
    period_hits = set()

    print("Startade nätverksskanning.")

    while True:
        started = time.time()

        current_period = int(time.time() // PERIOD_LENGTH) * PERIOD_LENGTH

        if current_period != period_start:

            with lock:
                published_status = {
                    mac.upper(): mac.upper() in period_hits
                    for mac in PHONES.values()
                }

            print(
                f"\n[{datetime.now().strftime('%H:%M:%S')}] "
                "Halvtimmen avslutad."
            )

            for name, mac in PHONES.items():
                status = (
                    "Hemma :)"
                    if mac.upper() in period_hits
                    else "Borta :("
                )

                print(f"{name}: {status}")

            period_start = current_period
            period_hits = set()

        arp_devices = get_arp_devices()
        nmap_devices = get_nmap_devices()

        found_devices = arp_devices | nmap_devices

        current_period = int(time.time() // PERIOD_LENGTH) * PERIOD_LENGTH

        if current_period != period_start:

            with lock:
                published_status = {
                    mac.upper(): mac.upper() in period_hits
                    for mac in PHONES.values()
                }

            print(
                f"\n[{datetime.now().strftime('%H:%M:%S')}] "
                "Halvtimmen avslutad."
            )

            for name, mac in PHONES.items():
                status = (
                    "Hemma :)"
                    if mac.upper() in period_hits
                    else "Borta :("
                )

                print(f"{name}: {status}")

            period_start = current_period
            period_hits = set()

        for name, mac in PHONES.items():
            if mac.upper() in found_devices:
                period_hits.add(mac.upper())

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] "
            f"ARP: {len(arp_devices)} enheter | "
            f"Nmap: {len(nmap_devices)} enheter"
        )

        for name, mac in PHONES.items():
            if mac.upper() in found_devices:
                print(f"  Hittade {name}!")

        elapsed = time.time() - started
        time.sleep(max(0, CHECK_INTERVAL - elapsed))


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/status")
def status():
    people = []

    with lock:
        current_status = published_status.copy()

    for name, mac in PHONES.items():
        result = current_status[mac.upper()]

        if result is None:
            state = "Samlar data..."
        elif result:
            state = "Hemma :)"
        else:
            state = "Borta :("

        people.append({
            "name": name,
            "status": state
        })

    return jsonify(people)


if __name__ == "__main__":
    scanner = threading.Thread(
        target=scan_network,
        daemon=True
    )

    scanner.start()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )
