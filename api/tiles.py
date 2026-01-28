from fastapi import APIRouter
from fastapi.responses import FileResponse

from services.tile_service import TileService

router = APIRouter(prefix="/tiles", tags=["Tiles"])

tile_service = TileService()


@router.post("/single")
def download_single_tile(
    lat: float,
    lon: float,
    zoom: int,
):
    """Download the tile for a single coordinate."""
    x, y = tile_service.download_single_coordinate(lat, lon, zoom)
    return {
        "zoom": zoom,
        "x_tile": x,
        "y_tile": y,
        "status": "downloaded",
    }


@router.post("/bbox")
def download_bbox_tiles(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    zoom: int,
):
    """Download all tiles inside a bounding box."""
    tiles = tile_service.download_bbox(lat1, lon1, lat2, lon2, zoom)

    return {
        "zoom": zoom,
        "tile_count": len(tiles),
        "tiles": tiles,
        "status": "downloaded",
    }


@router.post("/bbox/download")
def get_bbox_tiles(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    zoom: int,
):
    stitched_path = tile_service.get_stitched_bbox(
        lat1,
        lon1,
        lat2,
        lon2,
        zoom,
    )

    return FileResponse(
        stitched_path,
        media_type="image/png",
        filename="map.png",
    )
