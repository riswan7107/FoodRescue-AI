import time
from typing import Optional, Dict, Any
import httpx

from app.core.config import settings
from app.geospatial.tn_districts import (
    TAMIL_NADU_DISTRICTS,
    find_districts_by_pin,
    resolve_district,
)
from app.geospatial.haversine import haversine_km

# Simple in-memory cache to respect Nominatim rate limits
_cache: Dict[str, Dict[str, Any]] = {}
_last_call_ts: float = 0.0


def _throttle():
    global _last_call_ts
    now = time.time()
    elapsed = now - _last_call_ts
    if elapsed < 1.05:
        time.sleep(1.05 - elapsed)
    _last_call_ts = time.time()


def _nearest_district_hq(lat: float, lng: float) -> Dict[str, Any]:
    best = None
    best_dist = float("inf")
    for d in TAMIL_NADU_DISTRICTS:
        dist = haversine_km(lat, lng, d["hq_lat"], d["hq_lng"]) or 9999
        if dist < best_dist:
            best_dist = dist
            best = d
    return {"district": best, "distance_km": round(best_dist, 1)}


def reverse_geocode(lat: float, lng: float) -> Dict[str, Any]:
    """
    Reverse-geocode lat/lng using OpenStreetMap Nominatim.
    Respects rate limits and caches results. Falls back cleanly to nearest TN district HQ
    if network is unavailable, clearly labeling the source.
    """
    cache_key = f"rev:{round(lat, 4)}:{round(lng, 4)}"
    if cache_key in _cache:
        return _cache[cache_key]

    nearest = _nearest_district_hq(lat, lng)
    fallback_district = nearest["district"]["name"]

    result = {
        "latitude": lat,
        "longitude": lng,
        "display_name": f"Near {fallback_district}, Tamil Nadu ({lat:.4f}, {lng:.4f})",
        "locality": "",
        "town": fallback_district,
        "district": fallback_district,
        "district_ta": nearest["district"]["name_ta"],
        "state": "Tamil Nadu",
        "pin_code": "",
        "source": "district_hq_fallback",
    }

    try:
        _throttle()
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(
                f"{settings.NOMINATIM_URL}/reverse",
                params={"lat": lat, "lon": lng, "format": "jsonv2", "addressdetails": 1},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
            )
            if resp.status_code == 200:
                data = resp.json()
                addr = data.get("address", {})
                raw_dist = (
                    addr.get("state_district")
                    or addr.get("county")
                    or addr.get("city")
                    or fallback_district
                )
                cleaned_dist = raw_dist.replace(" district", "").replace(" District", "").strip()
                resolved = resolve_district(cleaned_dist) or nearest["district"]
                result = {
                    "latitude": lat,
                    "longitude": lng,
                    "display_name": data.get("display_name", result["display_name"]),
                    "locality": addr.get("suburb") or addr.get("neighbourhood") or addr.get("village") or "",
                    "town": addr.get("town") or addr.get("city") or addr.get("village") or addr.get("county") or resolved["name"],
                    "district": resolved["name"],
                    "district_ta": resolved["name_ta"],
                    "state": addr.get("state", "Tamil Nadu"),
                    "pin_code": addr.get("postcode", ""),
                    "source": "openstreetmap_nominatim",
                }
    except Exception:
        pass

    _cache[cache_key] = result
    return result


