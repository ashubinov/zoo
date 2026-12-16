# Резервная копия и проверка восстановления

[README](../README.md) · [Протокол И6](I6.md) · [Показ и акт](ACCEPTANCE.md)

Цель F01–F03 — проверить сохранность данных при перезапуске приложения, а затем открыть копию через отдельный экземпляр Zoo. Инструкция рассчитана на PowerShell из корня проекта. Все команды выполняйте в одном окне. Проверка не требует остановки исходной БД.

## 1. Новый тестовый стенд

Если проект `zoo-i6` уже работает и содержит нужные записи, **не запускайте повторно подготовку**. Используйте существующие настройки проекта. Для работы с запущенным приложением достаточно [открыть стенд](http://127.0.0.1:8012/). Остановка контейнера тестовой БД очищает обе временные базы.

Следующие команды предназначены для нового проекта на свободных портах 8012 и 8013. Они используют временные настройки вместо основного файла .env. Для новой установки введите их в отдельном окне PowerShell.

```powershell
$env:POSTGRES_PASSWORD = (New-Guid).ToString()
$env:ZOO_TEST_PORT = '8012'
$dc = @('compose','-p','zoo-i6','-f','docker-compose.yml','-f','compose.test.yml')
docker @dc build --no-cache app
if ($LASTEXITCODE) { throw 'Ошибка сборки' }
docker @dc up -d --wait --wait-timeout 120
if ($LASTEXITCODE) { throw 'Стенд не готов' }
docker @dc ps
Invoke-RestMethod http://127.0.0.1:8012/api/health
docker @dc exec -T app alembic current
docker @dc exec -T app alembic check
docker @dc exec -T app python -m pytest -q tests
if ($LASTEXITCODE) { throw 'Проверьте результаты регрессии' }
docker @dc exec -T app python tests/delivery.py seed
```

Ответ health должен содержать `zoo_test`. На свежем стенде в employee только первый зоотехник. [Сценарий подготовки](../tests/delivery.py) откажется создавать примеры при заполненных справочниках. Он использует HTTP API и сразу проверяет данные. Режим `verify` повторяет проверку без создания заданий и успешных отметок.

| Роль | Тестовый логин | Тестовый пароль | Что видно 02.12.2026 |
|---|---|---|---|
| Зоотехник | tester | zoo-demo-123 | Все пять заданий, в истории Бони две записи |
| Смотритель А | demo-ivan | test-keeper | Симба 09:00, Боня 11:00 и 15:00. Выполнено 11:00 с комментарием |
| Смотритель Б | demo-petrova | test-keeper | Тимофей 12:00 и Боня 17:00. Выполнено 17:00 без комментария |

Это открытые учебные данные только для локального тестового стенда. Используйте дату **02.12.2026** в графике независимо от даты запуска. В истории отражается фактический момент подтверждения. До сравнения копии воздержитесь от добавления или изменения записей.

## 2. F01 · Перезапуск

Запишите значение SHA-256, напечатанное при подготовке. Оно вычислено по ответам API со списками сотрудников, животных, кормов, рационов, заданиями и фактами выполнения. Пароли, сеансы и секреты в сравнении не участвуют.

```powershell
docker @dc restart app
docker @dc up -d --no-deps --wait --wait-timeout 120 app
if ($LASTEXITCODE) { throw 'API не готов после перезапуска' }
docker @dc exec -T app python tests/delivery.py verify
if ($LASTEXITCODE) { throw 'Ошибка проверки данных' }
```

Проверьте совпадение суммы и времени отметок. Завершите открытые сеансы приложения на этом стенде перед подсчётом строк. Сравнение числа строк выполняется одним запросом.

```powershell
$counts = @'
SELECT 'employee' AS table_name, count(*) AS rows FROM employee
UNION ALL SELECT 'auth_session', count(*) FROM auth_session
UNION ALL SELECT 'animal', count(*) FROM animal
UNION ALL SELECT 'feed', count(*) FROM feed
UNION ALL SELECT 'ration', count(*) FROM ration
UNION ALL SELECT 'ingredient', count(*) FROM ingredient
UNION ALL SELECT 'task', count(*) FROM task
UNION ALL SELECT 'completion', count(*) FROM completion
UNION ALL SELECT 'alembic_version', count(*) FROM alembic_version
ORDER BY 1
'@
docker @dc exec -T db psql -U zoo -d zoo_test -c $counts
```

## 3. F02 · Копия PostgreSQL

Создайте архив custom в контейнере и перенесите его на диск. Так PowerShell не преобразует двоичный поток в текст. Сумма файла отличается от суммы API, поскольку архив содержит также структуру БД, хеши паролей и служебные данные. Храните его отдельно от публикуемого кода. Каталог backups и файлы .dump исключены из Git.

```powershell
New-Item -ItemType Directory -Force -Path ./backups | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$file = "zoo-i6-$stamp.dump"
docker @dc exec -T db pg_dump -U zoo -d zoo_test -Fc -f "/tmp/$file"
if ($LASTEXITCODE) { throw 'Ошибка pg_dump' }
docker @dc cp "db:/tmp/$file" "./backups/$file"
if ($LASTEXITCODE) { throw 'Копия не перенесена' }
Get-FileHash "./backups/$file" -Algorithm SHA256
```

Для проверки ранее созданного архива присвойте `$file` его имя без каталога. Сверьте SHA-256 с сохранённым значением. Следующая команда возвращает в контейнер именно файл с диска.

```powershell
docker @dc cp "./backups/$file" "db:/tmp/check-$file"
if ($LASTEXITCODE) { throw 'Архив не прочитан' }
$toc = docker @dc exec -T db pg_restore --list "/tmp/check-$file"
if ($LASTEXITCODE) { throw 'Ошибка чтения оглавления' }
$toc | Select-String ' TABLE DATA |Format:'
if (($toc | Select-String ' TABLE DATA ').Count -ne 9) { throw 'Проверьте состав архива И6' }
```

Ожидаются восемь прикладных таблиц и alembic_version. Читаемое оглавление ещё не подтверждает возможность восстановления.

## 4. F03 · Восстановление в отдельную базу

Цель — новая пустая `zoo_restore`. Если она уже существует, создание завершится ошибкой. Сохраните существующую базу и используйте новый тестовый проект для следующего полного прогона. Команды не очищают исходную базу.

```powershell
docker @dc exec -T db createdb -U zoo -T template0 zoo_restore
if ($LASTEXITCODE) { throw 'Не удалось создать пустую базу. Остановите проверку.' }
docker @dc exec -T db pg_restore -U zoo -d zoo_restore --exit-on-error --single-transaction --no-owner --no-acl "/tmp/check-$file"
if ($LASTEXITCODE) { throw 'Восстановление отменено' }
docker @dc exec -T db psql -U zoo -d zoo_restore -c $counts
docker @dc run --no-deps -d --name zoo-i6-restored -p 127.0.0.1:8013:8000 -e POSTGRES_DB=zoo_restore app
if ($LASTEXITCODE) { throw 'Ошибка запуска копии' }
```

После запуска дождитесь состояния healthy у `zoo-i6-restored` в `docker ps`, затем выполните проверку.

```powershell
Invoke-RestMethod http://127.0.0.1:8013/api/health
docker exec zoo-i6-restored alembic check
docker exec zoo-i6-restored python tests/delivery.py verify
if ($LASTEXITCODE) { throw 'Проверьте восстановленные данные' }
docker @dc exec -T app python tests/delivery.py verify
docker @dc exec -T db psql -U zoo -d zoo_test -c $counts
```

На 8013 health должен вернуть `zoo_restore`, на 8012 — `zoo_test`. Сверьте обе суммы API с исходной, числа строк и сохранённые даты. Сценарий проверяет ответы 403 при доступе к общему графику от смотрителя и 409 при повторной отметке и правке выполненной записи. Откройте [восстановленный стенд](http://127.0.0.1:8013/), войдите зоотехником, выберите 02.12.2026 и нажмите «Применить». Сверьте пять заданий и две записи в «История» → «Слон Боня · В-2». Для одновременного просмотра разных портов используйте отдельные профили браузера, поскольку cookie одного хоста разделяется между портами.

## 5. Возврат примера после остановки Docker

Этот раздел относится к случаю, когда контейнеры проекта И6 сохранены, но после остановки Docker данные в tmpfs исчезли. Для работающих стендов на 8012 и 8013 этот шаг пропустите. Для новой установки без контейнеров используйте разделы 1–4.

Запустите Docker Desktop. В PowerShell из корня проекта проверьте наличие остановленных контейнеров `zoo-i6-db-1`, `zoo-i6-app-1` и `zoo-i6-restored` через `docker ps -a`. Запустите только БД командой `docker start zoo-i6-db-1`. Дождитесь статуса healthy в `docker ps`. До восстановления не запускайте приложения, иначе миграции создадут таблицы.

Ниже приведён вариант для локального архива прогона 15 декабря. Для другого архива укажите его путь и заранее записанную контрольную сумму. Если в целевой базе уже есть таблицы или zoo_restore существует, остановитесь и проверьте состояние стенда.

```powershell
$file = './backups/zoo-i6-20261215-233632.dump'
$sha = 'E814DB45CABE8E7FB884C6F839EA0CF46011D891D9619A73A321F30592E59739'
if ((Get-FileHash $file -Algorithm SHA256).Hash -ne $sha) { throw 'Проверьте архив' }
$sql = "SELECT count(*) FROM pg_tables WHERE schemaname='public'"
$count = docker exec zoo-i6-db-1 psql -U zoo -d zoo_test -Atc $sql
if ($LASTEXITCODE -or $count -ne '0') { throw 'Нужна пустая zoo_test' }
docker cp $file zoo-i6-db-1:/tmp/recover-i6.dump
if ($LASTEXITCODE) { throw 'Ошибка копирования' }
docker exec zoo-i6-db-1 createdb -U zoo -T template0 zoo_restore
if ($LASTEXITCODE) { throw 'Не удалось создать новую zoo_restore' }
foreach ($database in 'zoo_test','zoo_restore') {
    $count = docker exec zoo-i6-db-1 psql -U zoo -d $database -Atc $sql
    if ($LASTEXITCODE -or $count -ne '0') { throw 'База недоступна или уже заполнена' }
    docker exec zoo-i6-db-1 pg_restore -U zoo -d $database --exit-on-error --single-transaction --no-owner --no-acl /tmp/recover-i6.dump
    if ($LASTEXITCODE) { throw "Ошибка восстановления $database" }
}
docker start zoo-i6-app-1 zoo-i6-restored
```

После перехода обоих приложений в healthy проверьте результат без повторного запуска seed.

```powershell
foreach ($container in 'zoo-i6-app-1','zoo-i6-restored') {
    docker exec $container alembic check
    if ($LASTEXITCODE) { throw 'Проверьте схему' }
    docker exec $container python tests/delivery.py verify
    if ($LASTEXITCODE) { throw 'Проверьте данные' }
}
```

Для архива из примера обе суммы ответов API должны совпасть со значением из [протокола](I6.md#5-контрольные-данные-f01f03).

## 6. Завершение испытаний

Для показа оставьте стенды включёнными. После приёмки, когда временные данные больше не нужны и архив сохранён на диск, можно остановить копию и временный проект.

```powershell
docker stop zoo-i6-restored
docker rm zoo-i6-restored
docker @dc down
```

## 7. Копирование основной базы

Для основного проекта из [README](../README.md) используйте отдельное окно PowerShell с его действующим .env. Выполняйте `docker compose exec -T db pg_dump -U zoo -d zoo -Fc -f "/tmp/$file"` и `docker compose cp "db:/tmp/$file" "./backups/$file"` с новым именем файла из раздела 3. Сохраните SHA-256, ограничьте доступ к файлу. Восстанавливайте в отдельной среде с совместимой версией PostgreSQL и чистой целевой БД. Не запускайте демонстрационный seed для рабочих данных. Фактически в И6 проверена копия учебной базы.
