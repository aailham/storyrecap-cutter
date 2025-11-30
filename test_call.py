from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
import os

# Create a dummy file to pass existence check
with open("dummy.mp4", "w") as f:
    f.write("dummy content")

print("Attempting to call ffmpeg_extract_subclip with outputfile...")
try:
    # This might fail with ffmpeg error, but we want to see if it raises TypeError first
    ffmpeg_extract_subclip("dummy.mp4", 0, 1, outputfile="out.mp4")
    print("Success (or at least no TypeError)")
except TypeError as e:
    print(f"CAUGHT TYPE ERROR: {e}")
except Exception as e:
    print(f"Caught other error (expected): {e}")
