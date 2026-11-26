import sys

from PyQt6.QtWidgets import QApplication

from ui import ConfigWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = ConfigWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
