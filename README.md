# 💧 WaterWink

**A tiny desktop buddy that reminds you to drink water!**

WaterWink is a cute animated desktop water reminder built with Python and PySide6. Instead of boring notifications, it brings a little character to your screen to remind you to stay hydrated.

## ✨ Features

- 💧 Animated water-drop character
- 🚶 Walk-in and walk-out animations
- 🥤 Drinking animation
- 💬 Random funny hydration reminders
- 👋 Cute goodbye wave
- ⏰ Customizable reminder interval
- 🖥️ System tray support
- 🎲 Random reminder messages

## 🛠️ Built With

- Python
- PySide6
- PyInstaller

## 📁 Project Structure

```text
WaterWink/
├── assets/
│   ├── character.png
│   ├── walk_1.png
│   ├── walk_2.png
│   ├── drink_1.png
│   ├── drink_2.png
│   ├── drink_3.png
│   ├── reminder.png
│   ├── happy_reminder.png
│   ├── wave_1.png
│   └── exit.png
├── main.py
└── requirements.txt
```

## ▶️ Run Locally

1. Clone this repository.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the application:

```bash
python main.py
```

## 📦 Standalone Windows App

A Windows executable can be created using PyInstaller:

```bash
pyinstaller --clean --noconfirm --onefile --windowed --name WaterWink --add-data "assets;assets" main.py
```

## 💡 Inspiration

What happens when a random thought meets Python?

Meet WaterWink! 😂💧

A little reminder that taking care of yourself can be fun too.

---

**Made with Python and a little creativity.** 💙
