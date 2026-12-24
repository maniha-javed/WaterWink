import sys
import random
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QSpinBox,
    QSystemTrayIcon, QMenu
)
from PySide6.QtCore import (
    Qt, QPropertyAnimation, QTimer, QPoint, QSettings
)
from PySide6.QtGui import QPixmap, QAction, QIcon


BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"


class SettingsWindow(QWidget):
    def __init__(self, waterwink):
        super().__init__()
        self.waterwink = waterwink

        self.setWindowTitle("WaterWink Settings")
        self.setFixedSize(320, 250)
        self.setStyleSheet("""
            QWidget {
                background-color: #F5EDF9;
                color: #563C70;
                font-size: 14px;
            }
        """)

        title = QLabel("💧 WaterWink Settings", self)
        title.setGeometry(25, 15, 270, 35)

        label = QLabel("Reminder interval (minutes):", self)
        label.setGeometry(25, 65, 270, 25)

        self.interval = QSpinBox(self)
        self.interval.setGeometry(25, 95, 270, 35)
        self.interval.setRange(1, 180)
        self.interval.setValue(
            self.waterwink.reminder_interval_ms // 60000
        )

        save_button = QPushButton("Save Settings", self)
        save_button.setGeometry(25, 150, 270, 35)
        save_button.clicked.connect(self.save_settings)

        test_button = QPushButton("Test Reminder 💜", self)
        test_button.setGeometry(25, 195, 270, 35)
        test_button.clicked.connect(self.waterwink.show_reminder)

    def save_settings(self):
        minutes = self.interval.value()
        self.waterwink.reminder_interval_ms = minutes * 60 * 1000

        self.waterwink.settings_store.setValue(
            "reminder_interval", minutes
        )
        self.waterwink.settings_store.sync()
        self.waterwink.reminder_timer.start(
            self.waterwink.reminder_interval_ms
        )
        self.close()


