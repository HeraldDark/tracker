import sqlite3
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QTimeEdit
from PyQt6.QtCore import QTime

class SettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title = QLabel("⚙️ Налаштування застосунку")
        title.setStyleSheet("font-size: 24px; color: white; margin-bottom: 20px;")
        layout.addWidget(title)

        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Оберіть тему інтерфейсу:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Криваво-червоний (Default)", "Крижаний синій", "Смарагдовий", "Фіолетовий"])
        color_layout.addWidget(self.theme_combo)
        layout.addLayout(color_layout)

        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Час щоденного нагадування:"))
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        time_layout.addWidget(self.time_edit)
        layout.addLayout(time_layout)

        self.btn_save = QPushButton("Застосувати налаштування")
        self.btn_save.setMinimumHeight(50)
        self.btn_save.clicked.connect(self.save_settings)
        layout.addWidget(self.btn_save)

        layout.addStretch()
        self.setLayout(layout)
        self.load_settings_from_db()

    def load_settings_from_db(self):
        conn = sqlite3.connect('tracker.db')
        res = conn.execute("SELECT theme_index, notify_time FROM settings WHERE id = 1").fetchone()
        conn.close()
        if res:
            self.theme_combo.setCurrentIndex(res[0])
            self.time_edit.setTime(QTime.fromString(res[1], "HH:mm"))

    def save_settings(self):
        theme_idx = self.theme_combo.currentIndex()
        notify_time = self.time_edit.time().toString("HH:mm")

        conn = sqlite3.connect('tracker.db')
        conn.execute("UPDATE settings SET theme_index = ?, notify_time = ? WHERE id = 1", (theme_idx, notify_time))
        conn.commit()
        conn.close()

        if self.main_window:
            self.main_window.apply_theme(theme_idx)