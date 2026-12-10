import cv2
import mediapipe as mp
import pygame
import sys
import random
import time
import math
import os
import numpy as np
import json

# ==========================================
# INITIALIZATION
# ==========================================

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

try:
    pygame.mixer.init()
except pygame.error:
    print("Audio unavailable.")

WIDTH, HEIGHT = 1280, 720
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("GREEN vs RED")
clock = pygame.time.Clock()

# ==========================================
# COLORS
# ==========================================

BLACK = (7, 5, 15)
WHITE = (255, 255, 255)

NEON_GREEN = (0, 255, 120)
NEON_RED = (255, 45, 75)
NEON_GOLD = (255, 210, 40)
NEON_CYAN = (0, 220, 255)
NEON_PURPLE = (170, 50, 255)
NEON_PINK = (255, 70, 190)

# ==========================================
# ASSET PATHS
# ==========================================

# Get the main HAND_ARCADE folder
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Shared asset folders
SOUND_DIR = os.path.join(BASE_DIR, "assets", "sounds")
MUSIC_DIR = os.path.join(BASE_DIR, "assets", "music")
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")

PIXEL_FONT_PATH = os.path.join(
    FONT_DIR, "PressStart2P-Regular.ttf"
)

# ==========================================
# FONTS
# ==========================================

try:
    title_font = pygame.font.Font(PIXEL_FONT_PATH, 34)
    score_font = pygame.font.Font(PIXEL_FONT_PATH, 17)
    text_font = pygame.font.Font(PIXEL_FONT_PATH, 10)
    small_font = pygame.font.Font(PIXEL_FONT_PATH, 9)
    bonus_font = pygame.font.Font(PIXEL_FONT_PATH, 22)
except:
    title_font = pygame.font.SysFont("Arial", 40, bold=True)
    score_font = pygame.font.SysFont("Arial", 24, bold=True)
    text_font = pygame.font.SysFont("Arial", 17, bold=True)
    small_font = pygame.font.SysFont("Arial", 14)
    bonus_font = pygame.font.SysFont("Arial", 28, bold=True)

# ==========================================
# SOUND EFFECTS
# ==========================================

sound_on = True
music_on = True


def load_sound(filename):
    path = os.path.join(SOUND_DIR, filename)
    try:
        return pygame.mixer.Sound(path)
    except:
        print("Could not load sound:", filename)
        return None


green_sound = load_sound("green.wav")
gold_sound = load_sound("gold.wav")
game_over_sound = load_sound("game_over.wav")
powerup_sound = load_sound("powerup.wav")


def play_sound(sound):
    if sound_on and sound is not None:
        sound.play()


# ==========================================
# BACKGROUND MUSIC
# ==========================================

music_path = os.path.join(MUSIC_DIR, "arcade_loop.mp3")
music_available = False

try:
    pygame.mixer.music.load(music_path)
    pygame.mixer.music.set_volume(0.35)
    music_available = True
except:
    print("Background music not found. Add arcade_loop.mp3 to assets/music.")


def start_music():
    if music_available and music_on:
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(-1)


def toggle_music():
    global music_on
    music_on = not music_on

    if music_on:
        start_music()
    else:
        pygame.mixer.music.stop()


# ==========================================
# HAND TRACKING
# ==========================================

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Could not open webcam.")
    pygame.quit()
    sys.exit()

# ==========================================
# GAME VARIABLES
# ==========================================

score = 0
high_score = 0
game_state = "menu"

cursor_x = WIDTH // 2
cursor_y = HEIGHT // 2
hand_detected = False

# Finger pinch detection: pinch once to click, release, then pinch again.
pinch_detected = False
previous_pinch = False
PINCH_THRESHOLD = 35  # Approximate pixel distance between thumb and index tip.

BLOCK_SIZE = 65
BLOCK_TIME = 2.5
GOLD_BLOCK_TIME = 3.5

block_x = 0
block_y = 0
block_type = "green"
block_spawn_time = time.time()

# ==========================================
# HIGH SCORE SYSTEM
# ==========================================

DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

HIGH_SCORE_FILE = os.path.join(DATA_DIR, "high_scores.json")


def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, "r") as file:
            data = json.load(file)
            return data.get("high_score", 0)
    except (FileNotFoundError, json.JSONDecodeError):
        return 0


