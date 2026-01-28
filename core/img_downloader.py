from pathlib import Path
from typing import ClassVar

import requests


class GoogleTileDownloader:
    """
    Downloads a single Google Maps satellite tile.

    using zoom, x tile, and y tile coordinates.
    """

    HTTP_OK = 200  # success status code

    BASE_URL = (
        "https://www.google.com/maps/vt/pb="
        "!1m5!1m4"
        "!1i{zoom}!2i{x}!3i{y}"
        "!4i128!2m2!1e1!3i1005!3m9!2sen!3s!"
        "5e1105!12m1!1e4!12m1!1e47!12m1!1e3!"
        "4e0!5m2!1e0!5f2"
    )

    HEADERS: ClassVar = {
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Referer": "https://www.google.com/",
    }

    def download_tile(self, zoom: int, x_tile: int, y_tile: int) -> bytes:
        """
        Download a single satellite tile image.

        Args:
            zoom (int): Zoom level.
            x_tile (int): Tile X coordinate (Google scheme).
            y_tile (int): Tile Y coordinate (Google scheme).

        Returns:
            bytes: Raw image bytes.

        Raises:
            RuntimeError: If the request fails.

        """
        url = self.BASE_URL.format(
            zoom=zoom - 3,  # Google convert the zoom to minus 3!
            x=x_tile,
            y=y_tile,
        )

        response = requests.get(url, headers=self.HEADERS, timeout=10)

        if response.status_code != self.HTTP_OK:
            msg = (
                f"Tile download failed (zoom={zoom}, x={x_tile}, y={y_tile}) "
                f"status={response.status_code}"
            )
            raise RuntimeError(
                msg,
            )

        return response.content


if __name__ == "__main__":
    # ===== Test Cases! =====
    downloader = GoogleTileDownloader()

    zoom = 15
    x_tile = 5233
    y_tile = 3207

    image_bytes = downloader.download_tile(zoom, x_tile, y_tile)

    with Path.open(f"tile_{zoom}_{x_tile}_{y_tile}.png", "wb") as f:
        f.write(image_bytes)

    print("Tile saved")
