# Проверка витрины в браузере

Сценарии открывают только страницы портфолио, меняют параметры в демонстрациях и воспроизводят медиа. Для проверки контактов достаточно адреса ссылки. Программа не переходит в мессенджер.

| Сценарий | Что проверяет |
|---|---|
| [viewports.cjs](viewports.cjs) | Шесть разделов на семи ширинах от 320 до 1440 пикселей. Навигация и иллюстрации должны умещаться на экране. |
| [gallery.cjs](gallery.cjs) | Остатки для 15 вариантов ветровки, ракурсы, расчёт проживания, цены ленты в смете, интерьер, воспроизведение видео и звука. |
| [products.cjs](products.cjs) | Страницы Dune и Cassis на 14 ширинах, крупные планы, обложки, повтор ролика, пауза, клавиатура и переход к контактам. |
| [lagon.cjs](lagon.cjs) | Вертикальный ролик на девяти ширинах, переход к склейке, повторный запуск и возврат в видеогалерею. |

## Запуск

После изменений стилей или сценариев выполните из корня репозитория `python projects/gallery/assets.py`. Команда обновит ссылки только на изменившиеся файлы. Так при первом открытии новой страницы браузер загрузит подходящую версию плеера, даже если в кеше осталась старая. Проверка без перезаписи доступна по команде `python projects/gallery/assets.py --check`.

В корне репозитория запустите статический сервер на Python 3.

```sh
python -m http.server 8769 --bind 127.0.0.1
```

Во втором терминале откройте тот же каталог. Для запуска нужны Node.js, npm и браузер, поддерживаемый Playwright CLI. Версия CLI при проверке была 0.1.26.

```sh
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery open http://127.0.0.1:8769/projects/
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery run-code --filename=projects/gallery/checks/viewports.cjs
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery run-code --filename=projects/gallery/checks/gallery.cjs
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery run-code --filename=projects/gallery/checks/products.cjs
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery run-code --filename=projects/gallery/checks/lagon.cjs
npx --yes --package @playwright/cli@0.1.26 playwright-cli --session=gallery close
```

Для проверки опубликованной витрины укажите в первой команде адрес `https://eliseymaw.github.io/sayeli-portfolio/projects/`. После успешного прогона у каждого сценария поле `errors` пустое. В случае ошибки сценарий сообщает, что не совпало.

Каждый файл передаётся в `run-code` как одно выражение. Последняя строка заканчивается закрывающей фигурной скобкой без точки с запятой.
