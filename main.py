import pygame
import random
import sys
import os
from pathlib import Path

# ---------- Config ----------
GRID_SIZE = 4
TILE_SIZE = 110
TILE_GAP = 12
BOARD_MARGIN = 20
HEADER_H = 120
WIDTH = BOARD_MARGIN*2 + GRID_SIZE*TILE_SIZE + (GRID_SIZE-1)*TILE_GAP
HEIGHT = HEADER_H + BOARD_MARGIN + GRID_SIZE*TILE_SIZE + (GRID_SIZE-1)*TILE_GAP
FPS = 60

TITLE = "2048 (Arrow Keys or WASD | R = New Game | Esc = Quit)"
FONT_NAME = "arial"
SAVE_FILE = Path.home() / ".py2048_best.txt"

BG_COLOR = (250, 248, 239)
GRID_BG = (187, 173, 160)
EMPTY_TILE = (205, 193, 180)
TEXT_DARK = (119, 110, 101)
TEXT_LIGHT = (249, 246, 242)

TILE_COLORS = {
    0:  (205, 193, 180),
    2:  (238, 228, 218),
    4:  (237, 224, 200),
    8:  (242, 177, 121),
    16: (245, 149, 99),
    32: (246, 124, 95),
    64: (246, 94, 59),
    128: (237, 207, 114),
    256: (237, 204, 97),
    512: (237, 200, 80),
    1024:(237, 197, 63),
    2048:(237, 194, 46),
    4096:(60,  58,  50),
}

# ---------- Game Logic ----------
def new_board():
    board = [[0]*GRID_SIZE for _ in range(GRID_SIZE)]
    add_random_tile(board)
    add_random_tile(board)
    return board

def add_random_tile(board):
    empties = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE) if board[r][c] == 0]
    if not empties:
        return False
    r, c = random.choice(empties)
    board[r][c] = 4 if random.random() < 0.1 else 2
    return True

def compress(row):
    row = [x for x in row if x != 0]
    row += [0]*(GRID_SIZE - len(row))
    return row

def merge(row):
    score_gain = 0
    for i in range(GRID_SIZE-1):
        if row[i] != 0 and row[i] == row[i+1]:
            row[i] *= 2
            score_gain += row[i]
            row[i+1] = 0
    return row, score_gain

def move_left(board):
    moved = False
    score_gain_total = 0
    new_board = []
    for r in range(GRID_SIZE):
        row = compress(board[r][:])
        row, gain = merge(row)
        row = compress(row)
        if row != board[r]:
            moved = True
        score_gain_total += gain
        new_board.append(row)
    return new_board, moved, score_gain_total

def transpose(board):
    return [list(x) for x in zip(*board)]

def reverse_rows(board):
    return [list(reversed(r)) for r in board]

def move_right(board):
    rev = reverse_rows(board)
    moved_board, moved, gain = move_left(rev)
    return reverse_rows(moved_board), moved, gain

def move_up(board):
    tr = transpose(board)
    moved_board, moved, gain = move_left(tr)
    return transpose(moved_board), moved, gain

def move_down(board):
    tr = transpose(board)
    moved_board, moved, gain = move_right(tr)
    return transpose(moved_board), moved, gain

def can_move(board):
    # Empty space?
    if any(0 in row for row in board):
        return True
    # Adjacent matches horizontally
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE-1):
            if board[r][c] == board[r][c+1]:
                return True
    # Adjacent matches vertically
    for c in range(GRID_SIZE):
        for r in range(GRID_SIZE-1):
            if board[r][c] == board[r+1][c]:
                return True
    return False

# ---------- Persistence ----------
def load_best():
    try:
        if SAVE_FILE.exists():
            return int(SAVE_FILE.read_text().strip())
    except Exception:
        pass
    return 0

def save_best(best):
    try:
        SAVE_FILE.write_text(str(best))
    except Exception:
        pass

# ---------- Rendering ----------
def draw_round_rect(surface, rect, color, radius=10):
    pygame.draw.rect(surface, color, rect, border_radius=radius)

