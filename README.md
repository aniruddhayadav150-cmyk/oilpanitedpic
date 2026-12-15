# Python Oil Painting Portrait

Turn a photograph into a digital oil-painting-style portrait using Python. The program builds the artwork gradually, layering randomly placed curved brushstrokes that follow image edges and color details. Once the painting is complete, the eyes subtly follow the mouse cursor for an interactive finishing touch.

## Preview

Interactive browser demo: https://aniruddhayadav150-cmyk.github.io/oilpanitedpic/

The portrait is upscaled 2x and gently sharpened for display. Use the **HD photo** control on the demo to download the enhanced image; it improves presentation but cannot recover detail that was not present in the original.

## Features

- **Progressive painting effect:** Builds the portrait in multiple passes, from broad strokes to fine details.
- **Curved brushstrokes:** Uses Bézier-style curves to create a hand-painted appearance.
- **Edge-aware strokes:** Estimates image gradients and edge strength to guide stroke direction and emphasize details.
- **Automatic eye detection:** Estimates the eye positions from the source image.
- **Interactive gaze:** The pupils subtly follow the mouse cursor after the painting is complete.
- **Zoom animation:** Automatically zooms toward the eyes at the end; press `Z` to toggle the zoom manually.
- **Fullscreen support:** Starts in fullscreen mode and lets you switch display modes.
- **Save output:** Capture the current screen as an image.

## Built With

- **Python**
- **Pygame** — drawing, animation, display, and keyboard/mouse input.
- **Pillow (PIL)** — image loading, resizing, grayscale conversion, and edge detection.

## Project Structure

```text
oilpanitedpic/
├── oil_painter.py      # Main painting and animation script
├── closeup.png         # Original input portrait
├── closeup-enhanced.png # Sharpened 2x portrait used by default
├── requirements.txt    # Python dependencies
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/aniruddhayadav150-cmyk/oilpanitedpic.git
cd oilpanitedpic
```

### 2. Install dependencies

Make sure Python 3.9 or later is installed, then run:

```bash
pip install -r requirements.txt
```

### 3. Add your portrait

Place an image named `closeup.png` in the project folder. The script uses the included `closeup-enhanced.png` by default; change `IMAGE_PATH` to use your original or another image:

```python
IMAGE_PATH = "closeup-enhanced.png"
```

To use a different image or filename, update `IMAGE_PATH` in `oil_painter.py`.

### 4. Run the project

```bash
python oil_painter.py
```

The portrait will begin rendering automatically. The process uses multiple layers of brushstrokes, so the final painting appears gradually.

## Keyboard Controls

| Key | Action |
|---|---|
| `Space` | Pause or resume the painting |
| `R` | Restart the painting |
| `F` | Toggle fullscreen/windowed mode |
| `Esc` | Exit fullscreen mode |
| `Z` | Toggle zoom toward the eyes |
| `Arrow keys` | Adjust the detected eye positions |
| `S` | Save the current screen as `painted_output.png` |

Move the mouse around the screen to see the subtle eye-gaze interaction.

## How It Works

1. **Image preparation:** The input portrait is resized to fit the display while maintaining its aspect ratio.
2. **Edge analysis:** The image is converted to grayscale. Pixel gradients and an edge filter estimate local detail and brushstroke direction.
3. **Eye detection:** Dark regions within approximate eye areas are used to estimate the two eye centers.
4. **Layered painting:** The program places brushstrokes in several passes. Early passes use larger strokes; later passes add smaller, more detailed marks.
5. **Stroke direction and color:** Each stroke samples its color from the corresponding source-image pixel. Its direction follows the local image structure where edge information is available.
6. **Interactive finish:** The scene zooms toward the eyes, and the iris and pupil overlays shift slightly in response to the mouse position.

## Customization

You can experiment with the settings near the top of `oil_painter.py`:

- `FULLSCREEN` — choose whether the program starts fullscreen.
- `WINDOW_WIDTH` and `WINDOW_HEIGHT` — set the window size when using windowed mode.
- `BG_COLOR` — change the canvas background color.
- `FPS` — adjust the target frame rate.
- `PASSES` — change brush size, stroke length, curvature, opacity, and the number of strokes drawn per frame.

## Notes

- The input image must exist at the path specified by `IMAGE_PATH`.
- Eye detection uses approximate image regions, so it may need adjustment for portraits with unusual framing. Use the arrow keys to fine-tune the detected positions.
- Press `S` to save the current displayed frame. The saved image reflects the screen at the moment the key is pressed.

## License

No license has been specified for this project yet.
