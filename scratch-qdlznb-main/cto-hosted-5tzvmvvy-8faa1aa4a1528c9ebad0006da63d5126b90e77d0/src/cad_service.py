import cadquery as cq
# Topological Tracking Enhancement
cq.Workplane.ref = cq.Workplane.workplaneFromTagged
import traceback
import io
import ast
import os
import datetime
import json
import sqlite3
import multiprocessing
import tempfile
import pickle
from contextlib import redirect_stdout
from PySide6.QtCore import QObject, Signal, QThread
from openai import OpenAI
from anthropic import Anthropic
import google.generativeai as genai

# --- Robustness Utilities ---

class HardwareAPI:
    """ISO/DIN Compliant Hardware Factory"""
    @staticmethod
    def hex_bolt(size="M6", length=20):
        # Simplified ISO 4017 Dims
        dims = {
            "M3": {"d": 3.0, "s": 5.5, "k": 2.0},
            "M4": {"d": 4.0, "s": 7.0, "k": 2.8},
            "M5": {"d": 5.0, "s": 8.0, "k": 3.5},
            "M6": {"d": 6.0, "s": 10.0, "k": 4.0},
            "M8": {"d": 8.0, "s": 13.0, "k": 5.3},
            "M10": {"d": 10.0, "s": 16.0, "k": 6.4},
        }
        spec = dims.get(size, dims["M6"])
        bolt = cq.Workplane("XY").polygon(6, spec["s"]).extrude(spec["k"])
        bolt = bolt.faces("<Z").circle(spec["d"]/2).extrude(-length)
        return bolt

    @staticmethod
    def socket_head_cap_screw(size="M6", length=20):
        # Simplified DIN 912 Dims
        dims = {
            "M3": {"d": 3.0, "dk": 5.5, "k": 3.0, "s": 2.5},
            "M4": {"d": 4.0, "dk": 7.0, "k": 4.0, "s": 3.0},
            "M5": {"d": 5.0, "dk": 8.5, "k": 5.0, "s": 4.0},
            "M6": {"d": 6.0, "dk": 10.0, "k": 6.0, "s": 5.0},
            "M8": {"d": 8.0, "dk": 13.0, "k": 8.0, "s": 6.0},
            "M10": {"d": 10.0, "dk": 16.0, "k": 10.0, "s": 8.0},
        }
        spec = dims.get(size, dims["M6"])
        head = cq.Workplane("XY").circle(spec["dk"]/2).extrude(spec["k"])
        socket = head.faces(">Z").workplane().polygon(6, spec["s"]).extrude(-spec["k"]*0.6, combine='cut')
        screw = socket.faces("<Z").circle(spec["d"]/2).extrude(-length)
        return screw

    @staticmethod
    def hex_nut(size="M6"):
        # Simplified ISO 4032 Dims
        dims = {
            "M3": {"d": 3.0, "s": 5.5, "m": 2.4},
            "M4": {"d": 4.0, "s": 7.0, "m": 3.2},
            "M5": {"d": 5.0, "s": 8.0, "m": 4.7},
            "M6": {"d": 6.0, "s": 10.0, "m": 5.2},
            "M8": {"d": 8.0, "s": 13.0, "m": 6.8},
            "M10": {"d": 10.0, "s": 16.0, "m": 8.4},
        }
        spec = dims.get(size, dims["M6"])
        nut = cq.Workplane("XY").polygon(6, spec["s"]).extrude(spec["m"])
        nut = nut.faces(">Z").workplane().circle(spec["d"]/2).extrude(-spec["m"], combine='cut')
        return nut

class PhysicalProperties:
    @staticmethod
    def calculate(obj, material_density=0.00785):
        try:
            if hasattr(obj, "val"):
                shape = obj.val()
            else:
                shape = obj
            
            volume = shape.Volume()
            com = shape.Center()
            bbox = shape.BoundingBox()
            
            return {
                "volume": volume,
                "mass": volume * material_density,
                "com": (com.x, com.y, com.z),
                "bbox": {
                    "xmin": bbox.xmin, "xmax": bbox.xmax,
                    "ymin": bbox.ymin, "ymax": bbox.ymax,
                    "zmin": bbox.zmin, "zmax": bbox.zmax
                }
            }
        except Exception as e:
            return {"error": str(e)}

