async (page) => {
  const report = { images: 0, inventory: 0, prices: [], media: [], errors: [] };
  const check = (ok, message) => {
    if (!ok) report.errors.push(message);
  };
  page.setDefaultTimeout(15000);
  page.on('pageerror', (err) => report.errors.push(err.message));
  page.on('response', (resp) => {
    if (resp.status() >= 400) report.errors.push(resp.status() + ': ' + resp.url());
  });
  const show = async (path) => {
    const nav = page.locator('nav a[href="#' + path + '"]');
    await nav.click();
    await page.locator('[data-project="' + path + '"]').waitFor({ state: 'visible' });
    check((await nav.getAttribute('aria-current')) === 'page', 'navigation ' + path);
  };
  const value = async (selector) =>
    (await page.locator(selector).innerText()).replace(/[\s\u00a0]/g, '');
  const imageReady = async (sel) => {
    const ready = await page.locator(sel).evaluate(async (el) => {
      try {
        await el.decode();
        return el.complete && el.naturalWidth > 0;
      } catch {
        return false;
      }
    });
    check(ready, sel + ' image not loaded');
    if (ready) report.images++;
  };
  const clip = async (selector) => {
    const el = page.locator(selector);
    await el.waitFor({ state: 'visible' });
    await page.waitForFunction(
      (sel) => {
        const el = document.querySelector(sel);
        return el?.error || (el?.readyState >= 2 && el.currentTime > 0.04);
      },
      selector,
      { timeout: 15500 },
    );
    const timing = await el.evaluate((el) => [
      el.currentSrc.split('/').pop(),
      Math.round(el.duration * 100) / 100,
      el.error?.message || 'ok',
    ]);
    report.media.push(timing);
    check(timing[2] === 'ok', timing[0] + ' play');
  };
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await show('shop');
  for (const [color, stock] of Object.entries({
    Flame: [0, 3, 4, 2, 1],
    Cobalt: [2, 4, 5, 3, 1],
    Jet: [2, 5, 3, 4, 2],
  })) {
    await page.locator('[data-color="' + color + '"]').click();
    for (const [i, size] of ['XS', 'S', 'M', 'L', 'XL'].entries()) {
      await page.locator('[data-size="' + size + '"]').click();
      check(
        (await value('#stock')).includes(stock[i] ? 'Вналичии' + stock[i] + 'шт.' : 'закончился'),
        color + '-' + size,
      );
      report.inventory++;
    }
    for (const pose of ['front', 'side', 'rear', 'detail']) {
      await page.locator('[data-view="' + pose + '"]').click();
      await imageReady('#jacket');
      check(
        (await page.locator('#jacket').getAttribute('src')).endsWith(color + '-' + pose + '.png'),
        'incorrect photo',
      );
    }
  }
  await page.locator('[data-project="shop"] .watch').click();
  await clip('#player');
  await page.keyboard.press('Escape');
  check(!(await page.locator('#screen').isVisible()), 'dialog');
  await show('stay');
  await imageReady('#hotel');
  report.prices.push(await value('#room-total'));
  await page.locator('[data-hotel="cedar"]').click();
  await imageReady('#hotel');
  report.prices.push(await value('#room-total'));
  await page.locator('#less').click();
  report.prices.push(await value('#room-total'));
  check(await page.locator('#less').isDisabled(), 'min night');
  await page.locator('#more').click();
  await page.locator('[data-project="stay"] .watch').click();
  await clip('#player');
  await page.locator('#close-screen').click();
  await show('quote');
  for (const v of ['ask', 'warm', 'day', 'ask']) {
    await page.locator('[data-lamp="' + v + '"]').click();
    report.prices.push(await value('#quote-total'));
  }
  check(report.prices.join(',') === '9400₹,10500₹,5380₹,84000₽,93465₽,93570₽,84000₽', 'totals');
  await show('studio');
  for (const v of ['Room-Lagoon', 'Front-Sunset', 'Close-Lagoon']) {
    await page.locator('[data-shot="' + v + '"]').click();
    await imageReady('#room');
  }
  await show('film');
  for (const v of ['quote', 'shell']) {
    await page.locator('[data-video="' + v + '"]').click();
    await page.locator('#play-video').click();
    await clip('#film-player');
  }
  await show('stories');
  check(await page.locator('#film-player').evaluate((el) => el.paused), 'video did not pause');
  await page.locator('#audio-play').click();
  await clip('#audio');
  await page.locator('#audio-play').click();
  check(await page.locator('#audio').evaluate((el) => el.paused), 'audio did not pause');
  await show('shop');
  await page.goBack();
  await page.locator('[data-project="stories"]').waitFor({ state: 'visible' });
  if (report.errors.length) throw new Error(report.errors.join('\n'));
  return report;
}
