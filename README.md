# Лабораторная №7. Сборка и тестирование в GitHub Actions

Работай из корня репозитория в терминале Ubuntu. Команды рассчитаны на Bash. Выполняй блоки по порядку и проверяй результат перед следующим шагом.

## Что проверяем

| Событие | Процесс | Результат |
|---|---|---|
| Открытие, повторное открытие или обновление PR в main | [Regression test](.github/workflows/regression.yml) | 6 сценариев из tests/test_user.py. Защита ветки требует зелёную проверку |
| Любой push в main, в том числе после merge | [Full tests](.github/workflows/tests.yml), задание ci | Все 7 тестов из tests/, включая список пользователей |
| Завершение Full tests на main | [Build and Delivery](.github/workflows/build-and-delivery.yml), задание cd | При успехе собирает проверенный коммит и отправляет образ в Docker Hub. При ошибке задание пропускается |

Git хранит коммиты и ветки. GitHub принимает Pull Request (PR, запрос на слияние) и запускает инструкции из .github/workflows на временных машинах Ubuntu. Каждый запуск получает своё окружение. В шагах тестирования checkout забирает файлы, setup-python выбирает Python 3.12, PDM устанавливает зависимости из pdm.lock, pip добавляет pytest и httpx2. Сервис PostgreSQL 16 создаётся заново для каждого задания.

За основу взят [backend работы 6](lab6/backend). Java и nginx для этой лабораторной не нужны. В [работе 4](lab4/tests/test_user.py) была имитация БД и поиск по email. В новой схеме нет email и проверки его уникальности. Вместо проверки дубликата проверяем отказ при отсутствии обязательного возраста (422).

[Тесты](lab6/backend/tests/test_user.py) отправляют запросы в FastAPI через TestClient без отдельного веб-сервера. POST /api/v1/users/ возвращает числовой id и 201. GET и PUT используют /api/v1/users/{id}, DELETE принимает /api/v1/users?user_id=… без завершающего слеша. После изменения и удаления читаем запись ещё раз. [Фикстура](lab6/backend/tests/conftest.py) откатывает транзакцию после каждого теста. Это интеграционные тесты, выполняющие роль регрессионных.

В [обработчиках](lab6/backend/src/user_backend/routers/user.py) исправлено получение объектов User через scalars(). Раньше execute() возвращал строки с вложенной моделью, поэтому обращение к user.id ломалось. Сохранение выполняет Database при выходе из with. flush() даёт id до выхода.

## 1. Перенос в Ubuntu

Скопируй devops-lab7.bundle в домашний каталог. В нём уже есть первый коммит и ветки main и dev. Git bundle переносит историю без паролей и локальных настроек. Если перенёс целую папку с .git, войди в неё и пропусти этот блок.