def draw_header(screen, font_big, font_small, score, best):
    title = font_big.render("2048", True, TEXT_DARK)
    screen.blit(title, (BOARD_MARGIN, BOARD_MARGIN))

    # Score boxes
    def draw_box(label, value, x):
        w, h = 120, 60
        rect = pygame.Rect(x, BOARD_MARGIN, w, h)
        draw_round_rect(screen, rect, (187, 173, 160), 8)
        lbl = font_small.render(label, True, TEXT_LIGHT)
        val = font_small.render(str(value), True, TEXT_LIGHT)
        screen.blit(lbl, (rect.centerx - lbl.get_width()/2, rect.y + 8))
        screen.blit(val, (rect.centerx - val.get_width()/2, rect.y + 30))

    draw_box("SCORE", score, WIDTH - BOARD_MARGIN - 120)
    draw_box("BEST", best, WIDTH - BOARD_MARGIN - 120*2 - 10)

def draw_board(screen, board, font_num):
    # Grid background
    grid_rect = pygame.Rect(BOARD_MARGIN, HEADER_H, WIDTH - 2*BOARD_MARGIN, HEIGHT - HEADER_H - BOARD_MARGIN)
    draw_round_rect(screen, grid_rect, GRID_BG, 12)

    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            x = BOARD_MARGIN + c*(TILE_SIZE + TILE_GAP)
            y = HEADER_H + r*(TILE_SIZE + TILE_GAP)
            val = board[r][c]
            color = TILE_COLORS.get(val, TILE_COLORS[4096] if val >= 4096 else (60,58,50))
            tile_rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
            draw_round_rect(screen, tile_rect, color, 6)

            if val != 0:
                text_color = TEXT_DARK if val <= 4 else TEXT_LIGHT
                # Dynamic font size
                size = 48
                if val >= 1024:
                    size = 36
                elif val >= 128:
                    size = 42
                font_dynamic = pygame.font.SysFont(FONT_NAME, size, bold=True)
                label = font_dynamic.render(str(val), True, text_color)
                screen.blit(label, (x + (TILE_SIZE - label.get_width())/2,
                                    y + (TILE_SIZE - label.get_height())/2))

def draw_game_over(screen, font_big, font_small, won=False):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((238, 228, 218, 200))
    screen.blit(overlay, (0, 0))

    msg = "You win!" if won else "Game Over!"
    label = font_big.render(msg, True, TEXT_DARK)
    info = font_small.render("Press R for New Game or Esc to Quit", True, TEXT_DARK)
    screen.blit(label, (WIDTH/2 - label.get_width()/2, HEIGHT/2 - 40))
    screen.blit(info, (WIDTH/2 - info.get_width()/2, HEIGHT/2 + 10))

# ---------- Main ----------
def main():
    pygame.init()
    pygame.display.set_caption(TITLE)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font_big = pygame.font.SysFont(FONT_NAME, 56, bold=True)
    font_small = pygame.font.SysFont(FONT_NAME, 20, bold=True)
    font_num = pygame.font.SysFont(FONT_NAME, 48, bold=True)

    board = new_board()
    score = 0
    best = max(load_best(), 0)
    game_over = False
    won = False

    def do_move(direction):
        nonlocal board, score, game_over, won, best
        if direction == "left":
            nb, moved, gain = move_left(board)
        elif direction == "right":
            nb, moved, gain = move_right(board)
        elif direction == "up":
            nb, moved, gain = move_up(board)
        elif direction == "down":
            nb, moved, gain = move_down(board)
        else:
            return

        if moved:
            board = nb
            score += gain
            best = max(best, score)
            add_random_tile(board)
            if any(2048 in row for row in board):
                won = True
            if not can_move(board):
                game_over = True
                save_best(best)

    running = True
    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_best(best)
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE,):
                    save_best(best)
                    running = False
                if event.key in (pygame.K_r,):
                    # New game
                    board = new_board()
                    score = 0
                    game_over = False
                    won = False
                if not game_over:
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        do_move("left")
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        do_move("right")
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        do_move("up")
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        do_move("down")

        screen.fill(BG_COLOR)
        draw_header(screen, font_big, font_small, score, best)
        draw_board(screen, board, font_num)
        if game_over or won:
            draw_game_over(screen, font_big, font_small, won)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
