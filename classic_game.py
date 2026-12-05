"""MySudoku: a local desktop game. Run with python main.py."""
import copy
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageOps, PngImagePlugin
from sudoku import (DEFAULT_DIFFICULTY, DIFFICULTIES, box_size, candidates,
                    conflicts, generate, solutions, valid)
from stickers import AVATAR_VERSION, find_face, make_sticker, round_avatar

DATA = Path.home() / '.mysudoku'
MAX_MISTAKES = 3
GAME_OVER = 'Game over. Choose New game to play again.'
BACKGROUND = '#eef3f2'
INK = '#192f35'
TEAL = '#17625b'
DEFAULT_CAT_DIR = Path(__file__).resolve().parent / 'assets' / 'default-cats'
DEFAULT_CATS = (
    '1-orange-tabby.png', '2-bombay.png', '3-white-persian.png',
    '4-siamese.png', '5-calico.png', '6-british-shorthair.png',
    '7-bengal.png', '8-maine-coon.png', '9-scottish-fold.png',
)
# Soft colors inspired by the user's two design reference screenshots.
COLORS = ['#e8c35a', '#69bbb6', '#dd9295', '#a7c6e0', '#91a2d1',
          '#aa93d2', '#edb0cc', '#aed295', '#efb184']
BOX_COLORS = ['#fff9e8', '#eff9f6', '#fff0f0', '#f0f6fc', '#f2f1fb',
              '#f8f0fc', '#fff1f6', '#f1f8eb', '#fff4e9']


