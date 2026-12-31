<div align="center">

# ⌨️ Typing Trainer

**A small, smooth typing test for the GNOME desktop.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![GTK 4](https://img.shields.io/badge/GTK-4-4A86CF?logo=gtk&logoColor=white)
![libadwaita](https://img.shields.io/badge/libadwaita-1.6+-9141AC?logo=gnome&logoColor=white)
[![Tests](https://github.com/nezjusz/typing-trainer/actions/workflows/tests.yml/badge.svg)](https://github.com/nezjusz/typing-trainer/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-2EC27E)](LICENSE)

<img src="screenshots/typing.png" alt="Typing test in progress, with the current line above a dimmed next line" width="720">

</div>

## ✨ Features

- **Two lines at a time:** the line you are typing, and a preview of the next one
- **Smooth animations:** gliding cursor, sliding lines and a time bar that moves on every frame
- **Live results:** speed (WPM) and accuracy update as you type
- **10 languages** and **10 test lengths**, from 10 seconds to 10 minutes
- **Best scores** saved for each language and length
- **Keyboard friendly:** no mouse needed
- **Private:** no network access, and your scores stay in the app's folder

## 📸 Screenshots

| Results | Languages |
|:---:|:---:|
| <img src="screenshots/result.png" alt="Pop-up showing the final speed and accuracy" width="520"> | <img src="screenshots/languages.png" alt="Language dropdown menu" width="150"> |

## 🚀 Getting started

You need Python 3, GTK 4.12+, libadwaita 1.6+ and PyGObject.

**Debian 13 or newer**

```bash
sudo apt install git python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

**Run it**

```bash
git clone https://github.com/nezjusz/typing-trainer.git
cd typing-trainer
python3 main.py
```

## ⌨️ Shortcuts

| Key | Action |
|---|---|
| <kbd>Tab</kbd> | Restart with new words |
| <kbd>F2</kbd> | Choose a language |
| <kbd>F3</kbd> | Choose a test length |
| <kbd>Backspace</kbd> | Delete a letter |
| <kbd>Ctrl</kbd> + <kbd>Backspace</kbd> | Delete a word |
| <kbd>Ctrl</kbd> + <kbd>Q</kbd> | Quit |

## 🌍 Languages

Čeština · Deutsch · English · Español · Français · Italiano · Nederlands · Polski · Português · Svenska

To add words or a new language, edit [`words.py`](words.py). New languages show up in the menu automatically.

## 📏 How scoring works

- **WPM** is the number of correct characters divided by 5, per minute.
- **Accuracy** is the share of key presses that were right. Fixing a mistake still counts it.

## 🗂️ Project layout

| File | Purpose |
|---|---|
| `main.py` | Window, menus and keyboard handling |
| `lineview.py` | Animated text and time bar |
| `engine.py` | Test logic and saved scores |
| `words.py` | Word lists |
| `test_engine.py` | Tests for the logic and word lists |
| `test_app.py` | Opens the app and checks that it works |

## 🤝 Contributing

Bug reports, ideas and new languages are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## 📄 License

[MIT](LICENSE) © nezjusz
