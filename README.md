# Лабораторна 9. Метрики в Prometheus і Grafana

Це HTTP API з лабораторної 8, доповнений метриками. Маршрути /demo/info, /demo/warn і /demo/error і далі повертають 200, 429 і 503. JSON-логи пишуться у stdout, а за наявності FLUENTD_URL можуть надсилатися у Fluentd. Код 503 створюється навмисно для демонстрації.

## Запуск

Потрібні Docker Compose v2 і Python 3.9+. Усі порти прив’язані до 127.0.0.1. Grafana відкривається без входу в режимі Viewer тільки для локального стенду. Не відкривайте ці порти в інтернет.

```sh
docker compose up -d --build
python3 demo.py
```

- Метрики: http://127.0.0.1:9091/metrics
- Prometheus Targets: http://127.0.0.1:9090/targets
- Дашборд: http://127.0.0.1:3000/d/iit-lab09-metrics/lab-9-api-metrics

Prometheus опитує app:9091 кожні 3 секунди. Grafana бере дані з Prometheus. Дашборд показує доступність, запити за HTTP-кодами, частку 5xx і p95 часу відповіді. /health та /metrics не враховуються у власних метриках HTTP-трафіку. Дашборд і джерело даних завантажуються з файлів у grafana/.

Скрипт demo.py приблизно 45 секунд створює трафік і перевіряє метрики та дашборд. Якщо панелі порожні, дочекайтеся кількох опитувань і повторіть запуск скрипту. Щоб зупинити стек, виконайте docker compose down.

- [Типи метрик Prometheus](https://prometheus.io/docs/concepts/metric_types/)
- [Provisioning у Grafana](https://grafana.com/docs/grafana/latest/administration/provisioning/)
