"""Stream URL classification: one case-insensitive rule for every source-type decision."""
from app.core.constants import HTTP_URL_SCHEMES, NETWORK_URL_SCHEMES, RTSP_URL_SCHEMES, UDP_URL_SCHEMES


def _has_scheme(source, schemes) -> bool:
    return isinstance(source, str) and source.lower().startswith(schemes)


def is_rtsp_url(source) -> bool:
    return _has_scheme(source, RTSP_URL_SCHEMES)


def is_http_url(source) -> bool:
    return _has_scheme(source, HTTP_URL_SCHEMES)


def is_udp_url(source) -> bool:
    return _has_scheme(source, UDP_URL_SCHEMES)


def is_network_url(source) -> bool:
    return _has_scheme(source, NETWORK_URL_SCHEMES)
