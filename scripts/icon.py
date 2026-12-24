from PIL import Image
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

app = QApplication([])
QIcon("assets/codefable-icon.png").pixmap(256, 256).save("build/mark.png")
Image.open("build/mark.png").save(
    "build/mark.ico", sizes=[(i, i) for i in (16, 24, 32, 48, 64, 128, 256)]
)
