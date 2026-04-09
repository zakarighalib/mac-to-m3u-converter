#!/usr/bin/env python3
"""
MAC Portal to M3U Converter
Converts working MAC portal into M3U playlist file
"""

import hashlib
import json
import re
import requests
import sys
from urllib.parse import quote, urlparse

VERSION = "1.0.0"


def get_token(session, url, mac, timeout=30):
    """Get authentication token from the portal"""
    parsed_url = urlparse(url)
    parsed_path = parsed_url.path
    
    # Remove trailing 'c' or 'c/'
    if parsed_path.endswith("c"):
        parsed_path = parsed_path[:-1]
    if parsed_path.endswith("c/"):
        parsed_path = parsed_path[:-2]
    
    host = parsed_url.hostname
    port = parsed_url.port or 80
    base_url = f"http://{host}:{port}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (QtEmbedded; U; Linux; C) AppleWebKit/533.3 (KHTML, like Gecko) MAG200 stbapp ver: 2 rev: 250 Safari/533.3",
        "Accept-Encoding": "identity",
        "Accept": "*/*",
        "Connection": "keep-alive",
    }
    
    # Auto-detect portal type
    portal_type = None
    
    # Try portal.php
    version_url = f"{base_url}/c/version.js"
    try:
        response = requests.get(version_url, headers=headers, timeout=10)
        if response.status_code == 200:
            portal_type = "portal.php"
            print(f"✓ Detected portal type: Portal")
    except:
        pass
    
    # Try stalker_portal
    if not portal_type:
        version_url = f"{base_url}/stalker_portal/c/version.js"
        try:
            response = requests.get(version_url, headers=headers, timeout=10)
            if response.status_code == 200:
                portal_type = "stalker_portal/server/load.php"
                print(f"✓ Detected portal type: Stalker Portal")
        except:
            pass
    
    # Default to portal.php
    if not portal_type:
        portal_type = "portal.php"
        print(f"⚠ Using default portal type: Portal")
    
    # Construct base URL properly
    if parsed_path and not parsed_path.startswith('/'):
        parsed_path = '/' + parsed_path
    elif not parsed_path:
        parsed_path = '/'
    
    base_url = f"http://{host}:{port}{parsed_path}"
    
    # Remove duplicate stalker_portal
    if "stalker_portal/" in base_url and "stalker_portal/" in portal_type:
        base_url = base_url.replace("stalker_portal/", "")
    
    # Generate device IDs
    serialnumber = hashlib.md5(mac.encode()).hexdigest().upper()
    sn = serialnumber[0:13]
    device_id = hashlib.sha256(sn.encode()).hexdigest().upper()
    device_id2 = hashlib.sha256(mac.encode()).hexdigest().upper()
    hw_version_2 = hashlib.sha1(mac.encode()).hexdigest()
    
    cookies = {
        "adid": hw_version_2,
        "debug": "1",
        "device_id2": device_id2,
        "device_id": device_id,
        "hw_version": "1.7-BD-00",
        "mac": mac,
        "sn": sn,
        "stb_lang": "en",
        "timezone": "America/Los_Angeles",
    }
    
    handshake_url = f"{base_url}{portal_type}?action=handshake&type=stb&token=&JsHttpRequest=1-xml"
    
    try:
        response = session.get(handshake_url, cookies=cookies, headers=headers, timeout=timeout)
        response.raise_for_status()
        token = response.json().get("js", {}).get("token")
        
        if token:
            token_random = response.json().get("js", {}).get("random")
            return token, token_random, portal_type, base_url, sn, device_id, device_id2, hw_version_2
        else:
            return None, None, None, None, None, None, None, None
    except Exception as e:
        print(f"✗ Error getting token: {e}")
        return None, None, None, None, None, None, None, None


def get_all_channels(session, base_url, portal_type, mac, token, token_random, sn, device_id, device_id2, hw_version_2):
    """Get all channels from the portal"""
    serialnumber = hashlib.md5(mac.encode()).hexdigest().upper()
    snmac = f"{sn}{mac}"
    sig = hashlib.sha256(snmac.encode()).hexdigest().upper()
    
    session.cookies.update({
        "adid": hw_version_2,
        "debug": "1",
        "device_id2": device_id2,
        "device_id": device_id,
        "hw_version": "1.7-BD-00",
        "mac": mac,
        "sn": sn,
        "stb_lang": "en",
        "timezone": "America/Los_Angeles",
        "token": token,
    })
    
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (QtEmbedded; U; Linux; C) AppleWebKit/533.3 (KHTML, like Gecko) MAG200 stbapp ver: 2 rev: 250 Safari/533.3",
        "Accept-Encoding": "identity",
        "Accept": "*/*",
        "Connection": "keep-alive",
        "Authorization": f"Bearer {token}",
    })
    
    if token_random:
        session.headers.update({"X-Random": f"{token_random}"})
        sig = hashlib.sha256(token_random.encode()).hexdigest().upper()
    
    try:
        # Activate profile
        url = f"{base_url}{portal_type}?type=stb&action=get_profile&sn={sn}&device_id={device_id2}&device_id2={device_id2}&sig={sig}&JsHttpRequest=1-xml"
        session.get(url, timeout=10)
        
        # Get all channels
        channels_url = f"{base_url}{portal_type}?type=itv&action=get_all_channels&JsHttpRequest=1-xml"
        response = session.get(channels_url, timeout=30)
        
        if response.status_code == 200:
            data = json.loads(response.text)
            if "js" in data and "data" in data["js"]:
                return data["js"]["data"]
        
        return []
        
    except Exception as e:
        print(f"✗ Error getting channels: {e}")
        return []


