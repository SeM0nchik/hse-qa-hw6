# ДЗ 6. Статический анализ и CI

Python-клиент для учебного клиент-серверного приложения. [Задание в Smart LMS](https://edu.hse.ru/mod/assign/view.php?id=2405141).

## Запуск

В корне проекта, с Python 3.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-analysis.txt
python scripts/static_analysis.py
```

Команда последовательно запускает Black, Flake8, проверку когнитивной сложности, Pyrefly, Vulture, Bandit и pytest. Итоговый файл — `static-analysis.md`. [GitHub Actions](https://github.com/SeM0nchik/hse-qa-hw6/actions/workflows/static-analysis.yml) публикует его в сводке задания и в артефакте `static-analysis-report`.

Два HTTP-теста запускают приложенный в учебном архиве сервер, когда рядом с исходниками есть каталог `server/` с `HomeTask04Java.jar` и его зависимостями. Для этого запуска нужен JDK 25. В публичной копии и GitHub Actions те же тесты выполняются с локальной HTTP-фикстурой, которая возвращает ответы формата Java. Для собственного запущенного сервера можно задать `SERVER_URL`.

## Отчёты

- [Аналитическая часть](reports/analysis.md)
- [Исходный вывод анализаторов](reports/before.md)
- [Диагностика после исправления отступа](reports/after-syntax-only.md)
- [Локальный прогон с Java](reports/local-java.md)
- [Дополнительный анализ тестов](reports/test-audit.md)
