async (page) => {
  const base = page.url().split('/projects/')[0] + '/projects/';
  const errors = [];
  const check = (v, message) => { if (!v) errors.push(message); };
  page.setDefaultTimeout(16000);
  page.on('pageerror', (err) => errors.push(err.message));
  page.on('response', (res) => { if (res.status() >= 400) errors.push(res.status()+' '+res.url()); });
  await page.goto(base + 'lagon/');
  await page.evaluate(async () => {
    await document.fonts.ready;
    const image = new Image();
    image.src = document.querySelector('video').poster;
    await image.decode();
  });
  const sizes = [320, 360, 390, 568, 768, 900, 901, 1024, 1440];
  const video = page.locator('video');
  const cue = page.locator('.cue');
  const play = page.locator('.play');
  for (const width of sizes) {
    await page.setViewportSize({ width, height: width < 901 ? 833 : 885 });
    const dimensions = await page.evaluate(() => {
      const area = document.querySelector('video').getBoundingClientRect();
      return [document.documentElement.scrollWidth, area.width, area.height,
              document.querySelector('h1').innerText.replace(/\s+/g,' ')];
    });
    check(dimensions[0] === width && Math.abs(dimensions[1] / dimensions[2] - 9 / 16) < 0.01,
      'screen size ' + width);
    check(dimensions[3] === 'С высоты под воду', 'title ' + width);
  }
  check(await video.evaluate(v => v.paused && !v.controls && !v.muted), 'initial state');
  await cue.click();
  await page.waitForFunction(() => {
    const v = document.querySelector('video');
    return !v.paused && v.readyState >= 2 && v.currentTime >= 2.88;
  });
  const position = await video.evaluate(v => v.currentTime);
  check(position < 3.84, 'missed cut');
  await page.waitForFunction(() => document.querySelector('video').currentTime >= 4.12);
  await play.click();
  const meta = await video.evaluate(v => [v.duration, v.videoWidth, v.videoHeight, v.paused]);
  check(Math.abs(meta[0] - 11.52) < 0.05 && meta[1] === 1080 && meta[2] === 1920 && meta[3], 'video format');
  await video.evaluate(v => { v.currentTime = 11.24; });
  await play.press('Enter');
  await page.waitForFunction(() => document.querySelector('video').ended);
  check(await play.innerText() === 'Сначала', 'replay button');
  await play.click();
  await page.waitForFunction(() => {
    const v = document.querySelector('video');
    return !v.paused && v.currentTime < 2;
  });
  await play.click();
  await page.locator('.portfolio').click();
  await page.locator('[data-project="film"]').waitFor({state:'visible'});
  const film = page.locator('[data-project="film"]');
  check(await film.locator('a[href="cassis/"]').isVisible(), 'menu video missing');
  await film.locator('a[href="lagon/"]').click();
  await page.locator('.cover').click();
  await page.waitForFunction(() => document.querySelector('video').currentTime > 0.1);
  check(await video.evaluate(v => !v.paused && v.currentTime < 2), 'poster playback');
  await play.click();
  if (errors.length) throw new Error(errors.join('\n'));
  return { screens: sizes.length, position, meta, errors };
}
