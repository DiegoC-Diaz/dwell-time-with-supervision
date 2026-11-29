"""
Database loader utilities for loading polygons and zone data.
Delega las consultas al módulo unificado `database.zones`.
"""

import json
import os
import sys
from typing import List, Optional, Dict, Any
import numpy as np

API_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

from database.zones import GetZones, GetZoneById


def _extract_polygons_list(coordinates: Any) -> List[Any]:
    if isinstance(coordinates, str):
        coordinates = json.loads(coordinates)
    if isinstance(coordinates, dict):
        return coordinates.get("polygons", [])
    if isinstance(coordinates, list):
        return coordinates
    return []


def load_polygons(zone_id: int) -> List[np.ndarray]:
    """
    Carga los polígonos de una zona específica desde la base de datos.
    """
    zone_data = GetZoneById(zone_id)
    if not zone_data or not zone_data.get("is_active", True):
        raise ValueError(f"Zona con ID {zone_id} no encontrada o no está activa")

    polygons_data = _extract_polygons_list(zone_data.get("coordinates", []))
    if not polygons_data:
        raise ValueError(f"No hay polígonos definidos para la zona {zone_id}")

    polygons = [
        np.array(polygon_points, dtype=np.int32)
        for polygon_points in polygons_data
        if len(polygon_points) >= 3
    ]

    if not polygons:
        raise ValueError(f"No se pudieron cargar polígonos válidos para la zona {zone_id}")

    return polygons


def load_zone_info(zone_id: int) -> Optional[Dict[str, Any]]:
    """
    Carga información completa de una zona específica.
    """
    zone_data = GetZoneById(zone_id)
    if not zone_data or not zone_data.get("is_active", True):
        return None

    polygons_list = _extract_polygons_list(zone_data.get("coordinates", []))
    return {
        "id": zone_data["id"],
        "zone_name": zone_data["zone_name"],
        "zone_type": zone_data["zone_type"],
        "polygons": polygons_list,
        "description": zone_data["zone_name"],
        "total_polygons": len(polygons_list),
        "is_active": zone_data["is_active"],
        "created_at": zone_data.get("created_at"),
        "updated_at": zone_data.get("updated_at"),
    }


def list_available_zones() -> List[Dict[str, Any]]:
    """
    Lista todas las zonas activas disponibles en la base de datos.
    """
    zones_data = GetZones() or []
    zones = []
    for zone_data in zones_data:
        polygons_list = _extract_polygons_list(zone_data.get("coordinates", []))
        zones.append({
            "id": zone_data["id"],
            "zone_name": zone_data["zone_name"],
            "zone_type": zone_data["zone_type"],
            "total_polygons": len(polygons_list),
            "description": zone_data["zone_name"],
            "created_at": zone_data.get("created_at"),
        })
    return zones


def load_zones_config_from_db(zone_id: int) -> List[np.ndarray]:
    """
    Alias de compatibilidad para cargar polígonos desde la base de datos.
    """
    return load_polygons(zone_id)
