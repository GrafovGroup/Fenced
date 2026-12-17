// The build inserts the matching language's reviewed drawer markup as drawerHTML.
// All controls work locally. No framework, analytics, persistence or submissions.
const one = (selector, scope = document) => scope.querySelector(selector);
const all = (selector, scope = document) => [...scope.querySelectorAll(selector)];
const french = document.documentElement.lang.startsWith('fr');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

function navigation() {
  const toggles = all('.nav-dd-toggle');
  const set = (button, open) => button.setAttribute('aria-expanded', String(open));
  for (const button of toggles) {
    button.addEventListener('click', () => {
      const willOpen = button.getAttribute('aria-expanded') !== 'true';
      for (const toggle of toggles) set(toggle, willOpen && button === toggle);
    });
  }
  function clickOutside(event) {
    for (const button of toggles) {
      if (!button.closest('.nav-item').contains(event.target)) set(button, false);
    }
  }
  document.addEventListener('pointerdown', clickOutside);
  document.addEventListener('focusin', clickOutside);

  const button = one('.hamburger-btn');
  const openLabel = button.getAttribute('aria-label');
  const paths = all('path', button);
  const original = paths.map(p => p.getAttribute('d'));
  let overflow;
  function closeDrawer() {
    const drawer = one('#mobile-drawer');
    if (!drawer) return;
    drawer.remove();
    document.body.style.overflow = overflow;
    button.setAttribute('aria-label', openLabel);
    button.setAttribute('aria-expanded', 'false');
    one('svg', button).style.transform = 'rotate(0deg)';
    paths.forEach((p, i) => p.setAttribute('d', original[i]));
    paths[1].style.opacity = 1;
    button.focus({preventScroll:true});
  }
  button.addEventListener('click', () => {
    if (one('#mobile-drawer')) return closeDrawer();
    button.insertAdjacentHTML('afterend', drawerHTML);
    const drawer = one('#mobile-drawer');
    const close = one('button', drawer);
    const links = all('a', drawer);
    links[links.length-1].setAttribute('href', one('.mobile-lang-switch').getAttribute('href'));
    overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    button.setAttribute('aria-label', close.getAttribute('aria-label'));
    button.setAttribute('aria-expanded', 'true');
    one('svg', button).style.transform = 'rotate(180deg)';
    paths[0].setAttribute('d', 'M5 5 L17 17');
    paths[1].style.opacity = 0;
    paths[2].setAttribute('d', 'M5 17 L17 5');
    close.addEventListener('click', closeDrawer);
    links.forEach(link => link.addEventListener('click', closeDrawer));
    close.focus({preventScroll:true});
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    closeDrawer();
    for (const button of toggles) {
      if (button.getAttribute('aria-expanded') === 'true') {
        set(button, false);
        button.focus();
      }
    }
  });
}

function quoteButtons() {
  const options = all('.svcpick__opt');
  const choices = ['supply', 'rental'];
  const next = one('.hq__cta');
  const base = next.getAttribute('href');
  options.forEach((button, i) => button.addEventListener('click', () => {
    const select = !button.classList.contains('is-on');
    options.forEach(item => {
      const active = select && item === button;
      item.classList.toggle('is-on', active);
      item.setAttribute('aria-pressed', String(active));
    });
    next.setAttribute('href', select ? base + '?service=' + choices[i] : base);
  }));
  for (const button of all('.hp button.btn-primary')) {
    button.addEventListener('click', () => location.assign(base));
  }
}

// Match the public phone normalizer including its empty-digit result.
// The original only treats null (and a trimmed empty field) as invalid.
function phoneValue(value) {
  const clean = value.replace(/[^\d+]/g, '');
  const digits = clean.replace(/\+/g, '');
  if (!digits) return '';
  if (clean.startsWith('+')) return digits.length >= 8 && digits.length <= 15 ? '+' + digits : null;
  if (digits.length === 10) return '+1' + digits;
  return digits.length === 11 && digits[0] === '1' ? '+' + digits : null;
}
function quoteForm(form) {
  const requested = new URLSearchParams(location.search).get('service');
  for (const choice of all('[name="service"]', form)) {
    if (choice.value === requested) choice.checked = true;
  }
  const names = [...new Set(all('input, select, textarea', form).map(el => el.name))]
    .filter(name => name !== 'website' && name !== 'company');
  function issue(name) {
    const value = form.elements.namedItem(name).value.trim();
    if (!value) return french ? 'Ce champ est requis.' : 'This field is required.';
    if (name === 'phone' && phoneValue(value) === null)
      return french ? 'Veuillez entrer un numéro de téléphone valide.' : 'Please enter a valid phone number.';
    if (name === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value))
      return french ? 'Veuillez entrer une adresse courriel valide.' : 'Please enter a valid email address.';
    if (name === 'details' && value.length < 10)
      return french ? 'Veuillez entrer au moins 10 caractères.' : 'Please enter at least 10 characters.';
    return '';
  }
  function validate(name) {
    const field = one('[name="' + name + '"]', form);
    const box = field.closest('[role="radiogroup"]') || field;
    const id = 'f-' + name + '-error';
    const error = issue(name);
    one('#' + id, form)?.remove();
    if (!error) {
      box.removeAttribute('aria-invalid');
      box.removeAttribute('aria-describedby');
      return null;
    }
    box.setAttribute('aria-invalid', 'true');
    box.setAttribute('aria-describedby', id);
    const alert = document.createElement('p');
    alert.id = id;
    alert.setAttribute('role', 'alert');
    alert.style.cssText = 'color:var(--brass);font-size:13px;margin:0';
    alert.textContent = error;
    box.after(alert);
    return field;
  }
  names.forEach(name => {
    const field = one('[name="' + name + '"]', form);
    if (field.type !== 'radio') field.addEventListener('blur', () => validate(name));
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    const firstInvalid = names.map(validate).find(Boolean);
    if (firstInvalid) return firstInvalid.focus();
    const success = document.createElement('div');
    success.id = 'quote-preview';
    success.tabIndex = -1;
    success.setAttribute('role', 'status');
    const label = document.createElement('p');
    label.textContent = french ? 'Aperçu hors ligne' : 'Offline preview';
    const message = document.createElement('p');
    message.textContent = french
      ? 'Formulaire validé localement. Aucune demande envoyée ou enregistrée.'
      : 'Form validated locally. No quote request was sent or saved.';
    success.append(label, message);
    form.reset();
    form.replaceWith(success);
    success.scrollIntoView({block:'start', behavior:reduced.matches ? 'auto' : 'smooth'});
    success.focus({preventScroll:true});
  });
}

