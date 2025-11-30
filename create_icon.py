from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size=1024):
    # Create image
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background (Rounded Rectangle-ish - macOS handles the actual rounding usually, but we can make a bg)
    # Let's make a dark gray background
    bg_color = (30, 30, 30, 255)
    draw.rectangle([0, 0, size, size], fill=bg_color)

    # Add a "Film Strip" effect on sides
    strip_color = (50, 50, 50, 255)
    hole_color = (20, 20, 20, 255)
    strip_width = size // 8
    
    # Left Strip
    draw.rectangle([0, 0, strip_width, size], fill=strip_color)
    # Right Strip
    draw.rectangle([size - strip_width, 0, size, size], fill=strip_color)

    # Holes
    hole_size = strip_width // 2
    hole_margin = (strip_width - hole_size) // 2
    for y in range(hole_margin, size, int(hole_size * 2)):
        draw.rectangle([hole_margin, y, hole_margin + hole_size, y + hole_size], fill=hole_color)
        draw.rectangle([size - strip_width + hole_margin, y, size - strip_width + hole_margin + hole_size, y + hole_size], fill=hole_color)

    # Text "SC" (Story Cutter)
    # Try to load a font, fallback to default
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size=size//2)
    except:
        try:
            font = ImageFont.truetype("arial.ttf", size=size//2)
        except:
            font = ImageFont.load_default()

    text = "SC"
    text_color = (255, 100, 100, 255) # Red-ish
    
    # Center text
    # bbox = draw.textbbox((0, 0), text, font=font)
    # text_w = bbox[2] - bbox[0]
    # text_h = bbox[3] - bbox[1]
    # draw.text(((size - text_w) / 2, (size - text_h) / 2), text, font=font, fill=text_color)
    
    # Draw a "Cut" line (Dashed)
    line_y = size // 2
    dash_len = size // 20
    for x in range(strip_width, size - strip_width, dash_len * 2):
        draw.line([(x, line_y), (x + dash_len, line_y)], fill=(255, 50, 50, 255), width=size//40)

    # Scissors (Simplified as two crossing lines)
    center_x, center_y = size // 2, size // 2
    sciss_len = size // 3
    sciss_width = size // 30
    sciss_color = (200, 200, 200, 255)
    
    # Blade 1
    draw.line([(center_x - sciss_len//2, center_y - sciss_len//2), (center_x + sciss_len//2, center_y + sciss_len//2)], fill=sciss_color, width=sciss_width)
    # Blade 2
    draw.line([(center_x - sciss_len//2, center_y + sciss_len//2), (center_x + sciss_len//2, center_y - sciss_len//2)], fill=sciss_color, width=sciss_width)

    img.save("app_icon_source.png")
    print("Icon created: app_icon_source.png")

if __name__ == "__main__":
    create_icon()
