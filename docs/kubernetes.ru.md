# Как работать с AssetFlow в Minikube

Эта инструкция рассчитана на первое знакомство с Kubernetes. Полный справочник параметров и команд на английском: [kubernetes.md](kubernetes.md).

## Что теперь запускается на компьютере

Docker Desktop предоставляет Linux-среду. В ней Minikube создаёт отдельный кластер `assetflow`. Внутри кластера Kubernetes запускает наши приложения и инфраструктуру. Старый профиль `minikube` и данные Docker Compose не используются этим развёртыванием.

В текущем профиле один узел: весь кластер работает на одной машине. Это позволяет изучать API, планирование, перезапуски, обновления и хранение данных, но не обеспечивает отказоустойчивость нескольких серверов.

Кластер выделен в контекст `assetflow`, ресурсы проекта — в namespace `assetflow`. Контекст отвечает на вопрос «в какой кластер отправить команду», namespace — «в какой группе ресурсов искать объект». Во всех командах они указаны явно, чтобы случайно не обратиться к другому кластеру.

## Чем это отличается от Docker Compose

В Compose ты описываешь контейнеры и порядок запуска через `depends_on`. В Kubernetes описываешь желаемое состояние: например, «должны работать два воркера с таким образом». Kubernetes постоянно сравнивает реальное состояние с описанием и восстанавливает его.

Если процесс воркера упадёт, контейнер будет перезапущен. Если исчезнет Pod, Deployment создаст замену. При этом сообщения RabbitMQ и прикладная идемпотентность по-прежнему необходимы: Kubernetes не гарантирует однократное выполнение бизнес-операции.

Порядок появления сервисов не гарантирован. Миграции мы вынесли в отдельные Jobs и запускаем перед приложениями через Helm. Проверки готовности помогают не отправлять HTTP-запросы в ещё не готовые Pod. Повторные подключения к зависимостям остаются ответственностью приложения.

## Какие файлы за что отвечают

- `infrastructure/helm/platform/Chart.yaml` — название и версия чарта инфраструктуры.
- `infrastructure/helm/platform/values.yaml` — образы, порты, ресурсы, постоянные диски и параметры инфраструктуры.
- `infrastructure/helm/applications/values.yaml` — образы и число реплик приложений, настройки контейнеров и необязательного Ingress.
- `templates/workloads.yaml` — шаблон Deployment или StatefulSet для каждого компонента.
- `templates/services.yaml` — стабильные внутренние адреса сервисов.
- `templates/configmaps.yaml` и `files/` — конфигурационные файлы для контейнеров.
- `platform/templates/storage.yaml` — запросы постоянных дисков.
- `applications/templates/migrations.yaml` — задания миграций PostgreSQL и начального создания системных ролей.
- `applications/templates/ingress.yaml` — необязательные правила внешней HTTP-маршрутизации; по умолчанию выключены.
- `utilites/minikube.ps1` — короткие команды запуска, развёртывания, просмотра состояния и открытия портов.
- `utilites/kubernetes.py` — подготовка секретов, импорт образов и синхронизация общих конфигураций.

Манифест — обычный YAML с описанием объекта Kubernetes: `apiVersion`, `kind`, `metadata`, `spec`. Helm подставляет значения в шаблоны и получает такие манифесты. Посмотреть результат без установки можно командой:

```powershell
helm template assetflow infrastructure/helm/applications
```

Если `helm` не установлен в PATH, используй `./.local/tools/windows-amd64/helm.exe`. Этот локальный исполняемый файл не хранится в Git.

Helm release — установленный экземпляр чарта. У нас два release: `assetflow-platform` и `assetflow`. Первый содержит инфраструктуру, второй — приложения. Благодаря этому можно обновлять код воркера отдельно от PostgreSQL. Для текущих чартов сохраняй эти имена: внутренние DNS-имена и имена секретов рассчитаны на них.

## Pod, Deployment, Service и StatefulSet на примере

**Pod** — запущенный экземпляр приложения. В наших основных Pod по одному рабочему контейнеру. Pod может исчезнуть и получить замену с другим именем и IP.

**Deployment** хранит описание того, сколько Pod нужно и какой образ в них должен работать. У воркера `replicas: 2`, поэтому Kubernetes поддерживает два экземпляра. Сам Pod обычно не редактируют: меняют Deployment через Helm.

**Service** даёт стабильное имя, например `auth-service:8000`, и направляет трафик к подходящим готовым Pod. Когда auth Pod заменяется, asset-service продолжает использовать тот же адрес.

**StatefulSet** нужен нашим локальным компонентам с данными: у PostgreSQL будет стабильное имя Pod и подключённый постоянный диск. Увеличение `replicas` у PostgreSQL не создаёт репликацию БД. Наши StatefulSet рассчитаны на один экземпляр; полноценный PostgreSQL-кластер — отдельная задача.

