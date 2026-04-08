import pygame
import numpy as np
import sys
from collections import defaultdict

# Initialize Pygame
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# Set up borderless window to fill screen without changing resolution
info = pygame.display.Info()
SCREEN_WIDTH = info.current_w
SCREEN_HEIGHT = info.current_h
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.NOFRAME)  # Borderless full-size window

KEYBOARD_HEIGHT = SCREEN_HEIGHT * 3 // 4  # Keyboard takes 75% of height for larger keys
TRACK_HEIGHT = SCREEN_HEIGHT - KEYBOARD_HEIGHT

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
RED = (255, 0, 0)

# Piano key setup: Two octaves C4 to C6
NOTES = ['C4', 'C#4', 'D4', 'D#4', 'E4', 'F4', 'F#4', 'G4', 'G#4', 'A4', 'A#4', 'B4',
         'C5', 'C#5', 'D5', 'D#5', 'E5', 'F5', 'F#5', 'G5', 'G#5', 'A5', 'A#5', 'B5',
         'C6']
FREQUENCIES = [261.63, 277.18, 293.66, 311.13, 329.63, 349.23, 369.99, 392.00, 415.30, 440.00, 466.16, 493.88,
               523.25, 554.37, 587.33, 622.25, 659.25, 698.46, 739.99, 783.99, 830.61, 880.00, 932.33, 987.77,
               1046.50]

WHITE_KEYS = [i for i, note in enumerate(NOTES) if '#' not in note]
BLACK_KEYS = [i for i, note in enumerate(NOTES) if '#' in note]

NUM_WHITE_KEYS = len(WHITE_KEYS)
WHITE_KEY_WIDTH = SCREEN_WIDTH // NUM_WHITE_KEYS
BLACK_KEY_WIDTH = WHITE_KEY_WIDTH // 2
BLACK_KEY_HEIGHT = KEYBOARD_HEIGHT * 2 // 3

# Keyboard mapping for two octaves
key_to_note = {
    pygame.K_a: 'C4',
    pygame.K_w: 'C#4',
    pygame.K_s: 'D4',
    pygame.K_e: 'D#4',
    pygame.K_d: 'E4',
    pygame.K_f: 'F4',
    pygame.K_t: 'F#4',
    pygame.K_g: 'G4',
    pygame.K_y: 'G#4',
    pygame.K_h: 'A4',
    pygame.K_u: 'A#4',
    pygame.K_j: 'B4',
    pygame.K_k: 'C5',
    pygame.K_o: 'C#5',
    pygame.K_l: 'D5',
    pygame.K_p: 'D#5',
    pygame.K_SEMICOLON: 'E5',
    pygame.K_QUOTE: 'F5',
    pygame.K_LEFTBRACKET: 'F#5',
    pygame.K_RIGHTBRACKET: 'G5',
    pygame.K_BACKSLASH: 'G#5',
    pygame.K_z: 'A5',
    pygame.K_x: 'A#5',
    pygame.K_c: 'B5',
    pygame.K_v: 'C6'
}

# Function to generate a simple piano-like sound (sine wave with harmonics and decay)
def generate_tone(freq, duration=0.8, volume=0.3, sample_rate=44100):
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    tone = np.sin(freq * t * 2 * np.pi) + 0.5 * np.sin(2 * freq * t * 2 * np.pi) + 0.3 * np.sin(3 * freq * t * 2 * np.pi)
    envelope = np.exp(-t * 3.0)
    tone *= envelope
    audio = np.hstack((tone[:, np.newaxis], tone[:, np.newaxis]))
    audio *= volume * 32767 / np.max(np.abs(audio))
    return pygame.sndarray.make_sound(audio.astype(np.int16))

# Pre-generate sounds
sounds = {note: generate_tone(freq) for note, freq in zip(NOTES, FREQUENCIES)}

# Track data: list of (time_ms, note)
track = []
recording = False
start_time = 0

pygame.display.set_caption("Ethereal Piano Track Layer")