// Reproduce the nine split-fence reveals and the final grid using native
// scroll progress and sticky sections. No scroll hijacking or remote library.
function homepage() {
  quoteButtons();
  const glow = one('.hero-glow');
  const coarse = matchMedia('(pointer: coarse)');
  const mobile = matchMedia('(max-width: 768px)');
  window.addEventListener('mousemove', event => {
    if (!reduced.matches && !coarse.matches) {
      const x = (event.clientX / innerWidth - 0.5) * 60;
      const y = (event.clientY / innerHeight - 0.5) * 40;
      glow.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)';
    }
  }, {passive:true});
  const clamp = t => Math.min(1, Math.max(0, t));
  const scenes = all('.scene-fence,.scene-convergence').map((el, index) => ({
    el, index, pin:document.createElement('div'),
    stage:one('.scene-stage',el), copy:one('.scene-copy,.conv-copy',el),
    halves:all('.fence-half',el), spark:one('.fence-spark',el), grid:one('.conv-grid',el)
  }));
  function update(scene) {
    const {pin, el, index, stage, copy, halves, spark, grid} = scene;
    const progress = clamp(-pin.getBoundingClientRect().top / (pin.offsetHeight - el.offsetHeight));
    if (progress === scene.progress) return;
    scene.progress = progress;
    const small = mobile.matches;
    const join = small ? 0.42 : 0.45;
    const release = small ? 0.78 : 0.8;
    const reveal = clamp(progress / (grid ? 0.5 : join));
    copy.style.opacity = reveal;
    copy.style.transform = 'translateY(' + (1 - reveal) * (grid ? 20 : 24) + 'px)';
    if (grid) {
      grid.style.opacity = clamp(1.4 * reveal);
      const zoom = 1.35 - 0.35 * reveal - 0.08 * clamp((progress - 0.8) / 0.2);
      grid.style.transform = 'scale(' + zoom + ')';
      return;
    }
    const f = 1 - Math.pow(1 - reveal, 3);
    halves.forEach((part, i) => {
      part.style.opacity = 0.55 + 0.45 * f;
      part.style.transform = 'translate3d(' + (1 - f) * (i ? 35 : -35) + '%,0,0)';
    });
    const flash = Math.max(0, 1 - 3 * Math.abs(progress - join));
    const brightness = flash * flash * (3 - 2 * flash);
    spark.style.opacity = brightness;
    spark.style.transform = 'translate(-50%, -50%) scale(' + (0.85 + 0.4 * brightness) + ')';
    if (index === 1) {
      stage.style.transform = 'perspective(1800px) rotateY(' + (1 - f) * 3 + 'deg)';
    } else {
      const end = clamp((progress - release) / (1 - release));
      stage.style.transform = 'translateY(' + (-end * (small ? 30 : 80)) + 'px)';
      stage.style.opacity = 1 - end * (small ? 0.15 : 0.6);
    }
  }
  function refresh() {
    for (const scene of scenes) {
      const {pin, el, index, grid} = scene;
      scene.progress = null;
      if (reduced.matches) {
        if (pin.isConnected) pin.replaceWith(el);
        for (const part of all('.scene-stage,.fence-half,.fence-spark,.scene-copy,.conv-grid,.conv-copy',el))
          part.removeAttribute('style');
        glow.style.removeProperty('transform');
        continue;
      }
      if (!pin.isConnected) {
        pin.className = 'pin-spacer';
        el.replaceWith(pin);
        pin.append(el);
      }
      const duration = mobile.matches ? [2.1,1.6,2.4] : [1.6,1.2,1.8];
      pin.style.height = el.offsetHeight + Math.round(innerHeight * duration[grid ? 2 : index % 2]) + 'px';
    }
    if (!reduced.matches) scenes.forEach(update);
  }
  let pending = false;
  window.addEventListener('scroll', () => {
    if (reduced.matches || pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      if (!reduced.matches) scenes.forEach(update);
    });
  }, {passive:true});
  window.addEventListener('resize', refresh);
  reduced.addEventListener('change', refresh);
  refresh();
  document.fonts.ready.then(refresh);
}
navigation();
if (one('.hp')) homepage();
if (one('form')) quoteForm(one('form'));
