import ffmpeg
import os
import uuid

class VideoProcessor:
    def __init__(self, upload_dir="uploads", processed_dir="processed"):
        self.upload_dir = upload_dir
        self.processed_dir = processed_dir
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(processed_dir, exist_ok=True)

    def process_video(self, task_id, input_path, settings):
        output_filename = f"{task_id}_processed.mp4"
        output_path = os.path.join(self.processed_dir, output_filename)
        
        try:
            stream = ffmpeg.input(input_path)
            
            # Metadata stripping
            output_args = {'map_metadata': -1}
            
            # Apply transformations based on settings
            if settings.get('flip'):
                stream = ffmpeg.hflip(stream)
            
            if settings.get('zoom'):
                # Scale by 1.02 and then crop back to original size
                # Get original dimensions first? For simplicity we assume we can use iw/ih
                stream = stream.filter('scale', 'iw*1.02', -1).filter('crop', 'iw/1.02', 'ih/1.02')
            
            if settings.get('color'):
                stream = stream.filter('eq', brightness=0.02, contrast=1.02, saturation=1.05)
            
            if settings.get('noise'):
                stream = stream.filter('noise', alls=5, allf='t+p')
            
            audio = stream.audio
            if settings.get('audio_shift'):
                # Subtle pitch shift or tempo adjustment
                # atempo filter for tempo, rubberband or similar for pitch
                # For simplicity, let's just use atempo
                audio = audio.filter('atempo', 1.01)

            # Build and run
            process = (
                ffmpeg
                .output(stream, audio, output_path, **output_args)
                .overwrite_output()
                .run_async(pipe_stdout=True, pipe_stderr=True)
            )
            
            out, err = process.communicate()
            
            if process.returncode != 0:
                print(f"FFmpeg error: {err.decode()}")
                return None
                
            return output_path
        except Exception as e:
            print(f"Error processing video: {e}")
            return None
