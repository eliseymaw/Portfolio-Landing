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
  const initialText = button.textContent;
  const description = statusLine.textContent;
  const cue = document.querySelector('.cue');
  function update() {
    button.classList.toggle('playing', !video.paused);
    button.textContent = video.paused
      ? (video.ended ? 'Сначала' : video.currentTime > 0 ? 'Продолжить' : initialText)
      : 'Пауза';
  }
  function showFallback() {
    cover.hidden = true;
    video.controls = true;
    update();
    statusLine.textContent = 'Не удалось запустить ролик. Попробуйте открыть файл MP4 по ссылке ниже.';
  }
  function startAt(time) {
    cover.hidden = true;
    video.controls = true;
    if (time !== undefined) video.currentTime = time;
    video.play().catch(error => {
      if (error.name !== 'AbortError') showFallback();
    });
  }
  button.addEventListener('click', () => video.paused ? startAt() : video.pause());
  if (cue) {
    cue.hidden = false;
    cue.addEventListener('click', () => startAt(2.88));
  }
  cover.addEventListener('click', () => {
    button.focus({preventScroll: true});
    button.click();
  });
  video.addEventListener('playing', () => {
    statusLine.textContent = description;
    update();
  });
  video.addEventListener('pause', update);
  video.addEventListener('ended', update);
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
