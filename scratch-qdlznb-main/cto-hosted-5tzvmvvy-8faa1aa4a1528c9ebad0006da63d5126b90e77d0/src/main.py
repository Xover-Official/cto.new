import sys
import os
import json
import datetime
import tempfile
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                             QSplitter, QGroupBox, QFormLayout, QDoubleSpinBox, 
                             QLabel, QScrollArea, QSlider, QToolBar, QComboBox, 
                             QPushButton, QMessageBox, QFileDialog, QTextEdit, QLineEdit)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QByteArray, QObject
from PySide6.QtGui import QTextCursor

# Add the project root to sys.path to ensure imports work if run as a script
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.cad_service import CadService, AgentWorker

# --- Core Logic: Config Manager ---

class ConfigManager:
    def __init__(self, config_path="settings.json"):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self):
        default_config = {
            "api_keys": {"openai": "", "anthropic": "", "google": "", "nvidia": ""},
            "last_prompts": [],
            "window_geometry": None,
            "last_code": "",
            "last_params": {},
            "model_config": {"provider": "openai", "model_name": "gpt-4o"}
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    loaded = json.load(f)
                    # Merge api_keys
                    if "api_keys" in loaded:
                        default_config["api_keys"].update(loaded["api_keys"])
                        loaded["api_keys"] = default_config["api_keys"]
                    # Merge other fields
                    default_config.update(loaded)
                    return default_config
            except Exception as e:
                print(f"Error loading config: {e}")
        return default_config

    def save_config(self):
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self.save_config()

    def add_prompt(self, prompt):
        prompts = self.config.get("last_prompts", [])
        if prompt in prompts:
            prompts.remove(prompt)
        prompts.insert(0, prompt)
        self.config["last_prompts"] = prompts[:5]
        self.save_config()

# --- UI Components ---

class Viewer3D(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.plotter = QtInteractor(self)
        self.layout.addWidget(self.plotter.interactor)
        
        self.plotter.set_background("#1e1e1e")
        self.plotter.add_axes()
        self.plotter.show_grid(color="#444444")
        self.plotter.enable_trackball_style()
        self.plotter.show()

    def reset_view(self):
        self.plotter.view_isometric()
        self.plotter.reset_camera()

    def display_cad_result(self, result):
        try:
            with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tmp:
                tmp_path = tmp.name
            
            import cadquery as cq
            if hasattr(result, "val"):
                cq.exporters.export(result, tmp_path)
            else:
                cq.exporters.export(cq.Workplane(obj=result), tmp_path)
            
            mesh = pv.read(tmp_path)
            self.plotter.clear()
            self.plotter.add_mesh(mesh, color="lightblue", show_edges=True)
            self.plotter.reset_camera()
            
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception as e:
            print(f"Error displaying model: {e}")

    def clear(self):
        self.plotter.clear()
        self.plotter.reset_camera()

class ChatWidget(QWidget):
    send_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.history = QTextEdit()
        self.history.setReadOnly(True)
        self.layout.addWidget(self.history)

        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Describe your 3D model...")
        self.input_field.returnPressed.connect(self._on_send)
        self.input_field.installEventFilter(self)
        input_layout.addWidget(self.input_field)

        self.send_button = QPushButton("Generate")
        self.send_button.clicked.connect(self._on_send)
        input_layout.addWidget(self.send_button)
        self.layout.addLayout(input_layout)
        
        self.prompt_history = []
        self.history_index = -1

    def eventFilter(self, source, event):
        if source is self.input_field and event.type() == event.KeyPress:
            if event.key() == Qt.Key_Up:
                if self.prompt_history and self.history_index < len(self.prompt_history) - 1:
                    self.history_index += 1
                    self.input_field.setText(self.prompt_history[self.history_index])
                return True
            elif event.key() == Qt.Key_Down:
                if self.history_index > 0:
                    self.history_index -= 1
                    self.input_field.setText(self.prompt_history[self.history_index])
                elif self.history_index == 0:
                    self.history_index = -1
                    self.input_field.clear()
                return True
        return super().eventFilter(source, event)

    def _on_send(self):
        text = self.input_field.text().strip()
        if text:
            if not self.prompt_history or self.prompt_history[0] != text:
                self.prompt_history.insert(0, text)
            self.history_index = -1
            self.add_message("User", text)
            self.send_message.emit(text)
            self.input_field.clear()

    def add_message(self, sender, text):
        self.history.append(f"<b>{sender}:</b> {text}")
        self.history.verticalScrollBar().setValue(self.history.verticalScrollBar().maximum())

    def set_loading(self, loading):
        self.send_button.setEnabled(not loading)
        self.input_field.setEnabled(not loading)

class ConsoleWidget(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4; font-family: 'Consolas', monospace; font-size: 11px;")
        self.setPlaceholderText("Logs...")

    def log(self, stage, message, level="INFO"):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        colors = {"ERROR": "#f44336", "SUCCESS": "#4caf50", "WARNING": "#ff9800", "DEBUG": "#9e9e9e", "INFO": "#d4d4d4"}
        color = colors.get(level, "#d4d4d4")
        message = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
        html = f"<span style='color: #888888;'>[{timestamp}]</span> <b style='color: #569cd6;'>[{stage}]</b> <span style='color: {color};'>{message}</span>"
        self.append(html)
        self.moveCursor(QTextCursor.End)

    def log_gps_report(self, report):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        html = f"""
        <div style='border: 1px solid #f44336; margin: 5px; padding: 5px;'>
            <span style='color: #888888;'>[{timestamp}]</span> <b style='color: #f44336;'>[GPS ERROR]</b><br/>
            <b style='color: #ce9178;'>Line {report.get('line', '?')}:</b> <code>{report.get('code', 'Unknown')}</code><br/>
            <b style='color: #f44336;'>{report.get('error_type', 'Error')}:</b> {report.get('message', '')}<br/>
            <b style='color: #4caf50;'>Suggestion:</b> {report.get('suggestion', '')}
        </div>
        """
        self.append(html)
        self.moveCursor(QTextCursor.End)

# --- Main Window ---

class MainWindow(QMainWindow):
    param_update_requested = Signal(dict)
    export_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CadAgent Desktop")
        self.resize(1400, 900)

        self.config_manager = ConfigManager()
        self.cad_service = CadService()
        self.cad_thread = QThread()
        self.cad_service.moveToThread(self.cad_thread)
        self.cad_thread.start()

        self.setup_ui()
        self.setup_toolbar()
        self.connect_signals()
        
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.setInterval(150)
        self.update_timer.timeout.connect(self.process_param_update)
        self.pending_params = {}
        self.restore_session()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        self.splitter = QSplitter(Qt.Horizontal)
        
        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.chat_widget = ChatWidget()
        self.chat_widget.send_message.connect(self.start_generation)
        left_layout.addWidget(self.chat_widget, 3)

        self.stress_group = QGroupBox("Stress Test Suite")
        stress_layout = QHBoxLayout(self.stress_group)
        p1 = "A parametric involute spur gear with 22 teeth, 2mm module, 10mm thickness, 8mm bore."
        p2 = "A heavy-duty L-bracket, 80mm tall, 60mm wide, 6mm thick with a 3mm gusset."
        p3 = "A parametric electronics enclosure, 120x80x40mm, 2.5mm walls, with PCB bosses."
        
        for name, p in [("Gear", p1), ("Bracket", p2), ("Enclosure", p3)]:
            btn = QPushButton(name)
            btn.clicked.connect(lambda _, pr=p: self.start_generation(pr))
            stress_layout.addWidget(btn)
        left_layout.addWidget(self.stress_group)

        self.param_group = QGroupBox("Dynamic Parameters")
        self.param_layout = QFormLayout(self.param_group)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.param_group)
        left_layout.addWidget(scroll, 2)
        
        self.export_btn = QPushButton("Export Model (STL/STEP)")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.handle_export_request)
        left_layout.addWidget(self.export_btn)
        self.splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.v_splitter = QSplitter(Qt.Vertical)
        self.viewer = Viewer3D()
        self.console = ConsoleWidget()
        self.v_splitter.addWidget(self.viewer)
        self.v_splitter.addWidget(self.console)
        self.v_splitter.setStretchFactor(0, 4)
        right_layout.addWidget(self.v_splitter)
        self.splitter.addWidget(right)
        
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter)

    def setup_toolbar(self):
        toolbar = self.addToolBar("Main")
        toolbar.addWidget(QLabel(" Model: "))
        self.model_selector = QComboBox()
        self.model_selector.addItems(["GPT-4o (OpenAI)", "Claude 3.5 Sonnet (Anthropic)", "Gemini 1.5 Pro (Google)", "Llama 3.1 405B (NVIDIA)"])
        saved = self.config_manager.get("model_config", {})
        idx = {"openai": 0, "anthropic": 1, "google": 2, "nvidia": 3}.get(saved.get("provider"), 0)
        self.model_selector.setCurrentIndex(idx)
        self.model_selector.currentIndexChanged.connect(self.update_model_config)
        toolbar.addWidget(self.model_selector)
        
        reset_btn = QPushButton("Reset View")
        reset_btn.clicked.connect(self.viewer.reset_view)
        toolbar.addWidget(reset_btn)
        self.update_model_config()

    def update_model_config(self):
        txt = self.model_selector.currentText()
        if "OpenAI" in txt: provider, model = "openai", "gpt-4o"
        elif "Anthropic" in txt: provider, model = "anthropic", "claude-3-5-sonnet-20240620"
        elif "NVIDIA" in txt: provider, model = "nvidia", "meta/llama-3.1-405b-instruct"
        else: provider, model = "google", "gemini-1.5-pro"
        
        self.cad_service.set_model_config(provider, model)
        self.config_manager.set("model_config", {"provider": provider, "model_name": model})
        self.console.log("System", f"Model: {model}", "INFO")

    def connect_signals(self):
        self.cad_service.stageStarted.connect(self.handle_progress)
        self.cad_service.generationFinished.connect(self.handle_generation_finished)
        self.cad_service.executionFinished.connect(self.handle_execution_finished)
        self.cad_service.errorOccurred.connect(self.handle_error)
        self.cad_service.exportFinished.connect(self.handle_export_finished)
        self.param_update_requested.connect(self.cad_service.update_parameters)
        self.export_requested.connect(self.cad_service.export_model)

    def start_generation(self, user_input):
        self.chat_widget.set_loading(True)
        self.console.log("System", f"Starting: {user_input}", "INFO")
        self.config_manager.add_prompt(user_input)
        self.worker = AgentWorker(self.cad_service, user_input)
        self.worker_thread = QThread()
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker_thread.start()

    def handle_progress(self, stage, message, level):
        self.chat_widget.add_message(stage, message)
        self.console.log(stage, message, level)

    def handle_generation_finished(self, result):
        self.chat_widget.set_loading(False)
        if result and result.get("success"):
            self.viewer.display_cad_result(result["result"])
            self.update_parameters_ui(result["params"])
            self.export_btn.setEnabled(True)
            self.config_manager.set("last_code", result["code"])
            self.config_manager.set("last_params", result["params"])
        else:
            self.handle_error(result or {"error": "Failed"})

    def handle_execution_finished(self, result):
        self.viewer.display_cad_result(result["result"])
        self.config_manager.set("last_params", result["params"])

    def handle_error(self, err):
        self.chat_widget.set_loading(False)
        if err and "gps_report" in err and err["gps_report"]:
            self.console.log_gps_report(err["gps_report"])
        else:
            msg = err.get("error", "Unknown error") if err else "Unknown error"
            self.chat_widget.add_message("Error", msg)
            self.console.log("Error", msg, "ERROR")

    def handle_export_request(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export", "", "STL (*.stl);;STEP (*.step);;All (*)")
        if path: self.export_requested.emit(path)

    def handle_export_finished(self, path):
        QMessageBox.information(self, "Export Successful", f"Exported to {path}")

    def restore_session(self):
        prompts = self.config_manager.get("last_prompts", [])
        if prompts: self.chat_widget.prompt_history = prompts
        code = self.config_manager.get("last_code")
        params = self.config_manager.get("last_params")
        if code:
            self.cad_service.current_code = code
            self.cad_service.current_params = params
            self.update_parameters_ui(params)
            self.cad_service.update_parameters(params)

    def update_parameters_ui(self, params):
        while self.param_layout.count():
            item = self.param_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        if not params: return
        for name, data in params.items():
            default = data.get('default', 0) if isinstance(data, dict) else data
            min_v, max_v = (data.get('min', 0) if isinstance(data, dict) else 0), (data.get('max', 100) if isinstance(data, dict) else float(data)*2)
            container = QWidget()
            cl = QHBoxLayout(container)
            cl.setContentsMargins(0,0,0,0)
            spin = QDoubleSpinBox()
            spin.setRange(min_v, max_v)
            spin.setValue(float(default))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(int(min_v*100), int(max_v*100))
            slider.setValue(int(float(default)*100))
            
            def update_slider(v, s=slider):
                s.blockSignals(True)
                s.setValue(int(v*100))
                s.blockSignals(False)
            
            def update_spin(v, sp=spin):
                sp.blockSignals(True)
                sp.setValue(v/100.0)
                sp.blockSignals(False)

            spin.valueChanged.connect(update_slider)
            slider.valueChanged.connect(update_spin)
            spin.valueChanged.connect(lambda v, n=name: self.on_param_changed(n, v))
            cl.addWidget(spin); cl.addWidget(slider)
            self.param_layout.addRow(data.get('label', name) if isinstance(data, dict) else name, container)

    def on_param_changed(self, n, v):
        self.pending_params[n] = v
        self.update_timer.start()

    def process_param_update(self):
        if self.pending_params:
            self.param_update_requested.emit(self.pending_params)
            self.pending_params = {}

    def closeEvent(self, event):
        self.config_manager.set("window_geometry", self.saveGeometry().toHex().data().decode())
        self.cad_thread.quit(); self.cad_thread.wait()
        super().closeEvent(event)

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow()
    geom = win.config_manager.get("window_geometry")
    if geom: win.restoreGeometry(QByteArray.fromHex(geom.encode()))
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