def get_stream_url(session, base_url, portal_type, cmd):
    """Get actual stream URL from cmd"""
    try:
        # Remove ffmpeg prefix if present
        if cmd.startswith("ffmpeg "):
            cmd = cmd[len("ffmpeg "):]
        
        # Check if we need to call create_link
        if "/ch/" in cmd and cmd.endswith("_"):
            cmd_encoded = quote(cmd)
            create_link_url = f"{base_url}{portal_type}?type=itv&action=create_link&cmd={cmd_encoded}&JsHttpRequest=1-xml"
            
            response = session.get(create_link_url, timeout=10)
            if response.status_code == 200:
                data = json.loads(response.text)
                cmd_value = data.get("js", {}).get("cmd")
                if cmd_value:
                    if cmd_value.startswith("ffmpeg "):
                        cmd_value = cmd_value[len("ffmpeg "):]
                    return cmd_value
        
        return cmd
        
    except Exception as e:
        print(f"✗ Error getting stream URL: {e}")
        return cmd


def create_m3u(channels, output_file="playlist.m3u"):
    """Create M3U file from channels"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\\n")
        
        for channel in channels:
            name = channel.get("name", "Unknown")
            number = channel.get("number", "0")
            logo = channel.get("logo", "")
            cmd = channel.get("cmd", "")
            
            # Write channel info
            f.write(f'#EXTINF:-1 tvg-id="{number}" tvg-name="{name}" tvg-logo="{logo}" group-title="IPTV",{name}\\n')
            f.write(f'{cmd}\\n')
    
    print(f"\\n✓ M3U file created: {output_file}")


def main():
    print("=" * 60)
    print(f"MAC Portal to M3U Converter v{VERSION}")
    print("=" * 60)
    print()
    
    # Get portal URL
    portal_url = input("Enter Portal URL (e.g., http://example.com:8080/c/): ").strip()
    if not portal_url:
        print("✗ No URL provided. Exiting.")
        return
    
    # Get MAC address
    mac = input("Enter MAC Address (e.g., 00:1A:79:XX:XX:XX): ").strip().upper()
    if not mac:
        print("✗ No MAC provided. Exiting.")
        return
    
    # Validate MAC format
    if not re.match(r'^([0-9A-F]{2}:){5}[0-9A-F]{2}$', mac):
        print("✗ Invalid MAC address format. Use format: 00:1A:79:XX:XX:XX")
        return
    
    # Get output filename
    output_file = input("Enter output filename [playlist.m3u]: ").strip() or "playlist.m3u"
    if not output_file.endswith(".m3u"):
        output_file += ".m3u"
    
    print(f"\\n{'=' * 60}")
    print("Starting conversion...")
    print(f"{'=' * 60}\\n")
    
    session = requests.Session()
    
    # Step 1: Get token
    print("[1/3] Getting authentication token...")
    token, token_random, portal_type, base_url, sn, device_id, device_id2, hw_version_2 = get_token(
        session, portal_url, mac
    )
    
    if not token:
        print("✗ Failed to get token. Check your URL and MAC address.")
        return
    
    print(f"✓ Token obtained successfully")
    
    # Step 2: Get all channels
    print("\\n[2/3] Fetching channels...")
    channels = get_all_channels(
        session, base_url, portal_type, mac, token, token_random,
        sn, device_id, device_id2, hw_version_2
    )
    
    if not channels:
        print("✗ No channels found. This MAC may not have access.")
        return
    
    print(f"✓ Found {len(channels)} channels")
    
    # Step 3: Process channels and get stream URLs
    print("\\n[3/3] Processing stream URLs...")
    processed_channels = []
    
    for i, channel in enumerate(channels, 1):
        name = channel.get("name", "Unknown")
        cmd = channel.get("cmd", "")
        
        print(f"  [{i}/{len(channels)}] Processing: {name}... ", end="", flush=True)
        
        # Get actual stream URL
        stream_url = get_stream_url(session, base_url, portal_type, cmd)
        
        # Update channel with stream URL
        channel["cmd"] = stream_url
        processed_channels.append(channel)
        
        print("✓")
    
    # Step 4: Create M3U file
    print("\\n[4/4] Creating M3U file...")
    create_m3u(processed_channels, output_file)
    
    print(f"\\n{'=' * 60}")
    print(f"✓ SUCCESS!")
    print(f"{'=' * 60}")
    print(f"Channels: {len(processed_channels)}")
    print(f"Output file: {output_file}")
    print(f"\\nYou can now use this M3U file in any IPTV player!")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\\n\\n✗ Stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\\n\\n✗ Unexpected error: {e}")
        sys.exit(1)
