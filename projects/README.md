# Проекты Елисея

[Попробовать шесть примеров в браузере](https://eliseymaw.github.io/sayeli-portfolio/projects/) · [Обсудить задачу](https://eliseymaw.github.io/sayeli-portfolio/#contact)

## Магазин и бронирование

[Два сайта на трёх экранах](web/) показывают, как меняется покупка при новой цене и что произойдёт, если два гостя выберут последний номер.

[![Страница товара на трёх экранах](web/example-1.png)](web/)

| Проект | Что можно проверить |
|---|---|
| [Прямая кухня «Створка»](kitchen/) | [Рассчитать цену](https://eliseymaw.github.io/sayeli-portfolio/projects/kitchen/) по длине, отделке и верхнему ряду шкафов. [Видео за 12 секунд](kitchen/Kitchen.mp4) |
| [Интернет-магазин Shell 07](shell-store/) | Три цвета, пять размеров, актуальные остатки и подтверждение цены |
| [Бронирование Hillfold](hillfold/) | Выбор отеля, защита от двойной брони и работа с заявками |
| [Каталог Kadal](kochi/) | Сравнение жилья и подготовка запроса на бронь без отправки |
| [Описание товара](product-summary/) | Карточки с пустым полем и смена товара в одном шаблоне |

## Как проверить заказ до выставления счёта

В заявке указаны 30 метров светодиодной ленты. В прайсе две похожие модели с разной цветовой температурой. Какую цену поставить в счёт?

В [демонстрации сверки](quote-check/) можно проверить обе цены, выбрать ленту на 4 000 К и увидеть, как итог меняется с 84 000 до 93 570 ₽. Три позиции останутся на проверке. Товары и цены в примере вымышлены.

[Ролик за 19 секунд](quote-check/Sverka.mp4) · [Пример расчёта](quote-check/Sverka.pdf) · [Учебные слайды про упаковки](quote-check/pack-size.pdf) · [Исходники и тесты](quote-check/)

## Как программа справляется с неоднозначными данными

| Ситуация | Что показывает пример |
|---|---|
| [У партии товаров неверная валюта](product-feeds/) | Обновление цен целиком отклоняется. Результаты SQLite и PostgreSQL можно [сравнить в PDF](product-feeds/One-SKU-three-markets.pdf). |
| [Два списания на один счёт](invoices/) | Восемь вымышленных операций, ручная проверка совпадений и экспорт решения. [Посмотреть видео](invoices/Conferencia.mp4). |
| [После распознавания получился другой артикул](ocr-check/) | Обе лампы есть в каталоге. [Разбор](ocr-check/OCR-and-the-wrong-lamp.pdf) показывает, почему одного совпадения кода мало. |
| [Клиент уже забронировал время](follow-up/) | Запоздавшее событие не должно вернуть отменённое напоминание. Все действия смоделированы локально. |
| [Встреча в двух часовых поясах](call-window/) | Для каждого участника программа называет его местное время и дату. |

## Предметы, интерьеры и движение

[Спарта и Хук](https://eliseymaw.github.io/sayeli-portfolio/projects/edits/) — два музыкальных монтажа. Посмотрите, как на лице боксёра появляется бронзовый шлем, или замедлите [переход из игры в комнату](https://eliseymaw.github.io/sayeli-portfolio/projects/edits/#hook). [Кадры и авторы](edits/).

[Титры для рилса](https://eliseymaw.github.io/sayeli-portfolio/projects/title-studio/) — найдите черепаху в кадре дважды, измените паузу и сохраните свои титры. [Исходники и сборка видео](title-studio/).

[Как склеить реплики и сохранить синхронные субтитры](voice-cut/) — послушайте [десятисекундный пример](voice-cut/example.mp3) и сравните [выбор дублей](voice-cut/example.json) с [готовыми титрами](voice-cut/example.srt).

[Как проверить ролик перед сдачей](clip-review/) — локальная проверка размера, звуковой дорожки, тишины, чёрных кадров и остановок изображения.

[![Скульптура Tide с отверстием, меняющим форму под разными углами](tide-and-fold/build/Tide-gallery.jpg)](tide-and-fold/)

| Работа | Что посмотреть | Исходники |
|---|---|---|
| [Before the cart](before-the-cart/) | [Costco за 18 секунд на английском](https://eliseymaw.github.io/sayeli-portfolio/projects/before-the-cart/) и [версия 9:16 с подсветкой слов](https://eliseymaw.github.io/sayeli-portfolio/projects/before-the-cart/#shorts) | [Модели, графика, звук](before-the-cart/source/) и [субтитры](before-the-cart/captions.srt) |
| [Проверка звука](soundcheck/) | [Сравнить одну сценку в 16:9 и 9:16](https://eliseymaw.github.io/sayeli-portfolio/projects/soundcheck/) | [Blender, мимика, монтаж и звук](soundcheck/source/) |
| [Мальдивы](lagon/) | [С высоты под воду за 12 секунд](https://eliseymaw.github.io/sayeli-portfolio/projects/lagon/) | [Монтаж](lagon/shots.cjs), [титры](lagon/finish.cjs) и [музыка](lagon/score.py) |
| [Спальня Dune](dune/) | [Рассмотреть обивку изголовья и кант](https://eliseymaw.github.io/sayeli-portfolio/projects/dune/) | [Сцена Blender](dune/build/Dune.blend) |
| [Десерт Cassis](cassis/) | [Запустить ролик в меню](https://eliseymaw.github.io/sayeli-portfolio/projects/cassis/) или [открыть кадр](cassis/Cassis.png) | [Сцена Blender](cassis/build/Cassis.blend) |
| [Утро в детском саду](morning/) | [Три ракурса и две палитры](morning/Morning.pdf) | [Сцена Blender](morning/build/Morning.blend) |
| [Tide & Fold](tide-and-fold/) | [Поверхности и рендеры двух скульптур](tide-and-fold/Tide-and-Fold.pdf) | [STEP, STL и 3DM](tide-and-fold/build/) |
| [Shell 07](shell-film/) | [Ролик о ветровке, 8 секунд](shell-film/Shell-07.mp4) | [Предметная модель](shell-film/build/Shell-07.blend) |
| [Turn and Call](turn-and-call/) | [Поворот, движение головы и звук, 4 секунды](turn-and-call/Fossil.mp4) | [Анимация в GLB](turn-and-call/Turn-and-call.glb) |
| [Плавучая почта](floating-post/) | [Схема этажа с кольцевым маршрутом](floating-post/Post-00.pdf) | [Модель этажа](floating-post/build/Post.glb) |

## Тексты и звук

- [Сколько нот сыграл музыкант?](one-note/) — короткий научно-популярный выпуск. Сначала [послушайте](one-note/Odna-nota.mp3), затем откройте [сценарий с пометками для монтажа](one-note/Odna-nota.pdf).
- [Как выбрать покрытие и проверить габариты дивана](writing/) — статьи и сценарий для покупателей, с примерами расчётов и иллюстрациями.

Все проекты в подборке демонстрационные. В них нет переписки с покупателями, действующих платёжных форм или данных реальных заказов.
