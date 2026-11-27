# YouTube Downloader

A desktop app for macOS and Windows that saves YouTube videos and whole playlists as **MP4** or **MP3**.

**[⬇ Download the latest version (ZIP)](https://github.com/Hunnuz13/youtube-downloader/archive/refs/heads/main.zip)**, then follow the install steps for [macOS](#install-on-macos), [Windows](#install-on-windows) or [Linux](#install-on-linux).

You paste a link, choose a quality and click **Download**. Before you start, the app shows how big the download will be. While it downloads, it shows how much time is left.

## What it can do

- **Single videos.** Choose a quality (Best available, 1080p, 720p, …). Each choice in the menu shows the file size it will produce.
- **Playlists.** Paste a playlist link and every video is listed with its length. Tick the ones you want, or use Select all / Select none. Each playlist gets its own folder, and files are numbered in playlist order:
  `My Playlist/07 - Video title [id].mp4`
- **Audio only.** Saves the soundtrack as a 192 kbps MP3.
- **Size and time estimates.**
  - Before you download, it shows the estimated size. For a playlist, it measures one of its videos to get a realistic figure.
  - While downloading, it shows the time left, the clock time it should finish, the speed and the time elapsed. A playlist gets one progress bar for the current video and one for the whole playlist.
- **Files that play everywhere.** Videos are saved as H.264 + AAC in MP4, so they open in QuickTime, Windows Media Player and on phones.
- **Problem handling.**
  - **Cancel** stops the download and deletes the half-finished file.
  - If the connection drops, each video is retried up to 3 times and resumes where it stopped.
  - Private or deleted videos are skipped, and the app tells you which ones failed and why.
- **Light and dark mode.** It follows your system setting, or you can switch it yourself.

You don't need to install ffmpeg separately; it is included automatically.

---

## Install on macOS

### 1. Install Python 3.11 or newer

> ⚠️ Don't use the `python3` that comes with macOS (`/usr/bin/python3`). It is too old for yt-dlp, and its graphics library often shows a blank window.

Pick **one** of these:

- **Homebrew** (if you use it):
  ```bash
  brew install python-tk@3.13
  ```
  This installs Python 3.13 together with the Tk graphics library the app needs.

- **Installer from python.org:** download the latest **macOS 64-bit universal installer** from <https://www.python.org/downloads/macos/> and run it. Tk is included.

Check it worked:
```bash
python3.13 --version
```

### 2. Get the app

Pick **one** of these:

- **Download the ZIP:** [youtube-downloader ZIP](https://github.com/Hunnuz13/youtube-downloader/archive/refs/heads/main.zip). Double-click it to unzip, rename the folder from `youtube-downloader-main` to `youtube-downloader`, and move it to your home folder.
- **With git:**
  ```bash
  git clone https://github.com/Hunnuz13/youtube-downloader.git ~/youtube-downloader
  ```
  (If macOS asks to install the command line developer tools, click **Install**, then run the command again.)

### 3. Set it up (one time)

Open **Terminal** and run:
```bash
cd ~/youtube-downloader
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
This creates a private Python environment (`.venv`) inside the folder and installs the app's packages there. Nothing else on your Mac is changed.

### 4. Run it

```bash
cd ~/youtube-downloader
.venv/bin/python yt_downloader.py
```

---

## Install on Windows

### 1. Install Python 3.11 or newer

Download the latest **Windows installer (64-bit)** from <https://www.python.org/downloads/windows/> and run it.

- ✅ Tick **"Add python.exe to PATH"** on the first screen.
- Keep the default options. They include **tcl/tk and IDLE**, which the app needs for its window.

Check it worked. Open **Command Prompt** and run:
```bat
py --version
```

### 2. Get the app

Pick **one** of these:

- **Download the ZIP:** [youtube-downloader ZIP](https://github.com/Hunnuz13/youtube-downloader/archive/refs/heads/main.zip). Right-click the file and choose **Extract All**, rename the extracted folder from `youtube-downloader-main` to `youtube-downloader`, and move it to your user folder (`C:\Users\<you>\youtube-downloader`).
- **With git** (if you have [Git for Windows](https://git-scm.com/download/win)):
  ```bat
  git clone https://github.com/Hunnuz13/youtube-downloader.git %USERPROFILE%\youtube-downloader
  ```

### 3. Set it up (one time)

In **Command Prompt**:
```bat
cd %USERPROFILE%\youtube-downloader
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

### 4. Run it

```bat
cd %USERPROFILE%\youtube-downloader
.venv\Scripts\python yt_downloader.py
```

To run it without a console window, use `.venv\Scripts\pythonw yt_downloader.py`. You can also make a desktop shortcut that runs this command.

---

## Install on Linux

```bash
# Debian / Ubuntu (other distributions: install python3, venv and tkinter packages)
sudo apt install python3 python3-venv python3-tk git

git clone https://github.com/Hunnuz13/youtube-downloader.git ~/youtube-downloader
cd ~/youtube-downloader
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python yt_downloader.py
```
Your `python3` must be version 3.11 or newer. Check with `python3 --version`.

---

## How to use it

1. **Paste a link.** Copy a YouTube video or playlist link, then click **Paste**, or paste it into the box and click **Fetch**.
   - If the link is a video that is part of a playlist, the app asks whether you want the whole playlist or just that video.
2. **Choose videos** (playlists only). Untick any you don't want. The line above the list shows how many you picked and their total length.
3. **Choose a quality and a folder.** Downloads go to your **Downloads** folder unless you click **Browse…**.
   - Below the menu you'll see the estimated size. After your first download, you'll also see roughly how long it will take.
4. **Click Download.** Watch the time left and the finish time. Click **Cancel** to stop at any time.
5. **Click Open folder** to see your files.

### Quality guide

| Choice | What you get |
|---|---|
| Best available | Highest resolution the video has, up to 4K. Files can be large. |
| 1080p / 720p / … | That resolution or the closest one below it. 1080p is a good default. |
| Audio only (MP3) | Just the sound, 192 kbps MP3. |

> Above 1080p YouTube only offers the VP9 or AV1 video formats. Those files play in VLC, browsers and most modern players, but older QuickTime and Windows Media Player may not open them. Choose 1080p or lower if you need them to play everywhere.

---

## Keeping it working

YouTube changes its site often. When downloads suddenly start failing, update yt-dlp first.

**macOS / Linux**
```bash
cd ~/youtube-downloader
.venv/bin/pip install -U yt-dlp
```

**Windows**
```bat
cd %USERPROFILE%\youtube-downloader
.venv\Scripts\pip install -U yt-dlp
```

## Troubleshooting

| Problem | Fix |
|---|---|
| "Missing packages" dialog | Run the setup step 3 again (`pip install -r requirements.txt`) and start the app with `.venv/bin/python` (Windows: `.venv\Scripts\python`), not with plain `python`. |
| Window is blank or looks broken (macOS) | You are using the old system Python. Install Python from Homebrew or python.org (step 1), delete the `.venv` folder and repeat step 3. |
| `pip` says Python version is too old | Install Python 3.11 or newer, delete `.venv`, and repeat step 3. |
| "Couldn't read that link" | Check the link opens in your browser. Private, members-only and age-restricted videos can't be downloaded. Try updating yt-dlp. |
| Some playlist videos failed | The app lists them at the end with the reason. Usually they are private or removed. |
| Download very slow or stuck | The app retries network errors automatically. If it keeps failing, cancel, check your connection, update yt-dlp and try again. |

---

## For developers

The code is a small object-oriented package. `yt_downloader.py` is only the launcher.

```
yt_downloader.py          launcher: checks packages are installed, starts the app
downloader/
  formatting.py           helpers for showing sizes and times
  quality.py              Quality → VideoQuality, AudioOnlyQuality
  models.py               MediaItem, MediaSource → Video, Playlist
  eta.py                  EtaTracker - progress and time left
  ytdlp_client.py         YouTubeClient - reads links through yt-dlp
  download.py             DownloadJob - downloads, retries, cancelling
  ui/                     CustomTkinter window: panels + DownloaderApp controller
tests/test_core.py        unit tests for everything outside ui/
```

Nothing outside `downloader/ui/` imports tkinter, so the core can be tested without opening a window.

Run the tests:
```bash
.venv/bin/python -m unittest discover tests
```

Dependencies (see `requirements.txt`):

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) reads YouTube and downloads videos.
- [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) provides a bundled ffmpeg, which merges video and audio and converts to MP3.
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) provides the modern-looking window.

## Updating the app

- **ZIP:** download the ZIP again and replace the folder's files, keeping your `.venv` folder (or repeat setup step 3).
- **git:** run `git pull` inside the folder, then `pip install -r requirements.txt` again in case the requirements changed.

## Reporting problems

Open an issue at https://github.com/Hunnuz13/youtube-downloader/issues. Include your operating system, what you clicked, and the message the app showed.

## License

Copyright © 2026 Hani Hassan. All rights reserved.

No open-source license is granted. You may view the code here, but you may not copy, modify or redistribute it without permission.

## Please note

Only download videos you have the right to keep, such as your own uploads, Creative Commons content, or videos whose owner allows it. Downloading may be against YouTube's Terms of Service in other cases.