clock = pygame.time.Clock()

# Key rectangles (dynamically sized to fill width)
key_rects = []
# White keys
for wk_idx, i in enumerate(WHITE_KEYS):
    x = wk_idx * WHITE_KEY_WIDTH
    rect = pygame.Rect(x, SCREEN_HEIGHT - KEYBOARD_HEIGHT, WHITE_KEY_WIDTH, KEYBOARD_HEIGHT)
    key_rects.append((rect, NOTES[i], 'white'))
# Black keys
for i in BLACK_KEYS:
    white_index = sum(1 for j in WHITE_KEYS if j < i)
    x = white_index * WHITE_KEY_WIDTH - BLACK_KEY_WIDTH // 2
    rect = pygame.Rect(max(0, x), SCREEN_HEIGHT - KEYBOARD_HEIGHT, BLACK_KEY_WIDTH, BLACK_KEY_HEIGHT)
    key_rects.append((rect, NOTES[i], 'black'))
# Sort: whites first, blacks on top
key_rects.sort(key=lambda x: x[2] == 'black')

def draw_keyboard():
    for rect, note, color in key_rects:
        pygame.draw.rect(screen, WHITE if color == 'white' else BLACK, rect)
        pygame.draw.rect(screen, GRAY, rect, 1)

def draw_track():
    screen.fill(GRAY, (0, 0, SCREEN_WIDTH, TRACK_HEIGHT))
    if track:
        max_t = max(t for t, _ in track) or 1
        scale = SCREEN_WIDTH / max(max_t / 1000.0, 1)
        for t, note in track:
            try:
                note_idx = NOTES.index(note)
                height = TRACK_HEIGHT / len(NOTES)
                y = TRACK_HEIGHT - (note_idx + 1) * height
                x = (t / 1000.0) * scale
                pygame.draw.rect(screen, RED, (x, y, 10, height))
            except:
                pass

running = True
pressed_keys = set()
mouse_pressed_note = None  # Track mouse-pressed note for single touch

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE or event.key == pygame.K_q:  # ESC or Q to quit
                running = False
            elif event.key == pygame.K_r:
                recording = not recording
                if recording:
                    track = []
                    start_time = pygame.time.get_ticks()
                print("Recording:", recording)
            elif event.key == pygame.K_p:
                if not recording and track:
                    time_to_notes = defaultdict(list)
                    for t, note in track:
                        time_to_notes[t].append(note)
                    sorted_times = sorted(time_to_notes.keys())
                    prev_t = 0
                    for t in sorted_times:
                        wait_time = t - prev_t
                        if wait_time > 0:
                            pygame.time.wait(wait_time)
                        for note in time_to_notes[t]:
                            sounds[note].play()
                        prev_t = t
            elif event.key in key_to_note:
                note = key_to_note[event.key]
                sounds[note].play()
                if note not in pressed_keys:
                    pressed_keys.add(note)
                    if recording:
                        current_time = pygame.time.get_ticks() - start_time
                        track.append((current_time, note))
        elif event.type == pygame.KEYUP:
            if event.key in key_to_note:
                note = key_to_note[event.key]
                pressed_keys.discard(note)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            for rect, note, _ in key_rects:
                if rect.collidepoint(mouse_pos):
                    sounds[note].play()
                    mouse_pressed_note = note
                    if note not in pressed_keys:
                        pressed_keys.add(note)
                    if recording:
                        current_time = pygame.time.get_ticks() - start_time
                        track.append((current_time, note))
                    break
        elif event.type == pygame.MOUSEBUTTONUP:
            if mouse_pressed_note:
                pressed_keys.discard(mouse_pressed_note)
                mouse_pressed_note = None

    screen.fill(WHITE)

    draw_track()
    draw_keyboard()

    # Highlight pressed keys (for visual feedback on chords)
    for rect, note, _ in key_rects:
        if note in pressed_keys:
            pygame.draw.rect(screen, RED, rect, 3)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()