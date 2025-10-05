import cv2
import mediapipe as mp
import numpy as np
from time import time
from collections import deque

class VirtualKeyboard:
    def __init__(self):
        # Initialize MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Webcam setup
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, 1280)  # Width
        self.cap.set(4, 720)   # Height
        
        # Keyboard layout
        self.keys = [
            ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
            ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
            ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"]
        ]
        
        # Special keys
        # Layout will place ENTER on the left of space and BACKSPACE on the right of space.
        self.special_keys = {
            "ENTER": ("\n", 120, 50),
            "SPACE": (" ", 200, 50),
            "BACKSPACE": ("BACKSPACE", 160, 50),
        }
        
        # Colors
        self.key_colors = {
            'default': (200, 200, 200),
            'hover': (100, 200, 100),
            'pressed': (0, 255, 0)
        }
        
        # Typing state
        self.typed_text = ""
        self.last_click_time = 0
        self.click_delay = 0.25  # seconds for debounce

        # Pinch detection state (thumb-index distance)
        self.prev_pinched = False  # edge-triggered on False -> True
        self.prev_inside_key = None  # label of previously hovered key
        self.pinch_norm_threshold = 0.05  # relative to frame diagonal
        
        # Key dimensions
        self.key_width = 60
        self.key_height = 60
        self.key_margin = 18  # increased spacing between keys
        # Dynamic placement, computed each frame to pin keyboard bottom-center
        self.start_x = 100
        self.start_y = 100
        self.bottom_margin = 140  # raise keyboard higher from bottom
        self.top_bar_height = 70

        # Cached key rectangles per frame for hit testing
        self.key_rects = []  # list of (label, x, y, w, h)
        self.quit_requested = False
        
    def draw_keyboard(self, img, hover_label=None):
        # Compute dynamic placement for bottom-center alignment
        h, w, _ = img.shape
        cols = max(len(r) for r in self.keys)
        total_w = cols * self.key_width + (cols - 1) * self.key_margin
        rows = len(self.keys)
        kb_rows_height = rows * self.key_height + (rows - 1) * self.key_margin
        special_row_h = 50
        total_h = kb_rows_height + self.key_margin + special_row_h

        self.start_x = int((w - total_w) / 2)
        self.start_y = int(h - self.bottom_margin - total_h)

        # Precompute key rectangles for hit testing
        self.key_rects = []

        # Draw main keyboard
        for i, row in enumerate(self.keys):
            for j, key in enumerate(row):
                x = self.start_x + j * (self.key_width + self.key_margin)
                y = self.start_y + i * (self.key_height + self.key_margin)
                rect = (x, y, self.key_width, self.key_height)
                self.key_rects.append((key, *rect))
                color = self.key_colors['hover'] if hover_label == key else self.key_colors['default']
                cv2.rectangle(img, (x, y), (x + self.key_width, y + self.key_height), color, -1)
                cv2.putText(img, key, (x + 20, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

        # Special keys row centered
        space_row_y = self.start_y + rows * (self.key_height + self.key_margin)
        space_width = int(total_w * 0.55)
        space_x = self.start_x + int((total_w - space_width) / 2)
        # ENTER left of space, BACKSPACE right of space
        side_w = int(total_w * 0.2)
        enter_x = max(self.start_x, space_x - self.key_margin - side_w)
        backspace_x = min(self.start_x + total_w - side_w, space_x + space_width + self.key_margin)

        # Add a QUIT button to the far right beyond BACKSPACE
        quit_w = int(total_w * 0.12)
        quit_x = min(self.start_x + total_w - quit_w, backspace_x + side_w + self.key_margin)

        specials = {
            'ENTER': (enter_x, space_row_y, side_w, special_row_h),
            'SPACE': (space_x, space_row_y, space_width, special_row_h),
            'BACKSPACE': (backspace_x, space_row_y, side_w, special_row_h),
            'QUIT': (quit_x, space_row_y, quit_w, special_row_h),
        }

        for label, (sx, sy, sw, sh) in specials.items():
            self.key_rects.append((label, sx, sy, sw, sh))
            if label == 'SPACE':
                disp = 'SPACE'
            elif label == 'ENTER':
                disp = '⏎'
            elif label == 'BACKSPACE':
                disp = '⌫'
            else:
                disp = 'QUIT'
            color = self.key_colors['hover'] if hover_label == label else self.key_colors['default']
            cv2.rectangle(img, (sx, sy), (sx + sw, sy + sh), color, -1)
            text_size = cv2.getTextSize(disp, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)[0]
            tx = sx + (sw - text_size[0]) // 2
            ty = sy + (sh + text_size[1]) // 2
            cv2.putText(img, disp, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

        # Draw typed text bar at the top, full width with margin
        text_bar_margin = 20
        bar_h = self.top_bar_height
        cv2.rectangle(img, (text_bar_margin, text_bar_margin), (w - text_bar_margin, text_bar_margin + bar_h), (255, 255, 255), -1)
        cv2.putText(img, self.typed_text[-80:], (text_bar_margin + 10, text_bar_margin + int(bar_h * 0.7)), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    def check_key_press(self, x, y, pinched):
        """Pinch-to-type: on pinch edge (False->True) while inside a key area.
        Highlights are handled in draw by passing hover_label.
        """
        current_time = time()

        # Determine which key (if any) the point is inside
        inside_label = None
        for label, rx, ry, rw, rh in self.key_rects:
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                inside_label = label
                break

        pressed = False
        if inside_label is not None:
            # Edge-trigger on pinch start with debounce
            if pinched and not self.prev_pinched and (current_time - self.last_click_time) > self.click_delay:
                if inside_label == 'BACKSPACE':
                    self.typed_text = self.typed_text[:-1]
                elif inside_label == 'ENTER':
                    self.typed_text += "\n"
                elif inside_label == 'SPACE':
                    self.typed_text += " "
                elif inside_label == 'QUIT':
                    self.quit_requested = True
                else:
                    self.typed_text += inside_label
                self.last_click_time = current_time
                pressed = True

        # Update state
        self.prev_inside_key = inside_label
        self.prev_pinched = pinched
        return pressed, inside_label
    
    def run(self):
        while True:
            success, img = self.cap.read()
            if not success:
                continue
                
            img = cv2.flip(img, 1)  # Mirror the image
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.hands.process(img_rgb)
            
            # Draw keyboard FIRST so it is always visible
            self.draw_keyboard(img, hover_label=None)

            # Default hover label = None; will update after we compute fingertip
            hover_label = None
            
            # Hand landmarks detection
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Get index and thumb tip coordinates
                    h, w, _ = img.shape
                    index_tip = hand_landmarks.landmark[8]   # Index finger tip
                    thumb_tip = hand_landmarks.landmark[4]   # Thumb tip
                    index_x, index_y = int(index_tip.x * w), int(index_tip.y * h)
                    thumb_x, thumb_y = int(thumb_tip.x * w), int(thumb_tip.y * h)

                    # Visualize fingertip and a line to thumb
                    cv2.circle(img, (index_x, index_y), 10, (0, 255, 0), -1)
                    cv2.circle(img, (thumb_x, thumb_y), 8, (0, 200, 255), -1)
                    cv2.line(img, (thumb_x, thumb_y), (index_x, index_y), (0, 200, 255), 2)

                    # Pinch detection using normalized distance vs frame diagonal
                    dx = (thumb_x - index_x)
                    dy = (thumb_y - index_y)
                    dist = (dx*dx + dy*dy) ** 0.5
                    diag = (w*w + h*h) ** 0.5
                    pinched = (dist / diag) < self.pinch_norm_threshold

                    # Detect press and hover
                    pressed, hover_label = self.check_key_press(index_x, index_y, pinched)

                    # Redraw hovered key for visual feedback if needed
                    if hover_label is not None:
                        self.draw_keyboard(img, hover_label=hover_label)
                    break  # process one hand
            else:
                # No hand detected; reset hover state
                self.prev_inside_key = None
                self.prev_pinched = False
            # Keyboard already drawn at the start, so it remains visible
            
            # Display the image
            cv2.imshow("Virtual Keyboard", img)
            
            # Exit on 'q' key press
            if self.quit_requested or (cv2.waitKey(1) & 0xFF == ord('q')):
                break
                
        self.cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    keyboard = VirtualKeyboard()
    keyboard.run()
