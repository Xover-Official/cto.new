import pytest
import cadquery as cq
from src.cad_service import CadService

def test_cad_service_execute_success():
    service = CadService()
    code = "import cadquery as cq\nresult = cq.Workplane('XY').box(10, 10, 10)"
    res = service.execute_internal(code)
    assert res["success"] is True
    assert isinstance(res["result"], cq.Workplane)
    assert res["is_valid"] is True

def test_cad_service_execute_with_params():
    service = CadService()
    code = """
import cadquery as cq
if 'params' not in locals():
    params = {'width': 5}
result = cq.Workplane('XY').box(params['width'], 10, 10)
"""
    res = service.execute_internal(code, params={'width': 20})
    assert res["success"] is True

def test_cad_service_gps_report_attribute_error():
    service = CadService()
    code = """
import cadquery as cq
result = cq.Workplane('XY').box(10, 10, 10).non_existent_method()
"""
    res = service.execute_internal(code)
    assert res["success"] is False
    assert "gps_report" in res
    assert res["gps_report"]["error_type"] == "AttributeError"
    assert "Workplane" in res["gps_report"]["suggestion"]

def test_extract_parameters():
    service = CadService()
    code = "params = {'width': 10, 'height': {'default': 20, 'min': 5, 'max': 50}}"
    params = service.extract_parameters(code)
    assert params == {'width': 10, 'height': {'default': 20, 'min': 5, 'max': 50}}
