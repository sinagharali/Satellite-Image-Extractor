import math


class GlobalMercator:
    """
    Global Mercator projection utilities.

    Typically used when working with map tiles, satellite imagery,
    or any system compatible with Google Maps tiling scheme.

    Converts between:
    - Latitude / Longitude (WGS84)
    - Spherical Mercator meters (EPSG:900913 / EPSG:3857)
    - Pixels and tiles used in map tile pyramids (TMS / Google / Bing).
    """

    def __init__(self, tile_size=256):
        """
        Initialize the Global Mercator projection.

        Args:
            tile_size (int): Size of a single map tile in pixels.
                             Default is 256 (Google Maps standard).

        """
        self.tile_size = tile_size

        # Resolution at zoom level 0 (meters per pixel at the equator)
        self.initial_resolution = 2 * math.pi * 6378137 / self.tile_size

        # Half the Earth's circumference in meters (used for coordinate shifting)
        self.origin_shift = 2 * math.pi * 6378137 / 2.0

    def lat_lon_to_meters(self, lat, lon) -> tuple:
        """
        Convert latitude and longitude to Spherical Mercator meters.

        This is the core projection used by Google Maps and most web maps.

        Args:
            lat (float): Latitude in degrees.
            lon (float): Longitude in degrees.

        Returns:
            tuple: (mx, my) in meters (EPSG:900913).

        """
        # Longitude is linear
        mx = lon * self.origin_shift / 180.0

        # Latitude must be projected using Mercator formula
        my = math.log(math.tan((90 + lat) * math.pi / 360.0))
        my = my / (math.pi / 180.0)
        my = my * self.origin_shift / 180.0

        return mx, my

    def meters_to_lat_lon(self, mx, my) -> tuple:
        """
        Convert Spherical Mercator meters back to latitude and longitude.

        Args:
            mx (float): X coordinate in meters.
            my (float): Y coordinate in meters.

        Returns:
            tuple: (lat, lon) in degrees.

        """
        lon = (mx / self.origin_shift) * 180.0
        lat = (my / self.origin_shift) * 180.0

        # Inverse Mercator projection
        lat = (
            180
            / math.pi
            * (2 * math.atan(math.exp(lat * math.pi / 180.0)) - math.pi / 2.0)
        )

        return lat, lon

    def pixels_to_meters(self, px, py, zoom) -> tuple:
        """
        Convert pixel coordinates at a given zoom level to Mercator meters.

        Args:
            px (float): Pixel X coordinate.
            py (float): Pixel Y coordinate.
            zoom (int): Zoom level.

        Returns:
            tuple: (mx, my) in meters.

        """
        res = self.resolution(zoom)

        # Shift pixel origin to Mercator origin
        mx = px * res - self.origin_shift
        my = py * res - self.origin_shift

        return mx, my

    def meters_to_pixels(self, mx, my, zoom) -> tuple:
        """
        Convert Mercator meters to pixel coordinates at a given zoom level.

        Args:
            mx (float): X coordinate in meters.
            my (float): Y coordinate in meters.
            zoom (int): Zoom level.

        Returns:
            tuple: (px, py) pixel coordinates.

        """
        res = self.resolution(zoom)

        # Shift Mercator origin back to pixel space
        px = (mx + self.origin_shift) / res
        py = (my + self.origin_shift) / res

        return px, py

    def pixels_to_tile(self, px, py) -> tuple:
        """
        Convert pixel coordinates to tile indices.

        Args:
            px (float): Pixel X coordinate.
            py (float): Pixel Y coordinate.

        Returns:
            tuple: (tx, ty) tile indices.

        """
        # Each tile covers tile_size pixels
        tx = int(math.ceil(px / float(self.tile_size)) - 1)
        ty = int(math.ceil(py / float(self.tile_size)) - 1)

        return tx, ty

    def pixels_to_raster(self, px, py, zoom) -> tuple:
        """
        Convert pixel coordinates to raster space (top-left origin).

        This is useful for image rendering where Y grows downward.

        Args:
            px (float): Pixel X coordinate.
            py (float): Pixel Y coordinate.
            zoom (int): Zoom level.

        Returns:
            tuple: (rx, ry) raster coordinates.

        """
        map_size = self.tile_size << zoom  # tile_size * 2^zoom
        return px, map_size - py

    def meters_to_tile(self, mx, my, zoom) -> tuple:
        """
        Convert Mercator meters directly to tile indices.

        Args:
            mx (float): X coordinate in meters.
            my (float): Y coordinate in meters.
            zoom (int): Zoom level.

        Returns:
            tuple: (tx, ty) tile indices.

        """
        px, py = self.meters_to_pixels(mx, my, zoom)
        return self.pixels_to_tile(px, py)

    def tile_bounds(self, tx, ty, zoom) -> tuple:
        """
        Get Mercator bounds of a tile.

        Args:
            tx (int): Tile X index.
            ty (int): Tile Y index.
            zoom (int): Zoom level.

        Returns:
            tuple: (minx, miny, maxx, maxy) in meters.

        """
        minx, miny = self.pixels_to_meters(
            tx * self.tile_size,
            ty * self.tile_size,
            zoom,
        )
        maxx, maxy = self.pixels_to_meters(
            (tx + 1) * self.tile_size,
            (ty + 1) * self.tile_size,
            zoom,
        )

        return minx, miny, maxx, maxy

    def tile_lat_lon_bounds(self, tx, ty, zoom) -> tuple:
        """
        Get latitude/longitude bounds of a tile.

        Args:
            tx (int): Tile X index.
            ty (int): Tile Y index.
            zoom (int): Zoom level.

        Returns:
            tuple: (min_lat, min_lon, max_lat, max_lon).

        """
        bounds = self.tile_bounds(tx, ty, zoom)

        min_lat, min_lon = self.meters_to_lat_lon(bounds[0], bounds[1])
        max_lat, max_lon = self.meters_to_lat_lon(bounds[2], bounds[3])

        return min_lat, min_lon, max_lat, max_lon

    def resolution(self, zoom):
        """
        Calculate resolution (meters per pixel) at a given zoom level.

        Args:
            zoom (int): Zoom level.

        Returns:
            float: Resolution in meters per pixel.

        """
        return self.initial_resolution / (2**zoom)

    def zoom_for_pixel_size(self, pixel_size) -> int | None:
        """
        Find the closest zoom level for a given pixel size.

        Args:
            pixel_size (float): Desired pixel size in meters.

        Returns:
            int: Best zoom level.

        """
        for i in range(30):
            if pixel_size > self.resolution(i):
                return i - 1 if i != 0 else 0
        return None

    @staticmethod
    def google_tile(tx, ty, zoom) -> tuple:
        """
        Convert TMS tile coordinates to Google tile coordinates.

        Google flips the Y axis compared to TMS.

        Args:
            tx (int): TMS tile X.
            ty (int): TMS tile Y.
            zoom (int): Zoom level.

        Returns:
            tuple: (gx, gy) Google tile indices.

        """
        return tx, (2**zoom - 1) - ty

    def tile_to_latlon_bbox(self, zoom, x, y) -> tuple:
        """
        Get latitude/longitude bounding box for a Google tile.

        Args:
            zoom (int): Zoom level.
            x (int): Google tile X.
            y (int): Google tile Y.

        Returns:
            tuple: (min_lat, min_lon, max_lat, max_lon).

        """
        return self.tile_lat_lon_bounds(*self.google_tile(x, y, zoom), zoom)


if __name__ == "__main__":
    # ===== Test Cases! =====
    gm = GlobalMercator()

    # Qazvin point 1
    lat = 36.3211871
    lon = 49.9746086
    zoom = 13

    mx, my = gm.lat_lon_to_meters(lat, lon)
    tx, ty = gm.meters_to_tile(mx, my, zoom)
    gx, gy = gm.google_tile(tx, ty, zoom)

    print(f"Qazvin Coordinate number 1: {lat} , {lon} \nGoogle tail: {gx}, {gy} \n")

    # Qazvin point 2
    lat = 36.2550487
    lon = 50.0297675
    zoom = 13

    mx, my = gm.lat_lon_to_meters(lat, lon)
    tx, ty = gm.meters_to_tile(mx, my, zoom)
    gx, gy = gm.google_tile(tx, ty, zoom)

    print(f"Qazvin Coordinate number 2: {lat} , {lon} \nGoogle tail: {gx}, {gy}")
