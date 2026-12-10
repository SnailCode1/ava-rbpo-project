# Вклад участников

## M1

| Результат | Вклад | Проверяемый след |
| --- | --- | --- |
| Паспорт проекта и требования безопасности | Участвовал в выборе проекта и обсуждении его функций. Подготовил требования безопасности. | [Паспорт проекта](./PROJECT.md), [первичная редакция SR](https://github.com/SnailCode1/ava-rbpo-project/commit/5296e10acf670d10c7f4e8b27bb54414ebce8e32) |
| S06 и S07 | Описал проверки серверных полей при выдаче абонемента и доступа к истории посещений. Зафиксировал сценарии, результаты и границы проверок. | [Материалы S06](https://github.com/SnailCode1/ava-rbpo-project/commit/1c1c8b125d427919a2a3c85d7e9cdb7eaa70b9ec), [материалы S07](https://github.com/SnailCode1/ava-rbpo-project/commit/6ff73fa5e1110f340a85ee95dcdbcf5bafcbcdf4), [результаты S06 и S07](./EVIDENCE.md#s06-цепочка-подтверждения-свойства-безопасности) |
| S08 | Добавил описание стенда и рабочий процесс GitHub Actions для сборки, автоматических тестов и проверки запуска через Compose. | [Изменения S08](https://github.com/SnailCode1/ava-rbpo-project/commit/abd9d5fa945f2a1fe1abb2b8042a0bf83609fe1c), [результаты S08](./EVIDENCE.md#s08-сборка-тесты-и-стенд-проверок) |

## M2

| Результат | Вклад | Проверяемый след |
| --- | --- | --- |
| Паспорт проекта, сервер и проектные решения безопасности | Участвовал в выборе проекта и обсуждении его функций. Подготовил проектные решения и реализовал сервер приложения. | [Паспорт проекта](./PROJECT.md), [сервер](./product/src/club_service), [первичная редакция D](https://github.com/SnailCode1/ava-rbpo-project/commit/62f607a7cb7735ebe08ca6eedbd77aac2d9f728a) |
| Транзакционная согласованность | Добавил автоматические проверки на PostgreSQL для конкурентной регистрации визитов, подтверждения оплаты и заморозки, а также для отката при ошибке базы. | [Изменения тестов](https://github.com/SnailCode1/ava-rbpo-project/commit/550037d9fff2a106e13707dc3046548a021b7485), [результат CI](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588294/artifacts/16382716460) |
| Образ продукта и `nosniff` | Добавил защитный заголовок в приложение, тест ответа при необработанной ошибке и перевёл S11 и S12 на основной Dockerfile. | [Изменение](https://github.com/SnailCode1/ava-rbpo-project/commit/af369275eb51e41ba138e28a026354f1bce78d7d), [проверка S12](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588311/artifacts/16383970219) |

## M3

| Результат | Вклад | Проверяемый след |
| --- | --- | --- |
| Паспорт проекта и модель угроз | Участвовал в выборе проекта и обсуждении его функций. Подготовил модель угроз. | [Паспорт проекта](./PROJECT.md), [изменения модели угроз](https://github.com/SnailCode1/ava-rbpo-project/commit/1982aac0b1058d2b117286fc37783d76e0903b36) |
| S09 и S11 | Добавил автоматизированные проверки исходников, истории Git, зависимостей и образа, отчёты и разбор результатов. | [Изменения S09](https://github.com/SnailCode1/ava-rbpo-project/commit/50f504a9696b4a5f7cdcab641f16306a7c9d2a2c), [изменения S11](https://github.com/SnailCode1/ava-rbpo-project/commit/601785f1f6dca84d817ac19175c96f083fd3a28e), [реестр S11](./security/s11/FINDINGS.md) |
| S12 | Добавил воспроизводимую пассивную проверку с ZAP, первую обёртку для `nosniff` и материалы повторной проверки заголовка. | [Изменения S12](https://github.com/SnailCode1/ava-rbpo-project/commit/b06e7c579adaae718c1882d422abb7e7840f1a60), [первичные результаты](./security/s12/evidence/product), [F-S12-01](./FINDINGS.md#f-s12-01-отсутствовал-nosniff-у-приложения-клуба) |
