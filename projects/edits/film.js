(() => {
  'use strict'
  const $ = query => document.querySelector(query)
  const film = $('#film'), viewer = $('#viewer'), cover = $('#surface')
  const scrub = $('#seek'), toggle = $('#toggle'), speaker = $('#volume')
  const speed = $('#speed'), full = $('#full'), bar = $('#played')
  const names = document.querySelectorAll('nav a')
  const error = $('.error')
  const works = {
    sparta: {
      title: 'Спарта', frames: 990, song: 'Луна — Пули',
      text: 'Крик воина подхватывает боец в клетке. На лице боксёра проступает бронзовый шлем. В момент удара камера проходит под кожу.',
      cuts: [[48, 'Строй и щит'], [213, 'Сквозь сетку'], [546, 'Шлем и рентген']]
    },
    hook: {
      title: 'Хук', frames: 304, song: 'Вирус — Ручки (Red Line & M1CH3L P. RMX)',
      text: 'Один взмах соединяет Dota 2, аниме и мемы. Цепь вылетает из игры, подхватывает кресло и задаёт ритм танцу.',
      cuts: [[0, 'Троллфейс'], [52, 'Цепь и кресло'], [126, 'Танец']]
    }
  }
  let id, current, buttons, selected = -1, slow = false, token = 0, timer
  function time(t) {
    const n = Math.round(t * 10)
    return '00:' + String(Math.floor(n / 10)).padStart(2, '0') + '.' + n % 10
  }
  function state(btn, icon, label) {
    btn.setAttribute('aria-label', label)
    btn.title = label
    btn.querySelector('use').setAttribute('href', '#i-' + icon)
  }
  function indicate(el, on) {
    if (on) el.setAttribute('aria-current', 'true')
    else el.removeAttribute('aria-current')
  }
  function refresh() {
    const t = Math.min(film.currentTime, current.frames / 60) || 0
    const f = film.ended ? current.frames : Math.floor(t * 60 + .001)
    scrub.value = f
    scrub.setAttribute('aria-valuetext', time(t) + ' из ' + time(current.frames / 60))
    $('#clock').textContent = time(t)
    bar.style.width = 100 * t * 60 / current.frames + '%'
    const idx = current.cuts.reduce((k, row, j) => f >= row[0] ? j : k, -1)
    if (idx !== selected) {
      selected = idx
      buttons.forEach((b, j) => indicate(b, j === selected))
    }
  }
  function wake() {
    clearTimeout(timer)
    viewer.classList.remove('sleep')
    if (!film.paused) timer = setTimeout(() => viewer.classList.add('sleep'), 2450)
  }
  function tick() {
    refresh()
    if (!film.paused) token = requestAnimationFrame(tick)
  }
  function reveal() {
    if (viewer.classList.contains('sleep')) wake()
  }
  function audioLabel() {
    state(speaker, film.muted ? 'muted' : 'volume', film.muted ? 'Включить звук' : 'Выключить звук')
  }
  function showState() {
    cancelAnimationFrame(token)
    const playing = !film.paused
    viewer.classList.toggle('is-playing', playing)
    viewer.classList.toggle('has-started', !film.ended && (playing || film.currentTime > .001))
    const icon = film.ended ? 'replay' : (playing ? 'pause' : 'play')
    const label = film.ended ? 'Ещё раз' : (playing ? 'Пауза' : 'Смотреть')
    state(toggle, icon, label)
    state(cover, icon, label === 'Смотреть' ? ('Смотреть «' + current.title + '»') : label)
    wake()
    tick()
  }
  function start() {
    const playing = film.play()
    if (playing) playing.catch(e => {
      if (e.name !== 'AbortError' && film.error) error.hidden = false
      showState()
    })
  }
  function jump(frame) {
    const f = Math.max(0, Math.min(current.frames - 1, frame))
    film.currentTime = (f + .06) / 60
    refresh()
    wake()
  }
  function change() {
    if (!film.paused) { film.pause(); return }
    if (film.ended) jump(0)
    start()
  }
  function resizeState() {
    const expanded = !!document.fullscreenElement || viewer.classList.contains('theatre')
    document.body.classList.toggle('expanded', expanded)
    state(full, expanded ? 'small' : 'full', expanded ? 'Свернуть' : 'Во весь экран')
    wake()
  }
  async function expand() {
    if (document.fullscreenElement) return document.exitFullscreen()
    if (viewer.classList.contains('theatre')) {
      viewer.classList.remove('theatre')
    } else {
      try {
        if (viewer.requestFullscreen) return await viewer.requestFullscreen()
        if (film.webkitEnterFullscreen) return film.webkitEnterFullscreen()
      } catch (_) {}
      viewer.classList.add('theatre')
    }
    resizeState()
  }
  function choose() {
    const key = location.hash === '#hook' ? 'hook' : 'sparta'
    if (key === id) return
    film.pause()
    id = key
    current = works[key]
    error.hidden = true
    error.querySelector('a').href = id + '.mp4'
    selected = -1
    viewer.classList.toggle('is-hook', key === 'hook')
    names.forEach(a => indicate(a, a.hash === '#' + id))
    $('h1').textContent = current.title
    $('#description').textContent = current.text
    $('#soundtrack span').textContent = current.song
    film.setAttribute('aria-label', current.title + ', музыкальный монтаж')
    scrub.max = current.frames
    $('#duration').textContent = time(current.frames / 60)
    $('#cuts').replaceChildren()
    $('#marks').replaceChildren()
    buttons = current.cuts.map(([f, title], j) => {
      const btn = document.createElement('button')
      btn.className = 'cue'
      btn.type = 'button'
      btn.innerHTML = '<img alt=""><span></span><span class="stamp"></span><svg aria-hidden="true"><use href="#i-next"/></svg>'
      btn.querySelector('img').src = id + '-' + (j + 1) + '.jpg'
      btn.querySelector('span').textContent = title
      btn.querySelector('.stamp').textContent = (f / 60).toFixed(1).replace('.', ',') + ' с'
      btn.onclick = () => {
        jump(f)
        start()
        const frame = viewer.getBoundingClientRect()
        if (frame.top < -8 || frame.bottom > innerHeight + 8) viewer.scrollIntoView({block:'center'})
      }
      $('#cuts').append(btn)
      if (f > 0) {
        const mark = document.createElement('i')
        mark.style.left = 100 * f / current.frames + '%'
        $('#marks').append(mark)
      }
      return btn
    })
    if (film.getAttribute('src') !== id + '.mp4') {
      film.poster = id + '.jpg'
      film.src = id + '.mp4'
      film.load()
    }
    film.defaultPlaybackRate = film.playbackRate = slow ? .5 : 1
    showState()
    audioLabel()
  }
  film.controls = false
  cover.hidden = $('.controls').hidden = false
  cover.onclick = toggle.onclick = change
  speaker.onclick = () => { film.muted = !film.muted; wake() }
  speed.onclick = () => {
    slow = !slow
    film.defaultPlaybackRate = film.playbackRate = slow ? .5 : 1
    speed.setAttribute('aria-pressed', String(slow))
    speed.setAttribute('aria-label', slow ? 'Вернуть обычную скорость' : 'Смотреть вдвое медленнее')
    wake()
  }
  full.onclick = expand
  scrub.oninput = () => jump(Number(scrub.value))
  document.addEventListener('fullscreenchange', resizeState)
  viewer.addEventListener('pointermove', wake)
  viewer.addEventListener('pointerdown', wake)
  viewer.addEventListener('focusin', wake)
  viewer.addEventListener('pointerenter', reveal)
  viewer.addEventListener('pointerleave', () => {
    if (!film.paused && document.activeElement === cover) wake()
  })
  film.addEventListener('error', () => { error.hidden = false })
  film.addEventListener('volumechange', audioLabel)
  for (const e of ['play','pause','ended','loadedmetadata','seeked']) film.addEventListener(e, showState)
  document.addEventListener('keydown', ev => {
    if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.defaultPrevented) return
    if (ev.key === 'Escape' && (document.fullscreenElement || viewer.classList.contains('theatre'))) return expand()
    if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') {
      ev.preventDefault()
      const dir = ev.key === 'ArrowRight' ? 1 : -1
      jump(Math.floor(film.currentTime * 60 + .001) + dir * (film.paused ? 1 : 60))
    }
    if (ev.code === 'Space' && !ev.target.closest('button,a,input')) {
      ev.preventDefault()
      change()
    }
  })
  window.addEventListener('hashchange', choose)
  choose()
})()
