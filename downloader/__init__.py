"""YouTube Downloader package.

Layers (each only depends on the ones above it):

    formatting      pure helpers for showing sizes and times
    quality         Quality classes: how each choice asks yt-dlp for formats
    models          MediaItem / MediaSource (Video, Playlist) - what was fetched
    eta             EtaTracker - progress and time left for a job
    ytdlp_client    YouTubeClient - the only place that talks to yt-dlp for reading links
    download        DownloadJob - downloads items, reports to a DownloadListener
    ui              CustomTkinter window: panels + the controller that wires them

Nothing outside `ui` imports tkinter, so the core can be tested on its own.
"""