class WaterWink(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(390, 440)

        self.settings_store = QSettings("WaterWink", "WaterWinkApp")
        saved_interval = self.settings_store.value(
            "reminder_interval", 30, type=int
        )
        saved_interval = max(1, min(180, saved_interval))
        self.reminder_interval_ms = saved_interval * 60 * 1000

        self.messages = [
            "MANIHAAAA! HYDRATION EMERGENCY!!! 🚨",
            "YOUR WATER GLASS IS LONELY! 😭",
            "CODING CAN WAIT. WATER CANNOT! 💧",
            "EXCUSE ME?! WHEN DID YOU LAST DRINK WATER? 👀",
            "THREE SIPS. THAT'S AN ORDER! 🫡",
            "DON'T MAKE ME COME BACK WITH A MEGAPHONE!",
            "Your brain called. It requested hydration. 🧠",
            "Breaking news: you forgot water. AGAIN. 📰"
        ]

        # Character image area
        self.character = QLabel(self)
        self.character.setGeometry(10, 0, 370, 320)
        self.character.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Reminder bubble
        self.message = QLabel(self)
        self.message.setGeometry(45, 300, 300, 65)
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setWordWrap(True)
        self.message.setStyleSheet("""
            QLabel {
                background-color: #E9DDF5;
                color: #563C70;
                border-radius: 15px;
                padding: 8px;
                font-size: 14px;
                font-weight: bold;
            }
        """)

        self.button = QPushButton("I DRANK WATER! 💧", self)
        self.button.setGeometry(90, 375, 210, 45)
        self.button.setStyleSheet("""
            QPushButton {
                background-color: #A98AC5;
                color: white;
                border: none;
                border-radius: 18px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8965AC;
            }
        """)
        self.button.clicked.connect(self.dismiss_reminder)
        self.button.hide()
        self.message.hide()

        # Load available poses. Missing files fall back gracefully.
        self.frames = {
            "character": self.load_pose("character.png"),
            "walk": [
                self.load_pose("walk_1.png"),
                self.load_pose("walk_2.png")
            ],
            "drink": [
                self.load_pose("drink_1.png"),
                self.load_pose("drink_2.png"),
                self.load_pose("drink_3.png")
            ],
            "reminder": self.load_pose("reminder.png"),
            "wave": self.load_pose("wave_1.png"),
            "exit": self.load_pose("exit.png")
        }

        # Screen position
        screen = QApplication.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            self.end_x = area.right() - self.width() + 1
            self.start_x = area.right() + 1
            self.y = area.bottom() - self.height() + 1
        else:
            self.end_x, self.start_x, self.y = 800, 1200, 400

        self.phase = "idle"
        self.frame_index = 0
        self.drink_cycles = 0
        self.exiting = False

        # Slide animation
        self.animation = QPropertyAnimation(self, b"pos", self)
        self.animation.setDuration(950)
        self.animation.finished.connect(self.on_animation_finished)

        # Changes character pose while walking/drinking
        self.frame_timer = QTimer(self)
        self.frame_timer.timeout.connect(self.advance_frame)

        # Controls timing between stages
        self.stage_timer = QTimer(self)
        self.stage_timer.setSingleShot(True)
        self.stage_timer.timeout.connect(self.next_stage)

        # Automatic reminder timer
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.show_reminder)
        self.reminder_timer.start(self.reminder_interval_ms)

        self.settings = SettingsWindow(self)
        self.setup_tray()

        self.hide()
        # First reminder, shortly after startup.
        QTimer.singleShot(1200, self.show_reminder)

    def load_pose(self, filename):
        path = ASSETS_DIR / filename
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            print(f"Missing or unreadable image: {path}")
            return None
        return pixmap

    def set_pose(self, pixmap):
        if pixmap is None:
            pixmap = self.frames.get("character")
        if pixmap is None:
            return

        scaled = pixmap.scaled(
            350, 300,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.character.setPixmap(scaled)

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_pixmap = self.frames.get("character")
        if icon_pixmap:
            self.tray_icon.setIcon(QIcon(icon_pixmap))
        else:
            self.tray_icon.setIcon(QIcon())

        self.tray_icon.setToolTip("WaterWink - Stay Hydrated! 💧")

        tray_menu = QMenu()
        settings_action = QAction("Open Settings", self)
        settings_action.triggered.connect(self.open_settings)

        reminder_action = QAction("Show Reminder Now", self)
        reminder_action.triggered.connect(self.show_reminder)

        exit_action = QAction("Exit WaterWink", self)
        exit_action.triggered.connect(QApplication.quit)

        tray_menu.addAction(settings_action)
        tray_menu.addAction(reminder_action)
        tray_menu.addSeparator()
        tray_menu.addAction(exit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def open_settings(self):
        self.settings.interval.setValue(
            self.reminder_interval_ms // 60000
        )
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def show_reminder(self):
        # A manual test or scheduled reminder starts the sequence afresh.
        self.stage_timer.stop()
        self.frame_timer.stop()
        self.animation.stop()

        self.phase = "walking_in"
        self.frame_index = 0
        self.drink_cycles = 0
        self.message.hide()
        self.button.hide()

        self.set_pose(self.frames["walk"][0])
        self.show()
        self.raise_()
        self.move(self.start_x, self.y)

        self.frame_timer.start(180)
        self.animation.setStartValue(QPoint(self.start_x, self.y))
        self.animation.setEndValue(QPoint(self.end_x, self.y))
        self.animation.start()

    def on_animation_finished(self):
        if self.phase == "walking_in":
            self.frame_timer.stop()
            self.phase = "drinking"
            self.frame_index = 0
            self.drink_cycles = 0
            self.set_pose(self.frames["drink"][0])
            self.frame_timer.start(450)

        elif self.phase == "walking_out":
            self.frame_timer.stop()
            self.phase = "idle"
            self.hide()

    def advance_frame(self):
        if self.phase == "walking_in" or self.phase == "walking_out":
            walk_frames = self.frames["walk"]
            if walk_frames:
                self.frame_index = (self.frame_index + 1) % len(walk_frames)
                if self.phase == "walking_out":
                    self.set_pose(walk_frames[-1 - self.frame_index])
                else:
                    self.set_pose(walk_frames[self.frame_index])

        elif self.phase == "drinking":
            drink_frames = self.frames["drink"]
            if not drink_frames or all(frame is None for frame in drink_frames):
                self.frame_timer.stop()
                self.begin_reminder()
                return

            self.frame_index += 1
            if self.frame_index >= len(drink_frames):
                self.frame_index = 0
                self.drink_cycles += 1

            self.set_pose(drink_frames[self.frame_index])

            if self.drink_cycles >= 2:
                self.frame_timer.stop()
                self.begin_reminder()

    def begin_reminder(self):
        self.phase = "reminder"
        self.set_pose(self.frames["reminder"])
        self.message.setText(random.choice(self.messages))
        self.message.show()
        self.button.show()
        self.stage_timer.start(8000)

    def next_stage(self):
        if self.phase == "reminder":
            self.phase = "goodbye"
            self.message.hide()
            self.button.hide()
            self.set_pose(self.frames["wave"])
            self.stage_timer.start(1100)

        elif self.phase == "goodbye":
            self.phase = "turning"
            self.set_pose(self.frames["exit"])
            self.stage_timer.start(550)

        elif self.phase == "turning":
            self.phase = "walking_out"
            self.frame_index = 0
            self.set_pose(self.frames["walk"][-1])
            self.frame_timer.start(180)
            self.animation.stop()
            self.animation.setDuration(950)
            self.animation.setStartValue(QPoint(self.pos()))
            self.animation.setEndValue(QPoint(self.start_x, self.y))
            self.animation.start()

    def dismiss_reminder(self):
        # Acknowledging the reminder moves directly to the goodbye stage.
        self.stage_timer.stop()
        self.frame_timer.stop()
        if self.phase == "reminder":
            self.next_stage()
        self.reminder_timer.start(self.reminder_interval_ms)

    def closeEvent(self, event):
        # The app is designed to stay in the system tray.
        event.ignore()
        self.hide()


app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)

waterwink = WaterWink()
sys.exit(app.exec())