class VectorCache:
    def __init__(self, db_path="cad_cache.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt_text TEXT UNIQUE,
                    embedding BLOB,
                    code TEXT,
                    params_json TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def get(self, prompt, embedding=None):
        try:
            if embedding:
                return self.find_nearest(embedding)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT code, params_json FROM cache WHERE prompt_text = ?", (prompt,))
                row = cursor.fetchone()
                if row:
                    return {"code": row[0], "params": json.loads(row[1])}
        except Exception:
            pass
        return None

    def set(self, prompt, code, params, embedding=None):
        try:
            embedding_blob = sqlite3.Binary(pickle.dumps(embedding)) if embedding else None
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO cache (prompt_text, code, params_json, embedding) VALUES (?, ?, ?, ?)",
                    (prompt, code, json.dumps(params), embedding_blob)
                )
        except Exception:
            pass

    def find_nearest(self, query_embedding, threshold=0.95):
        import numpy as np
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT code, params_json, embedding FROM cache WHERE embedding IS NOT NULL")
                best_match = None
                max_sim = -1
                for code, params_json, emb_blob in cursor:
                    emb = pickle.loads(emb_blob)
                    sim = self._cosine_similarity(query_embedding, emb)
                    if sim > max_sim:
                        max_sim = sim
                        best_match = {"code": code, "params": json.loads(params_json)}
                
                if max_sim >= threshold:
                    return best_match
        except Exception:
            pass
        return None

    def _cosine_similarity(self, v1, v2):
        import numpy as np
        v1 = np.array(v1)
        v2 = np.array(v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0: return 0
        return np.dot(v1, v2) / (norm1 * norm2)

def _execution_worker(script_code, params, result_queue):
    """Isolated worker for CAD execution"""
    import cadquery as cq
    import io
    import sys
    import os
    import tempfile
    import traceback
    from contextlib import redirect_stdout
    
    local_vars = {"cq": cq, "Hardware": HardwareAPI}
    if params:
        if isinstance(params, dict) and any(isinstance(v, dict) for v in params.values()):
            flat_params = {k: (v['default'] if isinstance(v, dict) else v) for k, v in params.items()}
            local_vars["params"] = flat_params
        else:
            local_vars["params"] = params
            
    stdout_capture = io.StringIO()
    try:
        with redirect_stdout(stdout_capture):
            exec(script_code, {"cq": cq, "Hardware": HardwareAPI}, local_vars)
        
        result = local_vars.get("result")
        if result is None:
            result_queue.put({"success": False, "error": "No 'result' variable defined."})
            return

        # Use a temporary file to pass the result back since OCP objects aren't picklable
        with tempfile.NamedTemporaryFile(suffix=".step", delete=False) as tmp:
            tmp_path = tmp.name
        
        if hasattr(result, "val"):
            cq.exporters.export(result, tmp_path)
        else:
            cq.exporters.export(cq.Workplane(obj=result), tmp_path)
        
        with open(tmp_path, "rb") as f:
            step_data = f.read()
        os.remove(tmp_path)
        
        result_queue.put({
            "success": True,
            "step_data": step_data,
            "stdout": stdout_capture.getvalue()
        })
    except Exception as e:
        result_queue.put({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc(),
            "stdout": stdout_capture.getvalue()
        })

# --- Agent Base Classes ---

class BaseAgent:
    def __init__(self, role, instructions, provider=None, model_name=None):
        self.role = role
        self.instructions = instructions
        self.provider = provider or self._detect_provider()
        self.model_name = model_name or self._get_default_model(self.provider)
        self.client = self._setup_client()

    def _detect_provider(self):
        api_keys = {}
        if os.path.exists("settings.json"):
            try:
                with open("settings.json", "r") as f:
                    api_keys = json.load(f).get("api_keys", {})
            except Exception:
                pass

        if os.getenv("NVIDIA_API_KEY") or api_keys.get("nvidia"):
            return "nvidia"
        elif os.getenv("OPENAI_API_KEY") or api_keys.get("openai"):
            return "openai"
        elif os.getenv("ANTHROPIC_API_KEY") or api_keys.get("anthropic"):
            return "anthropic"
        elif os.getenv("GOOGLE_API_KEY") or api_keys.get("google"):
            return "google"
        return "openai" # Default to openai

    def _get_default_model(self, provider):
        if provider == "nvidia":
            return "meta/llama-3.1-405b-instruct"
        elif provider == "openai":
            return "gpt-4o"
        elif provider == "anthropic":
            return "claude-3-5-sonnet-20240620"
        elif provider == "google":
            return "gemini-1.5-pro"
        return "gpt-4o"

    def _setup_client(self):
        try:
            api_keys = {}
            if os.path.exists("settings.json"):
                with open("settings.json", "r") as f:
                    api_keys = json.load(f).get("api_keys", {})
            
            if self.provider == "nvidia":
                key = os.getenv("NVIDIA_API_KEY") or api_keys.get("nvidia")
                if key: return OpenAI(api_key=key, base_url="https://integrate.api.nvidia.com/v1")
            elif self.provider == "openai":
                key = os.getenv("OPENAI_API_KEY") or api_keys.get("openai")
                if key: return OpenAI(api_key=key)
            elif self.provider == "anthropic":
                key = os.getenv("ANTHROPIC_API_KEY") or api_keys.get("anthropic")
                if key: return Anthropic(api_key=key)
            elif self.provider == "google":
                key = os.getenv("GOOGLE_API_KEY") or api_keys.get("google")
                if key:
                    genai.configure(api_key=key)
                    return genai.GenerativeModel(self.model_name)
        except Exception:
            pass
        return None

    def query(self, prompt, model=None):
        model = model or self.model_name
        if not self.client:
            return "Error: No API key or client configured for provider."
        
        try:
            if self.provider == "openai" or self.provider == "nvidia":
                params = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": self.instructions},
                        {"role": "user", "content": prompt}
                    ]
                }
                if self.provider == "nvidia":
                    # NVIDIA-specific routing/parameters
                    params["temperature"] = 0.2
                    params["max_tokens"] = 4096

                response = self.client.chat.completions.create(**params)
                return response.choices[0].message.content
            elif self.provider == "anthropic":
                response = self.client.messages.create(
                    model=model,
                    max_tokens=4096,
                    system=self.instructions,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.content[0].text
            elif self.provider == "google":
                response = self.client.generate_content(
                    f"System Instructions:\n{self.instructions}\n\nUser Prompt:\n{prompt}"
                )
                return response.text
        except Exception as e:
            return f"Error during query: {str(e)}"
        return "Unsupported client."

class PlannerAgent(BaseAgent):
    def __init__(self, provider=None, model_name=None):
        instructions = (
            "You are a CAD Architect. Your goal is to analyze a natural language description "
            "of a 3D model and create a geometric execution plan. "
            "Output your plan in JSON format with a 'description', 'components', and 'parameters' fields. "
            "The 'parameters' should define the names and metadata for the model's dimensions. "
            "Each parameter should be a dict with 'default', 'min', 'max', 'step', and 'label' keys. "
            "Example: 'parameters': {'width': {'default': 10, 'min': 1, 'max': 100, 'step': 0.1, 'label': 'Total Width'}}"
        )
        super().__init__("Architect", instructions, provider, model_name)

    def plan(self, user_input):
        prompt = f"Create a CAD plan for: {user_input}"
        response = self.query(prompt)
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            return json.loads(response[start:end])
        except Exception:
            return {"error": "Failed to parse architect plan", "raw": response}

class CoderAgent(BaseAgent):
    def __init__(self, provider=None, model_name=None):
        instructions = (
            "You are a CAD Engineer. Your goal is to translate a geometric execution plan into CadQuery Python code. "
            "ROBUSTNESS RULES:\n"
            "1. TOPOLOGICAL TRACKING: Always use `.tag('name')` when creating critical faces/edges. "
            "MANDATORY: You must prefer selecting by tag using `.ref('name')` or `.workplaneFromTagged('name')` over volatile selectors like `.faces('>Z')` or `.edges('|Y')`. "
            "This ensures the model remains stable when parameters change and avoids the 'topological naming problem'.\n"
            "2. HARDWARE API: Use the `Hardware` global for standard parts. "
            "Available: `Hardware.hex_bolt(size, length)`, `Hardware.socket_head_cap_screw(size, length)`, `Hardware.hex_nut(size)`.\n"
            "3. PARAMETRIC PATTERN: Use a 'params' dictionary for all dimensions. "
            "Define it using: if 'params' not in locals(): params = { ... }\n"
            "4. OUTPUT: Assign the final object to 'result'. Use 'import cadquery as cq'.\n"
            "Example:\n"
            "import cadquery as cq\n"
            "if 'params' not in locals(): params = {'width': {'default': 20, 'min': 10, 'max': 50, 'step': 1, 'label': 'Width'}}\n"
            "result = cq.Workplane('XY').box(params['width'], 20, 10).faces('>Z').tag('top_face')\n"
            "result = result.workplaneFromTagged('top_face').hole(5)"
        )
        super().__init__("Engineer", instructions, provider, model_name)

    def generate_code(self, plan_json):
        prompt = f"Write CadQuery code for this plan: {plan_json}"
        response = self.query(prompt)
        if "```python" in response:
            code = response.split("```python")[1].split("```")[0].strip()
        elif "```" in response:
            code = response.split("```")[1].split("```")[0].strip()
        else:
            code = response.strip()
        return code

class ValidatorAgent(BaseAgent):
    def __init__(self, provider=None, model_name=None):
        instructions = (
            "You are a CAD Inspector. You perform static analysis on CadQuery code. "
            "Check for: \n"
            "1. Proper use of the 'params' dictionary.\n"
            "2. Assignment to the 'result' variable.\n"
            "3. Basic geometric common sense (no zero/negative dimensions).\n"
            "Output 'PASS' if everything is fine, otherwise provide feedback on what to fix."
        )
        super().__init__("Inspector", instructions, provider, model_name)

    def validate(self, code):
        try:
            ast.parse(code)
        except SyntaxError as e:
            return f"Syntax error: {e}"

        prompt = f"Inspect this CadQuery code:\n\n{code}"
        return self.query(prompt)

class RefinerAgent(BaseAgent):
    def __init__(self, provider=None, model_name=None):
        instructions = (
            "You are a CAD Technician. Your goal is to fix CadQuery code that failed to execute "
            "or resulted in invalid geometry. You will receive the code and the error message/traceback."
        )
        super().__init__("Technician", instructions, provider, model_name)

    def refine(self, code, error_msg):
        prompt = (
            f"The following CadQuery code failed with an error:\n\n"
            f"CODE:\n{code}\n\n"
            f"ERROR:\n{error_msg}\n\n"
            "Please fix the code and provide the full updated version."
        )
        response = self.query(prompt)
        if "```python" in response:
            code = response.split("```python")[1].split("```")[0].strip()
        elif "```" in response:
            code = response.split("```")[1].split("```")[0].strip()
        else:
            code = response.strip()
        return code

# --- Main Cad Service ---

class CadService(QObject):
    stageStarted = Signal(str, str, str) # role, message, level
    generationFinished = Signal(dict)
    executionFinished = Signal(dict)
    errorOccurred = Signal(dict)
    exportFinished = Signal(str)

    def __init__(self):
        super().__init__()
        self.planner = PlannerAgent()
        self.coder = CoderAgent()
        self.validator = ValidatorAgent()
        self.refiner = RefinerAgent()
        self.cache = VectorCache()
        
        self.current_code = ""
        self.current_params = {}
        self.last_result = None
        self.last_physical_props = None

    def set_model_config(self, provider, model_name):
        self.planner = PlannerAgent(provider, model_name)
        self.coder = CoderAgent(provider, model_name)
        self.validator = ValidatorAgent(provider, model_name)
        self.refiner = RefinerAgent(provider, model_name)

    def _log(self, stage, message, level="INFO"):
        self.stageStarted.emit(stage, message, level)

    def generate(self, user_input):
        try:
            # Check Cache
            cached = self.cache.get(user_input)
            if cached:
                self._log("System", "Found cached solution. Executing...")
                code = cached["code"]
                plan = {"parameters": cached["params"]}
            else:
                # Stage 1: Plan
                self._log("Architect", "Planning geometric structure...")
                plan = self.planner.plan(user_input)
                if "error" in plan:
                    err = {"success": False, "error": plan["error"], "raw": plan.get("raw")}
                    self.errorOccurred.emit(err)
                    return err

                # Stage 2: Code
                self._log("Engineer", "Generating CadQuery code...")
                code = self.coder.generate_code(plan)

                # Stage 3: Validate
                self._log("Inspector", "Validating code syntax...")
                validation_result = self.validator.validate(code)
                
                if "PASS" not in validation_result.upper():
                    self._log("Technician", "Fixing initial validation issues...", "WARNING")
                    code = self.refiner.refine(code, validation_result)

            # Stage 4: Execute & Refine (Self-healing loop)
            max_retries = 3
            retry_count = 0
            execution_result = {"success": False}
            
            while retry_count <= max_retries:
                if retry_count > 0:
                    self._log("Technician", f"Self-healing attempt {retry_count}/{max_retries}...", "WARNING")
                else:
                    self._log("Technician", "Executing and checking manifold...")

                execution_result = self.execute_internal(code, params=plan.get("parameters"))
                
                if execution_result["success"] and execution_result.get("is_valid", True):
                    break
                
                retry_count += 1
                if retry_count > max_retries:
                    break

                error_msg = execution_result.get("error")
                gps_report = execution_result.get("gps_report")
                validation_error = execution_result.get("validation_error")
                
                fix_prompt = "The following CadQuery code failed or produced non-manifold geometry.\n"
                if not execution_result["success"]:
                    fix_prompt += f"Execution Error: {error_msg}\n"
                    if gps_report:
                        fix_prompt += f"Failing Line {gps_report['line']}: {gps_report['code']}\n"
                else:
                    fix_prompt += f"Manifold Error: {validation_error}\n"
                
                fix_prompt += "\nPlease fix the code. IMPORTANT: Ensure all parts overlap by at least 0.1mm (e.g., use 0.1mm offsets) to ensure a single manifold solid. Check boolean operations."
                
                code = self.refiner.refine(code, fix_prompt)

            if execution_result["success"] and execution_result.get("is_valid", True):
                self.current_code = code
                extracted_params = self.extract_parameters(code)
                
                final_params = {}
                plan_params = plan.get("parameters", {})
                for k, v in extracted_params.items():
                    if k in plan_params and isinstance(plan_params[k], dict):
                        final_params[k] = plan_params[k]
                        if isinstance(v, (int, float)):
                            final_params[k]['default'] = v
                    else:
                        final_params[k] = v

                self.current_params = final_params
                self.last_result = execution_result["result"]
                self.last_physical_props = execution_result.get("physical_props")
                
                # Update Cache
                if not cached:
                    self.cache.set(user_input, code, final_params)

                res = {
                    "success": True,
                    "code": code,
                    "result": self.last_result,
                    "params": final_params,
                    "plan": plan,
                    "physical_props": self.last_physical_props
                }
                self.generationFinished.emit(res)
                self._log("System", "Model generated successfully!", "SUCCESS")
                return res
            else:
                err = {
                    "success": False,
                    "error": "Failed to generate valid model after retries.",
                    "details": execution_result.get("error") or execution_result.get("validation_error"),
                    "gps_report": execution_result.get("gps_report")
                }
                self.errorOccurred.emit(err)
                return err
        except Exception as e:
            self._log("Error", str(e), "ERROR")
            self.errorOccurred.emit({"error": str(e)})

    def execute_internal(self, script_code, params=None, timeout=30):
        result_queue = multiprocessing.Queue()
        p = multiprocessing.Process(
            target=_execution_worker, 
            args=(script_code, params, result_queue)
        )
        
        try:
            p.start()
            p.join(timeout)
            
            if p.is_alive():
                p.terminate()
                p.join()
                return {"success": False, "error": f"Execution timed out after {timeout}s"}
            
            if result_queue.empty():
                return {"success": False, "error": "No result returned from worker process"}
                
            worker_res = result_queue.get()
            if not worker_res["success"]:
                error_msg = worker_res.get("error", "Unknown error")
                tb_str = worker_res.get("traceback", "")
                gps_report = self._generate_gps_report_from_str(tb_str, script_code, error_msg)
                worker_res["gps_report"] = gps_report
                return worker_res
            
            step_data = worker_res["step_data"]
            stdout = worker_res["stdout"]
            
            # Rebuild shape from STEP data
            with tempfile.NamedTemporaryFile(suffix=".step", delete=False) as tmp:
                tmp.write(step_data)
                tmp_path = tmp.name
            
            result_shape = cq.importers.importStep(tmp_path)
            os.remove(tmp_path)
            
            # Validation and Physical Properties
            is_valid, validation_error = self._validate_geometry(result_shape)
            physical_props = PhysicalProperties.calculate(result_shape)
            
            return {
                "success": True,
                "result": result_shape,
                "is_valid": is_valid,
                "validation_error": validation_error,
                "physical_props": physical_props,
                "stdout": stdout
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "traceback": traceback.format_exc()
            }

    def update_parameters(self, new_params):
        for k, v in new_params.items():
            if k in self.current_params and isinstance(self.current_params[k], dict):
                self.current_params[k]['default'] = v
            else:
                self.current_params[k] = v
        
        exec_res = self.execute_internal(self.current_code, params=self.current_params)
        if exec_res["success"] and exec_res.get("is_valid", True):
            self.last_result = exec_res["result"]
            self.executionFinished.emit({
                "code": self.current_code,
                "params": self.current_params,
                "result": self.last_result
            })
        else:
            err_msg = exec_res.get("error") or exec_res.get("validation_error")
            self.errorOccurred.emit({"error": err_msg, "gps_report": exec_res.get("gps_report")})

    def _validate_geometry(self, result):
        try:
            if hasattr(result, "val"):
                if not result.val().isValid():
                    return False, "CadQuery reported invalid geometry."
            elif hasattr(result, "isValid"):
                if not result.isValid():
                    return False, "CadQuery reported invalid geometry."
            
            import trimesh
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tmp:
                tmp_path = tmp.name
            
            try:
                if hasattr(result, "val"):
                    cq.exporters.export(result, tmp_path)
                else:
                    cq.exporters.export(cq.Workplane(obj=result), tmp_path)
                
                mesh = trimesh.load(tmp_path)
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                
                if not mesh.is_watertight:
                    return False, "Geometry is not manifold (not watertight)."
            except Exception as e:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                return False, f"Mesh validation error: {str(e)}"
            
            return True, None
        except Exception as e:
            return False, f"Validation system error: {str(e)}"

    def _generate_gps_report_from_str(self, tb_str, script_code, error_msg):
        # Parse traceback string to find line number in <string>
        script_line = -1
        try:
            for line in tb_str.splitlines():
                if 'File "<string>", line' in line:
                    script_line = int(line.split('line ')[1].split(',')[0])
                    break
        except Exception:
            pass

        code_lines = script_code.splitlines()
        failing_line = code_lines[script_line - 1] if 0 < script_line <= len(code_lines) else "Unknown"
        
        return {
            "line": script_line,
            "code": failing_line,
            "error_type": error_msg.split(":")[0] if ":" in error_msg else "Error",
            "message": error_msg,
            "suggestion": "Check syntax and logic. For boolean errors, ensure 0.1mm overlaps."
        }

    def _generate_gps_report(self, exception, script_code):
        tb = traceback.extract_tb(exception.__traceback__)
        script_line = -1
        for frame in tb:
            if frame.filename == "<string>":
                script_line = frame.lineno
                break
        
        code_lines = script_code.splitlines()
        failing_line = code_lines[script_line - 1] if 0 < script_line <= len(code_lines) else "Unknown"
        
        return {
            "line": script_line,
            "code": failing_line,
            "error_type": type(exception).__name__,
            "message": str(exception),
            "suggestion": "Check syntax and logic. For boolean errors, ensure 0.1mm overlaps."
        }

    def extract_parameters(self, code):
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == 'params':
                            if isinstance(node.value, ast.Dict):
                                return self._parse_ast_dict(node.value)
        except Exception:
            pass
        return {}

    def _parse_ast_dict(self, node):
        params = {}
        for key, value in zip(node.keys, node.values):
            k = None
            if hasattr(key, 'value'): k = key.value
            elif hasattr(key, 's'): k = key.s
            
            if k is not None:
                if isinstance(value, (ast.Num, ast.Constant, ast.Str)):
                    if hasattr(value, 'value'): params[k] = value.value
                    elif hasattr(value, 'n'): params[k] = value.n
                    elif hasattr(value, 's'): params[k] = value.s
                elif isinstance(value, ast.Dict):
                    params[k] = self._parse_ast_dict(value)
        return params

    def export_model(self, filepath):
        if not self.last_result:
            return
        try:
            if hasattr(self.last_result, "val"):
                cq.exporters.export(self.last_result, filepath)
            else:
                cq.exporters.export(cq.Workplane(obj=self.last_result), filepath)
            self.exportFinished.emit(filepath)
            return filepath
        except Exception as e:
            self.errorOccurred.emit({"error": f"Export failed: {str(e)}"})
            return None

class AgentWorker(QObject):
    finished = Signal(dict)
    error = Signal(dict)
    
    def __init__(self, cad_service, user_input):
        super().__init__()
        self.cad_service = cad_service
        self.user_input = user_input
        
    def run(self):
        result = self.cad_service.generate(self.user_input)
        self.finished.emit(result)
