# S09: три этапа

Требования: [S09 курса](https://github.com/hse-rbpo-bachelor-2026/course/tree/main/seminars/S09).
Учебный объект: [s09-sast-secrets](https://github.com/hse-rbpo-bachelor-2026/s09-sast-secrets),
копия в `lab/`, отдельно от приложения клуба.

## До занятия

Использованы Windows, Git, .NET SDK 10.0.401 и Docker Linux Engine.
[SDK](evidence/lab/sdk.log), [locked restore](evidence/lab/restore.log),
[исходные тесты](evidence/lab/tests-baseline.log): 4 passed, 1 skipped.
SDK и NuGet установлены в игнорируемую `.tools-s09/`.
Semgrep CE 1.175.0 и Gitleaks 8.30.1 запускаются без сети из образов,
закреплённых по digest в `lab/scripts/`. Команды подготовки и требования к
VS Code/REST Client приведены в [инструкции стенда](lab/README.md).

## На занятии

1. Область: три C#-файла `lab/src`, пять правил `lab/semgrep.yml`.
   [Снимок до](evidence/lab/source-before.json) содержит SHA256 исходников и правил.
   commit/status равны null: стенд получен архивом без собственного `.git`.
   Точную версию задают хеши. [Собственный Semgrep](evidence/lab/semgrep-before.json):
   8 сигналов. `lab/reports/` содержит чужие примеры преподавателя;
   собственные прогоны — только в `evidence/lab/`.
   В повторном отчёте фактически проверены также три сгенерированных C#-файла
   `src/NotesApi/obj/Debug/net10.0/`: скрипт использует `--no-git-ignore`.
   Они не дали дополнительных сигналов; перечень файлов сохранён в `paths.scanned`.
2. `sql-commandtext-assignment` и `sql-commandtext-concat` в `Search` указывают
   на одну причину: входы `q` из GET и `owner` из `X-User` конкатенировались в SQL.
   Путь: `Program.cs` → `NotesRepository.Search` → `Read` → `ExecuteReader`.
   [HTTP до](evidence/lab/http-before.json): payload `%' OR 1=1 -- ` возвращает
   Alice заметку Bob. Это подтверждённая SQL-инъекция и нарушение изоляции владельцев.
3. Включён подготовленный `Search_Injection_Does_Not_Return_Bobs_Note`.
   [Красный тест](evidence/lab/tests-red.log): 1 failed, 4 passed; падение на
   присутствии ID Bob, не на ошибке сборки/HTTP.
4. [Исправление Search](lab/src/NotesApi/NotesRepository.cs): постоянный SQL,
   оба входа передаются как `$owner` и `$query` через `AddWithValue`.
   Поиск по подстроке сохранён; `X-User` остаётся учебным переключателем.
5. [Тесты после](evidence/lab/tests-after.log): 5 passed, 0 skipped.
   Проверены обычный поиск, отсутствие результатов, создание с апострофом, health.
   [HTTP после](evidence/lab/http-after.json): Alice видит свою обычную заметку,
   инъекция не возвращает Bob.
6. [Semgrep после](evidence/lab/semgrep-after.json): 7 сигналов; конкатенация
   больше не обнаруживается, широкое правило присваивания SQL остаётся.
   [Снимок после](evidence/lab/source-after.json) связывает rerun с версией.
   Команды и коды возврата находятся в соседних `*.command.json`.

Разбор всех сигналов — [FINDINGS.md](../../FINDINGS.md), записи LAB-S09.

## Секрет в истории

Bundle `lab/fixtures/secret-history.bundle` развёрнут отдельно в
`.tools-s09/s09-secret-history`. [Git log](evidence/lab/secret-history.log).
[Дерево](evidence/lab/gitleaks-tree.json): 0;
[история](evidence/lab/gitleaks-history.json): 1, `demo-settings.env:1`,
коммит `34d695f7967849875928173c3d4c03c8dc20c52e`. Значение скрыто.
`rbpo-training-token` применяется только к этому bundle.
Удаление из HEAD не удаляет секрет из истории. При реальной утечке сначала
отзывают/ротируют ключ, проверяют использование и область доступа, затем согласуют
очистку истории и копий; переписывание истории не заменяет отзыв.

## После занятия

При проверке текущей рабочей копии повторно выполнены тесты: C# — 5 прошли
([лог](evidence/review/tests-clean.log), [TRX](evidence/review/tests-clean.trx));
Python — 38 прошли, 7 PostgreSQL-тестов пропущены без `TEST_DATABASE_URL`.
До удаления комментариев SHA256 файлов из `source-after.json` совпали с C#-стендом;
хеши артефактов из обоих `run-info.json` также совпали. Старые отчёты не перезаписывались.
Это проверка сохранённых результатов и тестов; новые запуски анализаторов
в рамках этой сверки не выполнялись.

На Python-проект перенесены Bandit и Gitleaks со штатными правилами, включая
доступную историю. [Результаты и команды](README.md),
[цепочка проекта](verification-chain.md), [реестр](../../FINDINGS.md).
Подтверждённых дефектов нет; искусственный дефект не добавлялся.
Два B105 и три совпадения Gitleaks обоснованы, повторные проверки сохранены.
Эти снимки предшествуют C#-лабораторной и не подтверждают сканирование нового
дерева целиком. PostgreSQL-тесты в них пропущены.

Повторение лабораторной из `lab`: `dotnet restore NotesApi.slnx --locked-mode`,
`dotnet test NotesApi.slnx --no-restore`, затем `scripts/record-source.ps1 -Label after`
и `scripts/scan-sast.ps1 -Label after`. Полные команды — в `lab/README.md`.
Перед сборкой завершайте HTTP-сервер: Windows блокирует его исполняемый файл.
Для исходной уязвимой версии используйте отдельную копию репозитория преподавателя.

Личный вклад остаётся добавить в [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md). Прежние README.md, AI_USAGE.md и CONTRIBUTIONS.md восстановлены до состояния перед S09. Ссылки на них приведены здесь, сами документы не дополнялись.

Из нового C#-кода и PowerShell-скриптов удалены комментарии. Логика не менялась.
После этого все 5 тестов прошли. Сборка выполнена с параметром -p:OutputPath=bin/Review/, потому что обычные файлы сборки заняты запущенным сервером.
Текущие хеши записаны в evidence/review/source-current.json. Старые отчёты оставлены без изменений: номера строк в них относятся к коду с комментариями. Повторный запуск Semgrep после удаления комментариев не выполнен: Docker Engine недоступен из текущего окружения.
