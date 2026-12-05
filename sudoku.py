"""Sudoku rules, backtracking solver and unique puzzle generation."""
import random

DIFFICULTIES = {
    4: {'Easy': 6, 'Medium': 8, 'Hard': 10},
    9: {'Beginner': 33, 'Easy': 38, 'Medium': 42, 'Hard': 47,
        'Expert': 51, 'Extreme': 54},
}
DEFAULT_DIFFICULTY = 'Medium'
MIN_UNRESOLVED_AFTER_SINGLES = {'Expert': 1, 'Extreme': 20}


def box_size(n):
    if type(n) is not int or n not in (4, 9):
        raise ValueError('Supported sizes are 4 and 9.')
    return 2 if n == 4 else 3


def candidates(board, row, col):
    n = len(board)
    b = box_size(n)
    used = set(board[row])
    used.update(board[r][col] for r in range(n))
    used.update(board[r][c] for r in range(row // b * b, row // b * b + b)
                for c in range(col // b * b, col // b * b + b))
    return set(range(1, n + 1)) - used


def groups(n):
    """Yield coordinates for every row, column and square box."""
    b = box_size(n)
    for i in range(n):
        yield [(i, c) for c in range(n)]
        yield [(r, i) for r in range(n)]
    for br in range(0, n, b):
        for bc in range(0, n, b):
            yield [(r, c) for r in range(br, br + b) for c in range(bc, bc + b)]


def conflicts(board):
    """Return the coordinates of repeated nonzero symbols."""
    repeated = set()
    for group in groups(len(board)):
        seen = {}
        for r, c in group:
            value = board[r][c]
            if value:
                if value in seen:
                    repeated.update((seen[value], (r, c)))
                else:
                    seen[value] = (r, c)
    return repeated


def valid(board):
    if not isinstance(board, (list, tuple)) or len(board) not in (4, 9):
        return False
    n = len(board)
    return (all(isinstance(row, (list, tuple)) and len(row) == n for row in board)
            and all(type(value) is int and 0 <= value <= n
                    for row in board for value in row)
            and not conflicts(board))


def solutions(board, limit=2):
    """Find at most limit solutions; stop early after detecting ambiguity."""
    if limit <= 0 or not valid(board):
        return []
    work = [list(row) for row in board]
    found = []
    n = len(work)
    b = box_size(n)
    all_values = (1 << n) - 1
    rows, columns, boxes = [0] * n, [0] * n, [0] * n
    empty = []
    for r, row in enumerate(work):
        for c, value in enumerate(row):
            box = (r // b) * b + c // b
            if value:
                bit = 1 << (value - 1)
                rows[r] |= bit
                columns[c] |= bit
                boxes[box] |= bit
            else:
                empty.append((r, c, box))

    def search(depth=0):
        if depth == len(empty):
            found.append([row[:] for row in work])
            return

        best_index, best_mask, best_count = depth, 0, n + 1
        for index in range(depth, len(empty)):
            r, c, box = empty[index]
            mask = all_values & ~(rows[r] | columns[c] | boxes[box])
            count = mask.bit_count()
            if count == 0:
                return
            if count < best_count:
                best_index, best_mask, best_count = index, mask, count

        empty[depth], empty[best_index] = empty[best_index], empty[depth]
        r, c, box = empty[depth]
        while best_mask:
            bit = best_mask & -best_mask
            best_mask ^= bit
            work[r][c] = bit.bit_length()
            rows[r] |= bit
            columns[c] |= bit
            boxes[box] |= bit
            search(depth + 1)
            rows[r] ^= bit
            columns[c] ^= bit
            boxes[box] ^= bit
            if len(found) >= limit:
                break
        work[r][c] = 0
        empty[depth], empty[best_index] = empty[best_index], empty[depth]

    search()
    return found


def unresolved_after_singles(board):
    """Count cells left after applying naked and hidden singles."""
    work = [row[:] for row in board]
    n = len(work)
    units = list(groups(n))
    while True:
        options = {(r, c): candidates(work, r, c)
                   for r in range(n) for c in range(n) if work[r][c] == 0}
        forced = {cell: next(iter(values)) for cell, values in options.items()
                  if len(values) == 1}
        for unit in units:
            positions = {}
            for cell in unit:
                for value in options.get(cell, ()):
                    positions.setdefault(value, []).append(cell)
            for value, cells in positions.items():
                if len(cells) == 1:
                    forced[cells[0]] = value
        if not forced:
            return len(options)
        for (r, c), value in forced.items():
            work[r][c] = value


def generate(n=9, *, seed=None, difficulty=DEFAULT_DIFFICULTY):
    """Shuffle a valid grid, then remove clues only if uniqueness remains."""
    b = box_size(n)
    if difficulty not in DIFFICULTIES[n]:
        raise ValueError(f'Unsupported difficulty for a {n}×{n} board: {difficulty}')
    rng = random.Random(seed)
    target = DIFFICULTIES[n][difficulty]
    minimum = MIN_UNRESOLVED_AFTER_SINGLES.get(difficulty, 0)
    for _ in range(160 if minimum else 8):
        puzzle, answer = _generate_puzzle(n, b, rng, target)
        if sum(row.count(0) for row in puzzle) != target:
            continue
        if not minimum or unresolved_after_singles(puzzle) >= minimum:
            return puzzle, answer
    raise RuntimeError('Could not create a puzzle at this difficulty. Try New game again.')


def _generate_puzzle(n, b, rng, target):

    def shuffled(items):
        return rng.sample(list(items), len(items))
    rows = [g * b + r for g in shuffled(range(b)) for r in shuffled(range(b))]
    cols = [g * b + c for g in shuffled(range(b)) for c in shuffled(range(b))]
    symbols = shuffled(range(1, n + 1))
    answer = [[symbols[(r * b + r // b + c) % n] for c in cols] for r in rows]
    puzzle = [row[:] for row in answer]
    cells = shuffled(range(n * n))
    removed = 0
    for cell in cells:
        r, c = divmod(cell, n)
        value = puzzle[r][c]
        puzzle[r][c] = 0
        if len(solutions(puzzle)) != 1:
            puzzle[r][c] = value
        else:
            removed += 1
        if removed == target:
            break
    return puzzle, answer
