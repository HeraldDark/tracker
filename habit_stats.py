import sqlite3
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QLineEdit, QPushButton, QSpinBox)
from PyQt6.QtCore import Qt, QDate, QRect
from PyQt6.QtGui import QColor, QPainter, QFont


class HabitPieChartWidget(QWidget):
    def __init__(self, title):
        super().__init__()
        self.setMinimumHeight(180)
        self.data = []
        self.title = title

    def set_data(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.palette().window().color()))
        painter.drawRect(self.rect())

        painter.setPen(QColor("white"))
        painter.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        painter.drawText(10, 20, self.title)

        if not self.data: return
        total = sum([val for _, val, _ in self.data])
        if total == 0:
            painter.setFont(QFont("Arial", 10))
            painter.setPen(QColor("#777777"))
            painter.drawText(10, 50, "Немає даних")
            return

        size = min(self.width() - 160, self.height() - 40)
        if size <= 0: return
        rect = QRect(10, 30, int(size), int(size))

        start_angle = 0
        legend_x = int(size) + 30
        legend_y = 40

        painter.setFont(QFont("Arial", 9))

        for label, val, color in self.data:
            if val == 0: continue
            span_angle = int((val / total) * 360 * 16)

            painter.setBrush(QColor(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPie(rect, start_angle, span_angle)
            start_angle += span_angle

            painter.drawRect(legend_x, legend_y, 12, 12)
            painter.setPen(QColor("white"))
            painter.drawText(legend_x + 20, legend_y + 11, f"{label} ({val})")
            legend_y += 20


class HabitStatsTab(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent_app = parent
        main_lay = QHBoxLayout(self)

        left = QVBoxLayout()
        self.name_in = QLineEdit()
        self.name_in.setPlaceholderText("Назва звички")
        self.cat_in = QComboBox()
        self.cat_in.addItems(["💪 Спорт", "🍎 Здоров'я", "📚 Навчання", "🎨 Хобі"])
        self.int_in = QSpinBox()
        self.int_in.setSuffix(" дн.")

        btn_add = QPushButton("Додати нову")
        btn_add.clicked.connect(self.add_habit)
        self.btn_edit = QPushButton("✏️ Зберегти налаштування")
        self.btn_edit.clicked.connect(self.edit_habit_settings)
        btn_inc = QPushButton("+1 до серії")
        btn_inc.setObjectName("btnPlusHabit")
        btn_inc.clicked.connect(self.increment_habit)
        btn_del = QPushButton("Видалити звичку")
        btn_del.clicked.connect(self.delete_habit)

        self.sort = QComboBox()
        self.sort.addItems(["За новизною", "За алфавітом", "За серіями"])
        self.sort.currentIndexChanged.connect(self.load_data)

        self.filter_cat = QComboBox()
        self.filter_cat.addItems(["Усі жанри", "💪 Спорт", "🍎 Здоров'я", "📚 Навчання", "🎨 Хобі"])
        self.filter_cat.currentIndexChanged.connect(self.load_data)

        left.addWidget(QLabel("⚙️ Керування"))
        left.addWidget(self.name_in)
        left.addWidget(self.cat_in)
        left.addWidget(self.int_in)
        left.addWidget(btn_add)
        left.addWidget(QLabel("Дії з вибраною:"))
        left.addWidget(btn_inc)
        left.addWidget(self.btn_edit)
        left.addWidget(btn_del)
        left.addWidget(QLabel("Фільтри таблиці:"))
        left.addWidget(self.sort)
        left.addWidget(self.filter_cat)
        left.addStretch()

        mid = QVBoxLayout()
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Назва", "Жанр", "Серія", "Дн. назад", "Пропуски"])
        self.table.verticalHeader().setVisible(False)

        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.table.setWordWrap(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        self.table.itemSelectionChanged.connect(self.on_table_select)
        self.table.itemChanged.connect(self.on_inline_edit)

        mid.addWidget(self.table)

        right = QVBoxLayout()
        self.btn_show_all = QPushButton("👁️ Переглянути статистику всіх звичок")
        self.btn_show_all.clicked.connect(self.show_all_stats)

        self.chart1 = HabitPieChartWidget("📊 Співвідношення (Виконано / Пропущено)")
        self.chart2 = HabitPieChartWidget("📁 Частки за категоріями")
        self.chart3 = HabitPieChartWidget("⏳ Інтервали звичок")

        right.addWidget(self.btn_show_all)
        right.addWidget(self.chart1)
        right.addWidget(self.chart2)
        right.addWidget(self.chart3)

        main_lay.addLayout(left, 1)
        main_lay.addLayout(mid, 2)
        main_lay.addLayout(right, 2)
        self.load_data()

    def show_all_stats(self):
        self.table.clearSelection()
        self.update_charts(habit_name=None)

    def on_table_select(self):
        if self.table.selectedItems():
            row = self.table.selectedItems()[0].row()
            name = self.table.item(row, 0).text()

            conn = sqlite3.connect('tracker.db')
            r = conn.execute("SELECT category, interval_days FROM habits WHERE name=?", (name,)).fetchone()
            conn.close()
            if r:
                self.name_in.setText(name)
                self.cat_in.setCurrentText(r[0])
                self.int_in.setValue(r[1])

            self.update_charts(habit_name=name)

    def on_inline_edit(self, item):
        if item.column() != 0: return

        new_name = item.text().strip()
        old_name = item.data(Qt.ItemDataRole.UserRole)

        if not new_name or new_name == old_name:
            self.table.blockSignals(True)
            item.setText(old_name)
            self.table.blockSignals(False)
            return

        conn = sqlite3.connect('tracker.db')
        try:
            conn.execute("UPDATE habits SET name=? WHERE name=?", (new_name, old_name))
            conn.execute("UPDATE habit_logs SET habit_name=? WHERE habit_name=?", (new_name, old_name))
            conn.commit()
            item.setData(Qt.ItemDataRole.UserRole, new_name)
            self.table.resizeRowsToContents()

            self.name_in.setText(new_name)
            self.update_charts(new_name)
            if self.parent_app and hasattr(self.parent_app, 'load_habits'):
                self.parent_app.load_habits()
        except sqlite3.IntegrityError:
            self.table.blockSignals(True)
            item.setText(old_name)
            self.table.blockSignals(False)
        finally:
            conn.close()

    def edit_habit_settings(self):
        if not self.table.selectedItems(): return
        row = self.table.selectedItems()[0].row()
        old_name = self.table.item(row, 0).text()

        new_name = self.name_in.text().strip()
        new_cat = self.cat_in.currentText()
        new_int = self.int_in.value()

        if not new_name: return

        conn = sqlite3.connect('tracker.db')
        conn.execute("UPDATE habits SET name=?, category=?, interval_days=? WHERE name=?",
                     (new_name, new_cat, new_int, old_name))
        conn.execute("UPDATE habit_logs SET habit_name=? WHERE habit_name=?", (new_name, old_name))
        conn.commit()
        conn.close()

        self.load_data()
        self.update_charts(new_name)
        if self.parent_app and hasattr(self.parent_app, 'load_habits'):
            self.parent_app.load_habits()

    def update_charts(self, habit_name=None):
        conn = sqlite3.connect('tracker.db')
        theme_color = self.parent_app.current_color if hasattr(self.parent_app, 'current_color') else "#8c1111"

        if habit_name is None:
            self.btn_show_all.setStyleSheet("background-color: #333333; color: gray;")
            rows = conn.execute(
                "SELECT interval_days, last_done_date, category, total_done, total_missed, schedule_type, weekdays FROM habits").fetchall()

            t_done = 0
            t_missed = 0
            cat_counts = {}
            interval_counts = {"Щодня (1)": 0, "Раз на 2-3 дні": 0, "Рідко (>3)": 0}

            for r in rows:
                interval, last_date_str, cat, done_db, missed_db, sched_type, weekdays = r
                last_date = QDate.fromString(last_date_str, Qt.DateFormat.ISODate)

                current_misses = 0
                if sched_type == 'interval':
                    days_ago = last_date.daysTo(QDate.currentDate())
                    current_misses = max(0, days_ago - interval)
                else:
                    selected_days = [int(x) for x in weekdays.split(',') if x]
                    check_date = last_date.addDays(1)
                    while check_date < QDate.currentDate():
                        if check_date.dayOfWeek() in selected_days:
                            current_misses += 1
                        check_date = check_date.addDays(1)

                t_done += done_db
                t_missed += (missed_db + current_misses)

                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                if interval == 1:
                    interval_counts["Щодня (1)"] += 1
                elif interval <= 3:
                    interval_counts["Раз на 2-3 дні"] += 1
                else:
                    interval_counts["Рідко (>3)"] += 1

            c1_data = [("Виконано", t_done, theme_color), ("Пропущено", t_missed, "#444444")]

            c2_data = []
            palette = [theme_color, "#d08c60", "#99d98c", "#1a759f", "#e56b6f"]
            for idx, (category, count) in enumerate(cat_counts.items()):
                c2_data.append((category, count, palette[idx % len(palette)]))

            c3_data = [
                ("Щодня", interval_counts["Щодня (1)"], theme_color),
                ("2-3 дні", interval_counts["Раз на 2-3 дні"], "#777777"),
                ("Рідко", interval_counts["Рідко (>3)"], "#333333")
            ]
        else:
            self.btn_show_all.setStyleSheet(f"background-color: {theme_color}; color: white;")
            r = conn.execute(
                "SELECT interval_days, last_done_date, category, total_done, total_missed, schedule_type, weekdays FROM habits WHERE name=?",
                (habit_name,)).fetchone()
            if r:
                interval, last_date_str, cat, done_db, missed_db, sched_type, weekdays = r
                last_date = QDate.fromString(last_date_str, Qt.DateFormat.ISODate)

                current_misses = 0
                if sched_type == 'interval':
                    days_ago = last_date.daysTo(QDate.currentDate())
                    current_misses = max(0, days_ago - interval)
                else:
                    selected_days = [int(x) for x in weekdays.split(',') if x]
                    check_date = last_date.addDays(1)
                    while check_date < QDate.currentDate():
                        if check_date.dayOfWeek() in selected_days:
                            current_misses += 1
                        check_date = check_date.addDays(1)

                t_done = done_db
                t_missed = missed_db + current_misses

                c1_data = [("Виконано", t_done, theme_color), ("Пропущено", t_missed, "#444444")]
                c2_data = [(cat, 1, theme_color)]
                int_label = "Щодня (1)" if interval == 1 else ("Раз на 2-3 дні" if interval <= 3 else "Рідко (>3)")
                c3_data = [(int_label, 1, theme_color)]

        self.chart1.set_data(c1_data)
        self.chart2.set_data(c2_data)
        self.chart3.set_data(c3_data)
        conn.close()

    def load_data(self):
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        conn = sqlite3.connect('tracker.db')

        selected_cat = self.filter_cat.currentText()
        if selected_cat == "Усі жанри":
            rows = conn.execute(
                "SELECT name, category, streak, interval_days, last_done_date, total_missed, schedule_type, weekdays FROM habits").fetchall()
        else:
            rows = conn.execute(
                "SELECT name, category, streak, interval_days, last_done_date, total_missed, schedule_type, weekdays FROM habits WHERE category=?",
                (selected_cat,)).fetchall()

        sort_idx = self.sort.currentIndex()
        if sort_idx == 1:
            rows.sort(key=lambda x: x[0])
        elif sort_idx == 2:
            rows.sort(key=lambda x: x[2], reverse=True)

        for i, r in enumerate(rows):
            name, cat, streak, interval, last_done_str, db_missed, sched_type, weekdays = r
            last_date = QDate.fromString(last_done_str, Qt.DateFormat.ISODate)
            days_ago = last_date.daysTo(QDate.currentDate())

            current_misses = 0
            if sched_type == 'interval':
                if days_ago > interval:
                    streak = 0
                    conn.execute("UPDATE habits SET streak = 0 WHERE name = ?", (name,))
                current_misses = max(0, days_ago - interval)
            else:
                selected_days = [int(x) for x in weekdays.split(',') if x]
                check_date = last_date.addDays(1)
                is_broken = False
                while check_date < QDate.currentDate():
                    if check_date.dayOfWeek() in selected_days:
                        current_misses += 1
                        is_broken = True
                    check_date = check_date.addDays(1)
                if is_broken:
                    streak = 0
                    conn.execute("UPDATE habits SET streak = 0 WHERE name = ?", (name,))

            total_missed_display = db_missed + current_misses

            self.table.insertRow(i)

            name_item = QTableWidgetItem(name)
            name_item.setData(Qt.ItemDataRole.UserRole, name)
            self.table.setItem(i, 0, name_item)

            cat_item = QTableWidgetItem(cat)
            cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 1, cat_item)

            streak_item = QTableWidgetItem(str(streak))
            streak_item.setFlags(streak_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 2, streak_item)

            days_item = QTableWidgetItem(str(days_ago))
            days_item.setFlags(days_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 3, days_item)

            miss_item = QTableWidgetItem(str(total_missed_display))
            miss_item.setFlags(miss_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 4, miss_item)

        conn.commit()
        conn.close()

        self.table.resizeRowsToContents()
        self.table.blockSignals(False)
        self.update_charts(None)

    def add_habit(self):
        conn = sqlite3.connect('tracker.db')
        conn.execute(
            "INSERT INTO habits (name, streak, interval_days, last_done_date, category, total_done, total_missed, schedule_type, weekdays) VALUES (?, 0, ?, ?, ?, 0, 0, 'interval', '')",
            (self.name_in.text(), self.int_in.value(), QDate.currentDate().toString(Qt.DateFormat.ISODate),
             self.cat_in.currentText()))
        conn.commit()
        conn.close()
        self.load_data()

    def increment_habit(self):
        if not self.table.selectedItems(): return
        row = self.table.selectedItems()[0].row()
        name = self.table.item(row, 0).text()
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
        self.load_data()

        if self.parent_app and hasattr(self.parent_app, 'load_habits'):
            self.parent_app.load_habits()

    def delete_habit(self):
        if not self.table.selectedItems(): return
        row = self.table.selectedItems()[0].row()
        name = self.table.item(row, 0).text()
        conn = sqlite3.connect('tracker.db')
        conn.execute("DELETE FROM habits WHERE name = ?", (name,))
        conn.commit()
        conn.close()
        self.load_data()

        if self.parent_app and hasattr(self.parent_app, 'load_habits'):
            self.parent_app.load_habits()