**PVC** — запрос диска. Minikube выделяет ему локальное хранилище. Замена Pod не должна удалять данные на этом диске. Но удаление самого профиля Minikube может их уничтожить. Наличие PVC не заменяет резервную копию.

**ConfigMap** содержит настройки без паролей. **Secret** содержит пароли и ключ JWT. Secret не означает «данные зашифрованы и недоступны администратору»: доступ к кластеру и его резервным копиям нужно защищать отдельно.

## Первый запуск

Все команды выполняются из корня репозитория. Docker Desktop должен работать с Linux-контейнерами. Подготовлены профиль на 4 CPU / 6 ГБ и умеренное число реплик. Kibana по умолчанию выключена ради памяти; поиск Elasticsearch работает без неё.

```powershell
docker compose -f infrastructure/compose/compose.yaml stop
pwsh -File utilites/minikube.ps1 start
pwsh -File utilites/minikube.ps1 prepare
pwsh -File utilites/minikube.ps1 images -Build
pwsh -File utilites/minikube.ps1 deploy
pwsh -File utilites/minikube.ps1 status
```

`prepare` берёт локальные пароли и ключ из уже существующей конфигурации, создаёт namespace и Secrets. Сами данные PostgreSQL, MongoDB и SeaweedFS из Compose не переносятся. В Kubernetes первоначально будет отдельная пустая система.

`images -Build` собирает Docker-образы и загружает их в Minikube. Docker Desktop и Minikube имеют разные хранилища образов: наличие образа в `docker images` само по себе не означает, что Kubernetes его видит. Именно для этого нужен импорт.

`deploy` сначала ждёт инфраструктуру, потом выполняет миграции и запускает приложения. Первое развёртывание дольше последующих. Если готовые актуальные образы уже собраны, можно использовать `images` без `-Build`.

## Как открыть интерфейс

```powershell
pwsh -File utilites/minikube.ps1 forward
```

Открой http://localhost:8080. Терминал должен оставаться запущенным. Он прокладывает временный канал от твоего компьютера к Service gateway. Ctrl+C закрывает канал, но не останавливает Pod.

После замены Pod канал иногда требуется запустить заново. Если браузер помнит вход из Compose, выйди из системы или очисти cookies: у Kubernetes другая база пользователей.

Для Grafana и Jaeger открой дополнительные терминалы:

```powershell
pwsh -File utilites/minikube.ps1 forward -Service grafana -Port 3000
pwsh -File utilites/minikube.ps1 forward -Service prometheus -Port 9090
pwsh -File utilites/minikube.ps1 forward -Service jaeger -Port 16686
```

Адреса и работа с Jaeger остаются прежними. Ссылки на трассы в Grafana требуют открытого туннеля на порт 16686. Для проверки всей цепочки запусти:

```powershell
uv run --project auth-service python utilites/smoke.py
uv run --project auth-service python utilites/observability.py
```

Эти проверки работают через localhost. Не запускай параллельно Compose на тех же портах, иначе можно проверить не то окружение.

## Как создать администратора и тестовые роли

```powershell
kubectl --context assetflow -n assetflow exec -it deployment/auth-service -- python -m src.setup.bootstrap --demo-prefix demo
```

Команда выполняет существующую утилиту внутри auth Pod и интерактивно спрашивает пароль. Она создаст `demo.viewer@example.com`, `demo.member@example.com`, `demo.admin@example.com`. Уже существующие учётные записи не перезаписываются: для нового набора выбери другой prefix.

`exec` означает «выполнить команду в контейнере». Это удобно для диагностики и административных утилит, но не для ручной правки исходников или установки библиотек: такие изменения исчезнут при замене Pod и не будут воспроизводимыми.

## Как обновлять код

После изменения Python или frontend код нужно пересобрать в образ. Папки исходников с компьютера внутрь Pod не подключены.

```powershell
$tag = 'dev-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
pwsh -File utilites/minikube.ps1 images -Build -Tag $tag
pwsh -File utilites/minikube.ps1 deploy -Tag $tag
kubectl --context assetflow -n assetflow rollout status deployment/asset-service
```

Каждый раз используй новый tag. Если оставить старый, Kubernetes может использовать закешированный образ и вообще не увидеть изменения шаблона Pod.

Rolling update постепенно запускает новые Pod и убирает старые. Это не обещание абсолютного отсутствия ошибок: приложению нужны корректное завершение работы, совместимые миграции и разумные таймауты. На одной машине ещё должна хватать память на временный дополнительный Pod.

Для изменения только одного сервиса есть пример прямой команды `helm upgrade` в английском руководстве. `helm rollback` возвращает конфигурацию предыдущего релиза, но не откатывает данные и схему БД. Поэтому миграции следует делать обратно совместимыми.

Общие настройки мониторинга редактируются в привычных `infrastructure/otel`, `infrastructure/grafana` и других исходных папках. Затем обнови копии в чартах:

