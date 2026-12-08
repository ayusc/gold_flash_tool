# Gold Flash Tool

MTK Preloader Flash tool for the **Redmi Note 13 5G**, **Redmi Note 13R Pro**, and **POCO X6 Neo** (`gold` and `iron`) devices. It connects to a powered-off phone over MediaTek Preloader USB.

> [!CAUTION]
> Flash and erase operations can make a device unbootable or destroy data. Back up important files before changing partitions, confirm the firmware matches your exact device, and keep the USB cable connected until the operation finishes.

## Features

| Section | What you can do |
| --- | --- |
| **Device** | Connect or disconnect a phone, check USB connection status, and view SoC, hardware, and storage details. |
| **Firmware** | Load a MediaTek scatter `.txt` file from an extracted `fastboot` firmware package, review/read all partition info and flash to any slot. |
| **Partitions** | Browse and search the device's GPT partition table. Read partitions to local image files, assign `.img` or `.bin` files to flash, or erase selected partitions. |
| **Quick tools** | Back up available critical partitions, including NVRAM and NVDATA. Export the GPT layout as JSON, perform a factory reset, or access the **bootloader unlock** and lock-state spoofing features. |
| **Console** | Logs and transfer progress. |
| **Credits and updates** | View project contributors and check for new releases from the app header. |

## Requirements, Download and Installation

- A supported phone (`gold`/`iron`) that can enter MediaTek Preloader mode, a data-capable USB cable, and a Windows, Linux, or macOS computer.
- For firmware flashing, the **official** FASTBOOT ROM Package distributed by Xiaomi.
- The USB drivers or permissions described below.

**Download** the build for your system from [GitHub Releases](https://github.com/ayusc/gold_flash_tool/releases/latest).

| Platform | Release asset name |
| --- | --- |
| Windows | `GoldFlashTool.exe` |
| Linux (x86-64) | `GoldFlashTool-x86_64.AppImage` |
| macOS (Apple silicon) | `GoldFlashTool-macOS-arm64.dmg` |
| macOS (Intel) | `GoldFlashTool-macOS-x86_64.dmg` |

### Windows USB drivers

1. Install **MediaTek USB VCOM / Preloader drivers** so Windows can detect the phone in Preloader mode. [MediaTek USB VCOM driver guide](https://teamandroid.com/download-mediatek-usb-vcom-drivers/)
2. Install **UsbDk** for the tool's raw USB access. Follow the download link to the project's GitHub releases. [UsbDk installation and downloads](https://usbdk.com/)
3. Run `GoldFlashTool.exe`. If Console reports that Windows blocked raw USB access, try Run as administrator with UsbDk installed.

### Linux USB access

Use `libusb-1.0` and grant your desktop session permission to access the MediaTek USB device. On a desktop that uses systemd-logind, the following udev rule grants access to the active local user for MediaTek USB vendor ID `0e8d`. Reload the rules, then unplug and reconnect the phone. [ArchWiki udev guide](https://wiki.archlinux.org/title/Udev#Allowing_regular_users_to_use_devices)

```bash
sudo tee /etc/udev/rules.d/70-gold-flash-tool.rules >/dev/null <<'EOF_RULE'
SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="0e8d", TAG+="uaccess"
EOF_RULE
sudo udevadm control --reload
```

Make the AppImage executable and start it:

```bash
chmod +x GoldFlashTool-x86_64.AppImage
./GoldFlashTool-x86_64.AppImage
```

### macOS installation and USB access

1. Open the DMG for your Mac and drag **GoldFlashTool.app** into **Applications**.
2. Launch **GoldFlashTool** from **Applications**. If macOS can't verify the developer, see [Apple's guidance on opening downloaded apps](https://support.apple.com/en-us/102445).
3. Connect the phone using the steps below. On Apple silicon Mac laptops, unlock the Mac and approve the USB accessory if prompted. [Apple's USB accessory guidance](https://support.apple.com/en-us/102282)

The macOS app bundle includes `libusb` and can fall back to a `/dev/cu.usbmodem*` serial port when macOS exposes one. If Console reports that the port is busy, close other apps using the phone's USB or serial connection, then reconnect it.

### Run from source

Run these commands from the repository root. The same platform-specific USB setup requirements apply.

**Windows (PowerShell)**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

**macOS**

```bash
brew install libusb
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## Connect a phone

1. Unplug the USB cable and power the phone off completely.
2. In **Device**, select **Connect phone**.
3. Plug the phone in without holding any buttons. Wait for **Connected** to appear in the header.
4. Open **Partitions** to review the detected GPT or **Firmware** to load and review a scatter package.

If the phone is detected but the connection fails, check the **Console** for the full error. If it mentions USB access, check the USB setup for your operating system above. If detection is intermittent, try a different data cable or a direct USB port.

## Credits

- [Ayus](https://github.com/ayusc) — Authentication bypass and bootloader unlock exploit.
- [bkerler](https://github.com/bkerler) — Author of [MTK Client](https://github.com/bkerler/mtkclient), which Gold Flash Tool uses in modified form.
- [ukriu](https://github.com/ukriu) — User interface development & other misc changes.

## License

See the repository's [GNU General Public License v3](LICENSE).
