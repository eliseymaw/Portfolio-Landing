'use strict';

const detail = document.querySelector('.detail-controls');
if (detail) {
  const figure = document.querySelector('.picture');
  const label = document.getElementById('description');
  const captions = {
    all: 'Общий вид при боковом свете от окна.',
    head: 'Четыре мягкие секции со скруглёнными углами.',
    edge: 'Кант повторяет скругление у изножья кровати.',
  };
  const views = detail.querySelectorAll('button');
  for (const button of views) {
    button.addEventListener('click', () => {
      const current = button.dataset.view;
      figure.dataset.detail = current;
      for (const view of views) view.setAttribute('aria-pressed', String(view === button));
      label.textContent = captions[current];
    });
  }
  detail.hidden = false;
}

const video = document.querySelector('.picture video');
if (video) {
  const button = document.querySelector('.play');
  const cover = document.querySelector('.cover');
  const statusLine = document.getElementById('status');
  function update() {
    button.classList.toggle('playing', !video.paused);
    button.textContent = video.paused
      ? (video.currentTime > 0 ? 'Продолжить' : 'Смотреть в движении')
      : 'Пауза';
  }
  function showFallback() {
    cover.hidden = true;
    video.controls = true;
    update();
    statusLine.textContent = 'Не удалось запустить ролик. Попробуйте открыть файл MP4 по ссылке ниже.';
  }
  button.addEventListener('click', () => {
    if (!video.paused) return video.pause();
    cover.hidden = true;
    video.controls = true;
    video.play().catch(error => {
      if (error.name !== 'AbortError') showFallback();
    });
  });
  cover.addEventListener('click', () => {
    button.focus({preventScroll: true});
    button.click();
  });
  video.addEventListener('playing', () => {
    statusLine.textContent = 'Ролик повторяется без звука.';
    update();
  });
  video.addEventListener('pause', update);
  video.addEventListener('error', showFallback);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) video.pause();
  });
  if (video.error) showFallback();
  else {
    video.controls = false;
    cover.hidden = false;
  }
  button.hidden = false;
}
