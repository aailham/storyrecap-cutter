from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
import inspect

print(f"Function: {ffmpeg_extract_subclip}")
print(f"Signature: {inspect.signature(ffmpeg_extract_subclip)}")

# Try to inspect the actual code to see argument names
try:
    print(f"Code: {inspect.getsource(ffmpeg_extract_subclip)}")
except:
    print("Could not get source")
