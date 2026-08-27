import serial
import time

import pygame
import sys
import random
import csv
import os
from datetime import datetime

pygame.init()
arduino = serial.Serial("COM4", 9600)
time.sleep(2)  


# ---------------- SETTINGS ----------------

info = pygame.display.Info()

WIDTH = info.current_w
HEIGHT = info.current_h - 70

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.RESIZABLE
)

pygame.display.set_caption("EEG Interview Experiment")
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

font_large = pygame.font.SysFont(None, 70)
font_medium = pygame.font.SysFont(None, 50)

clock = pygame.time.Clock()

# ---------------- LOAD QUESTIONS ----------------

def load_questions(csv_file):
    questions = []
    with open(csv_file, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            questions.append({
                "text": row["text"],
                "difficulty": row["difficulty"],
                "correct_option": row["correct_option"]
            })
    return questions

# ---------------- EXPERIMENT DATA ----------------

participant_id = "P2"

questions = load_questions("dsa_questions.csv")

trial_order = list(range(len(questions)))
random.shuffle(trial_order)

current_question = 0
state = "start"

# Per-trial state timers (used internally for wheel reaction time)
wheel_start_time = 0

current_cue = ""

number_positions = []

# ---------------- EEG CONTINUOUS CLOCK ----------------
# experiment_start_time: set once when participant clicks fixation dot on FIRST trial.
# Never reset. All *_ms values are relative to this.

experiment_start_time = None   # None until first fixation click

# Per-trial EEG timestamps (ms from experiment start)
cue_ms = 0
question_ms = 0
wheel_ms = 0



# ---------------- SAVE CSV ----------------

def save_to_csv(question_text, real_difficulty, correct_option, cue_shown, selected_number,
                reaction_time, t_cue_ms, t_question_ms, t_wheel_ms, t_response_ms):

    if 1 <= selected_number <= 5:
        confidence = 6 - selected_number
    else:
        confidence = selected_number - 5

    file_exists = os.path.isfile("responses.csv")

    with open("responses.csv", "a", newline="") as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "participant_id",
                "trial",
                "cue_shown",
                "real_difficulty",
                "question_text",
                "correct_option",
                "selected_number",
                "confidence_strength",
                "cue_ms",
                "question_ms",
                "wheel_ms",
                "response_ms",
                "reaction_time_ms"
            ])

        writer.writerow([
            participant_id,
            current_question + 1,
            cue_shown,
            real_difficulty,
            question_text,
            correct_option,
            selected_number,
            confidence,
            t_cue_ms,
            t_question_ms,
            t_wheel_ms,
            t_response_ms,
            reaction_time
        ])

# ---------------- DRAW SCREENS ----------------

