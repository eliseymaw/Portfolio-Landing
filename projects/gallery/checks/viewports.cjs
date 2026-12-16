async (page) => {
  const base = page.url().split('#')[0],
    report = { pages: [], errors: [] };
  const check = (ok, message) => {
    if (!ok) report.errors.push(message);
  };
  page.on('pageerror', (err) => report.errors.push(err.message));
  page.on('response', (resp) => {
    if (resp.status() >= 400) report.errors.push(resp.status() + ': ' + resp.url());
  });
  const show = async (path) => {
    await page.goto(base + '#' + path);
    await page.locator('[data-project="' + path + '"]').waitFor({ state: 'visible' });
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all(
        [...document.querySelectorAll('article:not([hidden]) img')].map((img) => img.decode()),
      );
    });
  };
  const dimensions = async () =>
    await page.evaluate(() => {
      const x = document.querySelector('article:not([hidden])');
      const m = document.querySelector('nav');
      const { right } = x.getBoundingClientRect();
      const deck = x.querySelector('.frame').getBoundingClientRect();
      const newTitle = x.querySelector('h1').getBoundingClientRect();
      return [
        innerWidth,
        document.documentElement.scrollWidth,
        m.clientWidth,
        m.scrollWidth,
        Math.round(right),
        Math.round(deck.width),
        Math.round(newTitle.bottom - deck.top),
      ];
    });
  await page.reload();
  for (const width of [320, 375, 390, 720, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: width > 720 ? 920 : 844 });
    for (const name of ['shop', 'stay', 'quote', 'studio', 'film', 'stories']) {
      await show(name);
      let [inner, scroll, nav, scrollnav, right, stage, overlap] = await dimensions();
      check(
        inner === scroll &&
          nav >= scrollnav &&
          right <= inner &&
          stage > 0 &&
          !(inner <= 720 && overlap > 0),
        name + ': ' + [inner, scroll, nav, scrollnav, right, stage, overlap],
      );
      report.pages.push(name + width);
    }
  }
  report.pages = report.pages.length;
  if (report.errors.length) throw new Error(report.errors.join('\n'));
  return report;
}