def save_json(filename, state):
    """Replace a save only after writing the entire new file."""
    DATA.mkdir(parents=True, exist_ok=True)
    file = NamedTemporaryFile(mode='w', encoding='utf-8', dir=DATA, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            json.dump(state, file)
        temporary.replace(DATA / filename)
    finally:
        temporary.unlink(missing_ok=True)


class MySudoku:
    def __init__(self, root):
        self.root = root
        root.title('MySudoku — Your own characters')
        root.configure(bg=BACKGROUND)
        self.size = tk.IntVar(value=9)
        self.level = tk.StringVar(value=DEFAULT_DIFFICULTY)
        self.characters = tk.BooleanVar(value=True)
        self.note_mode = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Choose a cell, then choose a character.')
        self.selected = None
        self.history = []
        self.custom = {}
        self.notes = {}
        self.images = []
        self.marked_conflicts = set()
        self.remaining_labels = {}
        self.character_window = None
        self.build_ui()
        self.load_settings()
        if not self.load_game():
            self.new_game(confirm=False)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.bind('<Key>', self.on_key)

    def build_ui(self):
        # Standard Tkinter widgets keep the interface easy to edit.
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', font=('Arial', 11), foreground=INK)
        style.configure('TFrame', background=BACKGROUND)
        style.configure('TLabel', background=BACKGROUND)
        style.configure('Title.TLabel', font=('Arial', 27, 'bold'))
        style.configure('Small.TLabel', font=('Arial', 10), foreground='#475f63')
        style.configure('TButton', background='white', bordercolor='#cedbd9', padding=(10, 7))
        style.map('TButton', background=[('active', '#dcece9')])
        style.configure('Accent.TButton', background=TEAL, foreground='white')
        style.map('Accent.TButton', background=[('active', '#104b46')])
        style.configure('View.Toolbutton', background='white', bordercolor='#b8ceca',
                        font=('Arial', 12, 'bold'), padding=(14, 7), relief='flat')
        style.map('View.Toolbutton',
                  background=[('selected', TEAL), ('active', '#dcece9')],
                  foreground=[('selected', 'white')])
        style.configure('TCheckbutton', background=BACKGROUND, padding=3)
        style.map('TCheckbutton', background=[('active', BACKGROUND)])
        style.configure('Card.TFrame', background='white')
        style.configure('Count.TLabel', background='white', foreground='#475f63', font=('Arial', 9))
        style.configure('Symbol.TButton', background='#edf5f4', font=('Arial', 15, 'bold'),
                        padding=(4, 4))
        for name, bg, fg in [('Ready', '#d8eee5', '#174a39'),
                             ('Low', '#fff0cb', '#704500'),
                             ('Lost', '#ffe1df', '#852821')]:
            style.configure(f'{name}.Chance.TLabel', background=bg, foreground=fg,
                            font=('Arial', 14, 'bold'), padding=(12, 6))
        style.configure('Status.TLabel', background='#dfece9', font=('Arial', 11),
                        padding=(10, 6))
        style.configure('Error.Status.TLabel', background='#ffe1df', foreground='#852821',
                        font=('Arial', 11, 'bold'), padding=(10, 6))

        outer = ttk.Frame(self.root, padding=(18, 12))
        outer.pack(anchor='n')
        header = ttk.Frame(outer)
        header.pack(fill='x', pady=(0, 10))
        ttk.Label(header, text='MySudoku', style='Title.TLabel').pack(side='left')
        ttk.Button(header, text='My characters', command=self.customize).pack(side='right')

        top = ttk.Frame(outer)
        top.pack(fill='x')
        ttk.Label(top, text='Board').pack(side='left')
        size_picker = ttk.Combobox(top, textvariable=self.size, values=[4, 9],
                                   state='readonly', width=3)
        size_picker.pack(side='left', padx=6)
        size_picker.bind('<<ComboboxSelected>>', self.update_levels)
        self.level_picker = ttk.Combobox(top, textvariable=self.level,
                                         values=tuple(DIFFICULTIES[9]),
                                         state='readonly', width=8)
        self.level_picker.pack(side='left', padx=(0, 6))
        ttk.Button(top, text='New game', style='Accent.TButton', command=self.new_game).pack(side='left')

        view = ttk.Frame(top)
        view.pack(side='right')
        for label, value in [('Numbers', False), ('Characters', True)]:
            ttk.Radiobutton(view, text=label, value=value, variable=self.characters,
                            style='View.Toolbutton', command=self.toggle_view).pack(side='left', padx=1)

        summary = ttk.Frame(outer)
        summary.pack(fill='x', pady=(9, 7))
        self.progress_label = ttk.Label(summary, style='Small.TLabel')
        self.progress_label.pack(side='left')
        self.chance_label = ttk.Label(summary)
        self.chance_label.pack(side='right')

        board_card = tk.Frame(outer, bg='white', padx=8, pady=8,
                              highlightbackground='#bdcecd', highlightthickness=1)
        board_card.pack()
        self.canvas = tk.Canvas(board_card, width=504, height=504, bg='white', highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind('<Button-1>', self.select_cell)
        controls = ttk.Frame(outer)
        controls.pack(fill='x', pady=5)
        for name, action in [('Undo', self.undo), ('Erase', lambda: self.enter(0)),
                             ('Check', self.check), ('Hint', self.hint)]:
            ttk.Button(controls, text=name, command=action).pack(side='left', expand=True, fill='x', padx=2)
        ttk.Checkbutton(controls, text='Notes', variable=self.note_mode).pack(side='left', padx=6)

        self.palette = ttk.Frame(outer, style='Card.TFrame', padding=6)

        bottom = ttk.Frame(outer)
        bottom.pack(fill='x', pady=(8, 0))
        self.status_label = ttk.Label(bottom, textvariable=self.status, wraplength=390,
                                      style='Status.TLabel')
        self.status_label.pack(side='left', fill='x', expand=True, padx=(0, 6))
        ttk.Button(bottom, text='Save', command=self.save_game).pack(side='right')

        self.palette.pack(fill='x')

        ttk.Label(outer, text='1–9: enter   ·   N: notes   ·   arrows: move   ·   Ctrl+Z: undo',
                  style='Small.TLabel').pack(pady=(8, 0))

    def load_settings(self):
        try:
            settings = json.loads((DATA / 'characters.json').read_text())
            if not isinstance(settings, dict):
                raise ValueError('Invalid character settings')
            self.custom = {str(i): f'character_{i}.png' for i in range(1, 10)
                           if settings.get(str(i)) == f'character_{i}.png'}
        except (OSError, ValueError):
            self.custom = {}

    def make_images(self):
        self.images = []
        self.small_images = []
        side = int(504 / self.n) - 12
        for value in range(1, self.n + 1):
            avatar = self.load_character(value)
            if avatar is not None:
                diameter = int(504 / self.n) - 6
                picture = ImageOps.contain(avatar, (diameter, diameter), Image.Resampling.LANCZOS)
                preview = ImageOps.contain(avatar, (28, 28), Image.Resampling.LANCZOS)
                if str(value) in self.custom:
                    picture = picture.filter(ImageFilter.UnsharpMask(radius=.8, percent=80, threshold=3))
            else:
                picture = Image.new('RGBA', (side, side))
                d = ImageDraw.Draw(picture)
                # Simple original cat faces: ears, head, eyes and a small nose.
                color = COLORS[value - 1]
                d.polygon([(side*.13, side*.48), (side*.12, side*.08),
                           (side*.43, side*.28)], fill=color)
                d.polygon([(side*.57, side*.28), (side*.88, side*.08),
                           (side*.87, side*.48)], fill=color)
                d.ellipse((side*.08, side*.23, side*.92, side*.89), fill=color)
                eye = max(2, side // 22)
                for x in (side*.34, side*.66):
                    d.ellipse((x-eye, side*.5-eye, x+eye, side*.5+eye), fill='#47404b')
                d.polygon([(side*.46, side*.6), (side*.54, side*.6),
                           (side*.5, side*.65)], fill='#886666')
                preview = ImageOps.contain(picture, (28, 28), Image.Resampling.LANCZOS)
            self.images.append(ImageTk.PhotoImage(picture))
            self.small_images.append(ImageTk.PhotoImage(preview))

    def load_character(self, value):
        name = self.custom.get(str(value))
        if name is not None:
            try:
                with Image.open(DATA / name) as source:
                    version = source.info.get('sticker_style')
                    avatar = ImageOps.exif_transpose(source).convert('RGBA')
                if version != AVATAR_VERSION:
                    avatar = round_avatar(avatar, find_face(avatar))
                return avatar
            except (OSError, ValueError, Image.DecompressionBombError):
                pass

        try:
            with Image.open(DEFAULT_CAT_DIR / DEFAULT_CATS[value - 1]) as source:
                return source.convert('RGBA')
        except (OSError, ValueError, Image.DecompressionBombError):
            return None

    def update_levels(self, event=None):
        levels = DIFFICULTIES[self.size.get()]
        self.level_picker.configure(values=tuple(levels))
        if self.level.get() not in levels:
            self.level.set(DEFAULT_DIFFICULTY)

    def new_game(self, confirm=True):
        if confirm and not messagebox.askyesno('New game', 'Replace the current puzzle?'):
            self.size.set(self.n)
            self.level.set(self.difficulty)
            self.update_levels()
            return
        n = self.size.get()
        difficulty = self.level.get()
        self.status.set('Creating a puzzle with exactly one solution…')
        self.root.update_idletasks()
        try:
            givens, answer = generate(n, difficulty=difficulty)
        except RuntimeError as error:
            self.status.set(str(error))
            return
        self.n, self.difficulty = n, difficulty
        self.givens, self.answer = givens, answer
        self.board = copy.deepcopy(self.givens)
        self.mistakes = 0
        self.notes = {}
        self.history = []
        self.selected = None
        self.marked_conflicts.clear()
        self.note_mode.set(False)
        self.make_images()
        self.refresh()
        if self.save_game():
            self.status.set('New puzzle ready. Choose a cell and a symbol.')

    def toggle_view(self):
        self.refresh()
        self.save_game()

    def refresh(self):
        for child in self.palette.winfo_children():
            child.destroy()
        self.remaining_labels = {}
        # Palette icons stay small even on the larger 4x4 cells.
        for value in range(1, self.n + 1):
            frame = ttk.Frame(self.palette, style='Card.TFrame')
            frame.pack(side='left', expand=True, fill='x')
            if self.characters.get():
                image = self.small_images[value - 1]
                button = ttk.Button(frame, image=image, style='Symbol.TButton', command=lambda v=value: self.enter(v))
            else:
                button = ttk.Button(frame, text=str(value), width=2, style='Symbol.TButton',
                                    command=lambda v=value: self.enter(v))
            button.pack(fill='x', padx=1)
            label = ttk.Label(frame, style='Count.TLabel', anchor='center')
            label.pack(fill='x')
            self.remaining_labels[value] = label
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        cell = 504 / self.n
        b = box_size(self.n)
        selected_value = 0
        if self.selected:
            sr, sc = self.selected
            selected_value = self.board[sr][sc]
        for r in range(self.n):
            for c in range(self.n):
                x, y = c * cell, r * cell
                value = self.board[r][c]
                # Pale square boxes preserve normal Sudoku rules.
                if self.characters.get():
                    color = BOX_COLORS[(r // b) * b + c // b]
                else:
                    color = '#f2f8f7' if (r // b + c // b) % 2 else '#ffffff'
                if self.selected:
                    sr, sc = self.selected
                    if r == sr or c == sc or (r // b, c // b) == (sr // b, sc // b):
                        color = '#e3efed'
                    if selected_value and value == selected_value:
                        color = '#cce9e2'
                    if self.selected == (r, c):
                        color = '#b7ddd4'
                if (r, c) in self.marked_conflicts:
                    color = '#ffe0dd'
                self.canvas.create_rectangle(x, y, x+cell, y+cell, fill=color, outline='')
                if value:
                    if self.characters.get():
                        self.canvas.create_image(x+cell/2, y+cell/2, image=self.images[value-1])
                        badge_x, badge_y = x + cell - 10, y + cell - 10
                        self.canvas.create_oval(badge_x-7, badge_y-7, badge_x+7, badge_y+7,
                                                outline='', fill='#ffffff')
                        self.canvas.create_text(badge_x, badge_y, text=value,
                                                font=('Arial', 9, 'bold'), fill=INK)
                        if self.givens[r][c]:
                            self.canvas.create_oval(x+5, y+5, x+8, y+8, fill='#9695a0', outline='')
                    else:
                        self.canvas.create_text(x+cell/2, y+cell/2, text=value,
                                                font=('Arial', int(cell*.44), 'bold'),
                                                fill=INK if self.givens[r][c] else '#126a60')
                else:
                    for v in self.notes.get(f'{r},{c}', []):
                        nr, nc = divmod(v-1, b)
                        self.canvas.create_text(x+(nc+.5)*cell/b, y+(nr+.5)*cell/b,
                                                text=v, fill='#7c8390', font=('Arial', int(cell/b*.42)))
        for i in range(self.n+1):
            width = 3 if i % b == 0 else 1
            color = '#426067' if i % b == 0 else '#c9d9d8'
            self.canvas.create_line(i*cell, 0, i*cell, 504, width=width, fill=color)
            self.canvas.create_line(0, i*cell, 504, i*cell, width=width, fill=color)
        outlined = self.marked_conflicts.copy()
        if self.selected is not None:
            outlined.add(self.selected)
        for r, c in outlined:
            x, y = c * cell, r * cell
            self.canvas.create_rectangle(x+2, y+2, x+cell-2, y+cell-2,
                                         outline='#b13c34' if (r, c) in self.marked_conflicts else TEAL,
                                         width=2)

        filled = sum(value != 0 for row in self.board for value in row)
        self.progress_label.configure(
            text=f'{self.n} × {self.n}   ·   {self.difficulty}   ·   {filled} / {self.n*self.n} cells filled')
        chances = MAX_MISTAKES - self.mistakes
        chance_style = {3: 'Ready', 2: 'Low', 1: 'Lost', 0: 'Lost'}[chances]
        dots = '●' * chances + '○' * self.mistakes
        self.chance_label.configure(text=f'{dots}   Chances {chances} / {MAX_MISTAKES}',
                                    style=f'{chance_style}.Chance.TLabel')
        self.status_label.configure(
            style='Error.Status.TLabel' if self.marked_conflicts or not chances else 'Status.TLabel')
        for value, label in self.remaining_labels.items():
            count = sum(row.count(value) for row in self.board)
            prefix = f'{value} · ' if self.characters.get() else ''
            label.configure(text=f'{prefix}{max(0, self.n-count)} left')

    def select_cell(self, event):
        r, c = int(event.y / (504/self.n)), int(event.x / (504/self.n))
        if 0 <= r < self.n and 0 <= c < self.n:
            self.selected = (r, c)
            self.root.focus_set()
            self.draw()

    def remember(self):
        self.history.append((copy.deepcopy(self.board), copy.deepcopy(self.notes)))
        self.history = self.history[-200:]

    def game_is_over(self):
        if self.mistakes < MAX_MISTAKES:
            return False
        self.status.set(GAME_OVER)
        return True

    def enter(self, value):
        if self.game_is_over():
            return
        if self.selected is None:
            self.status.set('Choose a cell first.')
            return
        r, c = self.selected
        if self.givens[r][c]:
            self.status.set('This is a starting clue. Choose an empty editable cell.')
            return
        if not 0 <= value <= self.n:
            return
        key = f'{r},{c}'
        if self.note_mode.get() and value:
            if self.board[r][c]:
                self.status.set('Erase this value before adding notes.')
                return
            self.remember()
            values = set(self.notes.get(key, []))
            if value in values:
                values.remove(value)
            else:
                values.add(value)
            self.notes[key] = sorted(values)
        else:
            if value and value != self.answer[r][c]:
                self.mistakes += 1
                self.marked_conflicts = {(r, c)}
                self.draw()
                chances = MAX_MISTAKES - self.mistakes
                notice = (f'Incorrect entry. Chances left: {chances} / {MAX_MISTAKES}.'
                          if chances else f'Incorrect entry. {GAME_OVER}')
                saved = self.save_game()
                self.status.set(notice if saved else f'{notice} Progress could not be saved.')
                return
            if value == self.board[r][c] and not self.notes.get(key):
                return
            self.remember()
            self.board[r][c] = value
            self.notes.pop(key, None)
        self.marked_conflicts.clear()
        self.draw()
        if not self.save_game():
            return
        if all(all(row) for row in self.board) and valid(self.board):
            self.status.set('Congratulations! You completed the puzzle!')
        else:
            self.status.set('Move saved. Notes use the numbers in the character order.')

    def undo(self):
        if self.game_is_over():
            return
        if self.history:
            self.board, self.notes = self.history.pop()
            self.marked_conflicts.clear()
            self.draw()
            if self.save_game():
                self.status.set('Last move undone.')
        else:
            self.status.set('No move to undo.')

    def has_wrong_entry(self):
        # The givens have one solution, so matching it is enough to check progress.
        return any(value and value != self.answer[r][c]
                   for r, row in enumerate(self.board) for c, value in enumerate(row))

    def check(self):
        if self.game_is_over():
            return
        self.marked_conflicts = conflicts(self.board)
        self.draw()
        if self.marked_conflicts:
            self.status.set('A row, column or box contains a repeated character.')
        elif self.has_wrong_entry():
            self.status.set('No repeated characters, but these entries cannot finish this puzzle.')
        elif any(0 in row for row in self.board):
            self.status.set('The current entries are valid. Keep going!')
        else:
            self.status.set('Congratulations! Puzzle complete!')

    def hint(self):
        if self.game_is_over():
            return
        if self.has_wrong_entry():
            self.status.set('Correct or undo a wrong entry before asking for a hint.')
            return
        for r in range(self.n):
            for c in range(self.n):
                if self.board[r][c] == 0 and len(candidates(self.board, r, c)) == 1:
                    self.selected = (r, c)
                    self.draw()
                    self.status.set(f'Row {r+1}, column {c+1}: only character {self.answer[r][c]} fits the row, column and box.')
                    return
        for r in range(self.n):
            for c in range(self.n):
                if self.board[r][c] == 0:
                    self.selected = (r, c)
                    self.draw()
                    self.status.set(f'Solver hint: row {r+1}, column {c+1} is character {self.answer[r][c]}.')
                    return
        self.status.set('The puzzle is already complete.')

    def on_key(self, event):
        if event.state & 4 and event.keysym.lower() == 'z':
            self.undo()
        elif event.char in '123456789' and event.char and int(event.char) <= self.n:
            self.enter(int(event.char))
        elif event.keysym in ('BackSpace', 'Delete'):
            self.enter(0)
        elif event.keysym.lower() == 'n':
            self.note_mode.set(not self.note_mode.get())
        elif event.keysym in ('Up', 'Down', 'Left', 'Right'):
            r, c = self.selected or (0, 0)
            dr, dc = {'Up': (-1, 0), 'Down': (1, 0), 'Left': (0, -1), 'Right': (0, 1)}[event.keysym]
            self.selected = ((r+dr) % self.n, (c+dc) % self.n)
            self.draw()

    def save_game(self):
        try:
            state = dict(size=self.n, givens=self.givens, board=self.board,
                         notes=self.notes, characters=self.characters.get(),
                         mistakes=self.mistakes, difficulty=self.difficulty)
            save_json('progress.json', state)
            self.status.set(GAME_OVER if self.mistakes == MAX_MISTAKES else 'Game saved.')
            return True
        except OSError as error:
            self.status.set(f'Could not save: {error}')
            return False

    def load_game(self):
        try:
            state = json.loads((DATA / 'progress.json').read_text(encoding='utf-8'))
            if not isinstance(state, dict):
                return False
            mistakes = state.get('mistakes', 0)
            if type(mistakes) is not int or not 0 <= mistakes <= MAX_MISTAKES:
                return False
            n = state['size']
            box_size(n)
            givens, board = state['givens'], state['board']
            if len(givens) != n or len(board) != n or not valid(givens):
                return False
            if any(len(row) != n for row in board):
                return False
            for r in range(n):
                for c in range(n):
                    v = board[r][c]
                    if type(v) is not int or not 0 <= v <= n:
                        return False
                    if givens[r][c] and v != givens[r][c]:
                        return False
            answers = solutions(givens)
            if len(answers) != 1:
                return False
            notes = state.get('notes', {})
            if not isinstance(notes, dict):
                return False
            for key, values in notes.items():
                r, c = map(int, key.split(','))
                if not (0 <= r < n and 0 <= c < n) or not isinstance(values, list):
                    return False
                if (key != f'{r},{c}' or (values and board[r][c])
                        or any(type(v) is not int or not 1 <= v <= n for v in values)):
                    return False
            self.n, self.givens, self.board = n, givens, board
            self.answer = answers[0]
            self.mistakes = mistakes
            self.notes = notes
            self.history.clear()
            self.marked_conflicts.clear()
            difficulty = state.get('difficulty')
            self.difficulty = (difficulty if isinstance(difficulty, str)
                               and difficulty in DIFFICULTIES[n] else DEFAULT_DIFFICULTY)
            self.size.set(n)
            self.level.set(self.difficulty)
            self.update_levels()
            self.characters.set(bool(state.get('characters', True)))
            self.make_images()
            self.refresh()
            if not self.game_is_over():
                self.status.set('Your saved game has been restored.')
            return True
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            return False

    def customize(self):
        if self.character_window is not None and self.character_window.winfo_exists():
            self.character_window.lift()
            return

        window = tk.Toplevel(self.root, background=BACKGROUND)
        self.character_window = window
        window.title('My characters')
        window.transient(self.root)
        window.resizable(False, False)
        window.bind('<Escape>', lambda event: window.destroy())

        panel = ttk.Frame(window, padding=20)
        panel.pack()
        ttk.Label(panel, text='My characters', style='Title.TLabel').pack(anchor='w')
        ttk.Label(panel, text='Choose a PNG or JPG for each symbol.',
                  style='Small.TLabel').pack(anchor='w', pady=(3, 12))

        remove_background = tk.BooleanVar(window, value=False)
        ttk.Checkbutton(panel, text='Remove background from person photos',
                        variable=remove_background).pack(anchor='w', pady=(0, 6))

        cards = ttk.Frame(panel)
        cards.pack(fill='x')
        previews = []
        buttons = []

        def refresh_cards():
            for index, (preview, button) in enumerate(zip(previews, buttons)):
                custom = str(index + 1) in self.custom
                preview.configure(image=self.small_images[index],
                                  text='Custom image' if custom else 'Default cat')
                button.configure(text='Replace image' if custom else 'Import image')

        def change_image(value):
            self.import_image(value, parent=window, remove_background=remove_background.get(),
                              on_saved=refresh_cards)

        def restore_defaults():
            self.reset_images(parent=window)
            refresh_cards()

        columns = 2 if self.n == 4 else 3
        for column in range(columns):
            cards.columnconfigure(column, uniform='characters', weight=1)
        for index in range(self.n):
            value = index + 1
            row, column = divmod(index, columns)
            card = ttk.Frame(cards, style='Card.TFrame', padding=(10, 8))
            card.grid(row=row, column=column, sticky='nsew', padx=4, pady=4)
            ttk.Label(card, text=f'Symbol {value}', background='white',
                      font=('Arial', 12, 'bold')).pack()
            preview = ttk.Label(card, background='white', compound='top', anchor='center')
            preview.pack(pady=(5, 6))
            previews.append(preview)
            button = ttk.Button(card, width=13, command=lambda v=value: change_image(v),
                                style='Symbol.TButton')
            button.pack(fill='x')
            buttons.append(button)
        refresh_cards()

        ttk.Label(panel, text='Use images you own or have permission to use.',
                  style='Small.TLabel').pack(anchor='w', pady=(10, 8))
        footer = ttk.Frame(panel)
        footer.pack(fill='x')
        ttk.Button(footer, text='Restore defaults', command=restore_defaults).pack(side='left')
        ttk.Button(footer, text='Done', style='Accent.TButton',
                   command=window.destroy).pack(side='right')

        window.grab_set()
        buttons[0].focus_set()

    def import_image(self, value, parent=None, *, remove_background=False, on_saved=None):
        parent = parent or self.root
        name = filedialog.askopenfilename(parent=parent,
                                          filetypes=[('PNG / JPG images', '*.png *.jpg *.jpeg')])
        if not name:
            return

        if remove_background:
            self.process_cutout(name, value, parent, on_saved)
            return
        try:
            self.store_sticker(value, make_sticker(name))
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            messagebox.showerror('Image import failed', str(error), parent=parent)
        else:
            if on_saved is not None:
                on_saved()

    def process_cutout(self, path, value, parent, on_saved):
        """Run the model without blocking the Tk event loop."""
        progress = tk.Toplevel(parent, background=BACKGROUND)
        progress.title('Creating sticker')
        progress.transient(parent)
        progress.resizable(False, False)
        ttk.Label(progress, text='Removing background…', padding=(20, 12)).pack()
        ttk.Label(progress, text='The first use may download the model.',
                  style='Small.TLabel', padding=(20, 0, 20, 12)).pack()
        result = Queue()

        def cancel():
            progress.destroy()
            if parent.winfo_exists():
                parent.grab_set()

        ttk.Button(progress, text='Cancel', command=cancel).pack(pady=(0, 12))
        progress.protocol('WM_DELETE_WINDOW', cancel)
        progress.grab_set()

        def prepare():
            try:
                result.put((make_sticker(path, remove_background=True), None))
            except Exception as error:
                result.put((None, str(error)))

        def check_result():
            try:
                picture, error = result.get_nowait()
            except Empty:
                progress.after(100, check_result)
                return
            cancel()
            if error is not None:
                messagebox.showerror('Background removal failed',
                                     f'{error}\n\nYou can import again with background removal off.',
                                     parent=parent)
                return
            try:
                self.store_sticker(value, picture)
            except OSError as error:
                messagebox.showerror('Image import failed', str(error), parent=parent)
            else:
                if on_saved is not None:
                    on_saved()

        Thread(target=prepare, daemon=True).start()
        progress.after(100, check_result)

    def store_sticker(self, value, picture):
        DATA.mkdir(parents=True, exist_ok=True)
        filename = f'character_{value}.png'
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text('sticker_style', AVATAR_VERSION)
        picture.save(DATA / filename, pnginfo=metadata)
        updated = {**self.custom, str(value): filename}
        save_json('characters.json', updated)
        self.custom = updated
        self.make_images()
        self.refresh()
        self.status.set(f'Character {value} updated and saved.')

    def reset_images(self, parent=None):
        try:
            save_json('characters.json', {})
            self.custom = {}
            self.make_images()
            self.refresh()
        except OSError as error:
            messagebox.showerror('Settings error', str(error), parent=parent or self.root)

    def close(self):
        if self.save_game() or messagebox.askyesno('Save failed', 'Close without saving?'):
            self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    MySudoku(root)
    root.mainloop()
