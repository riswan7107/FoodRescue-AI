import math
from typing import Optional


def haversine_km(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
) -> Optional[float]:
    """Calculate great-circle distance in kilometres using the Haversine formula."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    R = 6371.0088  # Mean Earth radius in km
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(R * c, 2)


def is_within_tamil_nadu(lat: float, lng: float) -> bool:
    """Rough bounding box check for Tamil Nadu (approx 8.0°N–13.6°N, 76.1°E–80.4°E)."""
    return 7.9 <= lat <= 13.7 and 76.0 <= lng <= 80.5


DEFAULT_SEARCH_RADII_KM = [2, 5, 10, 25, 50, 100]