```powershell
uv run --project auth-service python utilites/kubernetes.py sync
```

Закоммить исходные файлы и копии. При следующем Helm upgrade контрольная сумма конфигурации изменится и Pod получат новые настройки. Изменение Secret само по себе не перезапускает контейнеры: после согласованного изменения секрета нужен явный rollout соответствующего сервиса.

## Как смотреть, что происходит

```powershell
kubectl --context assetflow -n assetflow get pods
kubectl --context assetflow -n assetflow get events --sort-by=.lastTimestamp
kubectl --context assetflow -n assetflow describe pod ИМЯ_POD
kubectl --context assetflow -n assetflow logs deployment/asset-service --tail=100
kubectl --context assetflow -n assetflow logs -l app.kubernetes.io/name=worker-service --prefix --tail=100
kubectl --context assetflow -n assetflow logs ИМЯ_POD --previous
kubectl --context assetflow -n assetflow logs job/auth-service-migrate
```

Вместо `ИМЯ_POD` подставь имя из `get pods`. `--previous` особенно полезен, если контейнер уже упал и был перезапущен: он показывает предыдущий запуск.

- `Pending`: Pod пока не размещён; часто не хватает памяти или не выделен диск. Смотри `describe` и события.
- `ImagePullBackOff`: образ не найден или не удалось скачать; проверь tag и импорт в нужный профиль.
- `CrashLoopBackOff`: процесс падает снова и снова; начни с текущих и предыдущих логов.
- `OOMKilled`: превышен лимит памяти; проверь фактическую нагрузку, лимит и доступную память узла.
- `Running`, но `0/1 READY`: процесс есть, но readiness-проверка не проходит.
- `Completed` у миграции: это нормальное успешное завершение Job.

Не нужно начинать с удаления ресурсов или полного пересоздания кластера: обычно события и логи дают конкретную причину.

После прерывания процесса Helm релиз может остаться в `pending-install` или `pending-upgrade`. Сначала убедись, что другая установка не продолжает работать, затем посмотри `helm history` и реальное состояние Pod. В ходе настройки прерванная первая установка платформы была восстановлена повторным применением сохранённой ревизии через `helm rollback`; базы и PVC не удалялись. Конкретная команда и её ограничения описаны в английском руководстве.

После возобновления компьютера также стоит учитывать системное время. При проверке был один неожиданный `401` сразу после выдачи токена; в логах зафиксирован скачок часов назад. Причинная связь не доказана, два последующих полных прогона прошли. Если повторится, нужно проверить время узла и валидацию сессии; отключать проверку времени JWT ради обхода ошибки не следует.

## Как потренироваться с репликами

```powershell
kubectl --context assetflow -n assetflow scale deployment/worker-service --replicas=3
kubectl --context assetflow -n assetflow get pods
```

Появится третий воркер. Это временное изменение: следующий Helm upgrade может вернуть число из values. Для постоянного результата измени `components.worker-service.replicas` и выполни upgrade.

`requests` в values — ресурсы, которые учитывает планировщик при размещении Pod. `limits.memory` — потолок памяти контейнера. Маленький request не делает приложение экономнее; он лишь влияет на решение планировщика. Наблюдай за реальным потреблением при нагрузке.

## Зачем здесь Ingress и почему он пока выключен

Ingress описывает, какой HTTP-host/path направить к какому Service. Исполняет эти правила отдельный ingress controller. В чарте есть необязательный Ingress с классом `traefik`, но сам контроллер этим развёртыванием не устанавливается.

Для первого запуска port-forward проще: адрес остаётся `localhost:8080`, OAuth-настройки не меняются. Позже можно поставить контроллер, настроить доступ к нему на Windows, домен и TLS. При смене адреса нужно согласовать auth origin, issuer, redirect URI и callback URL у GitHub/Google. Одного `ingress.enabled: true` для этого недостаточно.

## Как остановить и продолжить завтра

```powershell
pwsh -File utilites/minikube.ps1 stop
```

На следующий день:

```powershell
pwsh -File utilites/minikube.ps1 start
pwsh -File utilites/minikube.ps1 status
pwsh -File utilites/minikube.ps1 forward
```

Обычная остановка сохраняет профиль, образы и данные. Повторная установка Helm и генерация паролей при каждом запуске не нужны. Не используй `minikube delete`, удаление namespace или PVC как обычную остановку.

Чтобы вернуться к Compose, останови профиль и туннели, затем выполни `docker compose -f infrastructure/compose/compose.yaml up -d`. Там останутся прежние отдельные данные.

Следующие полезные упражнения: обновить только воркер новым tag, посмотреть rollout, увеличить его реплики, проследить обработку через Jaeger, затем исследовать восстановление после сбоя. Высокую доступность БД, резервные копии, NetworkPolicy и CI/CD стоит добавлять отдельными проверяемыми этапами.
