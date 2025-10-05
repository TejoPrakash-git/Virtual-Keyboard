# Virtual Keyboard with Hand Tracking

A virtual keyboard that can be controlled using hand gestures via your webcam. This project uses OpenCV for computer vision and MediaPipe for hand tracking.

## Features

- Real-time hand tracking using your webcam
- Virtual QWERTY keyboard interface
- Pinch-to-type: bring thumb and index fingertip together while hovering a key
- Visual feedback for key presses
- Space, Backspace, and Enter keys
- Keyboard is always visible and bottom-centered; text bar is at the top
- On-screen QUIT button to exit without using the physical keyboard
- Simple and intuitive interface

## Requirements

- Python 3.8
- Webcam

## Installation (Windows, Python 3.8)

1. Clone this repository or download the files.
2. Create and activate a virtual environment (recommended):
   ```powershell
   py -3.8 -m venv .venv
   .\.venv\Scripts\activate
   ```
3. Upgrade pip and install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

## Usage

1. Ensure your virtual environment is active:
   ```powershell
   .\.venv\Scripts\activate
   ```
2. Run the virtual keyboard:
   ```powershell
   python virtual_keyboard.py
   ```

2. Position your hand in front of the webcam (keyboard will be visible even without hands)
3. Move your index finger to hover over keys
4. Pinch: bring thumb and index together while inside a key area to press it
5. Quit by pinching the on-screen QUIT key (or press 'q' on your keyboard)

## Controls

- **Hover**: Move your index finger to highlight keys
- **Pinch**: Touch thumb and index together while inside a key area
- **Space**: Use the space bar on the bottom row
- **Backspace**: Use the ⌫ key on the bottom row (right side)
- **Enter**: Use the ⏎ key on the bottom row (left side)
- **Quit**: Pinch the on-screen QUIT key or press 'q' on your physical keyboard

## Customization

You can modify the following aspects of the keyboard in `virtual_keyboard.py`:
- Keyboard layout and keys
- Key sizes and spacing
- Colors and visual feedback
- Click sensitivity and timing

## Troubleshooting

- Ensure your webcam is not in use by another application.
- If hand tracking isn't working, ensure good lighting conditions and keep your hand fully visible.
- Adjust `min_detection_confidence` and `min_tracking_confidence` in `virtual_keyboard.py` if needed.
- If installation fails on Windows, make sure you are using Python 3.8 in the virtual environment and that pip is up to date.

## Future Improvements

- Implement word prediction
- Add sound feedback for key presses
- Support for special characters and numbers
- Improve gesture recognition and customizable pinch sensitivity
