async (page) => {
  const base = page.url().split('/projects/')[0] + '/projects/',
    result = { cases: 0, images: 0, errors: [], links: [], film: [], quoteImages: [] };
  page.setDefaultTimeout(15000);
  const check = (test, message) => {
    if (!test) result.errors.push(message);
  };
  const errors = (e) => result.errors.push(e.message);
  page.on('pageerror', errors);
  page.on('response', (resp) => {
    if (resp.status() >= 400) result.errors.push(resp.status() + ' ' + resp.url());
  });
  const gotos = async (name) => {
    await page.goto(base + name + '/');
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map((im) => im.decode()));
    });
    const target = await page.locator('.contact').getAttribute('href');
    check(target.endsWith('#contact'), 'contact ' + name);
  };
  const validSize = async (name, width) => {
    await page.setViewportSize({ width, height: width > 900 ? 870 : 812 });
    const dim = await page.evaluate(() => {
      const rect = (el) => el.getBoundingClientRect();
      const main = rect(document.querySelector('main'));
      return [
        innerWidth,
        document.documentElement.scrollWidth,
        Math.round(main.width),
        [...document.querySelectorAll('main button')].map((btn) => [
          btn.offsetWidth,
          btn.offsetHeight,
        ]),
        innerHeight,
        document.documentElement.scrollHeight,
      ];
    });
    check(
      dim[0] === dim[1] && dim[3].every(([w, h]) => w > 40 && h >= 44),
      name + ' size ' + JSON.stringify(dim),
    );
    result.cases++;
  };
  for (const name of ['dune', 'cassis']) {
    await gotos(name);
    const preview = await page.locator('[property="og:image"]').getAttribute('content');
    check(
      preview.endsWith('/' + name + '/' + name[0].toUpperCase() + name.slice(1) + '.png'),
      name + ' preview',
    );
    result.links.push(preview);
    for (const width of [
      320, 360, 375, 390, 540, 720, 768, 900, 901, 992, 1120, 1121, 1280, 1440,
    ]) {
      await validSize(name, width);
    }
    if (name === 'dune') {
      for (const v of ['head', 'edge', 'all']) {
        await page.locator('[data-view="' + v + '"]').click();
        await page.evaluate(() =>
          Promise.all(document.getAnimations().map((anim) => anim.finished)),
        );
        const detail = await page.locator('.picture').getAttribute('data-detail');
        check(
          detail === v && (await page.locator('[aria-pressed=true]').count()) === 1,
          'detail ' + v,
        );
        result.images++;
      }
    } else {
      const btn = page.locator('.play');
      const cover = page.locator('.cover');
      const movie = page.locator('video');
      check(
        (await cover.isVisible()) && !(await movie.evaluate((v) => v.controls)),
        'poster obscured',
      );
      await cover.click();
      await page.waitForFunction(() => document.querySelector('video').currentTime > 0.08);
      check(
        !(await cover.isVisible()) && (await movie.evaluate((v) => v.controls)),
        'player controls hidden',
      );
      await page.waitForFunction(() => document.querySelector('.play').textContent === 'Пауза');
      const meta = await movie.evaluate((v) => [
        v.duration,
        v.loop,
        v.muted,
        v.playsInline,
        v.videoWidth,
        v.videoHeight,
      ]);
      result.film = meta;
      check(JSON.stringify(meta) === '[4,true,true,true,1152,720]', 'film properties');
      await movie.evaluate((el) => {
        el.currentTime = 3.78;
      });
      await page.waitForFunction(() => document.querySelector('video').currentTime < 1.6);
      await btn.click();
      await page.waitForFunction(() => document.querySelector('video').paused);
      await btn.press('Enter');
      await page.waitForFunction(() => !document.querySelector('video').paused);
      await btn.click();
      await page.locator('.portfolio').click();
      await page.locator('[data-project="studio"]').waitFor({ state: 'visible' });
      const studio = page.locator('[data-project="studio"]');
      check(await studio.locator('[href="cassis/"]').isVisible(), 'missing cassis link');
      await studio.locator('[href="dune/"]').click();
      await page.locator('.dune').waitFor();
      await page.goBack();
      await page.locator('[data-project="studio"]').waitFor({ state: 'visible' });
    }
  }
  await page.goto(base + '#quote');
  await page.reload();
  await page.locator('[data-project="quote"]').waitFor({ state: 'visible' });
  result.quoteImages = await page.evaluate(() =>
    performance
      .getEntriesByType('resource')
      .filter((e) => e.initiatorType === 'img')
      .map((e) => e.name.split('/').pop()),
  );
  check(!result.quoteImages.includes('Flame-front.png'), 'jacket loaded on quote');
  await page.locator('.contact').click();
  await page.locator('#contact').waitFor({ state: 'visible' });
  const link = page.locator('#contact').getByRole('link', { name: /Telegram/i });
  result.contact = await link.count();
  if (result.contact === 1) {
    check(await link.evaluate((a) => {
      const url = new URL(a.href);
      return url.protocol === 'https:' && url.hostname === 't.me' && url.pathname.length > 1;
    }), 'contact destination');
  }
  await page.goBack();
  check(result.contact === 1, 'contact link');
  if (result.errors.length) throw new Error(result.errors.join('\n'));
  return result;
}
