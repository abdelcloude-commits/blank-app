import swisseph as swe
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import pandas as pd

# Set ephemeris path
swe.set_ephe_path('')

# Define celestial bodies with Swiss Ephemeris IDs and step sizes for scanning
BODIES = {
    "Soleil": {"id": swe.SUN, "step": 0.25, "icon": "☀️"},
    "Lune": {"id": swe.MOON, "step": 0.05, "icon": "🌙"},
    "Mercure": {"id": swe.MERCURY, "step": 0.1, "icon": "☿️"},
    "Vénus": {"id": swe.VENUS, "step": 0.1, "icon": "♀️"},
    "Mars": {"id": swe.MARS, "step": 0.25, "icon": "♂️"},
    "Jupiter": {"id": swe.JUPITER, "step": 0.5, "icon": "♃"},
    "Saturne": {"id": swe.SATURN, "step": 0.5, "icon": "♄"},
    "Uranus": {"id": swe.URANUS, "step": 1.0, "icon": "♅"},
    "Neptune": {"id": swe.NEPTUNE, "step": 1.0, "icon": "♆"},
    "Pluton": {"id": swe.PLUTO, "step": 1.0, "icon": "♇"},
    "Nœud Nord": {"id": swe.MEAN_NODE, "step": 0.5, "icon": "☊"}
}

ZODIACS = [
    {"name": "Bélier", "deg": 0, "symbol": "♈"},
    {"name": "Taureau", "deg": 30, "symbol": "♉"},
    {"name": "Gémeaux", "deg": 60, "symbol": "♊"},
    {"name": "Cancer", "deg": 90, "symbol": "♋"},
    {"name": "Lion", "deg": 120, "symbol": "♌"},
    {"name": "Vierge", "deg": 150, "symbol": "♍"},
    {"name": "Balance", "deg": 180, "symbol": "♎"},
    {"name": "Scorpion", "deg": 210, "symbol": "♏"},
    {"name": "Sagittaire", "deg": 240, "symbol": "♐"},
    {"name": "Capricorne", "deg": 270, "symbol": "♑"},
    {"name": "Verseau", "deg": 300, "symbol": "♒"},
    {"name": "Poissons", "deg": 330, "symbol": "♓"}
]

NY_TZ = ZoneInfo("America/New_York")


def get_planet_lon_speed(jd, planet_id):
    """Returns (longitude in degrees [0, 360), speed in deg/day) for given planet ID at Julian Day."""
    try:
        res, _ = swe.calc_ut(jd, planet_id, swe.FLG_MOSEPH)
    except Exception:
        # Fallback without flag if needed
        res, _ = swe.calc_ut(jd, planet_id)
    lon = res[0] % 360
    speed = res[3]
    return lon, speed


def format_deg_min_sec(degree_in_sign):
    """Formats degrees within a sign into degrees, minutes, seconds."""
    deg = int(degree_in_sign)
    rem_min = (degree_in_sign - deg) * 60
    minutes = int(rem_min)
    seconds = int((rem_min - minutes) * 60)
    return f"{deg:02d}°{minutes:02d}'{seconds:02d}\""


