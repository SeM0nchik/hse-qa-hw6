# Фактический отчёт о проверках

Python 3.12.13 · darwin

## 1. Black

Команда: `black --check --diff src tests scripts`

Код возврата: **0**.

```text
All done! ✨ 🍰 ✨
18 files would be left unchanged.
```

## 2. Flake8

Команда: `flake8 src --extend-ignore=CCR001`

Код возврата: **0**.

Консольный вывод пуст.

## 3. Когнитивная сложность

Команда: `flake8 src --select=CCR001 --max-cognitive-complexity=7`

Код возврата: **0**.

Консольный вывод пуст.

## 4. Pyrefly

Команда: `pyrefly check --config pyrefly.toml`

Код возврата: **0**.

```text
 INFO Checking project configured at `<project>/pyrefly.toml`
 INFO 0 errors
```

## 5. Vulture

Команда: `vulture src`

Код возврата: **0**.

Консольный вывод пуст.

## 6. Bandit

Команда: `bandit -r src`

Код возврата: **0**.

```text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.13
Run started:2026-12-12 10:16:57.688557+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 490
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
```

## 7. pytest

Команда: `pytest -q -rs`

Код возврата: **0**.

```text
........................................................................ [ 90%]
........                                                                 [100%]
80 passed in 5.71s
```
