"""Run with: python -m unittest -v. GUI tests need a display."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from sudoku import (DIFFICULTIES, MIN_UNRESOLVED_AFTER_SINGLES, candidates,
                    conflicts, generate, solutions, unresolved_after_singles, valid)


class RulesTests(unittest.TestCase):
    def test_multiple_solutions_and_no_mutation(self):
        board = [[0]*4 for _ in range(4)]
        original = copy.deepcopy(board)
        self.assertEqual(len(solutions(board)), 2)
        self.assertEqual(board, original)

    def test_duplicate_rejected(self):
        board = [[0]*4 for _ in range(4)]
        board[0][:2] = [1, 1]
        self.assertFalse(valid(board))
        self.assertEqual(solutions(board), [])

    def test_box_and_column_candidates(self):
        board = [[1, 0, 0, 0], [0, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
        self.assertEqual(candidates(board, 0, 1), {3, 4})

    def test_generated_puzzles_unique(self):
        for n in (4, 9):
            for seed in range(30):
                puzzle, answer = generate(n, seed=seed)
                self.assertTrue(valid(answer))
                self.assertTrue(any(0 in row for row in puzzle))
                self.assertEqual(solutions(puzzle), [answer])
                for r in range(n):
                    for c in range(n):
                        self.assertIn(puzzle[r][c], (0, answer[r][c]))


    def test_difficulty_targets_keep_unique_solutions(self):
        for size, levels in DIFFICULTIES.items():
            for level, target in levels.items():
                for seed in range(3):
                    with self.subTest(size=size, level=level, seed=seed):
                        puzzle, answer = generate(size, seed=seed, difficulty=level)
                        self.assertEqual(sum(row.count(0) for row in puzzle), target)
                        self.assertEqual(solutions(puzzle), [answer])
                        if level in MIN_UNRESOLVED_AFTER_SINGLES:
                            self.assertGreaterEqual(unresolved_after_singles(puzzle),
                                                    MIN_UNRESOLVED_AFTER_SINGLES[level])

    def test_invalid_input_and_zero_limit(self):
        self.assertFalse(valid([[False] * 4 for _ in range(4)]))
        self.assertFalse(valid([[0] * 4, None, [0] * 4, [0] * 4]))
        self.assertEqual(solutions([[0] * 4 for _ in range(4)], limit=0), [])

    def test_conflicts_cover_row_column_and_box(self):
        board = [[1, 0, 1, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0] * 4]
        self.assertEqual(conflicts(board), {(0, 0), (0, 2), (1, 1), (2, 2)})

    def test_no_conflicts_can_still_be_unsolvable(self):
        board = [[0, 1, 2, 3], [4, 0, 0, 0], [0] * 4, [0] * 4]
        self.assertTrue(valid(board))
        self.assertEqual(solutions(board), [])


class GameTests(unittest.TestCase):
    def setUp(self):
        import classic_game as main
        self.module = main
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        data_patch = patch.object(main, 'DATA', Path(self.temp.name))
        data_patch.start()
        self.addCleanup(data_patch.stop)

        if os.environ.get('MYSUDOKU_GUI_TESTS') == '1':
            import tkinter as tk
            root = tk.Tk()
            self.addCleanup(root.destroy)
            self.app = main.MySudoku(root)
            root.update()
        else:
            # Exercise callbacks and real files without opening a desktop window.
            self.app = main.MySudoku.__new__(main.MySudoku)
            a = self.app
            a.root = Mock()
            a.status = Mock()
            a.size = Mock()
            a.size.get.return_value = 9
            a.level = Mock()
            a.level.get.return_value = 'Medium'
            a.level_picker = Mock()
            a.characters = Mock()
            a.characters.get.return_value = True
            a.note_mode = Mock()
            a.note_mode.get.return_value = False
            a.custom = {}
            a.marked_conflicts = set()
            a.make_images = Mock()
            a.refresh = Mock()
            a.draw = Mock()
            a.new_game(confirm=False)

    def set_flag(self, flag, value):
        if isinstance(flag, Mock):
            flag.get.return_value = value
        flag.set(value)

    def status_text(self):
        status = self.app.status
        return status.set.call_args.args[0] if isinstance(status, Mock) else status.get()

    def empty_cell(self):
        return next((r, c) for r in range(self.app.n) for c in range(self.app.n)
                    if not self.app.givens[r][c])

    def test_notes_entry_undo_and_restore(self):
        a = self.app
        r, c = self.empty_cell()
        a.selected = (r, c)
        self.set_flag(a.note_mode, True)
        a.enter(1)
        self.assertEqual(a.notes[f'{r},{c}'], [1])
        a.enter(1)
        self.assertEqual(a.notes[f'{r},{c}'], [])
        self.set_flag(a.note_mode, False)
        a.enter(a.answer[r][c])
        self.assertEqual(a.board[r][c], a.answer[r][c])
        a.undo()
        self.assertEqual(a.board[r][c], 0)
        a.enter(a.answer[r][c])
        self.set_flag(a.characters, False)
        a.save_game()
        self.assertTrue(a.load_game())
        self.assertEqual(a.board[r][c], a.answer[r][c])
        self.assertFalse(a.characters.get())

    def test_fixed_clues_and_hint(self):
        a = self.app
        r, c = next((r, c) for r in range(a.n) for c in range(a.n) if a.givens[r][c])
        a.selected = (r, c)
        a.enter(0)
        self.assertEqual(a.board[r][c], a.givens[r][c])
        a.hint()
        self.assertTrue('hint' in self.status_text().lower() or 'only character' in self.status_text())
        self.assertIsNotNone(a.selected)

    def test_custom_image_is_copied_and_restored(self):
        from PIL import Image
        path = Path(self.temp.name) / 'source.jpg'
        Image.new('RGB', (900, 300), 'orange').save(path)
        with patch.object(self.module.filedialog, 'askopenfilename', return_value=str(path)):
            self.app.import_image(1)
        path.unlink()
        with Image.open(Path(self.temp.name) / 'character_1.png') as imported:
            self.assertEqual(imported.size, (256, 256))
            self.assertEqual(imported.getpixel((0, 0))[3], 0)
            self.assertEqual(imported.getchannel('A').getbbox(), (5, 5, 251, 251))
            self.assertEqual(imported.info['sticker_style'], 'round-face-v1')
        self.app.load_settings()
        self.app.make_images()
        self.assertEqual(self.app.custom['1'], 'character_1.png')
        self.app.reset_images()
        self.assertEqual(self.app.custom, {})

    def test_number_view_saves(self):
        a = self.app
        self.set_flag(a.characters, False)
        a.toggle_view()
        saved = (Path(self.temp.name) / 'progress.json').read_text()
        self.assertIn('"characters": false', saved)

    def test_wrong_entries_spend_three_chances_and_lock_after_reload(self):
        a = self.app
        r, c = self.empty_cell()
        wrong = a.answer[r][c] % a.n + 1
        a.selected = (r, c)
        self.set_flag(a.note_mode, True)
        a.enter(wrong)
        self.set_flag(a.note_mode, False)
        self.assertEqual(a.mistakes, 0)
        a.enter(wrong)
        self.assertEqual(a.marked_conflicts, {(r, c)})
        self.assertIn('2 / 3', self.status_text())
        self.assertEqual(a.notes[f'{r},{c}'], [wrong])
        a.undo()
        self.assertEqual(a.mistakes, 1)
        self.assertTrue(a.load_game())
        self.assertEqual(a.mistakes, 1)

        a.enter(wrong)
        self.assertIn('1 / 3', self.status_text())
        a.enter(wrong)
        self.assertIn('Game over', self.status_text())
        self.assertEqual(a.board[r][c], 0)
        self.assertTrue(a.load_game())
        for action in (lambda: a.enter(a.answer[r][c]), lambda: a.enter(0), a.undo, a.hint):
            action()
            self.assertIn('Game over', self.status_text())
        self.assertEqual(a.board[r][c], 0)
        self.assertEqual(a.mistakes, 3)
        a.new_game(confirm=False)
        self.assertEqual(a.mistakes, 0)

    def test_old_save_starts_with_three_chances_and_preserves_entries(self):
        import json

        a = self.app
        r, c = self.empty_cell()
        path = Path(self.temp.name) / 'progress.json'
        state = json.loads(path.read_text())
        state.pop('mistakes')
        state['board'][r][c] = a.answer[r][c] % a.n + 1
        path.write_text(json.dumps(state))
        self.assertTrue(a.load_game())
        self.assertEqual(a.board[r][c], state['board'][r][c])
        self.assertEqual(a.mistakes, 0)
        a.selected = (r, c)
        a.enter(0)
        self.assertEqual(a.board[r][c], 0)
        self.assertEqual(a.mistakes, 0)

    def test_png_import_and_reject_other_formats(self):
        from PIL import Image
        a = self.app
        path = Path(self.temp.name) / 'source.png'
        Image.new('RGBA', (80, 150), (255, 0, 0, 100)).save(path)
        with patch.object(self.module.filedialog, 'askopenfilename', return_value=str(path)):
            a.import_image(2)
            Image.new('RGB', (5, 5)).save(path, format='GIF')
            with patch.object(self.module.messagebox, 'showerror') as error:
                a.import_image(2)
                error.assert_called_once()
        with Image.open(Path(self.temp.name) / 'character_2.png') as imported:
            self.assertEqual(imported.getpixel((128, 128)), (255, 0, 0, 100))

    def test_optional_cutout_uses_mask_and_crops_transparent_padding(self):
        from PIL import Image
        from stickers import make_sticker

        path = Path(self.temp.name) / 'portrait.jpg'
        Image.new('RGB', (200, 200), 'navy').save(path)
        cutout = Image.new('RGBA', (200, 200))
        cutout.paste('red', (80, 50, 120, 150))
        with patch('stickers.remove_person_background', return_value=cutout) as removal:
            sticker = make_sticker(path, remove_background=True)
        self.assertEqual(removal.call_count, 1)
        self.assertEqual(sticker.size, (256, 256))
        self.assertEqual(sticker.getpixel((128, 128)), (255, 0, 0, 255))
        self.assertGreater(sticker.getpixel((128, 12))[3], 200)
        self.assertEqual(sticker.getpixel((0, 0))[3], 0)

    def test_4x4_completion_and_corrupt_save(self):
        a = self.app
        self.set_flag(a.size, 4)
        a.new_game(confirm=False)
        a.board = copy.deepcopy(a.answer)
        a.check()
        self.assertIn('complete', self.status_text())
        (Path(self.temp.name) / 'progress.json').write_text('{broken')
        self.assertFalse(a.load_game())


if __name__ == '__main__':
    unittest.main()
