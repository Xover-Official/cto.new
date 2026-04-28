import ffmpeg
import os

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
            # Probe the input to check for streams
            probe = ffmpeg.probe(input_path)
            video_info = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)
            audio_info = next((s for s in probe['streams'] if s['codec_type'] == 'audio'), None)
            
            if not video_info:
                print("No video stream found")
                return None

            inp = ffmpeg.input(input_path)
            v = inp.video
            
            # Apply transformations based on settings
            if settings.get('flip'):
                v = v.hflip()
            
            if settings.get('zoom'):
                # Zoom in: scale up slightly (1.05x) and crop back to original size
                v = v.filter('scale', 'iw*1.05', '-1').filter('crop', 'iw/1.05', 'ih/1.05')
            
            if settings.get('color'):
                # Subtle color jittering: brightness, contrast, saturation
                v = v.filter('eq', brightness=0.02, contrast=1.05, saturation=1.1)
            
            if settings.get('noise'):
                # Noise injection
                v = v.filter('noise', alls=3, allf='t+p')
            
            # Metadata stripping: -map_metadata -1
            output_args = {
                'map_metadata': -1,
                'vcodec': 'libx264',
                'pix_fmt': 'yuv420p',
                'crf': 23, # Good balance between quality and size
            }
            
            streams = [v]
            
            if audio_info:
                a = inp.audio
                if settings.get('audio_shift'):
                    # Subtle tempo adjustment
                    a = a.filter('atempo', 1.01)
                streams.append(a)
                output_args['acodec'] = 'aac'
            else:
                # No audio stream found, don't try to map it
                pass

            # Build and run
            process = (
                ffmpeg
                .output(*streams, output_path, **output_args)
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
