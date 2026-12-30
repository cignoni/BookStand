import os

os.environ["QT_API"] = "pyside6"
from PySide6.QtWidgets import QApplication
from .window import Studio


def main():
    app = QApplication([])
    app.setApplicationName("BookStand Studio")
    app.setStyle("Fusion")
    window = Studio()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
