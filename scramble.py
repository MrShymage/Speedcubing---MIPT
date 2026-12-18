"""Генератор скрамблов (перемешивающих последовательностей) для 3x3.

Реальные скрамблы на соревнованиях WCA генерирует случайный алгоритм
с запретом подряд идущих одинаковых граней. Здесь упрощённая версия:
случайные грани без повторов и без трёх одинаковых осей подряд.
"""
import random

FACES = ["U", "D", "L", "R", "F", "B"]
MODIFIERS = ["", "'", "2"]
# оси: U/D - вертикальная ось, L/R - горизонтальная, F/B - глубинная
AXES = {"U": 0, "D": 0, "L": 1, "R": 1, "F": 2, "B": 2}


def generate_scramble(length=20, rng=None):
    """Возвращает скрамбл вида 'R U2 F' D ...'."""
    rng = rng or random
    moves = []
    last_face = None
    last_axis = axis_run = -1
    while len(moves) < length:
        face = rng.choice(FACES)
        if face == last_face:
            continue
        axis = AXES[face]
        if axis == last_axis:
            axis_run += 1
            if axis_run >= 2:      # три хода одной оси подряд — плохо перемешивает
                continue
        else:
            axis_run = 0
        moves.append(face + rng.choice(MODIFIERS))
        last_face, last_axis = face, axis
    return " ".join(moves)
