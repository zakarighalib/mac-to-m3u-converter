# MAC Portal to M3U Converter

A lightweight, pure-Python script that converts closed MAC/Stalker portal channels architectures into standard `.m3u` IPTV playlist formats. 

This enables you to export your personal, legally authorized IPTV subscriptions and use them in any standard media player (like VLC, QuickTime, or standard Smart TV apps), breaking free from closed-ecosystem generic APK players.

## ✨ Features
- **Format Conversion:** Connects to standard Stalker APIs and resolves raw IPTV streams into a portable `.m3u` file.
- **Auto-Detection:** Automatically detects the portal gateway type (`portal.php` vs `stalker_portal/...`).
- **Token Handling:** Automates the handshaking and token exchange process using your valid MAC address.
- **Dynamic Resolution:** Resolves raw `ffmpeg` streams and dynamic `/ch/` proxy links to their actual playable stream URLs.

## 🚀 Getting Started

The script uses standard python libraries.

### 1. Prerequisites
You will need Python 3 installed, as well as the `requests` library.

```bash
pip install requests
```

### 2. Usage
Run the script interactively from your terminal:

```bash
python3 converter.py
```

You will be prompted to enter:
1. **Portal URL:** Your base IPTv service URL (e.g. `http://example.com/c/`)
2. **MAC Address:** Your device's registered 12-digit MAC address.
3. **Output File:** The name of the resulting file (defaults to `playlist.m3u`)

### 3. Output Example
```text
============================================================
MAC Portal to M3U Converter v1.0.0
============================================================

Enter Portal URL: http://example-portal.com/c/
Enter MAC Address: 00:1A:79:XX:XX:XX
Enter output filename [playlist.m3u]: 

============================================================
Starting conversion...
============================================================

[1/3] Getting authentication token...
✓ Detected portal type: Portal
✓ Token obtained successfully

[2/3] Fetching channels...
✓ Found 140 channels

[3/3] Processing stream URLs...
  [1/140] Processing: BBC One... ✓
  [2/140] Processing: Sky Sports... ✓

[4/4] Creating M3U file...

✓ SUCCESS!
```

Once the `.m3u` file is generated, simply drag and drop it into VLC or your favorite media player!

---

> **⚠️ Disclaimer:** This application is intended strictly for extracting interoperable feeds from legally authorized IPTV subscriptions that you own. It relies entirely on valid authentication metrics provided by the user. The author does not condone bypassing authorizations or stealing copyrighted IPTV content.