def draw_fixation():
    screen.fill(BLACK)
    pygame.draw.circle(screen, WHITE, (WIDTH // 2, HEIGHT // 2), 10)


def draw_blank():
    screen.fill(BLACK)


def draw_cue():
    screen.fill(BLACK)
    cue_text = font_large.render(current_cue.upper(), True, WHITE)
    screen.blit(cue_text, (WIDTH // 2 - cue_text.get_width() // 2, HEIGHT // 2 - 50))


def draw_question():
    screen.fill(BLACK)

    q_index = trial_order[current_question]
    question_text = questions[q_index]["text"]

    parts = question_text.split("\n")
    question = parts[0]
    option_a = parts[1]
    option_b = parts[2]

    # Wrap question text
    max_width = WIDTH - 150
    words = question.split()
    question_lines = []
    current_line = ""

    for word in words:
        test_line = current_line + word + " "
        if font_large.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            question_lines.append(current_line)
            current_line = word + " "
    question_lines.append(current_line)

    y = HEIGHT // 4

    for line in question_lines:
        text = font_large.render(line, True, WHITE)
        screen.blit(text, (WIDTH // 2 - text.get_width() // 2, y))
        y += 70

    y += 50

    option_x = WIDTH // 2 - 250

    text_a = font_large.render(option_a, True, WHITE)
    screen.blit(text_a, (option_x, y))
    y += 70

    text_b = font_large.render(option_b, True, WHITE)
    screen.blit(text_b, (option_x, y))
    y += 120

    info_surf = font_medium.render("Click to rate confidence", True, WHITE)
    screen.blit(info_surf, (WIDTH // 2 - info_surf.get_width() // 2, y))


# ---------------- CONFIDENCE WHEEL ----------------

def generate_wheel():
    global number_positions

    number_positions = []
    numbers = list(range(1, 11))
    random.shuffle(numbers)

    center = (WIDTH // 2, HEIGHT // 2)
    radius = 300

    for i, num in enumerate(numbers):
        start_angle = i * 36
        end_angle = start_angle + 36
        mid_angle = start_angle + 18

        vector = pygame.math.Vector2(1, 0).rotate(mid_angle)

        x = center[0] + (radius * 0.72) * vector.x
        y = center[1] + (radius * 0.72) * vector.y

        rect = pygame.Rect(0, 0, 1, 1)
        rect.center = (x, y)

        number_positions.append({
            "num": num,
            "start": start_angle,
            "end": end_angle,
            "rect": rect,
            "slice": i
        })


def draw_wheel():
    screen.fill(BLACK)

    center = (WIDTH // 2, HEIGHT // 2)
    radius = 300
    center_radius = 45

    title = font_medium.render("Confidence Wheel", True, WHITE)
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 150))

    slices = 10
    step = 360 / slices

    for i in range(slices):
        start_angle = i * step
        end_angle = start_angle + step

        color = (220, 220, 220) if i % 2 == 0 else (100, 100, 100)

        points = [center]
        for a in range(int(start_angle), int(end_angle) + 1, 5):
            vec = pygame.math.Vector2(1, 0).rotate(a)
            x = center[0] + radius * vec.x
            y = center[1] + radius * vec.y
            points.append((x, y))

        pygame.draw.polygon(screen, color, points)

    pygame.draw.circle(screen, WHITE, center, radius, 1)

    for i in range(10):
        angle = i * 36
        vec = pygame.math.Vector2(1, 0).rotate(angle)
        x = center[0] + radius * vec.x
        y = center[1] + radius * vec.y
        pygame.draw.line(screen, BLACK, center, (x, y), 1)

    pygame.draw.circle(screen, (180, 180, 180), center, center_radius)
    pygame.draw.circle(screen, BLACK, center, center_radius, 1)

    for slice_data in number_positions:
        num = slice_data["num"]
        rect = slice_data["rect"]
        slice_index = slice_data["slice"]

        text_color = BLACK if slice_index % 2 == 0 else WHITE
        text = font_large.render(str(num), True, text_color)
        text_rect = text.get_rect(center=rect.center)
        screen.blit(text, text_rect)


# ---------------- FINISH SCREEN ----------------

def draw_finish():
    screen.fill(BLACK)

    title = font_large.render("Your Exam is Finished", True, WHITE)
    msg = font_medium.render("Click anywhere to Exit", True, WHITE)

    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 80))
    screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 + 20))


# ---------------- MAIN LOOP ----------------

running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if state == "start":

                mouse_x, mouse_y = event.pos
                center_x = WIDTH // 2
                center_y = HEIGHT // 2
                distance = ((mouse_x - center_x) ** 2 + (mouse_y - center_y) ** 2) ** 0.5

                # Only start if the fixation dot is clicked
                if distance <= 10:
                    arduino.write(b'A') 
                    # Start the continuous experiment clock on the very first trial
                    if experiment_start_time is None:
                        experiment_start_time = pygame.time.get_ticks()

                    state = "cue"
                    current_cue = random.choice(["Easy", "Medium", "Hard"])

                    # Record cue onset relative to experiment start
                    cue_ms = pygame.time.get_ticks() - experiment_start_time

            elif state == "finish":
                running = False

            elif state == "cue":
                arduino.write(b'B')
                state = "question"

                # Record question onset relative to experiment start
                question_ms = pygame.time.get_ticks() - experiment_start_time

            elif state == "question":
                arduino.write(b'C')
                state = "wheel"
                generate_wheel()
                arduino.write(b'D')

                # Record wheel onset (both absolute for reaction time and relative for EEG)
                wheel_start_time = pygame.time.get_ticks()
                wheel_ms = wheel_start_time - experiment_start_time

            elif state == "wheel":

                mouse_x, mouse_y = pygame.mouse.get_pos()
                center_x, center_y = WIDTH // 2, HEIGHT // 2
                dx = mouse_x - center_x
                dy = mouse_y - center_y
                distance = (dx ** 2 + dy ** 2) ** 0.5
                center_radius = 45

                if center_radius < distance <= 300:

                    angle = (pygame.math.Vector2(dx, dy).angle_to((1, 0)) * -1) % 360

                    for slice_data in number_positions:

                        if slice_data["start"] <= angle < slice_data["end"]:

                            num = slice_data["num"]

                            now = pygame.time.get_ticks()

                            # Reaction time: ms from wheel onset to response
                            reaction_time = now - wheel_start_time

                            # Response timestamp relative to experiment start
                            response_ms = now - experiment_start_time

                            q_index = trial_order[current_question]
                            arduino.write(b'R')
                            save_to_csv(
                                questions[q_index]["text"],
                                questions[q_index]["difficulty"],
                                questions[q_index]["correct_option"],
                                current_cue,
                                num,
                                reaction_time,
                                cue_ms,
                                question_ms,
                                wheel_ms,
                                response_ms
                            )

                            current_question += 1

                            if current_question >= len(questions):
                                state = "finish"
                            else:
                                state = "start"

                            break

    # -------- DRAW --------

    if state == "start":
        draw_fixation()

    elif state == "cue":
        draw_cue()

    elif state == "question":
        draw_question()

    elif state == "wheel":
        draw_wheel()

    elif state == "finish":
        draw_finish()

    pygame.display.update()
    clock.tick(60)

pygame.quit()
sys.exit()
