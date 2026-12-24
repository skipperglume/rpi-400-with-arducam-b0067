# Arducam on your phone

The Pi runs the camera and stores photos. Your phone needs only a browser on the same trusted Wi-Fi network. All assets are served locally.

## First start

Follow the [hardware setup and first photo](../README.md#first-photo), including the register table checkout. Stop other camera programs, notebook capture loops and any temporary HTTP file server. Use your normal Pi account with SPI, I²C and GPIO permissions.

Run these commands **from the repository root** on Raspberry Pi OS Trixie.

```bash
sudo apt update
sudo apt install python3-flask python3-waitress
hostname -I
/usr/bin/python3 -m camera --host 0.0.0.0
```

Choose a unique password of at least 12 characters at the first prompt. On your phone open `http://<Pi-LAN-IP>:8080`, substituting the Pi's local address from `hostname -I`. For example, `http://192.168.1.105:8080`. Keep the terminal running. Press Ctrl+C to stop.

**Network privacy** — HTTP sends credentials, photos and controls without encryption. Use only a trusted private network. Binding to 0.0.0.0 listens on every IPv4 interface. Bind to a specific LAN address when appropriate. Keep port 8080 off the public internet. Omit the host flag for Pi-only access. Anyone with the password can control the camera and view or trash all gallery photos.

The password hash lives in `~/.config/b0067/password`. Stop the app, run `/usr/bin/python3 -m camera --password` and restart to change it. Restarting signs everyone out. Ten failed logins in a minute temporarily pause sign-in.

## Use the camera

1. Tap **Start preview**. Each refresh initializes the camera and reads one 320×240 frame into memory. The interval depends on settling time and SPI speed. Preview pauses when the tab goes into the background.
2. Select a resolution up to 1600×1200 and set exposure, gain, white balance, effect, tone, orientation, compression and timing. Lower JPEG numbers retain more detail. Exposure counts depend on sensor timing. Brightness and contrast share registers, so set one to Off to enable the other.
3. Tap **Take photo**. The app waits for any pending preview, saves one full selected-size JPEG and pauses preview. It records the requested settings and capture duration in `captures/.gallery.sqlite`. Settings reset on page reload.
4. Open **Gallery**. Filter by Pi-local file modification date or resolution. Tap a thumbnail for settings, then tap the image for full resolution and pinch to zoom. **Download** saves the original. **Compare** lets you select two photos side by side.
5. **Move to trash** moves the file into `captures/.trash/` after confirmation. Restore it on the Pi by moving it back under its original name. Trash still consumes disk space.

The gallery includes existing JPEGs directly under `captures/` and reads available settings from the two comparison notebooks. Use **Refresh** for photos added elsewhere. No camera access is needed for browsing.

## Optional automatic startup

After setting the password, stop the foreground process. From the repository root install the service for the same Pi user. Keep the checkout at this location.

```bash
mkdir -p ~/.config/systemd/user
install -m 644 camera/b0067.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user edit b0067.service
```

In the editor add the following lines above the comment boundary. Replace the example with the absolute repository path printed by `pwd`.

```ini
[Service]
WorkingDirectory=/home/pi/rpi-400-with-arducam-b0067
```

```bash
systemctl --user enable --now b0067.service
sudo loginctl enable-linger "$USER"
journalctl --user -u b0067.service -n 40
```

Lingering lets this user's services run without a login. To stop automatic startup run `systemctl --user disable --now b0067.service`. Disable lingering only if your other user services do not need it.

## Troubleshooting

- **Phone cannot connect** — verify the Pi address, port and network. Guest Wi-Fi often isolates devices. Check `ss -ltn | grep 8080`.
- **Camera busy** — stop other previews. The server serializes hardware requests within one process. Keep notebooks and CLI captures closed during web capture.
- **Capture failed** — inspect the terminal or service journal, check `df -h .` and follow the [hardware checklist](../docs/troubleshooting.md). Try 320×240 at 1 MHz.
- **Testing** — the web tests use simulated JPEGs. Physical camera timing and the boot service require verification on the Pi.
