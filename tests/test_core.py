"""Tests for the non-UI classes. Run:  .venv/bin/python -m unittest discover tests"""

import threading
import unittest

from downloader.download import DownloadListener, _ItemProgress
from downloader.eta import EtaTracker
from downloader.formatting import fmt_bytes, fmt_duration, fmt_length, joined, shorten
from downloader.models import MediaItem, Playlist, Video
from downloader.quality import (AUDIO_ONLY, BEST, DEFAULT_PLAYLIST_QUALITY, PLAYLIST_QUALITIES,
                                AudioOnlyQuality, VideoQuality, video_qualities)
from downloader.ytdlp_client import LinkKind, clean_error, is_network_error


class FormattingTests(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(fmt_duration(9), "9s")
        self.assertEqual(fmt_duration(252), "4m 12s")
        self.assertEqual(fmt_duration(3900), "1h 05m")
        self.assertEqual(fmt_duration(None), "-")

    def test_length(self):
        self.assertEqual(fmt_length(245), "4:05")
        self.assertEqual(fmt_length(3723), "1:02:03")
        self.assertEqual(fmt_length(None), "")

    def test_bytes(self):
        self.assertEqual(fmt_bytes(742_000), "742 KB")
        self.assertEqual(fmt_bytes(1_400_000_000), "1.4 GB")
        self.assertEqual(fmt_bytes(0), "-")

    def test_text_helpers(self):
        self.assertEqual(shorten("abcdef", 4), "abc…")
        self.assertEqual(joined("a", None, "b"), "a  ·  b")


class QualityTests(unittest.TestCase):
    def test_labels_and_equality(self):
        self.assertEqual(BEST.label, "Best available")
        self.assertEqual(VideoQuality(720).label, "720p")
        self.assertEqual(AUDIO_ONLY.label, "Audio only (MP3)")
        self.assertEqual(VideoQuality(720), VideoQuality(720))  # usable as dict keys
        self.assertNotEqual(BEST, AUDIO_ONLY)

    def test_video_options_limit_height_and_prefer_h264(self):
        opts = VideoQuality(720).ydl_options()
        self.assertIn("[height<=720]", opts["format"])
        self.assertEqual(opts["format_sort"], ["res:720", "vcodec:h264", "acodec:aac"])
        self.assertEqual(opts["merge_output_format"], "mp4")
        self.assertNotIn("height<=", BEST.ydl_options()["format"])

    def test_audio_options_convert_to_mp3(self):
        pp = AUDIO_ONLY.ydl_options()["postprocessors"][0]
        self.assertEqual((pp["key"], pp["preferredcodec"]), ("FFmpegExtractAudio", "mp3"))

    def test_video_size_sums_selected_parts(self):
        parts = [{"filesize": 1000}, {"filesize_approx": 500}]
        self.assertEqual(VideoQuality(720).estimate_size(60, lambda opts: parts), 1500)
        self.assertIsNone(VideoQuality(720).estimate_size(60, lambda opts: [{}]))

    def test_audio_size_comes_from_bitrate(self):
        never = lambda opts: self.fail("audio size must not need format selection")  # noqa
        self.assertEqual(AudioOnlyQuality(192).estimate_size(10, never), 10 * 192_000 / 8)

    def test_video_qualities_menu(self):
        qs = video_qualities([360, 1080, 720, 1080])
        self.assertEqual([q.label for q in qs],
                         ["Best available", "1080p", "720p", "360p", "Audio only (MP3)"])


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.items = [MediaItem("u1", "One", 100, 1), MediaItem("u2", "Two", 300, 2),
                      MediaItem("u3", "[Private video]", None, 3, available=False)]
        self.playlist = Playlist("link", "My list", "Chan", self.items,
                                 rates={VideoQuality(720): 1000.0})

    def test_playlist_describe(self):
        self.assertEqual(self.playlist.describe(),
                         "Playlist  ·  Chan  ·  3 videos  ·  6m 40s  ·  1 unavailable")

    def test_playlist_estimate_uses_measured_rate_then_typical(self):
        est = self.playlist.estimate_size(VideoQuality(720), self.items[:2])
        self.assertEqual((est.size, est.exact), (400 * 1000.0, False))
        est = self.playlist.estimate_size(AUDIO_ONLY, self.items[:1])
        self.assertEqual(est.size, 100 * 192_000 / 8)
        self.assertIsNone(self.playlist.estimate_size(BEST, self.items[:2]))  # no rate known

    def test_playlist_qualities(self):
        self.assertTrue(self.playlist.selectable)
        self.assertEqual(self.playlist.qualities, PLAYLIST_QUALITIES)
        self.assertEqual(self.playlist.default_quality, DEFAULT_PLAYLIST_QUALITY)
        self.assertEqual(self.playlist.folder_name, "My list")

    def test_video(self):
        v = Video("link", "Clip", "Chan", 19, "watch", {BEST: 742_000, AUDIO_ONLY: None})
        self.assertFalse(v.selectable)
        self.assertEqual(v.items[0].url, "watch")
        self.assertEqual(v.menu_label(BEST), "Best available  ·  ≈ 742 KB")
        self.assertEqual(v.menu_label(AUDIO_ONLY), "Audio only (MP3)")
        self.assertTrue(v.estimate_size(BEST, v.items).exact)
        self.assertIsNone(v.folder_name)


class LinkTests(unittest.TestCase):
    def test_link_kinds(self):
        self.assertIs(LinkKind.of("https://www.youtube.com/watch?v=abc"), LinkKind.VIDEO)
        self.assertIs(LinkKind.of("youtu.be/abc"), LinkKind.VIDEO)
        self.assertIs(LinkKind.of("https://www.youtube.com/playlist?list=PL1"), LinkKind.PLAYLIST)
        self.assertIs(LinkKind.of("https://www.youtube.com/watch?v=abc&list=PL1"),
                      LinkKind.VIDEO_IN_PLAYLIST)
        self.assertIs(LinkKind.of("https://youtu.be/abc?list=PL1"), LinkKind.VIDEO_IN_PLAYLIST)

    def test_errors(self):
        self.assertEqual(clean_error(Exception("ERROR: boom")), "boom")
        self.assertTrue(is_network_error(Exception("The read operation timed out")))
        self.assertFalse(is_network_error(Exception("This video is unavailable")))


class EtaTrackerTests(unittest.TestCase):
    def test_progress_is_weighted_by_length(self):
        t = EtaTracker([100, 300])
        t.start_item(0)
        t.update(500, 1000, speed=1000)
        self.assertAlmostEqual(t.snapshot().overall_fraction, 50 / 400)
        t.update(1000, 1000, speed=1000)
        t.finish_item(ok=True)
        snap = t.snapshot()
        self.assertEqual(snap.completed, 1)
        self.assertAlmostEqual(snap.overall_fraction, 100 / 400)

    def test_eta_predicts_unstarted_videos_from_bytes_per_second(self):
        t = EtaTracker([100, 300])
        t.start_item(0)
        t.update(0, 1000, speed=100)  # 10 bytes per second of video
        eta = t.snapshot().eta
        # 1000 bytes now + 300 s * 10 B/s later = 4000 bytes at 100 B/s = 40 s,
        # plus the default per-video overhead for 1.5 videos.
        self.assertAlmostEqual(eta, 40 + 1.5 * EtaTracker.DEFAULT_OVERHEAD, places=3)

    def test_next_video_still_counted_while_it_is_being_read(self):
        t = EtaTracker([100, 100])
        t.start_item(0)
        t.update(1000, 1000, speed=100)
        t.finish_item(ok=True)
        t.start_item(1)  # reading info, no bytes yet
        self.assertGreater(t.snapshot().eta, 9)  # ~1000 bytes still to come at 100 B/s


class ItemProgressTests(unittest.TestCase):
    def test_two_part_video_counts_as_one_file(self):
        tracker, statuses = EtaTracker([60]), []

        class Listener(DownloadListener):
            def status(self, text):
                statuses.append(text)

        tracker.start_item(0)
        p = _ItemProgress(tracker, Listener(), threading.Event())
        p.expect({"requested_formats": [{"format_id": "v", "filesize": 900},
                                        {"format_id": "a", "filesize": 100}]})
        p.on_progress({"status": "downloading", "downloaded_bytes": 450, "total_bytes": 900,
                       "info_dict": {"format_id": "v"}})
        self.assertAlmostEqual(tracker.snapshot().item_fraction, 0.45)
        p.on_progress({"status": "finished", "total_bytes": 900, "info_dict": {"format_id": "v"}})
        p.on_progress({"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100,
                       "info_dict": {"format_id": "a"}})
        self.assertAlmostEqual(tracker.snapshot().item_fraction, 0.95)
        p.on_progress({"status": "finished", "total_bytes": 100, "info_dict": {"format_id": "a"}})
        self.assertEqual(tracker.snapshot().item_fraction, 1.0)
        self.assertEqual(statuses, ["Finishing up…"])

    def test_cancel_raises_from_the_hook(self):
        from yt_dlp.utils import DownloadCancelled

        cancel = threading.Event()
        cancel.set()
        p = _ItemProgress(EtaTracker([1]), DownloadListener(), cancel)
        with self.assertRaises(DownloadCancelled):
            p.on_progress({"status": "downloading"})


if __name__ == "__main__":
    unittest.main()
