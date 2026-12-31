<div align="center">

<img src="icons/typing-trainer.svg" alt="" width="128">

# Typing Trainer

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
- **Weak letter practice:** gives you more words with the letters you miss most
- **Results screen:** speed, accuracy, mistakes and missed letters after every test
- **Progress graph:** see your speed over your last 50 tests
- **10 languages** and **10 test lengths**, from 10 seconds to 10 minutes
- **Best scores** saved for each language and length
- **Keyboard friendly:** no mouse needed
- **Private:** no network access, and your scores stay in the app's folder

## 📸 Screenshots

| Results | Languages |
|:---:|:---:|
| <img src="screenshots/result.png" alt="Results screen with speed, accuracy and missed letters" width="520"> | <img src="screenshots/languages.png" alt="Language dropdown menu" width="150"> |

<div align="center">
<img src="screenshots/progress.png" alt="Progress graph of typing speed per test, with example data" width="720">
<br><em>Progress graph (example data)</em>
</div>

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
| <kbd>F4</kbd> | Turn weak letter practice on or off |
| <kbd>F5</kbd> | Open or close the progress graph |
| <kbd>←</kbd> <kbd>→</kbd> | Choose a test in the graph |
| <kbd>Enter</kbd> | Try again, from the results screen |
| <kbd>Backspace</kbd> | Delete a letter |
| <kbd>Ctrl</kbd> + <kbd>Backspace</kbd> | Delete a word |
| <kbd>Ctrl</kbd> + <kbd>Q</kbd> | Quit |

## 🌍 Languages

Čeština · Deutsch · English · Español · Français · Italiano · Nederlands · Polski · Português · Svenska

Each language is a plain text file in the [`words`](words) folder. Add a file and it shows up in the menu.
**No coding needed:** see [how to add a language](CONTRIBUTING.md#adding-or-fixing-a-language).

## 📏 How scoring works

- **WPM** is the number of correct characters divided by 5, per minute.
- **Accuracy** is the share of key presses that were right. Fixing a mistake still counts it.
- **Weak letters** come from your last 20 tests in that language. Practice tests don't change your best score.
- **Abandoned tests** with almost no typing (under 1 key per 3 seconds) are not saved.
- **Saved results:** the newest 500 are kept, plus your best score for each language and length.

## 🗂️ Project layout

| File | Purpose |
|---|---|
| `main.py` | Window, menus and keyboard handling |
| `lineview.py` | Animated text and time bar |
| `chart.py` | Progress graph |
| `engine.py` | Test logic and saved scores |
| `icons/` | App icon |
| `words/` | Word lists, one text file per language |
| `test_engine.py` | Tests for the logic and word lists |
| `test_app.py` | Opens the app and checks that it works |

## 🤝 Contributing

Bug reports, ideas and new languages are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## 📄 License

[MIT](LICENSE) © nezjusz
