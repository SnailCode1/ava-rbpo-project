# S11: ход проверки

## Учебный стенд

Исходная версия: `0883f0590da597ad8b0bc69fb371947a1b7e075c`.
Образ: `sha256:aa45874505d4a3660b6eae3f58d721eda670cc15e54ba9c765e13ae6d9556700`.

Исходники получены из репозитория курса. Перед запуском удалены комментарии,
через restore созданы lock-файлы и зафиксирована локальная версия.
Рабочее дерево перед сборкой было чистым.

1. [Исходный запуск](evidence/lab/before/run-info.json) фиксирует инструменты,
   образ и SHA256 отчётов. [SBOM](evidence/lab/before/image.cdx.json) содержит
   799 компонентов, включая Newtonsoft.Json 12.0.3 и System.Drawing.Common 4.7.0.
2. [SCA](evidence/lab/before/sca.json) и [образ](evidence/lab/before/image-scan.json)
   содержат CVE-2024-21907. POST `/rules/preview` читает тело запроса и передаёт
   его в `JsonConvert.DeserializeObject`. Вызов доступен для внешнего ввода.
3. Принято решение обновить Newtonsoft.Json до 13.0.1.
   [Изменение](lab/fix.patch) включает версию пакета и два машинных lock-файла.
   System.Drawing.Common и Dockerfile в этом исправлении не менялись.
4. Исправленная версия: `70d609b4664af934d7eff04ad967ca64c9fe29bd`.
   Новый образ: `sha256:03d54182a2421c80fa568eed5e200d15bc30d385594039a55bde1195993ef214`.
5. [Повторный запуск](evidence/lab/after/run-info.json): SBOM по-прежнему содержит
   799 компонентов, Newtonsoft.Json теперь 13.0.1. CVE-2024-21907 отсутствует
   в SCA, image scan и проверке SBOM. CVE-2021-24112 остаётся.
6. [Тесты до](evidence/lab/before/s11-tests.trx) и
   [после](evidence/lab/after/s11-tests.trx): по 3 прошедших безопасных сценария.
   Они проверяют обычное поведение, а не воспроизводят отказ в обслуживании.

SCA видит одну причину в lock-файле и в `.deps.json`, поэтому две записи
Newtonsoft до исправления относятся к одному решению.

Для восстановления обеих версий сохранён [Git bundle](lab/source-history.bundle).
Из корня проекта:

```powershell
git clone security/s11/lab/source-history.bundle security/s11/.work/demo-sbom
cd security/s11/.work/demo-sbom
git checkout s11-before
dotnet restore tests/DemoSbom.Tests/DemoSbom.Tests.csproj --locked-mode
powershell -ExecutionPolicy Bypass -File scripts/collect.ps1 -Stage before
git checkout main
powershell -ExecutionPolicy Bypass -File scripts/collect.ps1 -Stage after
```

Повторный запуск использует доступные на тот момент базовые теги и базу Trivy,
поэтому образ и часть сигналов могут отличаться от сохранённых.
Хеши экспортированных файлов и upstream-коммит записаны в
[lab-source.json](evidence/lab-source.json). `offline/` содержит учебные примеры,
они не использованы вместо собственных запусков.

## Приложение клуба

Код приложения: коммит `50f504a9696b4a5f7cdcab641f16306a7c9d2a2c` — полный хеш и снимок файлов находятся
в [исходном run-info](evidence/product/before/run-info.json).
Файлы продукта между двумя сборками не менялись.

| Этап | Dockerfile | Image ID |
| --- | --- | --- |
| До | product/Dockerfile | sha256:0bb30c199e89c074b5eb98b36d46da7109aebe1e92f74825f33bd09f00061f27 |
| После | security/s11/Dockerfile | sha256:ff5073b58bc565e0ed89bc7bf62266c141d1ebb34e11ac3c95d24b0bfd2380cc |

Первый [образ](evidence/product/before/image-scan.json) дал сигналы для старого
pip и системных пакетов. В отдельном Dockerfile обновлены pip и доступные пакеты
Debian, а исходный базовый образ закреплён по digest. Точные действия есть в коде
и `build.log`; хеш Dockerfile записан в `run-info.json` каждого этапа.

После сборки повторены SCA, Syft и обе проверки образа/SBOM.
Сигналы pip исчезли, число системных записей снизилось с 392 до 341.
У оставшихся Python-сигналов источник — вложенная SBOM pip, это разобрано
в [реестре](FINDINGS.md). Правила сканера не отключались.

[Тесты до](evidence/product/before/tests.xml) и
[после](evidence/product/after/tests.xml): 45 прошли, пропусков нет.
Тестовые контейнеры удалены после запуска. Их установка зависимостей не меняла
сохранённые образы. Сравнение `runtime-packages.json` с `test-environment.json`
подтверждает неизменность версий runtime-пакетов.

Итоговые отчёты относятся к конкретным локальным образам и датам базы.
Оставшиеся системные сигналы не объявлены исправленными или безопасными.
