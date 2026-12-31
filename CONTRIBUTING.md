# Contributing

Thanks for wanting to help! Bug reports, word list fixes, new languages and code are all welcome.

## Reporting a bug or suggesting an idea

[Open an issue](https://github.com/nezjusz/typing-trainer/issues/new/choose) and pick a template.
For anything bigger than a small fix, please open an issue before writing code.

## Adding or fixing a language

You don't need to know how to code, and you can do it all on the GitHub website.

**To fix a word:** open the language in the [`words`](words) folder, click the pencil icon, make your change,
then click **Commit changes** and follow the steps to open a pull request.

**To add a language:**

1. [Create a new file](https://github.com/nezjusz/typing-trainer/new/main/words) in the `words` folder.
2. Name it after the language, in that language, such as `Suomi.txt`.
3. Write one word per line.
4. Click **Commit changes** and follow the steps to open a pull request.

The app finds the file by itself. A good list has:

- more than 80 common, correctly spelled words, each listed once
- only letters, so no apostrophes, hyphens or numbers
- no offensive words

GitHub checks the list for you and shows what to fix if something is wrong.

## Setting up for code changes

Install the requirements listed in the [README](README.md#-getting-started), fork the repo, then:

```bash
git clone https://github.com/YOUR-USERNAME/typing-trainer.git
cd typing-trainer
git switch -c my-change
python3 main.py
```

## Changing code

- Keep test logic in `engine.py`, without any GTK code, so it stays easy to test.
- Everything must work with only a keyboard.
- Use the standard library, GTK and libadwaita. Please avoid new dependencies.
- Keep animations light, because the app should run well on older laptops.

## Before you open a pull request with code

1. Run `python3 test_engine.py` and `python3 test_app.py`. GitHub runs both on every pull request too.
2. Start the app and try your change.
3. Add a screenshot if it changes how the app looks.

By contributing, you agree that your work is shared under the [MIT License](LICENSE).
