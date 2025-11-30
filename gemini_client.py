import google.generativeai as genai
import time
import os

class GeminiClient:
    def __init__(self, api_key):
        self.api_key = api_key
        genai.configure(api_key=self.api_key)

    def upload_video(self, video_path):
        """Uploads a video file to Gemini."""
        print(f"Uploading file: {video_path}...")
        video_file = genai.upload_file(path=video_path)
        print(f"Completed upload: {video_file.uri}")
        return video_file

    def wait_for_processing(self, video_file):
        """Waits for the video file to be processed."""
        print("Waiting for video processing...")
        while video_file.state.name == "PROCESSING":
            print('.', end='', flush=True)
            time.sleep(2)
            video_file = genai.get_file(video_file.name)
        
        print(f"\nVideo processing complete: {video_file.state.name}")
        
        if video_file.state.name == "FAILED":
            raise Exception("Video processing failed.")
        
        return video_file

    def analyze_video(self, video_path, prompt_text, model_name="gemini-2.0-flash", existing_video_file=None, progress_callback=None):
        """Uploads, waits, and generates content from video."""
        try:
            video_file = existing_video_file
            
            if not video_file:
                # 1. Upload
                if progress_callback: progress_callback(0.1, "Uploading video to Gemini...")
                video_file = self.upload_video(video_path)
                
                # 2. Wait for processing
                if progress_callback: progress_callback(0.3, "Waiting for video processing...")
                video_file = self.wait_for_processing(video_file)
            else:
                if progress_callback: progress_callback(0.5, "Using existing uploaded video...")
            
            # 3. Generate Content
            if progress_callback: progress_callback(0.6, f"Generating content using {model_name}...")
            print(f"Generating content using {model_name}...")
            model = genai.GenerativeModel(model_name=model_name)
            
            response = model.generate_content(
                [video_file, prompt_text],
                request_options={"timeout": 600}
            )
            
            if progress_callback: progress_callback(0.9, "Finalizing...")
            
            # 4. Cleanup (Optional: delete file from cloud to save storage?)
            # genai.delete_file(video_file.name) 
            
            return response.text, video_file
            
        except Exception as e:
            print(f"An error occurred: {e}")
        except Exception as e:
            print(f"An error occurred: {e}")
            raise e
