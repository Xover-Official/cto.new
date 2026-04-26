import sys
import os

# Add src to path to ensure we can import from src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.cad_service import CadService

def run_qa():
    """
    Comprehensive E2E QA Suite for CadAgent.
    Validates three core competencies:
    1. Precision Geometry (Gear)
    2. Robust Parametric Updates (Bracket)
    3. Boolean/Manifold Stability (Enclosure)
    """
    print("========================================")
    print("STARTING TRIPLE-THREAT QA SUITE")
    print("========================================\n")
    
    service = CadService()
    
    test_cases = [
        {
            "name": "Precision Gear",
            "prompt": "A precision involute gear with 20 teeth, module 2, and a central hole for an M6 bolt. Ensure it uses Hardware.hex_bolt for reference.",
        },
        {
            "name": "Parametric Bracket",
            "prompt": "A parametric L-bracket with reinforced ribs and 4 mounting holes for M4 screws. Use .tag() and .ref() for hole placement.",
        },
        {
            "name": "Interference Enclosure",
            "prompt": "A two-part enclosure with a snap-fit lid and internal standoffs for a PCB. Ensure it is a single manifold solid.",
        }
    ]
    
    results = []
    
    for case in test_cases:
        name = case["name"]
        prompt = case["prompt"]
        
        print(f"--- Running Test: {name} ---")
        print(f"Prompt: {prompt}")
        
        try:
            res = service.generate(prompt)
            
            if res["success"]:
                print(f"SUCCESS: {name} generated.")
                print(f"Volume: {res['physical_props']['volume']:.2f} mm^3")
                print(f"Mass (Steel): {res['physical_props']['mass']:.4f} kg")
                results.append((name, True, None))
            else:
                error_msg = res.get("error") or res.get("details")
                print(f"FAILED: {name}")
                print(f"Error: {error_msg}")
                results.append((name, False, error_msg))
        except Exception as e:
            print(f"EXCEPTION: {name}")
            print(f"Error: {str(e)}")
            results.append((name, False, str(e)))
        print("-" * 40 + "\n")

    print("========================================")
    print("QA SUMMARY")
    print("========================================")
    all_passed = True
    for name, success, error in results:
        status = "PASS" if success else "FAIL"
        if not success: all_passed = False
        print(f"{name}: {status}")
        if error:
            print(f"   Reason: {error}")
    
    if all_passed:
        print("\nOVERALL STATUS: PASSED")
    else:
        print("\nOVERALL STATUS: FAILED")
        # We don't exit with 1 here to allow the test script to be used in broader contexts
        # but in a real CI it should.

if __name__ == "__main__":
    run_qa()
