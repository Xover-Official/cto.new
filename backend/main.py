import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict
import json

from processor import VideoProcessor

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
PROCESSED_DIR = "processed"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

processor = VideoProcessor(UPLOAD_DIR, PROCESSED_DIR)

# Task storage (In-memory for simplicity, use Redis/DB for production)
tasks: Dict[str, Dict] = {}

class TransformationSettings(BaseModel):
    flip: bool = False
    zoom: bool = False
    color: bool = False
    noise: bool = False
    audio_shift: bool = False

@app.post("/api/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    settings: str = "{}"
):
    task_id = str(uuid.uuid4())
    input_path = os.path.join(UPLOAD_DIR, f"{task_id}_{file.filename}")
    
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        settings_dict = json.loads(settings)
    except:
        settings_dict = {}

    tasks[task_id] = {"status": "processing", "file_path": None}
    
    background_tasks.add_task(
        run_processing, task_id, input_path, settings_dict
    )
    
    return {"task_id": task_id}

def run_processing(task_id, input_path, settings):
    output_path = processor.process_video(task_id, input_path, settings)
    if output_path:
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["file_path"] = output_path
    else:
        tasks[task_id]["status"] = "failed"

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]

@app.get("/api/download/{task_id}")
async def download_video(task_id: str):
    if task_id not in tasks or tasks[task_id]["status"] != "completed":
        raise HTTPException(status_code=404, detail="File not ready or task failed")
    
    file_path = tasks[task_id]["file_path"]
    return FileResponse(file_path, media_type='video/mp4', filename=f"uniqueness_{task_id}.mp4")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
