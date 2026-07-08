import sys
import sqlite3
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QPushButton,
                             QLineEdit, QListWidget, QListWidgetItem,
                             QCalendarWidget, QLabel, QSpinBox, QTabWidget,
                             QComboBox, QSystemTrayIcon, QStyle)
from PyQt6.QtCore import Qt, QDate, QTimer, QTime
from PyQt6.QtGui import QTextCharFormat, QColor

from habit_stats import HabitStatsTab
from settings_tab import SettingsTab

from task_manager import TaskManagerWidget


class TrackerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tracker ")
        self.setGeometry(100, 100, 1300, 700)
        self.current_color = "#8c1111"

        self.init_db()

        conn = sqlite3.connect('tracker.db')
        res = conn.execute("SELECT theme_index FROM settings WHERE id = 1").fetchone()
        conn.close()
        self.apply_theme(res[0] if res else 0)

        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
        self.tray_icon.show()

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.dashboard_tab = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(20)

        habit_layout = QVBoxLayout()
        habit_layout.addWidget(QLabel("🔥 Звички"))

        self.habit_list = QListWidget()

        self.habit_category = QComboBox()
        self.habit_category.addItems(["💪 Спорт", "🍎 Здоров'я", "📚 Навчання", "🎨 Хобі", "🧹 Побут", "⚡ Різне"])

        self.habit_type_combo = QComboBox()
        self.habit_type_combo.addItems(["📆 За інтервалом днів", "📅 Днями тижня"])
        self.habit_type_combo.currentIndexChanged.connect(self.toggle_schedule_ui)

        self.habit_input = QLineEdit()
        self.habit_input.setPlaceholderText("Нова звичка...")

        self.interval_container = QWidget()
        int_lay = QHBoxLayout(self.interval_container)
        int_lay.setContentsMargins(0, 0, 0, 0)
        int_lay.addWidget(QLabel("Раз на:"))
        self.habit_interval = QSpinBox()
        self.habit_interval.setMinimum(1)
        self.habit_interval.setSuffix(" дн.")
        int_lay.addWidget(self.habit_interval)

        self.weekdays_container = QWidget()
        week_lay = QHBoxLayout(self.weekdays_container)
        week_lay.setContentsMargins(0, 0, 0, 0)
        self.day_buttons = []
        days_shorts = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нед"]
        for day in days_shorts:
            btn = QPushButton(day)
            btn.setCheckable(True)
            btn.setFixedWidth(33)
            self.day_buttons.append(btn)
            week_lay.addWidget(btn)
        self.weekdays_container.hide()

        self.btn_add_habit = QPushButton("Додати нову")
        self.btn_plus_habit = QPushButton("+1")
        self.btn_plus_habit.setObjectName("btnPlusHabit")
        self.btn_del_habit = QPushButton("Видалити звичку")

        habit_layout.addWidget(self.habit_list)
        habit_layout.addWidget(self.habit_category)
        habit_layout.addWidget(self.habit_type_combo)
        habit_layout.addWidget(self.interval_container)
        habit_layout.addWidget(self.weekdays_container)
        habit_layout.addWidget(self.habit_input)
        habit_layout.addWidget(self.btn_add_habit)
        habit_layout.addWidget(self.btn_plus_habit)
        habit_layout.addWidget(self.btn_del_habit)

        task_layout = QVBoxLayout()
        task_layout.addWidget(QLabel("📋 Розширений список справ"))
        self.task_manager_widget = TaskManagerWidget(self)
        task_layout.addWidget(self.task_manager_widget)

        cal_layout = QVBoxLayout()
        self.calendar = QCalendarWidget()
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        cal_layout.addWidget(QLabel("📅 Календар"))
        cal_layout.addWidget(self.calendar)
        cal_layout.addStretch()

        main_layout.addLayout(habit_layout, 2)
        main_layout.addLayout(task_layout, 4)
        main_layout.addLayout(cal_layout, 2)

        self.dashboard_tab.setLayout(main_layout)

        self.stats_tab = HabitStatsTab(self)
        self.settings_tab = SettingsTab(self)

        self.tabs.addTab(self.dashboard_tab, "🏠 Головна")
        self.tabs.addTab(self.stats_tab, "📊 Статистика")
        self.tabs.addTab(self.settings_tab, "⚙️ Настройки")

        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.load_habits()

        self.btn_add_habit.clicked.connect(self.add_habit)
        self.btn_del_habit.clicked.connect(self.delete_habit)
        self.btn_plus_habit.clicked.connect(self.increment_habit)

        QTimer.singleShot(2000, self.show_startup_notification)
        self.notify_timer = QTimer(self)
        self.notify_timer.timeout.connect(self.check_notification_time)
        self.notify_timer.start(60000)

    def toggle_schedule_ui(self, index):
        if index == 0:
            self.interval_container.show()
            self.weekdays_container.hide()
        else:
            self.interval_container.hide()
            self.weekdays_container.show()

    def show_startup_notification(self):
        conn = sqlite3.connect('tracker.db')
        current_date_str = QDate.currentDate().toString(Qt.DateFormat.ISODate)

        rows_habits = conn.execute(
            "SELECT interval_days, last_done_date, schedule_type, weekdays FROM habits").fetchall()
        burning_habits_count = 0
        current_date = QDate.currentDate()

        for interval, last_done_str, sched_type, weekdays in rows_habits:
            last_date = QDate.fromString(last_done_str, Qt.DateFormat.ISODate)
            if sched_type == 'interval':
                if last_date.daysTo(current_date) >= interval:
                    burning_habits_count += 1
            else:
                selected_days = [int(x) for x in weekdays.split(',') if x]
                if current_date.dayOfWeek() in selected_days and last_date != current_date:
                    burning_habits_count += 1

        tasks_count = conn.execute("SELECT COUNT(*) FROM tasks WHERE task_date = ? AND is_completed = 0",
                                   (current_date_str,)).fetchone()[0]
        conn.close()

        total_deals = burning_habits_count + tasks_count
        if total_deals > 0:
            self.tray_icon.showMessage(
                "🏠 З поверненням!",
                f"Вам варто виконати сьогодні {total_deals} спр.",
                QSystemTrayIcon.MessageIcon.Information,
                10000
            )

    def check_notification_time(self):
        conn = sqlite3.connect('tracker.db')
        res = conn.execute("SELECT notify_time FROM settings WHERE id = 1").fetchone()
        conn.close()
        if res and res[0] == QTime.currentTime().toString("HH:mm"):
            self.trigger_push_notifications()

    def trigger_push_notifications(self):
        conn = sqlite3.connect('tracker.db')
        rows = conn.execute(
            "SELECT name, interval_days, last_done_date, schedule_type, weekdays FROM habits").fetchall()
        current_date_str = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        tasks_count = conn.execute("SELECT COUNT(*) FROM tasks WHERE task_date = ? AND is_completed = 0",
                                   (current_date_str,)).fetchone()[0]
        conn.close()

        burning = []
        current_date = QDate.currentDate()
        for r in rows:
            name, interval, last_done_str, sched_type, weekdays = r
            last_date = QDate.fromString(last_done_str, Qt.DateFormat.ISODate)
            if sched_type == 'interval':
                if last_date.daysTo(current_date) >= interval:
                    burning.append(name)
            else:
                selected_days = [int(x) for x in weekdays.split(',') if x]
                if current_date.dayOfWeek() in selected_days and last_date != current_date:
                    burning.append(name)

        if burning or tasks_count > 0:
            msg = ""
            if burning: msg += f"Прострочені: {', '.join(burning)}. "
            if tasks_count > 0: msg += f"Залишилось завдань на сьогодні: {tasks_count}."

            self.tray_icon.showMessage("⏳ Час прийшов!", msg.strip(), QSystemTrayIcon.MessageIcon.Information, 10000)

    def apply_theme(self, index):
        themes = [
            {"base": "#8c1111", "light": "#ff3333", "dark": "#4a0909", "bg": "#1a0303"},
            {"base": "#005f73", "light": "#0a9396", "dark": "#002b36", "bg": "#001217"},
            {"base": "#2d6a4f", "light": "#52b788", "dark": "#081c15", "bg": "#020806"},
            {"base": "#5a189a", "light": "#9d4edd", "dark": "#240046", "bg": "#0d0114"}
        ]
        t = themes[index]
        base, light, dark, bg = t["base"], t["light"], t["dark"], t["bg"]
        self.current_color = base
        txt = light if index != 0 else "#ffdddd"

        qss = f"""
            QWidget {{ background-color: {bg}; color: white; }}
            QMainWindow {{ background-color: {bg}; }}
            QLabel {{ color: {txt}; font-weight: bold; font-size: 16px; margin-bottom: 5px; background-color: transparent; }}
            QTabWidget::pane {{ border: 2px solid {dark}; background-color: {bg}; border-radius: 4px; top: -1px; }}
            QTabBar::tab {{ background-color: {bg}; color: {txt}; border: 1px solid {dark}; border-bottom: none; padding: 10px 20px; font-weight: bold; font-size: 15px; }}
            QTabBar::tab:selected {{ background-color: {dark}; color: white; border: 2px solid {light}; }}
            QTreeWidget {{ background-color: {bg}; color: #ffdddd; gridline-color: {dark}; border: 1px solid {dark}; border-radius: 8px; }}
            QTreeWidget::item {{ padding: 6px; }}
            QTableWidget {{ background-color: {bg}; color: #ffdddd; gridline-color: {dark}; border: 1px solid {dark}; border-radius: 8px; }}
            QHeaderView::section {{ background-color: {dark}; color: #ffffff; font-weight: bold; padding: 6px; }}
            QListWitem:selected {{ background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {dark}, stop:1 #1a0303); border-left: 3px solid {light}; }}
            QListWidget::indicator {{ width: 20px; height: 20px; border: 2px solid {base}; border-radius: 5px; background-color: {bg}; }}
            QListWidget::indicator:checked {{ background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {light}, stop:1 {base}); border: 2px solid {txt}; }}
            QPushButton {{ background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {base}, stop:1 {dark}); color: white; font-weight: bold; border-radius: 6px; padding: 10px; border: 1px solid {light}; }}
            QPushButtidget, QLineEdit, QSpinBox, QComboBox, QTimeEdit, QDateEdit {{ background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {bg}, stop:1 {dark}); color: #ffdddd; border: 1px solid {dark}; border-radius: 8px; padding: 6px; }}
            QListWidget::on:hover {{ border: 1px solid white; }}
            QPushButton:checked {{ background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {light}, stop:1 {base}); color: black; border: 1px solid white; }}
            QPushButton#btnPlusHabit {{ background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {light}, stop:1 {base}); }}
            QCalendarWidget {{ border: 1px solid {dark}; background-color: {bg}; }}
            QCalendarWidget QWidget#qt_calendar_navigationbar {{ background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {dark}, stop:1 {bg}); }}
            QCalendarWidget QTableView {{ background-color: {bg}; selection-background-color: {base}; }}
        """
        self.setStyleSheet(qss)
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(dark))
        fmt.setForeground(QColor("white"))
        if hasattr(self, 'calendar'): self.calendar.setHeaderTextFormat(fmt)

    def on_tab_changed(self, index):
        if index == 1:
            self.stats_tab.load_data()
        elif index == 0:
            self.load_habits()
            if hasattr(self, 'task_manager_widget'):
                self.task_manager_widget.load_tasks()

    def init_db(self):
        conn = sqlite3.connect('tracker.db')
        cursor = conn.cursor()
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, is_completed BOOLEAN, task_date TEXT)''')
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS habits (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, streak INTEGER, interval_days INTEGER, last_done_date TEXT, category TEXT, total_done INTEGER DEFAULT 0, total_missed INTEGER DEFAULT 0, schedule_type TEXT DEFAULT 'interval', weekdays TEXT DEFAULT '')''')
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS habit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, habit_name TEXT, log_date TEXT)''')
        cursor.execute(
            '''CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, theme_index INTEGER, notify_time TEXT)''')
        cursor.execute("INSERT OR IGNORE INTO settings (id, theme_index, notify_time) VALUES (1, 0, '09:00')")
        conn.commit()
        conn.close()

    def load_habits(self):
        self.habit_list.clear()
        conn = sqlite3.connect('tracker.db')

        rows = conn.execute(
            "SELECT name, streak, interval_days, last_done_date, schedule_type, weekdays, category FROM habits").fetchall()

        current_date = QDate.currentDate()
        day_names = {1: "Пн", 2: "Вт", 3: "Ср", 4: "Чт", 5: "Пт", 6: "Сб", 7: "Нед"}

        for r in rows:
            name, streak, interval, last_done_str, sched_type, weekdays, category = r
            last_date = QDate.fromString(last_done_str, Qt.DateFormat.ISODate)
            days_passed = last_date.daysTo(current_date)

            if sched_type == "interval":
                if days_passed > interval:
                    conn.execute("UPDATE habits SET streak = 0 WHERE name = ?", (name,))
                    streak = 0
                sched_info = f"раз в {interval} дн."
            else:
                selected_days = [int(x) for x in weekdays.split(',') if x]
                is_broken = False
                check_date = last_date.addDays(1)
                while check_date < current_date:
                    if check_date.dayOfWeek() in selected_days:
                        is_broken = True
                        break
                    check_date = check_date.addDays(1)
                if is_broken:
                    conn.execute("UPDATE habits SET streak = 0 WHERE name = ?", (name,))
                    streak = 0

                days_list = [day_names[d] for d in selected_days]
                sched_info = ", ".join(days_list) if days_list else "Не задано"

            if days_passed == 0:
                time_text = "Сьогодні"
            elif days_passed == 1:
                time_text = "Вчора"
            else:
                time_text = f"{days_passed} дн. назад"

            cat_emoji = category.split()[0] if category else "🔥"

            item = QListWidgetItem(f"{cat_emoji} {streak} дн. | {name} ({sched_info}) [{time_text}]")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.habit_list.addItem(item)

        conn.commit()
        conn.close()

    def add_habit(self):
        if not self.habit_input.text(): return
        sched_type = "interval" if self.habit_type_combo.currentIndex() == 0 else "weekdays"
        weekdays_str = ",".join([str(i) for i, b in enumerate(self.day_buttons, 1) if b.isChecked()])

        conn = sqlite3.connect('tracker.db')
        conn.execute(
            "INSERT INTO habits (name, streak, interval_days, last_done_date, category, total_done, total_missed, schedule_type, weekdays) VALUES (?, 0, ?, ?, ?, 0, 0, ?, ?)",
            (self.habit_input.text(), self.habit_interval.value(), QDate.currentDate().toString(Qt.DateFormat.ISODate),
             self.habit_category.currentText(), sched_type, weekdays_str))
        conn.commit()
        conn.close()

        for b in self.day_buttons: b.setChecked(False)
        self.load_habits()
        self.habit_input.clear()

    def increment_habit(self):
        if not self.habit_list.selectedItems(): return
        name = self.habit_list.selectedItems()[0].data(Qt.ItemDataRole.UserRole)
        current_date = QDate.currentDate().toString(Qt.DateFormat.ISODate)

        conn = sqlite3.connect('tracker.db')
        r = conn.execute("SELECT last_done_date, interval_days, schedule_type, weekdays FROM habits WHERE name=?",
                         (name,)).fetchone()

        last_date = QDate.fromString(r[0], Qt.DateFormat.ISODate)
        sched_type, weekdays = r[2], r[3]

        current_misses = 0
        if sched_type == 'interval':
            days_ago = last_date.daysTo(QDate.currentDate())
            current_misses = max(0, days_ago - r[1])
        else:
            selected_days = [int(x) for x in weekdays.split(',') if x]
            check_date = last_date.addDays(1)
            while check_date < QDate.currentDate():
                if check_date.dayOfWeek() in selected_days:
                    current_misses += 1
                check_date = check_date.addDays(1)

        conn.execute(
            "UPDATE habits SET streak = streak + 1, last_done_date = ?, total_done = total_done + 1, total_missed = total_missed + ? WHERE name = ?",
            (current_date, current_misses, name))
        conn.commit()
        conn.close()
        self.load_habits()

        if hasattr(self, 'stats_tab'):
            self.stats_tab.load_data()

    def delete_habit(self):
        if not self.habit_list.selectedItems(): return
        name = self.habit_list.selectedItems()[0].data(Qt.ItemDataRole.UserRole)
        conn = sqlite3.connect('tracker.db')
        conn.execute("DELETE FROM habits WHERE name = ?", (name,))
        conn.commit()
        conn.close()
        self.load_habits()

        if hasattr(self, 'stats_tab'):
            self.stats_tab.load_data()


if __name__ == "__main__":
    import ctypes

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('student.coursework.redtracker.1')
    app = QApplication(sys.argv)
    window = TrackerApp()
    window.show()
    sys.exit(app.exec())

