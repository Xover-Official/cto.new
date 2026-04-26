import pytest
from unittest.mock import MagicMock, patch
from src.cad_service import CadService

class MockResponse:
    def __init__(self, content):
        self.content = content

@pytest.fixture
def cad_service():
    service = CadService()
    # Mock agents to avoid actual LLM calls
    service.planner.plan = MagicMock(return_value={
        "success": True, 
        "parameters": {"width": 10}, 
        "description": "test plan"
    })
    service.coder.generate_code = MagicMock(return_value="import cadquery as cq\nresult = cq.Workplane().box(params['width'], 10, 10)")
    service.validator.validate = MagicMock(return_value="PASS")
    return service

def test_pipeline_flow(cad_service):
    """Test the basic pipeline flow with mocked agents."""
    result = cad_service.generate("a simple box")
    assert result["success"] is True
    assert "result" in result
    assert result["params"]["width"] == 10

def test_parametric_updates(cad_service):
    """Test that updating parameters correctly triggers re-execution."""
    cad_service.generate("a simple box")
    
    # Mock executionFinished signal
    mock_slot = MagicMock()
    cad_service.executionFinished.connect(mock_slot)
    
    cad_service.update_parameters({"width": 20})
    
    assert mock_slot.called
    assert cad_service.current_params["width"] == 20

def test_error_handling_retry(cad_service):
    """Test that the system retries on execution error."""
    cad_service.planner.plan.return_value = {"success": True, "parameters": {}}
    
    # First call fails, second succeeds
    with patch.object(CadService, 'execute_internal') as mock_exec:
        mock_exec.side_effect = [
            {"success": False, "error": "Runtime Error", "gps_report": {"line": 1, "code": "xxx", "suggestion": "fix it"}},
            {"success": True, "result": MagicMock(), "stdout": ""}
        ]
        
        cad_service.refiner.refine = MagicMock(return_value="import cadquery as cq\nresult = cq.Workplane().box(1,1,1)")
        
        result = cad_service.generate("invalid then valid")
        assert result["success"] is True
        assert mock_exec.call_count == 2
        assert cad_service.refiner.refine.called

def test_impossible_request(cad_service):
    """Test handling of 'impossible' requests where all retries fail."""
    cad_service.planner.plan.return_value = {"success": True, "parameters": {}}
    
    with patch.object(CadService, 'execute_internal') as mock_exec:
        mock_exec.return_value = {"success": False, "error": "Persistent Error"}
        cad_service.refiner.refine = MagicMock(return_value="still broken")
        
        result = cad_service.generate("impossible")
        assert result["success"] is False
        assert "Failed to generate valid model" in result["error"]

@patch('src.cad_service.cq.exporters.export')
def test_export_stl(mock_export, cad_service):
    """Test STL export functionality."""
    cad_service.last_result = MagicMock()
    filepath = cad_service.export_stl(prefix="test_model")
    assert filepath is not None
    assert "test_model" in filepath
    assert filepath.endswith(".stl")
    assert mock_export.called

def test_rapid_fire_updates(cad_service):
    """Simulate rapid-fire parameter updates."""
    cad_service.generate("a simple box")
    
    for i in range(10):
        cad_service.update_parameters({"width": i})
    
    assert cad_service.current_params["width"] == 9
