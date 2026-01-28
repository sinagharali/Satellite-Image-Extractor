import logging
from pathlib import Path

from PIL import Image

from core.global_mercator import GlobalMercator
from core.img_downloader import GoogleTileDownloader

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


class TileService:
    """Service responsible for calculating tiles and downloading satellite images."""

    def __init__(self) -> None:
        self.mercator = GlobalMercator()
        self.downloader = GoogleTileDownloader()

    def download_single_coordinate(
        self,
        lat: float,
        lon: float,
        zoom: int,
    ) -> tuple:
        """
        Download the tile that contains a single coordinate.

        Returns:(x_tile, y_tile)

        """
        mx, my = self.mercator.lat_lon_to_meters(lat, lon)
        tx, ty = self.mercator.meters_to_tile(
            mx,
            my,
            zoom - 2,
        )  # Bug fix, It's now fit on standard zoom size of google map!
        gx, gy = self.mercator.google_tile(
            tx,
            ty,
            zoom - 2,
        )  # Bug fix, It's now fit on standard zoom size of google map!

        image = self.downloader.download_tile(zoom, gx, gy)

        self._save_tile(image, zoom, gx, gy)
        return gx, gy

    def download_bbox(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        zoom: int,
    ) -> list:
        """Download all tiles inside a bounding box."""
        logger.info(
            f"Starting bbox download: lat/lon ({lat1},{lon1}) -> ({lat2},{lon2}), zoom={zoom}"
        )

        # Convert lat/lon to meters
        mx1, my1 = self.mercator.lat_lon_to_meters(lat1, lon1)
        mx2, my2 = self.mercator.lat_lon_to_meters(lat2, lon2)
        logger.debug(f"Meters: ({mx1},{my1}) -> ({mx2},{my2})")

        # Get TMS tile coordinates at zoom-2 (same hack as single-coordinate)
        tx_min, ty_min = self.mercator.meters_to_tile(
            min(mx1, mx2),
            min(my1, my2),
            zoom - 2,
        )
        tx_max, ty_max = self.mercator.meters_to_tile(
            max(mx1, mx2),
            max(my1, my2),
            zoom - 2,
        )
        logger.info(f"TMS tile range: x [{tx_min}-{tx_max}], y [{ty_min}-{ty_max}]")

        downloaded_tiles = []

        for tx in range(tx_min, tx_max + 1):
            for ty in range(ty_min, ty_max + 1):
                # Convert TMS to Google tile using zoom-2
                gx, gy = self.mercator.google_tile(tx, ty, zoom - 2)

                logger.debug(
                    f"Downloading tile: TMS({tx},{ty}) -> Google({gx},{gy}), zoom={zoom}"
                )

                try:
                    # Download and save
                    image = self.downloader.download_tile(zoom, gx, gy)
                    self._save_tile(image, zoom, gx, gy)
                    downloaded_tiles.append((gx, gy))
                except Exception as e:
                    logger.error(
                        f"Failed to download tile zoom={zoom} x={gx} y={gy}: {e}"
                    )

        logger.info(f"Finished downloading {len(downloaded_tiles)} tiles for bbox.")
        return downloaded_tiles

    def get_stitched_bbox(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        zoom: int,
    ) -> Path:
        """Download all tiles inside a bounding box,stitch them into one image, and return the image path."""
        logger.info(
            f"Downloading bbox tiles lat1={lat1}, lon1={lon1}, "
            f"lat2={lat2}, lon2={lon2}, zoom={zoom}",
        )

        # Convert to meters
        mx1, my1 = self.mercator.lat_lon_to_meters(lat1, lon1)
        mx2, my2 = self.mercator.lat_lon_to_meters(lat2, lon2)

        # IMPORTANT: zoom - 2 (your proven fix)
        tx_min, ty_min = self.mercator.meters_to_tile(
            min(mx1, mx2),
            min(my1, my2),
            zoom - 2,
        )
        tx_max, ty_max = self.mercator.meters_to_tile(
            max(mx1, mx2),
            max(my1, my2),
            zoom - 2,
        )

        logger.debug(f"TMS range tx=[{tx_min},{tx_max}] ty=[{ty_min},{ty_max}]")

        tile_size = self.mercator.tile_size
        cols = tx_max - tx_min + 1
        rows = ty_max - ty_min + 1

        stitched = Image.new(
            "RGB",
            (cols * tile_size, rows * tile_size),
        )

        for tx in range(tx_min, tx_max + 1):
            for ty in range(ty_min, ty_max + 1):
                gx, gy = self.mercator.google_tile(
                    tx,
                    ty,
                    zoom - 2,
                )

                image_bytes = self.downloader.download_tile(zoom, gx, gy)
                tile_path = self._save_tile(image_bytes, zoom, gx, gy)

                tile_img = Image.open(tile_path)

                x_offset = (tx - tx_min) * tile_size
                y_offset = (ty_max - ty) * tile_size

                stitched.paste(tile_img, (x_offset, y_offset))

        output_dir = Path("tiles") / "stitched"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / f"bbox_z{zoom}.png"
        stitched.save(output_path)

        logger.info(f"Stitched image saved to {output_path}")

        return output_path

    def _save_tile(self, image: bytes, zoom: int, x: int, y: int) -> Path:
        """Save tile image to disk and return its path."""
        path = Path("tiles") / str(zoom)
        path.mkdir(parents=True, exist_ok=True)

        file_path = path / f"{x}_{y}.png"

        file_path.write_bytes(image)

        return file_path