def save_high_score():
    data = {"high_score": high_score}
    with open(HIGH_SCORE_FILE, "w") as file:
        json.dump(data, file, indent=4)


high_score = load_high_score()


def update_high_score():
    global high_score

    if score > high_score:
        high_score = score
        save_high_score()


# ==========================================
# POWER-UP VARIABLES
# ==========================================

shield_active = False

slow_motion_active = False
slow_motion_end = 0

double_points_active = False
double_points_end = 0

POWERUP_DURATION = 8

powerup_message = ""
powerup_message_end = 0


def activate_powerup(powerup):
    global shield_active
    global slow_motion_active
    global slow_motion_end
    global double_points_active
    global double_points_end
    global powerup_message
    global powerup_message_end

    now = time.time()

    if powerup == "shield":
        shield_active = True
        powerup_message = "SHIELD ACTIVATED!"
        color = NEON_CYAN

    elif powerup == "slow":
        slow_motion_active = True
        slow_motion_end = now + POWERUP_DURATION
        powerup_message = "SLOW MOTION!"
        color = NEON_PURPLE

    elif powerup == "double":
        double_points_active = True
        double_points_end = now + POWERUP_DURATION
        powerup_message = "DOUBLE POINTS!"
        color = NEON_PINK

    else:
        return

    powerup_message_end = now + 2

    create_particles(block_x, block_y, color, 40)
    play_sound(powerup_sound)


def get_points(points):
    if double_points_active and time.time() < double_points_end:
        return points * 2
    return points


def update_powerups():
    global slow_motion_active
    global double_points_active

    now = time.time()

    if slow_motion_active and now >= slow_motion_end:
        slow_motion_active = False

    if double_points_active and now >= double_points_end:
        double_points_active = False


# ==========================================
# DIFFUSED GLOW FUNCTION
# ==========================================

