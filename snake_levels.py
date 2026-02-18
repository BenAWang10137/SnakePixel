import tkinter as tk

from game_logic import SnakeLevelsGame


def main():
    root = tk.Tk()
    SnakeLevelsGame(root)
    root.mainloop()

if __name__ == "__main__":
    main()
