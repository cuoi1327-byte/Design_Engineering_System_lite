"""CI-01. Opaque sRGB, D65 XYZ/Lab, OKLab/OKLCH and explicit gamut mapping."""
import colorsys
import math

from ..knowledge_bank import normalize_hex

D65 = (.95047, 1., 1.08883)
RGB_XYZ = ((.4124564, .3575761, .1804375),
           (.2126729, .7151522, .0721750), (.0193339, .1191920, .9503041))
XYZ_RGB = ((3.2404542, -1.5371385, -.4985314),
           (-.9692660, 1.8760108, .0415560), (.0556434, -.2040259, 1.0572252))
RGB_LMS = ((.4122214708, .5363325363, .0514459929),
           (.2119034982, .6806995451, .1073969566), (.0883024619, .2817188376, .6299787005))
LMS_OK = ((.2104542553, .7936177850, -.0040720468),
          (1.9779984951, -2.4285922050, .4505937099), (.0259040371, .7827717662, -.8086757660))
OK_LMS = ((1., .3963377774, .2158037573), (1., -.1055613458, -.0638541728),
          (1., -.0894841775, -1.2914855480))
LMS_RGB = ((4.0767416621, -3.3077115913, .2309699292),
           (-1.2684380046, 2.6097574011, -.3413193965), (-.0041960863, -.7034186147, 1.7076147010))
EPSILON = 3e-6
NEUTRAL = 1e-6


def number(value, low, high, name):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")
    return value


def triple(values):
    items = tuple(values)
    if len(items) != 3 or any(type(x) not in (int, float) or not math.isfinite(x) for x in items):
        raise ValueError("Expected three finite colour channels")
    return items


def matrix(rows, values):
    values = triple(values)
    return tuple(sum(a * b for a, b in zip(row, values)) for row in rows)


def rgb(value):
    value = normalize_hex(value)
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def in_gamut(channels, tolerance=EPSILON):
    return all(-tolerance <= x <= 1 + tolerance for x in triple(channels))


def hex_rgb(channels):
    if not in_gamut(channels):
        raise ValueError("Out-of-gamut RGB; map before encoding")
    return "#" + "".join(f"{math.floor(min(1, max(0, x)) * 255 + .5):02X}" for x in channels)


def linear(channels):
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
                 for x in triple(channels))


def srgb(channels):
    return tuple(12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055
                 for x in triple(channels))


def hsl(channels):
    if not in_gamut(channels, 0):
        raise ValueError("HSL expects in-gamut sRGB")
    hue, lightness, saturation = colorsys.rgb_to_hls(*channels)
    return (None if saturation == 0 else hue * 360, saturation, lightness)


def from_hsl(hue, saturation, lightness):
    number(saturation, 0, 1, "saturation")
    number(lightness, 0, 1, "lightness")
    return colorsys.hls_to_rgb(0 if hue is None and saturation == 0 else
                               number(hue, -36000, 36000, "hue") % 360 / 360,
                               lightness, saturation)


def xyz(channels):
    return matrix(RGB_XYZ, channels)


def from_xyz(channels):
    return matrix(XYZ_RGB, channels)


def lab(channels):
    values = (x / white for x, white in zip(triple(channels), D65))
    x, y, z = (v ** (1 / 3) if v > (6 / 29) ** 3 else v / (3 * (6 / 29) ** 2) + 4 / 29
               for v in values)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def from_lab(channels):
    lightness, a, b = triple(channels)
    y = (lightness + 16) / 116
    return tuple(white * (v ** 3 if v > 6 / 29 else 3 * (6 / 29) ** 2 * (v - 4 / 29))
                 for white, v in zip(D65, (y + a / 500, y, y - b / 200)))


def oklab(channels):
    return matrix(LMS_OK, tuple(math.copysign(abs(x) ** (1 / 3), x) for x in matrix(RGB_LMS, channels)))


def from_oklab(channels):
    return matrix(LMS_RGB, tuple(x ** 3 for x in matrix(OK_LMS, channels)))


def oklch(channels):
    lightness, a, b = triple(channels)
    chroma = math.hypot(a, b)
    return lightness, chroma, math.degrees(math.atan2(b, a)) % 360 if chroma > NEUTRAL else None


def from_oklch(lightness, chroma, hue):
    number(lightness, 0, 1.00000001, "lightness")
    number(chroma, 0, 1.2, "chroma")
    angle = math.radians(0 if hue is None and chroma <= NEUTRAL else
                         number(hue, -36000, 36000, "hue"))
    return lightness, chroma * math.cos(angle), chroma * math.sin(angle)


def to_lab(value):
    return lab(xyz(linear(rgb(value))))


def to_oklch(value):
    return oklch(oklab(linear(rgb(value))))


def luminance(value):
    return sum(w * x for w, x in zip((.2126, .7152, .0722), linear(rgb(value))))


def contrast(first, second):
    low, high = sorted((luminance(first), luminance(second)))
    return (high + .05) / (low + .05)


def delta_e76(first, second):
    return math.dist(to_lab(first), to_lab(second))


def hue_distance(first, second):
    number(first, -36000, 36000, "hue")
    number(second, -36000, 36000, "hue")
    return abs((first - second + 180) % 360 - 180)


def circular_mean(hues):
    angles = [math.radians(h) for h in hues if h is not None]
    if not angles:
        return None
    x, y = (sum(f(h) for h in angles) for f in (math.cos, math.sin))
    return math.degrees(math.atan2(y, x)) % 360 if math.hypot(x, y) > 1e-10 else None


def map_oklch(lightness, chroma, hue):
    number(lightness, 0, 1, "lightness")
    number(chroma, 0, 1.2, "chroma")

    def render(c):
        return srgb(from_oklab(from_oklch(lightness, c, hue)))

    requested = render(chroma)
    mapped = chroma
    if not in_gamut(requested):
        low, high = 0., chroma
        for _ in range(28):
            mid = (low + high) / 2
            if in_gamut(render(mid)):
                low = mid
            else:
                high = mid
        mapped = low
    return {"hex": hex_rgb(render(mapped)), "in_srgb_gamut": True,
            "gamut_mapping": {"method": "OKLCH chroma reduction (fixed L/h)",
                              "corrected": mapped != chroma, "requested_chroma": chroma,
                              "mapped_chroma": mapped}}
