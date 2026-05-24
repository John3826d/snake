#!/usr/bin/env python3
import curses
import json
import random
import time
from pathlib import Path

SCORES_FILE = Path(__file__).parent / "scores.json"

DIRECTIONS = {
    curses.KEY_UP:    (-1,  0),
    curses.KEY_DOWN:  ( 1,  0),
    curses.KEY_LEFT:  ( 0, -1),
    curses.KEY_RIGHT: ( 0,  1),
    ord('k'):         (-1,  0),
    ord('j'):         ( 1,  0),
    ord('h'):         ( 0, -1),
    ord('l'):         ( 0,  1),
    ord('w'):         (-1,  0),
    ord('s'):         ( 1,  0),
    ord('a'):         ( 0, -1),
    ord('d'):         ( 0,  1),
}

OPPOSITES = {(-1,0):(1,0), (1,0):(-1,0), (0,-1):(0,1), (0,1):(0,-1)}


def load_scores():
    try:
        return json.loads(SCORES_FILE.read_text())
    except Exception:
        return []


def save_score(score):
    scores = load_scores()
    scores.append({"score": score, "date": time.strftime("%Y-%m-%d %H:%M")})
    scores.sort(key=lambda x: x["score"], reverse=True)
    SCORES_FILE.write_text(json.dumps(scores[:10], indent=2))
    return scores[:10]


def place_food(snake, height, width):
    body = set(snake)
    while True:
        pos = (random.randint(1, height - 2), random.randint(1, width - 2))
        if pos not in body:
            return pos


def draw_scores_screen(stdscr, scores, last_score):
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    lines = [
        "╔══════════════════════════════╗",
        "║     🏆  MEILLEURS SCORES     ║",
        "╠══════════════════════════════╣",
    ]
    for i, s in enumerate(scores[:8]):
        medal = ["🥇","🥈","🥉"][i] if i < 3 else f" {i+1}."
        line = f"║ {medal}  {s['score']:>5} pts  {s['date']}  ║"
        lines.append(line[:34].ljust(33) + "║")
    lines += [
        "╠══════════════════════════════╣",
        f"║  Votre score : {last_score:>5} pts       ║",
        "╠══════════════════════════════╣",
        "║  [R] Rejouer   [Q] Quitter   ║",
        "╚══════════════════════════════╝",
    ]
    start_y = max(0, h // 2 - len(lines) // 2)
    for i, line in enumerate(lines):
        y = start_y + i
        if y < h:
            stdscr.addstr(y, max(0, w // 2 - 16), line[:w-1])
    stdscr.refresh()

    while True:
        key = stdscr.getch()
        if key in (ord('r'), ord('R')):
            return True
        if key in (ord('q'), ord('Q')):
            return False


def game(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN,  curses.COLOR_BLACK)  # snake
    curses.init_pair(2, curses.COLOR_RED,    curses.COLOR_BLACK)  # food
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # head
    curses.init_pair(4, curses.COLOR_CYAN,   curses.COLOR_BLACK)  # border/ui
    curses.init_pair(5, curses.COLOR_WHITE,  curses.COLOR_BLACK)  # text

    while True:
        stdscr.clear()
        h, w = stdscr.getmaxyx()

        if h < 16 or w < 40:
            stdscr.addstr(0, 0, f"Terminal trop petit ({w}x{h}). Besoin: 40x16.")
            stdscr.refresh()
            stdscr.getch()
            return

        snake = [(h // 2, w // 4 + i) for i in range(4, -1, -1)]
        direction = (0, 1)
        pending_dir = direction
        food = place_food(snake, h, w)
        score = 0
        level = 1
        speed = 0.15

        stdscr.nodelay(True)
        stdscr.timeout(int(speed * 1000))

        while True:
            # Input
            key = stdscr.getch()
            if key == ord('q'):
                return
            if key in DIRECTIONS:
                nd = DIRECTIONS[key]
                if nd != OPPOSITES.get(direction):
                    pending_dir = nd

            # Draw border
            stdscr.attron(curses.color_pair(4))
            stdscr.border()
            stdscr.attroff(curses.color_pair(4))

            # HUD
            hud = f" Score: {score}  Niveau: {level}  [Q] quitter "
            stdscr.attron(curses.color_pair(5))
            stdscr.addstr(0, max(1, w // 2 - len(hud) // 2), hud[:w-2])
            stdscr.attroff(curses.color_pair(5))

            # Draw food
            fy, fx = food
            if 0 < fy < h-1 and 0 < fx < w-1:
                stdscr.attron(curses.color_pair(2) | curses.A_BOLD)
                stdscr.addch(fy, fx, '●')
                stdscr.attroff(curses.color_pair(2) | curses.A_BOLD)

            # Draw snake
            for i, (sy, sx) in enumerate(snake):
                if 0 < sy < h-1 and 0 < sx < w-1:
                    if i == 0:
                        stdscr.attron(curses.color_pair(3) | curses.A_BOLD)
                        stdscr.addch(sy, sx, '◆')
                        stdscr.attroff(curses.color_pair(3) | curses.A_BOLD)
                    else:
                        stdscr.attron(curses.color_pair(1))
                        stdscr.addch(sy, sx, '■')
                        stdscr.attroff(curses.color_pair(1))

            stdscr.refresh()
            time.sleep(speed)

            # Move
            direction = pending_dir
            head_y, head_x = snake[0]
            dy, dx = direction
            new_head = (head_y + dy, head_x + dx)
            ny, nx = new_head

            # Collision: wall
            if not (0 < ny < h-1 and 0 < nx < w-1):
                break

            # Collision: self
            if new_head in snake[1:]:
                break

            snake.insert(0, new_head)

            if new_head == food:
                score += 10 * level
                food = place_food(snake, h, w)
                # Level up every 5 foods
                if len(snake) % 5 == 0:
                    level += 1
                    speed = max(0.05, speed * 0.85)
                    stdscr.timeout(int(speed * 1000))
            else:
                snake.pop()

        # Game over
        stdscr.nodelay(False)
        stdscr.timeout(-1)
        scores = save_score(score)
        if not draw_scores_screen(stdscr, scores, score):
            return


def main():
    curses.wrapper(game)


if __name__ == "__main__":
    main()
