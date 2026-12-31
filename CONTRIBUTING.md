# Contributing

Thanks for wanting to help! Bug reports, word list fixes, new languages and code are all welcome.

## Reporting a bug or suggesting an idea

[Open an issue](https://github.com/nezjusz/typing-trainer/issues/new/choose) and pick a template.
For anything bigger than a small fix, please open an issue before writing code.

## Setting up

Install the requirements listed in the [README](README.md#-getting-started), fork the repo, then:

```bash
git clone https://github.com/YOUR-USERNAME/typing-trainer.git
cd typing-trainer
git switch -c my-change
python3 main.py
```

## Adding or fixing a language

Word lists live in [`words.py`](words.py). A good list:

- has more than 80 common, correctly spelled words (the tests check the number)
- uses the language's own name as its key, such as `"Suomi"`
- has no offensive words, and no apostrophes or hyphens

New languages appear in the menu automatically. Please add the name to the README too.

## Changing code

- Keep test logic in `engine.py`, without any GTK code, so it stays easy to test.
- Everything must work with only a keyboard.
- Use the standard library, GTK and libadwaita. Please avoid new dependencies.
- Keep animations light, because the app should run well on older laptops.

## Before you open a pull request

1. Run `python3 test_engine.py` and `python3 test_app.py`. GitHub runs both on every pull request too.
2. Start the app and try your change.
3. Add a screenshot if it changes how the app looks.

By contributing, you agree that your work is shared under the [MIT License](LICENSE).
