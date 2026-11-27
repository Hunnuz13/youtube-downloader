# YouTube Downloader

A desktop app for Windows and macOS that saves YouTube videos and whole playlists as **MP4** or **MP3**.

You paste a link, choose a quality and click **Download**. Before you start, the app shows how big the download will be. While it downloads, it shows how much time is left.

## Download

| Your computer | Download | |
|---|---|---|
| **Windows** 10 / 11 (64-bit) | **[⬇ YouTube-Downloader-Windows.exe](https://github.com/Hunnuz13/youtube-downloader/releases/latest/download/YouTube-Downloader-Windows.exe)** | [How to install](#windows) |
| **Mac** with Apple Silicon (M1 or newer) | **[⬇ YouTube-Downloader-macOS.zip](https://github.com/Hunnuz13/youtube-downloader/releases/latest/download/YouTube-Downloader-macOS.zip)** | [How to install](#mac) |
| Intel Mac or Linux | Run it from the source code | [How to run from source](#run-from-source) |

Nothing else needs installing: Python, the video tools and ffmpeg are all inside the app. Older versions are on the [Releases page](https://github.com/Hunnuz13/youtube-downloader/releases).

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

---

## Install

The apps aren't signed with a paid Microsoft or Apple developer certificate. That's why both systems show a warning the first time you open the app. The steps below show how to get past it. You only need to do this once.

### Windows

1. Download **[YouTube-Downloader-Windows.exe](https://github.com/Hunnuz13/youtube-downloader/releases/latest/download/YouTube-Downloader-Windows.exe)**. If your browser says the file "isn't commonly downloaded", choose **Keep**.
2. Move it somewhere permanent, e.g. your Desktop or `Documents`.
3. Double-click it.
   - If a blue **"Windows protected your PC"** box appears, click **More info**, then **Run anyway**.
4. The window opens after a few seconds. The first start is the slowest, because the app unpacks itself.

Tip: right-click the file and choose **Pin to Start**, or **Send to → Desktop (create shortcut)**.

### Mac

1. Download **[YouTube-Downloader-macOS.zip](https://github.com/Hunnuz13/youtube-downloader/releases/latest/download/YouTube-Downloader-macOS.zip)**.
2. Double-click the ZIP in your Downloads folder to unzip it. You get **YouTube Downloader**.
3. Drag **YouTube Downloader** into your **Applications** folder.
4. Open it. The first time, macOS says it "can't be opened" or "can't verify the developer". Click **Done** or **Cancel**, then:
   - **macOS 15 Sequoia and newer:** open **System Settings → Privacy & Security**, scroll down to *"YouTube Downloader" was blocked*, click **Open Anyway** and confirm with your password.
   - **macOS 14 and older:** in Applications, **right-click** (or Control-click) the app, choose **Open**, then **Open** again.
5. When the app first saves to your Downloads folder, macOS asks for permission. Click **Allow**.

<details>
<summary>Terminal alternative for step 4</summary>

```bash
xattr -dr com.apple.quarantine "/Applications/YouTube Downloader.app"
```
This removes the "downloaded from the internet" mark, so the app opens normally.
</details>

### Updating

Download the latest file from the links above and replace the old one. On a Mac, replace the app in Applications.

When YouTube changes its site, downloads can stop working until a new version of the app is released. If that happens, check the [Releases page](https://github.com/Hunnuz13/youtube-downloader/releases) for an update.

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

## Troubleshooting

| Problem | Fix |
|---|---|
| Windows: "Windows protected your PC" | Click **More info → Run anyway** (see [Windows](#windows)). |
| Windows: antivirus deletes or blocks the .exe | Some antivirus tools wrongly flag unsigned apps. Restore the file from quarantine and add an exception, or [run from source](#run-from-source). |
| Mac: "can't be opened" / "developer cannot be verified" | Use **Open Anyway** in Privacy & Security (see [Mac](#mac)). |
| Mac: "is damaged and can't be opened" | Run the Terminal command in [Mac](#mac) step 4, then open it again. |
| Mac: app won't start on an Intel Mac | The Mac app is built for Apple Silicon. [Run from source](#run-from-source) instead. |
| "Couldn't read that link" | Check the link opens in your browser. Private, members-only and age-restricted videos can't be downloaded. If every link fails, YouTube may have changed something; look for a newer version. |
| Some playlist videos failed | The app lists them at the end with the reason. Usually they are private or removed. |
| Download very slow or stuck | The app retries network errors automatically. If it keeps failing, cancel, check your connection and try again. |

---

## Run from source

Use this on an Intel Mac or Linux, or if you'd rather not run an unsigned app. You need **Python 3.11 or newer**.

<details>
<summary><b>macOS</b></summary>

1. Install Python with Tk. Don't use the `python3` that comes with macOS (`/usr/bin/python3`); it is too old.
   - Homebrew: `brew install python-tk@3.13`, **or**
   - the macOS installer from <https://www.python.org/downloads/macos/>
2. Get the code and set it up (one time):
   ```bash
   git clone https://github.com/Hunnuz13/youtube-downloader.git ~/youtube-downloader
   cd ~/youtube-downloader
   python3.13 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Run it:
   ```bash
   cd ~/youtube-downloader && .venv/bin/python yt_downloader.py
   ```
</details>

<details>
<summary><b>Windows</b></summary>

1. Install Python from <https://www.python.org/downloads/windows/>. Tick **"Add python.exe to PATH"** and keep the default options (they include tcl/tk).
2. Download the code as a [ZIP](https://github.com/Hunnuz13/youtube-downloader/archive/refs/heads/main.zip), extract it, and rename the folder to `youtube-downloader` in your user folder. Or use `git clone` if you have Git.
3. Set it up (one time), in **Command Prompt**:
   ```bat
   cd %USERPROFILE%\youtube-downloader
   py -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
4. Run it:
   ```bat
   cd %USERPROFILE%\youtube-downloader && .venv\Scripts\pythonw yt_downloader.py
   ```
</details>

<details>
<summary><b>Linux</b></summary>

```bash
# Debian / Ubuntu (other distributions: install python3, venv, tkinter and git)
sudo apt install python3 python3-venv python3-tk git
git clone https://github.com/Hunnuz13/youtube-downloader.git ~/youtube-downloader
cd ~/youtube-downloader
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python yt_downloader.py
```
</details>

When running from source, update yt-dlp whenever YouTube downloads start failing:
`.venv/bin/pip install -U yt-dlp` (Windows: `.venv\Scripts\pip install -U yt-dlp`).
To get a new version of the app itself, run `git pull` and then `pip install -r requirements.txt` again.

---

## For developers

The code is a small object-oriented package. `yt_downloader.py` is only the launcher.

```
yt_downloader.py          launcher: checks packages are installed, starts the app
build.py                  packages the app with PyInstaller (.exe / .app)
downloader/
  formatting.py           helpers for showing sizes and times
  quality.py              Quality → VideoQuality, AudioOnlyQuality
  models.py               MediaItem, MediaSource → Video, Playlist
  eta.py                  EtaTracker - progress and time left
  ytdlp_client.py         YouTubeClient - reads links through yt-dlp
  download.py             DownloadJob - downloads, retries, cancelling
  selftest.py             checks a packaged build has everything it needs
  ui/                     CustomTkinter window: panels + DownloaderApp controller
.github/workflows/
  release.yml             builds and publishes the Windows and Mac apps
```

Nothing outside `downloader/ui/` imports tkinter.

### Building the apps

Build on the system you're building for. PyInstaller can't make a Windows `.exe` on a Mac, or a Mac app on Windows.

```bash
pip install -r requirements.txt pyinstaller
python build.py
```

The result goes in `release/`:
- on a Mac: `YouTube-Downloader-macOS.zip`
- on Windows: `YouTube-Downloader-Windows.exe`

To check a build, run it with `--self-test`. This checks the window toolkit, ffmpeg and yt-dlp. Add a video link to also test a real MP4 and MP3 download:

```bash
"dist/YouTube Downloader.app/Contents/MacOS/YouTube Downloader" --self-test https://www.youtube.com/watch?v=jNQXAC9IVRw
```

### Publishing a release

Push a version tag:

```bash
git tag v1.0.1
git push origin v1.0.1
```

GitHub Actions then builds the app on Windows and on macOS, runs the self-test on both, and creates a release with both files attached. The download links at the top of this README always point to the newest release.

To build without releasing, open **Actions → Build apps → Run workflow**. The files appear under *Artifacts* on that run's page.

Dependencies (see `requirements.txt`):

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) reads YouTube and downloads videos.
- [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) provides a bundled ffmpeg, which merges video and audio and converts to MP3.
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) provides the modern-looking window.
- [PyInstaller](https://pyinstaller.org) packages everything into one app, and is only needed for building.

## Reporting problems

Open an issue at https://github.com/Hunnuz13/youtube-downloader/issues. Include your operating system, the app version, what you clicked, and the message the app showed.

## License

Copyright © 2026 Hani Hassan. All rights reserved.

No open-source license is granted. You may download and use the released app, but you may not copy, modify or redistribute the code without permission.

## Please note

Only download videos you have the right to keep, such as your own uploads, Creative Commons content, or videos whose owner allows it. Downloading may be against YouTube's Terms of Service in other cases.