```bash
cd ~
git clone -b main ~/devops-lab7.bundle devops-lab7
cd `/devops-lab7
git branch --no-track dev origin/dev
git remote remove origin
git remote add origin https://github.com/Priweta-exe/devops-lab7.git
```

Проверь окружение. При отсутствии Git или curl установи их через `sudo apt update && sudo apt install git curl`. Для Docker нужны Engine и плагин Compose v2 либо новее. [Установка Docker для Ubuntu](https://docs.docker.com/engine/install/ubuntu/).

```bash
git status -sb
git branch
git remote -v
ls -a .github/workflows
docker version
docker compose version
git config user.name
git config user.email
```

Ожидай звёздочку рядом с main, вторую ветку dev, адрес GitHub, три YAML-файла и секции Client и Server у Docker. Если автор Git пустой, задай свои данные локально через `git config user.name "Имя"` и `git config user.email "Адрес из GitHub"`. Если Docker сообщает permission denied, проверь `sudo docker version` и при необходимости используй sudo для Docker. Переменную APP_IMAGE тогда передавай через `sudo env APP_IMAGE="$APP_IMAGE" docker compose up -d`.

## 2. Запуск тестов до публикации

```bash
docker compose -f compose.test.yaml run --build --rm tests tests/test_user.py
docker compose -f compose.test.yaml run --rm tests
docker compose -f compose.test.yaml down
```

Первый запуск требует интернета. Compose собирает образ из lab6/backend/Dockerfile, ждёт готовности временной БД и подключает каталог тестов только для чтения. Ожидай `6 passed` и `7 passed`. После правок backend снова добавляй --build. Тестовая база работает внутри сети Docker, порт 5432 на Ubuntu свободен для других приложений. Python и PostgreSQL на хост ставить не нужно.

## 3. Docker Hub и GitHub до первого push

1. В [Docker Hub](https://hub.docker.com/) создай репозиторий my-app в личном пространстве, если его ещё нет. Выбери видимость с учётом того, кому можно видеть исходники внутри образа. Для приватного образа потребуется `docker login` перед скачиванием.
2. В Account settings → Personal access tokens создай [токен Docker Hub](https://docs.docker.com/security/access-tokens/) с правами Read & Write. Право удаления не требуется. Сохрани значение в менеджере паролей. Используй токен вместо предложенного методичкой пароля.
3. Открой [Settings → Secrets and variables → Actions](https://github.com/Priweta-exe/devops-lab7/settings/secrets/actions). Во вкладке Secrets создай Repository secret `DOCKERHUB_TOKEN` со значением токена. Во вкладке [Variables](https://github.com/Priweta-exe/devops-lab7/settings/variables/actions) создай Repository variable `DOCKERHUB_USERNAME` с логином Docker Hub без @ и без /my-app. Регистр логина должен совпадать с именем пространства Docker Hub.
4. Убедись, что GitHub Actions разрешены для репозитория. Токен Docker не вставляй в Git, YAML, сообщения или скриншоты. Данные в Compose предназначены только для локальных учебных баз.

## 4. Первый push

```bash
git push -u origin main
```

Для HTTPS используй авторизацию GitHub через менеджер учётных данных или токен GitHub с правами записи содержимого и workflows. Docker Hub к авторизации Git отношения не имеет. При отказе non-fast-forward проверь `git fetch origin` и `git log --oneline --all --graph`. Не используй принудительную отправку.

Открой [Actions](https://github.com/Priweta-exe/devops-lab7/actions). Дождись зелёных Full tests и Build and Delivery. В первом открой ci → Run pytest. Во втором cd получает точный head_sha из события workflow_run, входит в Docker Hub и передаёт Docker контекст ./lab6/backend. Проверь тег latest на странице my-app. Regression test появится только при PR.

Если cd пропущено, проверь Full tests. При denied проверь имя пространства, имя переменной, секрет и права записи токена. После исправления настроек повтори неудачное задание через Re-run jobs. Если процесс доставки совсем не появился, проверь, что main является веткой по умолчанию и содержит все три файла.

## 5. Проверка опубликованного образа

Вместо YOUR_LOGIN подставь логин Docker Hub. Оставь этот терминал открытым для следующих команд.

```bash
export APP_IMAGE=YOUR_LOGIN/my-app:latest
docker compose pull api
docker compose up -d
docker compose ps
docker compose logs api
curl -fsS --retry 10 --retry-connrefused --retry-delay 1 http://127.0.0.1:8080/api/v1/users/
curl -i -X POST http://127.0.0.1:8080/api/v1/users/ \
  -H 'Content-Type: application/json' -d '{"name":"Ivan","age":23}'
