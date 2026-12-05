# MySudoku

MySudoku is an MIT-licensed desktop Sudoku game with **three difficulty levels on 4×4 boards** and **six on 9×9 boards**. Play with numbers, built-in cats, or your own images, and switch views while keeping the same puzzle and progress.

## Highlights

- **4×4 and 9×9 puzzles** with three and six difficulty levels, respectively. Every generated puzzle has exactly one solution, and Expert and Extreme require deductions beyond basic singles.
- **Numbers, built-in cats, and custom photos** for the same puzzle. Photo imports support optional portrait background removal.
- **Automatic progress saving and 17 automated tests** covering puzzle generation, game actions, and save and image handling.

## Motivation

I play Sudoku every day. I enjoy the challenge, but looking at the same numbers every time can feel repetitive. When I came across Meowdoku!, I liked how cats made a logic puzzle feel more playful. That gave me the idea to keep the standard Sudoku rules and let players swap the numbers for favorite characters or personal photos. Players can switch back to numbers at any time while keeping the same puzzle and progress. [Meowdoku! by Oakever Games](https://apps.apple.com/app/id6761760135)

While testing the 9×9 board, I found it hard to tell the people in my photos apart when the images were small. I wanted the faces to fill more of each cell, so I chose a tighter crop and kept a small number badge next to each character to make the symbols easier to tell apart.

## Difficulty levels

Choose **4** or **9** under **Board**, select a difficulty, and click **New game**. Changing the difficulty selection applies to the next puzzle you start.

| Difficulty | 4×4 starting clues | 9×9 starting clues |
| --- | ---: | ---: |
| Beginner | — | 48 |
| Easy | 10 | 43 |
| Medium | 8 | 39 |
| Hard | 6 | 34 |
| Expert | — | 30 |
| Extreme | — | 27 |

Higher levels start with fewer clues. **Expert** and **Extreme** also require deductions beyond finding cells with one candidate or values with only one possible spot in a row, column, or box. On **Extreme**, at least 20 cells remain empty after applying those two techniques. Every generated puzzle has exactly one solution.

## Demo

Switch between **Numbers** and **Characters** while keeping the same puzzle and progress. The screenshots below show two different 9×9 puzzles.

| 9×9 with numbers | 9×9 with characters |
| --- | --- |
| <img src="docs/9x9-numbers.png" width="390" height="595" alt="9×9 Sudoku in Numbers view"> | <img src="docs/9x9-default-cats.jpg" width="390" height="595" alt="9×9 Sudoku with the default cat stickers"> |

On a 4×4 board, a wrong entry highlights the cell and uses one of the three chances. The same board can also be played with custom stickers.

| Incorrect entry and remaining chances | 4×4 with custom stickers |
| --- | --- |
| <img src="docs/4x4-incorrect-entry.png" width="390" height="595" alt="Incorrect entry highlighted in red with two of three chances remaining"> | <img src="docs/4x4-characters.png" width="390" height="595" alt="4×4 Sudoku in Characters view with cats and imported portrait stickers"> |

Open **My characters** to import a PNG or JPG, preview each symbol, and enable optional background removal for portraits.

![Character settings showing default cats, custom image previews and the background removal option](docs/character-settings.png)

## Install and play

Use Python 3.10 or newer with Tkinter and a graphical desktop. On Linux, install your distribution’s Tkinter package if it is missing (for example, `python3-tk` on Debian or Ubuntu).

Extract the ZIP and open a terminal in the extracted folder containing `main.py`.

**macOS and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Controls

Fill each row, column and square box with each symbol exactly once. In Characters view, a dot marks each fixed starting clue.

- Select a cell, then click a symbol or press its number. The arrow keys move between cells. Use **Numbers** or **Characters** to switch the board and palette without changing any entries. In Numbers view, clues are dark and player entries are teal.
- Turn on **Notes** (N) to toggle candidates in an empty cell. Notes use the numbers assigned to the characters. **Erase** clears the selected entry or its notes. **Undo** (Ctrl+Z) reverses the last edit during the session.
- Each puzzle starts with **3 chances**. A wrong entry is rejected, the cell is highlighted, and the notice shows how many chances remain. Notes, erasing, and correct entries are free. Undo leaves the chance count as it is. On the third mistake, the puzzle ends. Choose **New game** to start with three chances again. The remaining chances are saved with the board.
- **Check** highlights repeated symbols and reports when entries without duplicates still block the unique solution. **Hint** first looks for a cell with one legal candidate. If there is none, it reveals one cell from the solver’s answer. Hints leave the board unchanged.
- **My characters** turns a PNG or JPEG into a 256×256 sticker. Photos become circular avatars with transparent corners and a white outline. If available, the face detector centers the crop on the largest frontal face. Photos without a detected face use an automatic crop. The card, palette and board update after import. **Restore defaults** returns to the built-in cats.
- Moves and character/number view are saved automatically. **Save** also writes progress immediately. The next launch restores the last classic puzzle, entries and notes. Saves and character settings are under `~/.mysudoku` (the current user’s home folder on Windows as well).

## Optional portrait background removal

Install the extra dependency in the same environment used to run the game. This feature requires Python 3.11 or newer and a compatible ONNX Runtime CPU wheel. It was tested on Apple silicon with Python 3.14.

```bash
python -m pip install -r requirements-stickers.txt
```

Open **My characters**, tick **Remove background from person photos**, then choose **Import image** or **Replace image**. The first use downloads the pretrained model (about 176 MB). The photo is processed locally. A single person against a clear background works best. If the result is unsuitable, import the original photo again with the option cleared.

The pretrained model produces a mask that controls image transparency. Pillow crops around the detected face and adds the circular mask and outline. For transparent portraits without a detected face, the crop favors the upper part of the subject. Regular photo imports work with the base requirements alone.

## How the solver and generator work

The board is a list of rows. Zero means empty. Integers identify symbols in both views, so changing a picture has no effect on puzzle logic.

1. The solver checks the clues for invalid symbols and repeated values. It computes the allowed values for every empty cell using that cell’s row, column and box.
2. Backtracking tries each allowed value in the cell with the fewest candidates. An empty candidate set ends that branch. The uniqueness check stops after finding a second solution.
3. The generator starts with a valid filled pattern, shuffles symbols and rows and columns in ways that preserve the boxes, then tries removing one clue at a time. A removal is kept only when the solver finds exactly one solution. The number of blank cells depends on the chosen difficulty. Expert and Extreme also require deductions beyond naked and hidden singles. Expert leaves at least one cell unresolved after those techniques, and Extreme leaves at least 20.

A saved game’s starting clues are checked for uniqueness before play resumes. This lets **Check** distinguish visible rule conflicts from other entries that would prevent completion.

## Files

| File | Purpose |
| --- | --- |
| `main.py` | Launches MySudoku |
| `classic_game.py` | Sudoku interface, image settings and progress |
| `stickers.py` | Image preparation and optional portrait background removal |
| `sudoku.py` | Rules, solver and unique puzzle generation |
| `test_sudoku.py` | Automated tests |
| `START_HERE_KO.md` | Korean quick-start guide |

## Verification

All 17 automated tests passed on macOS, including exact clue counts, unique solutions, and the additional checks for Expert and Extreme.

Run `python -m unittest -v` for the rules and game-action tests. The default suite uses real temporary save and image files and simulated widgets. On a desktop, set `MYSUDOKU_GUI_TESTS=1` and run `python -m unittest -v test_sudoku.GameTests` to use real Tk windows for the classic game tests.

The delivery includes 4×4 and 9×9 boards. The proposed 16×16 and experimental 32×32 boards remain future work. Undo history is kept for the current session. The board uses a fixed 504-pixel canvas.

## Credits and license

The Sudoku rules, solver, and puzzle generator are in `sudoku.py`. The desktop interface and progress saving are in `classic_game.py`, and photo preparation is in `stickers.py`. The tutorial references below explain backtracking and image processing. At runtime, Tkinter provides the interface widgets, Pillow handles image processing, and the optional background removal feature uses rembg with pretrained U²-Net weights.

The MIT License covers the MySudoku source code. Third-party libraries and models retain their own license terms.

The default character set comes from the supplied `cat-head-stickers-expressions.zip` artwork. The nine PNGs are bundled in `assets/default-cats/` in symbol order. The program also includes a drawn fallback for missing image assets. Use personal images you have permission to use. See the [MIT License](LICENSE) for the project source code.


### Sudoku implementation reference

- [Tech With Tim, Python Sudoku Solver Tutorial with Backtracking p.1](https://www.youtube.com/watch?v=eqUwSA0xI-s) — Further reading on how a Python Sudoku solver tries candidate values and backtracks when a choice leads to a dead end.

### Background-removal references

- [Python Project: Remove Image Background Quickly 2025 (rembg, pillow)](https://www.youtube.com/watch?v=44HnV-PkpuM) — Tutorial reference for the workflow of removing a photo background and producing a transparent PNG.
- [Daniel Gatis, rembg](https://github.com/danielgatis/rembg) and [usage documentation](https://github.com/danielgatis/rembg/blob/main/USAGE.md) — External MIT-licensed Python library used by the optional portrait feature. The app calls its API with the pretrained `u2net_human_seg` model.
- [U²-Net source and paper](https://github.com/xuebinqin/U-2-Net) — Upstream model project. MySudoku uses pretrained weights downloaded by rembg.
- [scikit-image face detection documentation](https://scikit-image.org/docs/stable/auto_examples/applications/plot_face_detection.html) — Optional frontal-face detection using the bundled LBP cascade. The crop and circular frame are built in MySudoku with Pillow.
