"""
Get data From Youtube
"""

from __future__ import annotations

def save_video(video_url: str, outfolder: str) -> None:
    """
    Download a YouTube video (highest resolution) with ``pytube``.

    Parameters
    ----------
    video_url : str
        Video URL.
    outfolder : str
        Output folder.
    """

    from pytube import YouTube

    video = YouTube(video_url)

    video.streams.get_by_itag(18).download(outfolder)

