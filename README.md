# Home Dashboard

A simple home presence dashboard running on a Raspberry Pi.

The dashboard detects whether me or my girlfriend are home by scanning the local network for their phones using Nmap and ARP Scan.

The result is displayed on a webpage in Chromium running in kiosk mode on a connected screen.

## Preview

![Home Dashboard](images/dashboardimage.JPG)

## Features

- Detects whether household members are home
- Uses Nmap and ARP Scan to scan the local network
- Displays presence on a webpage
- Runs Chromium in kiosk mode
- Starts automatically with the Raspberry Pi

## Built With

- Python
- Flask
- HTML, CSS and JavaScript
- Nmap
- ARP Scan
- Chromium

## Configuration

The dashboard uses a separate `config.py` file to store device information and network settings.

Create a copy of the example configuration:

```bash
cp config.example.py config.py
```

Open `config.py`:

```bash
vi config.py
```

Add the MAC addresses of the phones you want to detect and your local network address:

```python
PHONES = {
    "Person 1": "AA:BB:CC:DD:EE:FF",
    "Person 2": "11:22:33:44:55:66"
}

NETWORK = "192.168.1.0/24"
```

Replace the example values with your own information.

**Important:** The `config.py` file contains private network information and is excluded from Git using `.gitignore`. Only `config.example.py` should be uploaded to GitHub.

## Automatic Startup

Automatic startup is configured in two parts.

### 1. Start the Python server with systemd

Create the service file:

```bash
sudo vi /etc/systemd/system/dashboard.service
```

Add the following configuration. Replace `USERNAME` with your Linux username:

```ini
[Unit]
Description=Home Dashboard
After=network.target

[Service]
User=USERNAME
WorkingDirectory=/home/USERNAME/dashboard
ExecStart=/usr/bin/python3 /home/USERNAME/dashboard/app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable dashboard
sudo systemctl start dashboard
```

The systemd service starts the Python application automatically when the Raspberry Pi boots. If the application stops unexpectedly, systemd attempts to restart it.

### 2. Start Chromium in kiosk mode

Create the labwc configuration directory:

```bash
mkdir -p ~/.config/labwc
vi ~/.config/labwc/autostart
```

Add:

```bash
sleep 5
/usr/bin/chromium --kiosk --noerrdialogs --disable-translate --disable-features=Translate,TranslateUI --disable-session-crashed-bubble --no-first-run --password-store=basic --lang=sv-SE http://localhost:5000 &
```

The delay gives the Python server time to start before Chromium opens the dashboard.

### 3. Reboot and test

```bash
sudo reboot
```

After rebooting, the Python server starts automatically and Chromium opens the dashboard in kiosk mode.
