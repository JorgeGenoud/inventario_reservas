"""Tests unitarios para los endpoints de datos de inventario y visualización espacial."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.src.application.use_cases.inventory_data import router

app = FastAPI()
app.include_router(router, prefix="/api/v1")

client = TestClient(app)


def test_get_kpis_endpoint():
    """Verifica que el endpoint GET /api/v1/kpis retorne las métricas consolidadas."""
    response = client.get("/api/v1/kpis")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "total_pozos" in data
    assert "volumen_p50" in data
    assert "activos_pct" in data
    assert "cambios_pendientes" in data
    assert data["total_pozos"] > 0
    assert data["activos_pct"] >= 0


def test_get_kpis_with_filters():
    """Verifica que el endpoint de KPIs respete filtros de fluido y hub."""
    response = client.get("/api/v1/kpis?fluido=Gas")
    assert response.status_code == 200
    data = response.json()
    assert data["unidad_volumen"] == "Bcf"


def test_post_inventory_data_pagination():
    """Verifica paginación y ordenamiento en POST /api/v1/inventory/data."""
    payload = {
        "page": 1,
        "page_size": 10,
        "sort_by": "volumen",
        "sort_dir": "desc",
    }
    response = client.post("/api/v1/inventory/data", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert len(data["items"]) == 10
    # Verificar orden descendente
    assert data["items"][0]["volumen"] >= data["items"][1]["volumen"]


def test_post_inventory_data_filter_search():
    """Verifica búsqueda por texto."""
    payload = {
        "page": 1,
        "page_size": 25,
        "search": "POZ",
    }
    response = client.post("/api/v1/inventory/data", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert all("POZ" in item["pozu_db"].upper() for item in data["items"])


def test_post_map_wells():
    """Verifica que el mapa 2D retorne coordenadas vectoriales y bounds."""
    payload = {"fluido": "Petróleo"}
    response = client.post("/api/v1/map/wells", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "bounds" in data
    assert len(data["wells"]) > 0
    first_well = data["wells"][0]
    assert len(first_well["boca"]) == 2
    assert len(first_well["lp"]) == 2
    assert len(first_well["ep"]) == 2


def test_post_gunbarrel():
    """Verifica que el corte Gun Barrel devuelva las bandas oficiales y pozos clasificados."""
    payload = {}
    response = client.post("/api/v1/gunbarrel", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "bands" in data
    assert data["bands"] == ["BerrS", "COC", "COC_2", "OS1"]
    assert len(data["wells"]) > 0
    assert "band_index" in data["wells"][0]
    assert "coord_x" in data["wells"][0]


def test_post_eur_data_scenarios():
    """Verifica cálculo de radios y valores EUR para escenarios P50 y P90."""
    # P50
    resp_p50 = client.post("/api/v1/eur/data", json={"escenario": "P50"})
    assert resp_p50.status_code == 200
    data_p50 = resp_p50.json()
    assert data_p50["escenario"] == "P50"
    assert len(data_p50["wells"]) > 0

    # P90
    resp_p90 = client.post("/api/v1/eur/data", json={"escenario": "P90"})
    assert resp_p90.status_code == 200
    data_p90 = resp_p90.json()
    assert data_p90["escenario"] == "P90"

    # Comparar EUR de P90 vs P50 para el mismo pozo
    eur_p50 = data_p50["wells"][0]["eur_value"]
    eur_p90 = data_p90["wells"][0]["eur_value"]
    assert eur_p90 < eur_p50