def draw_diffused_glow(
    surface,
    center,
    size,
    color,
    sigma=18,
    strength=1.0,
    shape="rect"
):
    width, height = size
    padding = int(sigma * 3)

    glow_width = width + padding * 2
    glow_height = height + padding * 2

    mask_surface = pygame.Surface(
        (glow_width, glow_height),
        pygame.SRCALPHA
    )

    if shape == "rect":
        pygame.draw.rect(
            mask_surface,
            WHITE,
            (padding, padding, width, height),
            border_radius=15
        )
    else:
        pygame.draw.circle(
            mask_surface,
            WHITE,
            (glow_width // 2, glow_height // 2),
            width // 2
        )

    mask_array = pygame.surfarray.array3d(mask_surface)
    mask = np.max(mask_array, axis=2).T

    blurred = cv2.GaussianBlur(
        mask,
        (0, 0),
        sigmaX=sigma,
        sigmaY=sigma
    )

    intensity = (blurred.astype(np.float32) / 255.0) * strength

    rgb = np.zeros(
        (glow_height, glow_width, 3),
        dtype=np.uint8
    )

    for channel in range(3):
        rgb[:, :, channel] = np.clip(
            intensity * color[channel],
            0,
            255
        ).astype(np.uint8)

    glow_image = pygame.image.frombuffer(
        rgb.tobytes(),
        (glow_width, glow_height),
        "RGB"
    )

    position = (
        int(center[0] - glow_width // 2),
        int(center[1] - glow_height // 2)
    )

    surface.blit(
        glow_image,
        position,
        special_flags=pygame.BLEND_ADD
    )


# ==========================================
# PARTICLE SYSTEM
# ==========================================

particles = []


def create_particles(x, y, color, count=25):
    for _ in range(count):
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(2, 7)

        particles.append({
            "x": x,
            "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(20, 40),
            "color": color,
            "size": random.randint(3, 6)
        })


def update_particles():
    for particle in particles[:]:
        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]
        particle["life"] -= 1
        particle["size"] *= 0.96

        if particle["life"] <= 0:
            particles.remove(particle)


def draw_particles():
    for particle in particles:
        pygame.draw.circle(
            screen,
            particle["color"],
            (int(particle["x"]), int(particle["y"])),
            max(1, int(particle["size"]))
        )


# ==========================================
# GOLD BONUS EFFECTS
# ==========================================

bonus_text_time = 0
gold_flash = 0
bonus_x = 0
bonus_y = 0


def trigger_gold_effect(x, y):
    global bonus_text_time
    global gold_flash
    global bonus_x
    global bonus_y

    create_particles(x, y, NEON_GOLD, 45)
    bonus_text_time = time.time()
    gold_flash = 12
    bonus_x = x
    bonus_y = y


def draw_bonus_effect():
    global gold_flash

    if time.time() - bonus_text_time < 1.2:
        elapsed = time.time() - bonus_text_time
        y_offset = int(elapsed * 45)

        bonus_surface = bonus_font.render(
            "+5 BONUS!",
            True,
            NEON_GOLD
        )

        bonus_rect = bonus_surface.get_rect(
            center=(bonus_x, bonus_y - y_offset - 40)
        )
        screen.blit(bonus_surface, bonus_rect)

    if gold_flash > 0:
        flash_surface = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA
        )
        flash_surface.fill((255, 210, 40, gold_flash * 3))
        screen.blit(flash_surface, (0, 0))
        gold_flash -= 1


# ==========================================
# POWER-UP MESSAGE
# ==========================================

def draw_powerup_message():
    if time.time() < powerup_message_end:
        text = bonus_font.render(
            powerup_message,
            True,
            NEON_CYAN
        )
        screen.blit(
            text,
            text.get_rect(center=(WIDTH // 2, 250))
        )


# ==========================================
# PROGRESSIVE DIFFICULTY - SIX PHASES
# ==========================================

def get_difficulty_phase():
    if score <= 5:
        return 1, "BEGINNER"
    elif score <= 10:
        return 2, "EASY"
    elif score <= 20:
        return 3, "MEDIUM"
    elif score <= 30:
        return 4, "HARD"
    elif score <= 45:
        return 5, "EXTREME"
    else:
        return 6, "INSANE"


def get_difficulty_block_time():
    phase, _ = get_difficulty_phase()

    times = {
        1: 2.5,
        2: 2.2,
        3: 1.9,
        4: 1.6,
        5: 1.35,
        6: 1.1
    }

    return times[phase]


def get_red_probability():
    phase, _ = get_difficulty_phase()

    probabilities = {
        1: 0.30,
        2: 0.32,
        3: 0.35,
        4: 0.38,
        5: 0.42,
        6: 0.45
    }

    return probabilities[phase]


# ==========================================
# SPAWN BLOCK
# ==========================================

def spawn_block():
    global block_x
    global block_y
    global block_type
    global block_spawn_time
    global BLOCK_TIME

    block_x = random.randint(110, WIDTH - 110)
    block_y = random.randint(280, HEIGHT - 110)

    chance = random.random()
    red_probability = get_red_probability()

    if chance < 0.05:
        block_type = "gold"
        BLOCK_TIME = GOLD_BLOCK_TIME

    elif chance < 0.08:
        block_type = "shield"
        BLOCK_TIME = get_difficulty_block_time()

    elif chance < 0.11:
        block_type = "slow"
        BLOCK_TIME = get_difficulty_block_time()

    elif chance < 0.14:
        block_type = "double"
        BLOCK_TIME = get_difficulty_block_time()

    elif chance < 0.14 + red_probability:
        block_type = "red"
        BLOCK_TIME = get_difficulty_block_time()

    else:
        block_type = "green"
        BLOCK_TIME = get_difficulty_block_time()

    block_spawn_time = time.time()


# ==========================================
# TIMER CALCULATION
# ==========================================

def get_elapsed_time():
    elapsed = time.time() - block_spawn_time

    if slow_motion_active and time.time() < slow_motion_end:
        elapsed *= 0.5

    return elapsed


# ==========================================
# NEON BORDER
# ==========================================

def draw_neon_border(surface):
    border_rect = pygame.Rect(
        50, 217, WIDTH - 100, HEIGHT - 267
    )

    for width, alpha in [
        (16, 20),
        (11, 35),
        (7, 65),
        (4, 120)
    ]:
        glow_surface = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            glow_surface,
            (170, 50, 255, alpha),
            border_rect,
            width=width,
            border_radius=18
        )

        surface.blit(glow_surface, (0, 0))

    pygame.draw.rect(
        surface,
        NEON_PURPLE,
        border_rect,
        width=2,
        border_radius=18
    )


# ==========================================
# DRAW TITLE
# ==========================================

def draw_title():
    green_title = title_font.render("GREEN", True, NEON_GREEN)
    vs_title = title_font.render("vs", True, NEON_CYAN)
    red_title = title_font.render("RED", True, NEON_RED)

    spacing = 30

    total_width = (
        green_title.get_width()
        + vs_title.get_width()
        + red_title.get_width()
        + spacing * 2
    )

    start_x = (WIDTH - total_width) // 2
    title_y = 65

    screen.blit(green_title, (start_x, title_y))

    screen.blit(
        vs_title,
        (start_x + green_title.get_width() + spacing, title_y)
    )

    screen.blit(
        red_title,
        (
            start_x + green_title.get_width()
            + vs_title.get_width() + spacing * 2,
            title_y
        )
    )


# ==========================================
# DRAW HEADER
# ==========================================

def draw_header():
    draw_title()

    instructions = text_font.render(
        "TOUCH GREEN | AVOID RED | GOLD +5",
        True,
        WHITE
    )

    screen.blit(
        instructions,
        instructions.get_rect(center=(WIDTH // 2, 155))
    )

    score_text = score_font.render(
        "SCORE: " + str(score),
        True,
        WHITE
    )
    screen.blit(score_text, (75, 180))

    best_text = small_font.render(
        "BEST: " + str(high_score),
        True,
        NEON_GOLD
    )
    screen.blit(best_text, (75, 205))

    phase, phase_name = get_difficulty_phase()
    phase_text = small_font.render(
        "PHASE " + str(phase) + ": " + phase_name,
        True,
        NEON_PURPLE
    )
    screen.blit(phase_text, (75, 230))

    sound_text = small_font.render(
        "SOUND: ON" if sound_on else "SOUND: OFF",
        True,
        NEON_GREEN if sound_on else NEON_RED
    )
    screen.blit(
        sound_text,
        sound_text.get_rect(topright=(WIDTH - 70, 145))
    )

    music_text = small_font.render(
        "MUSIC: ON" if music_on else "MUSIC: OFF",
        True,
        NEON_CYAN if music_on else NEON_RED
    )
    screen.blit(
        music_text,
        music_text.get_rect(topright=(WIDTH - 70, 165))
    )

    pygame.draw.rect(
        screen,
        WHITE,
        (WIDTH - 350, 180, 280, 12),
        2
    )


# ==========================================
# DRAW TIMER
# ==========================================

def draw_timer():
    elapsed = get_elapsed_time()

    remaining = max(0, BLOCK_TIME - elapsed)
    ratio = remaining / BLOCK_TIME
    bar_width = int(272 * ratio)

    if ratio > 0.5:
        color = NEON_GREEN
    elif ratio > 0.25:
        color = NEON_GOLD
    else:
        color = NEON_RED

    pygame.draw.rect(
        screen,
        color,
        (WIDTH - 346, 184, bar_width, 4)
    )


# ==========================================
# DRAW BLOCK
# ==========================================

def draw_block():
    colors = {
        "green": NEON_GREEN,
        "red": NEON_RED,
        "gold": NEON_GOLD,
        "shield": NEON_CYAN,
        "slow": NEON_PURPLE,
        "double": NEON_PINK
    }

    color = colors.get(block_type, NEON_GREEN)

    draw_diffused_glow(
        screen,
        (block_x, block_y),
        (BLOCK_SIZE, BLOCK_SIZE),
        color,
        sigma=22,
        strength=1.5,
        shape="rect"
    )

    rect = pygame.Rect(
        block_x - BLOCK_SIZE // 2,
        block_y - BLOCK_SIZE // 2,
        BLOCK_SIZE,
        BLOCK_SIZE
    )

    pygame.draw.rect(
        screen,
        color,
        rect,
        border_radius=15
    )

    if block_type == "gold":
        angle = time.time() * 3
        points = []

        for i in range(10):
            radius = 23 if i % 2 == 0 else 10
            a = angle + i * math.pi / 5

            x = block_x + math.cos(a) * radius
            y = block_y + math.sin(a) * radius

            points.append((int(x), int(y)))

        pygame.draw.polygon(screen, WHITE, points, 2)
        label = "GOLD"

    elif block_type == "shield":
        label = "S"
    elif block_type == "slow":
        label = "T"
    elif block_type == "double":
        label = "2X"
    else:
        label = ""

    if label:
        label_text = text_font.render(
            label,
            True,
            BLACK if block_type != "gold" else WHITE
        )

        screen.blit(
            label_text,
            label_text.get_rect(center=(block_x, block_y))
        )


# ==========================================
# ACTIVE POWER-UP DISPLAY
# ==========================================

def draw_active_powerups():
    y = 260

    if shield_active:
        text = small_font.render(
            "SHIELD: READY",
            True,
            NEON_CYAN
        )
        screen.blit(text, (75, y))
        y += 25

    if slow_motion_active:
        remaining = max(0, slow_motion_end - time.time())
        text = small_font.render(
            "SLOW: " + str(round(remaining, 1)) + "s",
            True,
            NEON_PURPLE
        )
        screen.blit(text, (75, y))
        y += 25

    if double_points_active:
        remaining = max(0, double_points_end - time.time())
        text = small_font.render(
            "DOUBLE: " + str(round(remaining, 1)) + "s",
            True,
            NEON_PINK
        )
        screen.blit(text, (75, y))


# ==========================================
# DRAW HAND POINTER
# ==========================================

def draw_pointer():
    if not hand_detected:
        return

    draw_diffused_glow(
        screen,
        (cursor_x, cursor_y),
        (24, 24),
        NEON_CYAN,
        sigma=15,
        strength=1.5,
        shape="circle"
    )

    pygame.draw.circle(
        screen,
        NEON_CYAN,
        (cursor_x, cursor_y),
        9
    )

    pygame.draw.circle(
        screen,
        WHITE,
        (cursor_x, cursor_y),
        4
    )


# ==========================================
# ANIMATED BACKGROUND
# ==========================================

def draw_animated_background():
    screen.fill(BLACK)

    offset = int(time.time() * 15) % 50

    for x in range(-50, WIDTH, 50):
        pygame.draw.line(
            screen,
            (18, 13, 35),
            (x + offset, 0),
            (x + offset, HEIGHT),
            1
        )

    for y in range(-50, HEIGHT, 50):
        pygame.draw.line(
            screen,
            (18, 13, 35),
            (0, y + offset),
            (WIDTH, y + offset),
            1
        )


# ==========================================
# START MENU
# ==========================================

def draw_start_menu():
    draw_animated_background()
    draw_title()

    subtitle = text_font.render(
        "THE NEON ARCADE CHALLENGE",
        True,
        NEON_CYAN
    )
    screen.blit(
        subtitle,
        subtitle.get_rect(center=(WIDTH // 2, 150))
    )

    best_text = score_font.render(
        "BEST SCORE: " + str(high_score),
        True,
        NEON_GOLD
    )
    screen.blit(
        best_text,
        best_text.get_rect(center=(WIDTH // 2, 225))
    )

    button_rect = pygame.Rect(
        WIDTH // 2 - 150,
        290,
        300,
        75
    )

    hovering = (
        hand_detected
        and button_rect.collidepoint((cursor_x, cursor_y))
    )

    button_color = NEON_CYAN if hovering else NEON_GREEN

    pygame.draw.rect(
        screen,
        button_color,
        button_rect,
        border_radius=15
    )

    pygame.draw.rect(
        screen,
        WHITE,
        button_rect,
        3 if hovering else 2,
        border_radius=15
    )

    start_text = score_font.render(
        "START GAME",
        True,
        BLACK
    )
    screen.blit(
        start_text,
        start_text.get_rect(center=button_rect.center)
    )

    if hovering:
        hint = small_font.render(
            "PINCH TO START!",
            True,
            NEON_CYAN
        )
        screen.blit(
            hint,
            hint.get_rect(center=(WIDTH // 2, 385))
        )

    instructions = [
        "TOUCH GREEN BLOCKS TO SCORE",
        "AVOID RED BLOCKS",
        "GOLD BLOCK = +5 POINTS",
        "CYAN = SHIELD | PURPLE = SLOW",
        "PINK = DOUBLE POINTS"
    ]

    for i, line in enumerate(instructions):
        text = small_font.render(line, True, WHITE)
        screen.blit(
            text,
            text.get_rect(center=(WIDTH // 2, 410 + i * 28))
        )

    controls = small_font.render(
        "M: SOUND   B: MUSIC   ESC: QUIT",
        True,
        NEON_CYAN
    )
    screen.blit(
        controls,
        controls.get_rect(center=(WIDTH // 2, 590))
    )

    sound_text = small_font.render(
        "SOUND: " + ("ON" if sound_on else "OFF"),
        True,
        NEON_GREEN if sound_on else NEON_RED
    )
    music_text = small_font.render(
        "MUSIC: " + ("ON" if music_on else "OFF"),
        True,
        NEON_CYAN if music_on else NEON_RED
    )

    screen.blit(sound_text, (75, 650))
    screen.blit(music_text, (WIDTH - 230, 650))

    return button_rect


# ==========================================
# GAME OVER ANIMATION
# ==========================================

game_over_start = 0
final_phase = 1
final_phase_name = "BEGINNER"


def draw_game_over():
    elapsed = time.time() - game_over_start

    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    # Red flash at the beginning
    if elapsed < 0.5:
        alpha = int(100 * (1 - elapsed / 0.5))
        flash = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA
        )
        flash.fill((255, 0, 40, alpha))
        screen.blit(flash, (0, 0))

    # Animated title
    pulse = 1 + 0.08 * math.sin(time.time() * 5)

    game_over_text = title_font.render(
        "GAME OVER",
        True,
        NEON_RED
    )

    new_size = (
        int(game_over_text.get_width() * pulse),
        int(game_over_text.get_height() * pulse)
    )

    game_over_text = pygame.transform.smoothscale(
        game_over_text,
        new_size
    )

    screen.blit(
        game_over_text,
        game_over_text.get_rect(center=(WIDTH // 2, 235))
    )

    # Reveal score after the animation begins
    if elapsed > 0.7:
        score_text = score_font.render(
            "FINAL SCORE: " + str(score),
            True,
            WHITE
        )
        screen.blit(
            score_text,
            score_text.get_rect(center=(WIDTH // 2, 325))
        )

    if elapsed > 1.2:
        best_text = score_font.render(
            "BEST SCORE: " + str(high_score),
            True,
            NEON_GOLD
        )
        screen.blit(
            best_text,
            best_text.get_rect(center=(WIDTH // 2, 385))
        )

    if elapsed > 1.7:
        phase_text = text_font.render(
            "PHASE REACHED: " + str(final_phase)
            + " - " + final_phase_name,
            True,
            NEON_PURPLE
        )
        screen.blit(
            phase_text,
            phase_text.get_rect(center=(WIDTH // 2, 440))
        )

    if elapsed > 2.2:
        restart_text = text_font.render(
            "PRESS R TO RESTART",
            True,
            NEON_GREEN
        )

        if int(time.time() * 2) % 2 == 0:
            screen.blit(
                restart_text,
                restart_text.get_rect(center=(WIDTH // 2, 510))
            )

        quit_text = small_font.render(
            "PRESS ESC TO QUIT",
            True,
            NEON_CYAN
        )
        screen.blit(
            quit_text,
            quit_text.get_rect(center=(WIDTH // 2, 555))
        )


# ==========================================
# TRIGGER GAME OVER
# ==========================================

def trigger_game_over():
    global game_state
    global game_over_start
    global final_phase
    global final_phase_name

    if game_state != "game_over":
        game_state = "game_over"
        game_over_start = time.time()

        final_phase, final_phase_name = get_difficulty_phase()

        update_high_score()
        play_sound(game_over_sound)

        create_particles(
            cursor_x,
            cursor_y,
            NEON_RED,
            55
        )


# ==========================================
# RESET GAME
# ==========================================

def reset_game():
    global score
    global game_state
    global particles
    global bonus_text_time
    global gold_flash
    global shield_active
    global slow_motion_active
    global double_points_active
    global slow_motion_end
    global double_points_end
    global powerup_message
    global powerup_message_end

    score = 0
    game_state = "playing"
    particles = []

    bonus_text_time = 0
    gold_flash = 0

    shield_active = False
    slow_motion_active = False
    double_points_active = False

    slow_motion_end = 0
    double_points_end = 0

    powerup_message = ""
    powerup_message_end = 0

    spawn_block()


# ==========================================
# MAIN GAME LOOP
# ==========================================

running = True

start_button_rect = pygame.Rect(
    WIDTH // 2 - 150,
    290,
    300,
    75
)

while running:
    clock.tick(FPS)

    # ======================================
    # EVENTS
    # ======================================

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_m:
                sound_on = not sound_on

            if event.key == pygame.K_b:
                toggle_music()

            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if game_state == "menu":
                    reset_game()

            if event.key == pygame.K_r:
                if game_state == "game_over":
                    reset_game()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and game_state == "menu":
                if start_button_rect.collidepoint(event.pos):
                    reset_game()

    # ======================================
    # HAND TRACKING
    # ======================================

    success, frame = cap.read()

    # Reset each frame so a lost hand cannot leave a stale pinch active.
    hand_detected = False
    pinch_detected = False

    if success:
        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            hand_detected = True
            hand = results.multi_hand_landmarks[0]

            index_tip = hand.landmark[8]
            thumb_tip = hand.landmark[4]

            cursor_x = int(
                70 + index_tip.x * (WIDTH - 140)
            )

            cursor_y = int(
                235 + index_tip.y * (HEIGHT - 295)
            )

            cursor_x = max(70, min(WIDTH - 70, cursor_x))
            cursor_y = max(235, min(HEIGHT - 60, cursor_y))

            # Convert normalized landmark distance to approximate screen pixels.
            distance_between_fingers = math.sqrt(
                ((index_tip.x - thumb_tip.x) * WIDTH) ** 2
                + ((index_tip.y - thumb_tip.y) * HEIGHT) ** 2
            )

            pinch_detected = (
                distance_between_fingers < PINCH_THRESHOLD
            )

    # ======================================
    # START MENU
    # ======================================

    if game_state == "menu":
        start_button_rect = draw_start_menu()
        draw_pointer()
        start_music()

        # Finger click: pinch while the pointer is over START GAME.
        if (
            hand_detected
            and pinch_detected
            and not previous_pinch
            and start_button_rect.collidepoint((cursor_x, cursor_y))
        ):
            reset_game()

    # ======================================
    # PLAYING
    # ======================================

    elif game_state == "playing":
        draw_animated_background()

        update_powerups()

        draw_header()
        draw_timer()
        draw_neon_border(screen)
        draw_active_powerups()

        elapsed = get_elapsed_time()

        distance = math.sqrt(
            (cursor_x - block_x) ** 2
            + (cursor_y - block_y) ** 2
        )

        touching = distance < BLOCK_SIZE // 2 + 10

        if hand_detected and touching:
            if block_type == "green":
                points = get_points(1)
                score += points
                update_high_score()

                create_particles(
                    block_x,
                    block_y,
                    NEON_GREEN,
                    25
                )

                play_sound(green_sound)
                spawn_block()

            elif block_type == "gold":
                points = get_points(5)
                score += points
                update_high_score()

                trigger_gold_effect(block_x, block_y)
                play_sound(gold_sound)
                spawn_block()

            elif block_type == "red":
                if shield_active:
                    shield_active = False

                    create_particles(
                        block_x,
                        block_y,
                        NEON_CYAN,
                        40
                    )

                    powerup_message = "SHIELD USED!"
                    powerup_message_end = time.time() + 2

                    spawn_block()
                else:
                    trigger_game_over()

            elif block_type in ("shield", "slow", "double"):
                activate_powerup(block_type)
                spawn_block()

        if game_state == "playing" and elapsed > BLOCK_TIME:
            if block_type == "green":
                trigger_game_over()
            else:
                spawn_block()

        if game_state == "playing":
            draw_block()

        draw_powerup_message()

        update_particles()
        draw_particles()

        draw_bonus_effect()
        draw_pointer()

    # ======================================
    # GAME OVER
    # ======================================

    elif game_state == "game_over":
        draw_animated_background()

        draw_header()
        draw_neon_border(screen)

        update_particles()
        draw_particles()

        draw_pointer()
        draw_game_over()

    # Store pinch state at the end of every frame.
    # The next pinch only counts after the fingers have been released.
    previous_pinch = pinch_detected

    pygame.display.flip()


# ==========================================
# CLEANUP
# ==========================================

pygame.mixer.music.stop()
cap.release()
hands.close()
pygame.quit()
sys.exit()
