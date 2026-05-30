import sys

from PyQt6.QtWidgets import QApplication
import db
from windows.login_window import LoginWindow


def main():
    if not db.test_connection():
        from PyQt6.QtWidgets import QMessageBox
        app = QApplication(sys.argv)
        QMessageBox.critical(
            None, '启动失败',
            '无法连接到数据库！\n请检查 db.py 中的连接配置后重试。'
        )
        sys.exit(1)

    app = QApplication(sys.argv)

    window = LoginWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()