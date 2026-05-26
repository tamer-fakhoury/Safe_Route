import pytest
from app.domains.geofence import is_within_geofence, haversine_distance

GEOFENCE_RADIUS = 500


def test_haversine_same_point():
    dist = haversine_distance(24.7136, 46.6753, 24.7136, 46.6753)
    assert dist == 0.0


def test_haversine_known_distance():
    # Riyadh city center to ~500m north
    dist = haversine_distance(24.7136, 46.6753, 24.7180, 46.6753)
    assert 400 < dist < 600  # roughly 490m


def test_is_within_500m():
    within, dist = is_within_geofence(24.7136, 46.6753, 24.7170, 46.6753)
    assert within is True
    assert dist < 500


def test_is_outside_500m():
    within, dist = is_within_geofence(24.7136, 46.6753, 24.7500, 46.6753)
    assert within is False
    assert dist > 500