def get_current_positions(dt_utc=None):
    """Calculates current position, sign, and motion for all bodies at dt_utc (defaults to now)."""
    if dt_utc is None:
        dt_utc = datetime.now(timezone.utc)

    jd = swe.julday(
        dt_utc.year, dt_utc.month, dt_utc.day,
        dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0
    )
    dt_ny = dt_utc.astimezone(NY_TZ)

    positions = []
    for name, info in BODIES.items():
        try:
            lon, speed = get_planet_lon_speed(jd, info["id"])
            sign_index = int(lon // 30) % 12
            deg_in_sign = lon % 30
            sign_info = ZODIACS[sign_index]
            motion = "Rétrograde" if speed < 0 else "Direct"

            positions.append({
                "Astre": f"{info['icon']} {name}",
                "Signe": f"{sign_info['symbol']} {sign_info['name']}",
                "Position dans le signe": format_deg_min_sec(deg_in_sign),
                "Longitude absolue": f"{lon:.4f}°",
                "Mouvement": motion,
                "Vitesse (deg/j)": f"{speed:+.4f}"
            })
        except Exception:
            continue

    return pd.DataFrame(positions), dt_ny


def find_ingresses(body_names, start_dt, end_dt, filter_sign_deg=None):
    """
    Finds sign ingress dates and times for specified body names between start_dt and end_dt.
    If filter_sign_deg is specified (e.g. 0 for Aries - start of zodiac), only ingresses into that sign degree boundary are returned.
    """
    swe.set_ephe_path('')

    jd_start = swe.julday(start_dt.year, start_dt.month, start_dt.day, 0.0)
    jd_end = swe.julday(end_dt.year, end_dt.month, end_dt.day, 23.9999)

    results = []

    for body_name in body_names:
        if body_name not in BODIES:
            continue

        info = BODIES[body_name]
        planet_id = info["id"]
        step = info["step"]

        t = jd_start
        try:
            prev_lon, _ = get_planet_lon_speed(t, planet_id)
        except Exception:
            continue

        prev_sign = int(prev_lon // 30) % 12

        while t < jd_end:
            t_next = min(t + step, jd_end)
            try:
                next_lon, _ = get_planet_lon_speed(t_next, planet_id)
            except Exception:
                break

            next_sign = int(next_lon // 30) % 12

            if prev_sign != next_sign:
                # Check direction
                diff = (next_lon - prev_lon + 180) % 360 - 180
                is_direct = diff > 0

                # Boundary degree being crossed
                boundary_deg = (next_sign * 30.0) if is_direct else (prev_sign * 30.0)
                boundary_deg = boundary_deg % 360

                # Optional sign boundary filter
                if filter_sign_deg is None or abs(boundary_deg - filter_sign_deg) < 1e-4:
                    # Binary search for precise crossing time
                    t_low, t_high = t, t_next
                    for _ in range(35):
                        t_mid = (t_low + t_high) / 2.0
                        mid_lon, _ = get_planet_lon_speed(t_mid, planet_id)
                        d = (mid_lon - boundary_deg + 180) % 360 - 180
                        if is_direct:
                            if d < 0:
                                t_low = t_mid
                            else:
                                t_high = t_mid
                        else:
                            if d > 0:
                                t_low = t_mid
                            else:
                                t_high = t_mid

                    t_exact = (t_low + t_high) / 2.0
                    year, month, day, hour_dec = swe.revjul(t_exact)
                    hours = int(hour_dec)
                    minutes = int((hour_dec - hours) * 60)
                    seconds = int((((hour_dec - hours) * 60) - minutes) * 60)

                    # Convert to datetime and timezones
                    dt_utc = datetime(year, month, day, hours, minutes, seconds, tzinfo=timezone.utc)

                    # Filter out any result outside strict date range
                    if start_dt.tzinfo is None:
                        start_cmp = start_dt.replace(tzinfo=timezone.utc)
                    else:
                        start_cmp = start_dt

                    if end_dt.tzinfo is None:
                        end_cmp = end_dt.replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
                    else:
                        end_cmp = end_dt

                    if start_cmp <= dt_utc <= end_cmp:
                        dt_ny = dt_utc.astimezone(NY_TZ)

                        entered_sign_info = ZODIACS[next_sign]

                        results.append({
                            "Astre": f"{info['icon']} {body_name}",
                            "Signe Entré": f"{entered_sign_info['symbol']} {entered_sign_info['name']}",
                            "Degré Entrée": f"{int(boundary_deg)}° (Début du signe)" if boundary_deg != 0 else "0° (Début du Zodiaque - Bélier)",
                            "Date & Heure New York": dt_ny.strftime("%Y-%m-%d %H:%M:%S %Z"),
                            "Date & Heure UTC": dt_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
                            "Mouvement": "Direct" if is_direct else "Rétrograde",
                            "_dt_ny": dt_ny,
                            "_dt_utc": dt_utc
                        })

            t = t_next
            prev_sign = next_sign
            prev_lon = next_lon

    # Sort results by time
    results.sort(key=lambda x: x["_dt_utc"])
    return results