curl -i http://127.0.0.1:8080/api/v1/users/
```

Команда docker run из методички сама по себе здесь не запустит сервис. Нужны параметры подключения и доступный PostgreSQL. [Compose](compose.yaml) поднимает db, ждёт его готовности, передаёт DB_* в api и публикует порт только на localhost. Ожидай 201 и id, затем 200 и массив с записью. Открой [Swagger UI](http://127.0.0.1:8080/docs) в браузере Ubuntu. Если порт занят, замени левый 8080 в compose.yaml и адресах запросов, сохрани внутренний порт 8080.

```bash
docker compose down
```

Данные приложения сохраняются в томе. Для проверки локальной сборки до публикации можно выполнить `docker build -t lab7-local:check lab6/backend` и `unset APP_IMAGE`, затем выполнить блок с up, пропустив export и pull.

## 6. Регистрация проверки и защита main

GitHub может не предлагать проверку до первого успешного запуска. Сделай пробный зелёный PR. Полезное изменение в README останется в ветке после исправления специально внесённой ошибки.

```bash
git switch dev
printf '\nДля интерактивной проверки API открой /docs в запущенном сервисе.\n' >> lab6/backend/README.md
git add lab6/backend/README.md
git commit -m "Document interactive API check"
git push -u origin dev
```

На [странице сравнения](https://github.com/Priweta-exe/devops-lab7/compare/main...dev) выбери base main и compare dev, нажми Create pull request. Дождись успешного Regression test. Оставь PR открытым.

Открой [Settings → Branches](https://github.com/Priweta-exe/devops-lab7/settings/branches) → Add classic branch protection rule. Шаблон имени ветки `main`. Включи Require status checks to pass before merging и выбери задание `Regression test` от GitHub Actions. Для демонстрации блокировки владельца включи Do not allow bypassing the above settings. Можно включить Require a pull request before merging без обязательных одобрений, если работаешь один. Сохрани правило. На GitHub Free защита доступна для публичных репозиториев. Для приватного проверь [условия тарифа](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) до изменения видимости.

Закрой пробный PR кнопкой Close pull request без слияния и без удаления dev. Если выберешь другой способ создания PR, можно оставить этот PR открытым и проверить сбой на следующем push через событие synchronize.

## 7. Демонстрация ошибки и исправления

Убедись, что активна dev и нет несохранённых правок. Меняем только код ответа в обработчике создания.

```bash
git status -sb
file=lab6/backend/src/user_backend/routers/user.py
sed -i 's/status.HTTP_201_CREATED/status.HTTP_200_OK/' "$file"
git diff -- "$file"
docker compose -f compose.test.yaml run --build --rm tests tests/test_user.py
```

Ожидаемая ошибка `assert 200 == 201`. Теперь зафиксируй поломку в dev.

```bash
git add "$file"
git commit -m "Demonstrate regression in user creation status"
git push
```

Открой новый PR dev → main через Compare & pull request или повторно открой пробный через Reopen pull request. Проверь красный Regression test, строку ошибки в Run pytest и заблокированное слияние. Сохрани скриншот. Закрой PR без слияния, сохрани dev. Следующая команда отменяет последний коммит отдельным коммитом. Сначала убедись, что последний коммит именно Demonstrate regression.

```bash
git log -1 --oneline
git revert --no-edit HEAD
docker compose -f compose.test.yaml run --build --rm tests tests/test_user.py
docker compose -f compose.test.yaml down
git push
```

После `6 passed` и push заново открой закрытый PR. Если GitHub не предлагает Reopen, создай новый из dev. Дождись зелёной проверки и доступной кнопки Merge pull request. После слияния проверь повторный запуск Full tests и Build and Delivery. Обнови локальную main.

```bash
git switch main
git pull --ff-only origin main
```

Для отчёта сохрани результаты обоих наборов тестов, настройки защиты, красный и зелёный PR, оба успешных процесса на main, тег latest и ответ API. На скриншотах не должно быть значений секретов.

## Контрольные вопросы

1. **Зачем CI/CD?** Автоматические сборки и проверки дают быструю обратную связь и воспроизводимый выпуск. Здесь ошибка 200 вместо 201 обнаруживается до слияния.
2. **Сборка для Windows, Linux и macOS перед тестами** относится к CI. Обычно это матрица заданий по ОС.
3. **Continuous Delivery** подготавливает проверенный выпуск для развёртывания. **Continuous Deployment** автоматически развёртывает прошедшие проверки изменения в рабочей среде. Здесь реализована доставка образа, запуск на Ubuntu остаётся ручным.
4. **Артефакт сборки** — результат, который можно передать дальше, например исполняемый файл или Docker-образ. latest — изменяемый тег, digest идентифицирует конкретное содержимое.
5. **До слияния** обязательная проверка блокирует ошибочный PR. **После слияния** проверяется фактическая main. Сбой остановит доставку, но сам коммит останется в main.
6. **GitHub Actions** читает YAML из .github/workflows. Событие запускает процесс, runner выполняет шаги задания. Между процессами здесь используется workflow_run. Альтернативы включают GitLab CI/CD, Jenkins и TeamCity.
7. **Интегрированная CI/CD** использует учётные записи, события, права, секреты и интерфейс PR той же платформы. Меньше отдельных подключений и проще связать ошибку с коммитом.
