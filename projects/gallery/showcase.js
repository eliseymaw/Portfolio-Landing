// All examples run on the visitor's device. No order, message or reservation is sent.
'use strict';
const id = name => document.getElementById(name);
const all = selector => [...document.querySelectorAll(selector)];
const amount = value => new Intl.NumberFormat('ru-RU').format(value);
const sections = all('[data-project]');
const film = id('film-player');
const audio = id('audio');
const screen = id('screen');
const player = id('player');

function openProject() {
  const active = sections.find(el => el.dataset.project === location.hash.slice(1)) || sections[0];
  if (screen.open) screen.close();
  for (const media of [audio, film]) media.pause();
  for (const section of sections) section.hidden = section !== active;
  for (const link of all('nav a')) {
    if (link.hash.slice(1) === active.dataset.project) {
      link.setAttribute('aria-current', 'page');
      const nav = link.parentElement;
      nav.scrollLeft = link.offsetLeft - (nav.clientWidth - link.offsetWidth) / 2;
      document.title = link.textContent + ' · Проекты Елисея';
    } else link.removeAttribute('aria-current');
  }
  for (const asset of active.querySelectorAll('[data-src]')) {
    if (!asset.hasAttribute('src')) asset.src = asset.dataset.src;
  }
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', openProject);

function select(attribute, apply) {
  const buttons = all('[data-' + attribute + ']');
  for (const button of buttons) {
    button.addEventListener('click', () => {
      buttons.forEach(el => el.setAttribute('aria-pressed', String(el === button)));
      apply(button.dataset[attribute], button);
    });
  }
}

// The same initial quantities as in the local Shell 07 shop.
const stock = { Flame: [0, 3, 4, 2, 1], Cobalt: [2, 4, 5, 3, 1], Jet: [2, 5, 3, 4, 2] };
const sizeButtons = all('[data-size]');
const colors = {Flame: 'Оранжевая', Cobalt: 'Синяя', Jet: 'Графитовая'};
const views = {front: 'спереди', side: 'сбоку', rear: 'сзади', detail: 'крупным планом'};
let color = 'Flame', size = 'M', view = 'front';
function updateShop() {
  const image = id('jacket');
  const next = 'shell-store/frontend/assets/' + color + '-' + view + '.png';
  image.dataset.src = next;
  if (!image.closest('article').hidden && image.getAttribute('src') !== next) image.src = next;
  image.alt = colors[color] + ' ветровка Shell 07 ' + views[view];
  sizeButtons.forEach((b, i) => {
    const empty = !stock[color][i];
    b.dataset.empty = String(empty);
    b.setAttribute('aria-label', b.dataset.size + (empty ? ', нет в наличии' : ''));
  });
  const qty = stock[color][sizeButtons.findIndex(b => b.dataset.size === size)];
  id('stock').textContent = qty ? 'В наличии ' + qty + ' шт.' : 'Размер ' + size + ' закончился. Есть синий и графитовый.';
}
select('color', (value, button) => {
  color = value;
  id('color-name').textContent = button.getAttribute('aria-label');
  updateShop();
});
select('size', value => { size = value; updateShop(); });
select('view', value => { view = value; updateShop(); });

const rates = {
  pine: {name: 'Pine Hollow', rate: 4200, tax: 380, fee: 240},
  cedar: {name: 'Cedar Courtyard', rate: 4700, tax: 420, fee: 260},
};
let hotel = 'pine', nights = 2;
function recalculate() {
  const {rate, tax, fee, name} = rates[hotel];
  const taxes = nights * tax + fee;
  const price = rate * nights;
  const unit = n => n % 10 === 1 && n !== 11 ? 'ночь' : (n % 10 >= 2 && n % 10 <= 4 && (n < 10 || n > 20) ? 'ночи' : 'ночей');
  id('nights').textContent = nights + ' ' + unit(nights);
  id('room-total').textContent = amount(price + taxes) + ' ₹';
  id('breakdown').textContent = amount(price) + ' ₹ за номер и ' + amount(taxes) + ' ₹ сборов';
  id('hotel').src = 'hillfold/frontend/assets/' + hotel + '.webp';
  id('hotel').alt = 'Иллюстрация отеля ' + name;
  id('less').disabled = nights <= 1;
  id('more').disabled = nights >= 30;
}
select('hotel', value => { hotel = value; recalculate(); });
id('less').onclick = () => { if (nights > 1) nights--; recalculate(); };
id('more').onclick = () => { if (nights < 30) nights++; recalculate(); };

select('lamp', value => {
  const price = {ask: 0, warm: 315.5, day: 319}[value];
  const code = {ask: 'Лента', warm: 'TN-24-30', day: 'TN-24-40'}[value];
  id('lamp-name').textContent = code + ', 30 м';
  id('lamp-total').textContent = price ? amount(price * 30) + ' ₽' : 'Уточнить';
  id('equation').textContent = price ? '30 м × ' + amount(price) + ' ₽ за метр' : 'Цена зависит от модели';
  id('quote-total').textContent = amount(84000 + 30 * price) + ' ₽';
  id('pending').textContent = 'Ещё ' + (price ? 3 : 4) + ' строки требуют проверки';
});
select('shot', (value, button) => {
  id('room').src = 'morning/build/catalogue-' + value + '.png';
  id('room').alt = 'Зона умывания. ' + button.textContent;
});

function tryPlay(el) {
  el.play().catch(() => { if (el.error) el.focus(); });
}
for (const opener of all('[data-clip]')) {
  opener.onclick = () => {
    film.pause(); audio.pause();
    id('screen-title').textContent = opener.dataset.title;
    player.src = opener.dataset.clip;
    player.setAttribute('aria-label', opener.dataset.title);
    screen.showModal();
    tryPlay(player);
  };
}
id('close-screen').onclick = () => screen.close();
screen.addEventListener('close', () => {
  player.pause();
  player.removeAttribute('src');
  player.load();
});
screen.onclick = e => {
  if (e.target !== screen) return;
  const {left, top, right, bottom} = screen.getBoundingClientRect();
  if (e.clientX < left || e.clientX > right || e.clientY < top || e.clientY > bottom) screen.close();
};

const clipNames = {
  quote: ['Как меняется', 'смета?', 'Заказчик выбирает светодиодную ленту. За 19 секунд запись экрана, голос и титры показывают, откуда в смете ещё 9 570 ₽.', 'quote-check/Sverka.mp4', 'quote-check/video'],
  shell: ['Три цвета', 'за 8 секунд.', 'Ветровка поворачивается в кадре. За один оборот можно рассмотреть силуэт, фактуру ткани и три расцветки одной модели.', 'shell-film/Shell-07.mp4', 'shell-film']
};
select('video', value => {
  const [first, second, description, file, project] = clipNames[value];
  film.pause();
  id('film-title').replaceChildren(first, document.createElement('br'), second);
  document.querySelector('[data-project="film"] p').textContent = description;
  film.src = file;
  film.setAttribute('aria-label', first + ' ' + second);
  id('film-code').href = 'https://github.com/eliseymaw/sayeli-portfolio/tree/main/projects/' + project;
  id('film-text').hidden = value !== 'quote';
  if (value === 'quote') film.setAttribute('aria-describedby', 'film-text');
  else film.removeAttribute('aria-describedby');
  id('related-project').href = value === 'quote' ? '#quote' : '#shop';
  id('related-project').textContent = value === 'quote' ? 'Проверить смету' : 'Выбрать цвет';
});
id('play-video').onclick = () => film.paused ? tryPlay(film) : film.pause();
film.onplay = () => { id('play-video').textContent = 'Пауза'; };
film.onpause = () => { id('play-video').textContent = film.ended ? 'Смотреть ещё раз' : film.currentTime ? 'Продолжить' : 'Смотреть ролик'; };
film.onloadstart = () => { id('play-video').textContent = 'Смотреть ролик'; };

// Root mean square amplitude in 108 equal intervals of the sample episode.
const envelope = [87,61,65,60,23,36,44,49,50,64,39,62,77,56,47,52,61,80,68,55,34,61,64,55,74,60,90,80,73,55,68,51,93,51,45,68,72,82,72,67,62,56,24,54,66,62,71,69,53,79,65,43,64,69,36,81,64,74,19,45,71,38,85,46,86,72,57,53,69,76,49,5,70,26,17,79,61,73,43,95,56,76,57,57,70,76,68,43,65,83,47,65,67,64,58,52,47,67,21,51,65,70,63,55,58,64,29,25];
const bars = envelope.map(height => {
  const bar = document.createElement('i');
  bar.style.height = height + '%';
  id('wave').append(bar);
  return bar;
});
audio.ontimeupdate = () => {
  const position = audio.currentTime / audio.duration * bars.length;
  bars.forEach((bar, i) => bar.classList.toggle('played', i < position));
};
const toggleAudio = id('audio-play');
toggleAudio.onclick = () => audio.paused ? tryPlay(audio) : audio.pause();
audio.onplay = audio.onpause = () => {
  toggleAudio.setAttribute('aria-label', audio.paused ? 'Слушать выпуск' : 'Пауза');
  toggleAudio.firstElementChild.textContent = audio.paused ? '▶' : 'Ⅱ';
};
openProject();
updateShop();
