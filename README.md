# Video Uniqueness Engine

A web-based tool to transform existing videos to avoid duplicate content detection by modifying visual and audio signatures using FFmpeg and a React/FastAPI stack.

## Features
- **Visual Transformations**: Horizontal flipping, subtle scaling/cropping, color jittering, and noise injection.
- **Audio Transformations**: Subtle tempo/pitch adjustment.
- **Metadata**: Complete stripping of video metadata.
- **Modern UI**: Intuitive drag-and-drop interface built with React and Tailwind CSS.

## Architecture
- **Backend**: FastAPI (Python) interfacing with FFmpeg.
- **Frontend**: React (Vite) with Tailwind CSS.
- **Containerization**: Docker & Docker Compose.

## Getting Started

### Using Docker (Recommended)
1. Ensure you have Docker and Docker Compose installed.
2. Run the following command in the root directory:
   ```bash
   docker-compose up --build
   ```
3. Access the frontend at `http://localhost` and the backend API at `http://localhost:8000`.

### Local Development

#### Backend
1. Navigate to `backend/`.
2. Install dependencies: `pip install -r requirements.txt`.
3. Ensure FFmpeg is installed on your system.
4. Run the server: `python main.py`.

#### Frontend
1. Navigate to `frontend/`.
2. Install dependencies: `npm install`.
3. Run the development server: `npm run dev`.

## Safety & Disclaimer
This tool is intended for educational and creative purposes. Ensure you comply with the terms of service of any platform where you upload content.