def forward_geocode(query: str) -> Dict[str, Any]:
    """
    Forward-geocode an address, town, district (English/Tamil), or PIN code in Tamil Nadu.
    Uses Nominatim when reachable, with local TN district & PIN fallback.
    """
    q = (query or "").strip()
    if not q:
        return {"found": False, "message": "Please enter a district, town, address, or PIN code."}

    cache_key = f"fwd:{q.lower()}"
    if cache_key in _cache:
        return _cache[cache_key]

    # Try exact district/alias/Tamil match first for instant accuracy
    pin_digits = "".join(ch for ch in q if ch.isdigit())
    if len(pin_digits) == 6:
        pin_matches = find_districts_by_pin(pin_digits)
        try:
            _throttle()
            with httpx.Client(timeout=6.0) as client:
                resp = client.get(
                    f"{settings.NOMINATIM_URL}/search",
                    params={
                        "postalcode": pin_digits,
                        "country": "India",
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "limit": 1,
                    },
                    headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                )
                if resp.status_code == 200 and resp.json():
                    item = resp.json()[0]
                    lat, lng = float(item["lat"]), float(item["lon"])
                    nearest = _nearest_district_hq(lat, lng)["district"]
                    addr = item.get("address", {})
                    raw_dist = (addr.get("state_district") or addr.get("county") or "").replace(" district", "").replace(" District", "")
                    resolved = resolve_district(raw_dist) or (pin_matches[0] if pin_matches else nearest)
                    res = {
                        "found": True,
                        "latitude": lat,
                        "longitude": lng,
                        "display_name": item.get("display_name", f"PIN {pin_digits}, {resolved['name']}, Tamil Nadu"),
                        "district": resolved["name"],
                        "district_ta": resolved["name_ta"],
                        "town": addr.get("town") or addr.get("city") or addr.get("village") or resolved["name"],
                        "pin_code": pin_digits,
                        "source": "openstreetmap_nominatim",
                    }
                    _cache[cache_key] = res
                    return res
        except Exception:
            pass
        if pin_matches:
            d = pin_matches[0]
            res = {
                "found": True,
                "latitude": d["hq_lat"],
                "longitude": d["hq_lng"],
                "display_name": f"PIN {pin_digits} (approximate area: {d['name']}, Tamil Nadu)",
                "district": d["name"],
                "district_ta": d["name_ta"],
                "town": d["name"],
                "pin_code": pin_digits,
                "source": "pin_prefix_fallback",
            }
            _cache[cache_key] = res
            return res

    # Try Nominatim free-text search scoped to Tamil Nadu
    try:
        _throttle()
        search_q = q if "tamil nadu" in q.lower() else f"{q}, Tamil Nadu, India"
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(
                f"{settings.NOMINATIM_URL}/search",
                params={"q": search_q, "format": "jsonv2", "addressdetails": 1, "limit": 1},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
            )
            if resp.status_code == 200 and resp.json():
                item = resp.json()[0]
                lat, lng = float(item["lat"]), float(item["lon"])
                addr = item.get("address", {})
                nearest = _nearest_district_hq(lat, lng)["district"]
                raw_dist = (addr.get("state_district") or addr.get("county") or "").replace(" district", "").replace(" District", "")
                resolved = resolve_district(raw_dist) or resolve_district(q) or nearest
                res = {
                    "found": True,
                    "latitude": lat,
                    "longitude": lng,
                    "display_name": item.get("display_name", q),
                    "district": resolved["name"],
                    "district_ta": resolved["name_ta"],
                    "town": addr.get("town") or addr.get("city") or addr.get("village") or q,
                    "pin_code": addr.get("postcode", ""),
                    "source": "openstreetmap_nominatim",
                }
                _cache[cache_key] = res
                return res
    except Exception:
        pass

    # Local fallback across all 38 districts, Tamil names, aliases & taluks
    resolved = resolve_district(q)
    if resolved:
        res = {
            "found": True,
            "latitude": resolved["hq_lat"],
            "longitude": resolved["hq_lng"],
            "display_name": f"{resolved['name']} ({resolved['name_ta']}), Tamil Nadu — District HQ reference",
            "district": resolved["name"],
            "district_ta": resolved["name_ta"],
            "town": resolved["name"],
            "pin_code": "",
            "source": "tn_district_reference",
        }
        _cache[cache_key] = res
        return res

    return {
        "found": False,
        "message": f"Could not locate '{q}' in Tamil Nadu. Try selecting a district or entering a 6-digit PIN code.",
    }
