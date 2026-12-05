"""Launch MySudoku."""
import tkinter as tk

from classic_game import MySudoku


def main():
    root = tk.Tk()
    MySudoku(root)
    root.mainloop()


if __name__ == "__main__":
    main()
