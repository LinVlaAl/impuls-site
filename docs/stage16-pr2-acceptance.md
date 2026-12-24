# Этап 16 — расширенная локальная приёмка PR № 2

Дата: 24 декабря 2026 года. База проверки: точный архив коммита 89200f605aeb85a685141910a4ca34c4f638f50a из GitHub; расширен только регрессионный тест. Прикладной JavaScript не менялся.

## Результаты

Тест сравнивает все 162 поля опросного листа с исходными значениями, полученными нативным form.reset() на отдельной форме-копии, до имитации восстановления браузером. На текущей странице присутствуют text, date, select, email, tel, number, checkbox, textarea.

Успешны Chromium, Firefox и WebKit (Linux Playwright): исходные значения всех полей, отмена очистки без изменения полей и черновика, подтверждённая очистка, сохранность корзины и остальных ключей localStorage, создание нового черновика без прежних контактов и комментариев, отсутствие pageerror в проверяемом сценарии.

Дополнительно успешны tests/test_site_corrections.py (включает сборку), tests/test_survey_conflicts_browser.py, tests/test_survey_draft_browser.py и tests/test_survey_journey_browser.py. Всего 7 успешных процессов; адаптивные сценарии выполнялись на ширинах 320, 390, 1440.

Отрицательный контроль: после временной подстановки js/10-surveyDraft.js из main до исправления и пересборки новый тест в Chromium ожидаемо отклоняет результат очистки на проверке соответствия нативному сбросу. Исправленная версия восстановлена и пересобрана.

Первый запуск расширенного теста выявил ошибку самого теста: клик вызывает blur/change и повторное сохранение с новым временем. Перед фиксацией состояния добавлен явный blur; прикладной код для этого не изменялся.

## Запуск

python tests/test_site_corrections.py
BROWSER=chromium python tests/test_survey_defaults_browser.py
BROWSER=firefox python tests/test_survey_defaults_browser.py
BROWSER=webkit python tests/test_survey_defaults_browser.py
python tests/test_survey_conflicts_browser.py
python tests/test_survey_draft_browser.py
python tests/test_survey_journey_browser.py

Нужны Playwright и установленные браузерные движки. WebKit в Linux не является проверкой на настоящем iPhone/Safari.

## Удалённая приёмка и ограничения

При чтении GitHub перед обновлением PR: open, draft, merged=false, mergeable_state=clean. Для 89200f6 combined status: pending, total_count=0, statuses=[]; отзывов нет. Это не успешный результат GitHub Actions. У текущего workflow deploy.yml единственный триггер — push в main; проверки pull_request не настроены, публикация загружает корень проекта (path: .).

В этом этапе workflow и main не изменяются, PR не сливается, публичный сайт не обновляется. Прежний HTTP 403 на запись workflow не проверялся повторно. Изолированная публикация и перенос офлайн-PDF из этапа 14 по-прежнему не входят в PR № 2. Сгенерированный index.html в GitHub не обновляется: существующий workflow выполняет build.py.
