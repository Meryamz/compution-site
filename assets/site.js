/* Compution — site motion
   Everything here is progressive: without JS (or GSAP) the page is fully
   readable, because initial "hidden" states are only ever set from here. */
(function () {
    'use strict';

    var doc = document.documentElement;
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var fine = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    var $ = function (s, c) { return (c || document).querySelector(s); };
    var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

    var yearEl = $('#year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();

    // Hover text-roll: wrap label text in an inner span (CSS does the roll)
    $$('.btn-roll, .nav-link > span').forEach(function (el) {
        el.innerHTML = '<span>' + el.innerHTML + '</span>';
    });

    initForm();
    initDrawer();
    initVideos();

    // Muted gameplay loops: load and play only while on screen. With reduced
    // motion they never autoplay; the viewer gets controls instead.
    function initVideos() {
        $$('video[data-autoplay]').forEach(function (v) {
            if (reduce || !('IntersectionObserver' in window)) { v.controls = true; return; }
            new IntersectionObserver(function (es) {
                if (es[0].isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () { v.controls = true; }); }
                else v.pause();
            }, { threshold: .25 }).observe(v);
        });
    }

    var hasGsap = window.gsap && window.ScrollTrigger;
    if (!hasGsap) { hideLoader(); return; }

    var gsap = window.gsap, ST = window.ScrollTrigger;
    gsap.registerPlugin(ST);
    if (window.SplitText) gsap.registerPlugin(window.SplitText);

    /* ------------------------------------------------------------ smooth scroll */
    var lenis = null;
    if (!reduce && window.Lenis) {
        lenis = new window.Lenis({ duration: 1.15, easing: function (t) { return Math.min(1, 1.001 - Math.pow(2, -10 * t)); }, smoothWheel: true });
        lenis.on('scroll', ST.update);
        gsap.ticker.add(function (t) { lenis.raf(t * 1000); });
        gsap.ticker.lagSmoothing(0);
    }
    function scrollTo(target) {
        if (lenis) lenis.scrollTo(target, { offset: 0, duration: 1.4 });
        else (typeof target === 'number' ? window.scrollTo(0, target) : target.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' }));
    }
    $$('a[href^="#"]').forEach(function (a) {
        a.addEventListener('click', function (e) {
            var id = a.getAttribute('href');
            if (id.length < 2 && id !== '#') return;
            var t = id === '#top' || id === '#' ? 0 : $(id);
            if (t === null) return;
            e.preventDefault();
            closeDrawer();
            scrollTo(t);
        });
    });

    /* ------------------------------------------------------------ loader + intro */
    var seen = false;
    try { seen = sessionStorage.getItem('cmp-seen') === '1'; sessionStorage.setItem('cmp-seen', '1'); } catch (e) {}

    // Hero initial states
    var heroLines = $$('.ht-line').map(function (l) {
        var inner = document.createElement('span');
        inner.className = 'ht-in';
        while (l.firstChild) inner.appendChild(l.firstChild);
        l.appendChild(inner);
        return inner;
    });
    if (!reduce) {
        gsap.set(heroLines, { yPercent: 110, rotate: 4, transformOrigin: '0 0' });
        gsap.set('.hero-badge, [data-fade]', { y: 30, autoAlpha: 0 });
    }

    var loader = $('#loader');
    if (reduce || !loader) { hideLoader(); intro(); }
    else {
        var num = $('#loaderNum'), o = { v: 0 };
        var dur = seen ? 0.25 : 0.8;
        var tl = gsap.timeline();
        tl.to(o, { v: 100, duration: dur, ease: 'power2.inOut', onUpdate: function () { num.textContent = String(Math.round(o.v)).padStart(3, '0'); } })
          .to('.loader-inner', { y: -30, autoAlpha: 0, duration: .45, ease: 'power2.in' })
          .to('.loader-panel', { yPercent: -100, duration: 1, ease: 'expo.inOut' }, '-=.15')
          .add(intro, '-=.55')
          .add(hideLoader);
    }
    function hideLoader() { var l = $('#loader'); if (l) l.classList.add('is-done'); }

    function intro() {
        if (reduce) return;
        var tl = gsap.timeline();
        tl.to('.hero-badge', { y: 0, autoAlpha: 1, duration: .9, ease: 'expo.out' })
          .to(heroLines, { yPercent: 0, rotate: 0, duration: 1.4, ease: 'expo.out', stagger: .12 }, '-=.7')
          .to('[data-fade]', { y: 0, autoAlpha: 1, duration: 1.1, ease: 'expo.out', stagger: .1 }, '-=1');
    }

    /* ------------------------------------------------------------ hero WebGL */
    initShader();

    if (!reduce) {
        gsap.to('.hero-inner', { yPercent: -18, autoAlpha: .2, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
        gsap.to('.hero-gl', { scale: 1.06, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    }

    /* ------------------------------------------------------------ nav + progress */
    var nav = $('#nav'), prog = $('#progress'), lastY = 0;
    function onScroll() {
        var y = window.scrollY || doc.scrollTop;
        nav.classList.toggle('is-solid', y > 30);
        if (!$('#drawer').classList.contains('is-open')) nav.classList.toggle('is-hidden', y > 300 && y > lastY + 2);
        if (y < lastY - 2) nav.classList.remove('is-hidden');
        lastY = y;
        var max = doc.scrollHeight - window.innerHeight;
        prog.style.transform = 'scaleX(' + (max > 0 ? y / max : 0) + ')';
        updateRail(y, max);
        updateTheme();
    }
    if (lenis) lenis.on('scroll', onScroll); else window.addEventListener('scroll', onScroll, { passive: true });

    /* ------------------------------------------------------------ section themes */
    var THEMES = {
        base:    { '--bg': '#07080c', '--line': 'rgba(255,255,255,.09)' },
        replate: { '--bg': '#e9ecf2', '--line': 'rgba(11,13,18,.12)' },
        umpteen: { '--bg': '#7c3aed', '--line': 'rgba(255,255,255,.2)' },
        battled: { '--bg': '#0a1020', '--line': 'rgba(255,255,255,.09)' }
    };
    var themed = $$('[data-theme]'), current = 'base';
    function updateTheme() {
        var mid = window.innerHeight * 0.5, next = 'base';
        for (var i = 0; i < themed.length; i++) {
            var r = themed[i].getBoundingClientRect();
            if (r.top <= mid && r.bottom >= mid) { next = themed[i].getAttribute('data-theme'); break; }
        }
        if (next === current) return;
        current = next;
        gsap.to(doc, Object.assign({ duration: reduce ? 0 : .8, ease: 'power2.out', overwrite: true }, THEMES[next]));
        var meta = $('meta[name="theme-color"]'); if (meta) meta.setAttribute('content', THEMES[next]['--bg']);
    }
    updateTheme();

    /* ------------------------------------------------------------ velocity marquee */
    (function () {
        var track = $('[data-vm]'); if (!track) return;
        var x = 0, dir = -1, skew = 0, vel = 0;
        ST.create({ trigger: '.vmarquee', start: 'top bottom', end: 'bottom top', onUpdate: function (s) {
            vel = s.getVelocity(); if (vel !== 0) dir = vel > 0 ? -1 : 1;
        } });
        var setX = gsap.quickSetter(track, 'x', 'px'), setSkew = gsap.quickSetter(track, 'skewX', 'deg');
        gsap.ticker.add(function (t, dt) {
            var half = track.scrollWidth / 2; if (!half) return;
            var speed = (reduce ? 0 : 1.1) + Math.min(Math.abs(vel) / 300, 5);
            x += dir * speed * (dt / 16.67);
            if (x <= -half) x += half; if (x > 0) x -= half;
            vel *= .92;
            skew += ((reduce ? 0 : gsap.utils.clamp(-4, 4, -vel / 400)) - skew) * .1;
            setX(x); setSkew(skew);
        });
    })();

    if (reduce) return;
    doc.classList.add('anim');

    /* ------------------------------------------------------------ text reveals */
    if (window.SplitText) {
        var stmt = $('#statement');
        if (stmt) {
            var sp = new window.SplitText(stmt, { type: 'words', wordsClass: 'w' });
            gsap.to(sp.words, { opacity: 1, stagger: .1, ease: 'none', scrollTrigger: { trigger: stmt, start: 'top 80%', end: 'bottom 45%', scrub: true } });
        }
        $$('[data-split]').forEach(function (h) {
            var s = new window.SplitText(h, { type: 'lines', mask: 'lines' });
            gsap.from(s.lines, { yPercent: 110, duration: 1.2, ease: 'expo.out', stagger: .1, scrollTrigger: { trigger: h, start: 'top 85%' } });
        });
    }
    gsap.utils.toArray('.lead, .eyebrow').forEach(function (el) {
        gsap.from(el, { y: 24, autoAlpha: 0, duration: 1, ease: 'expo.out', scrollTrigger: { trigger: el, start: 'top 90%' } });
    });

    // "Shipped. Live. Yours to try."
    var megaIn = $$('.mega-line').map(function (l) { l.innerHTML = '<span style="display:block">' + l.innerHTML + '</span>'; return l.firstChild; });
    gsap.from(megaIn, { yPercent: 105, rotate: 3, transformOrigin: '0 0', duration: 1.3, ease: 'expo.out', stagger: .12, scrollTrigger: { trigger: '#shippedTitle', start: 'top 80%' } });

    // stats + counters
    gsap.from('.stat', { y: 40, autoAlpha: 0, duration: 1, ease: 'expo.out', stagger: .08, scrollTrigger: { trigger: '.stats', start: 'top 85%' } });
    $$('[data-count]').forEach(function (el) {
        var end = +el.getAttribute('data-count'), o = { v: 0 };
        el.textContent = '0';
        ST.create({ trigger: el, start: 'top 90%', once: true, onEnter: function () {
            gsap.to(o, { v: end, duration: 1.8, ease: 'power3.out', onUpdate: function () { el.textContent = Math.round(o.v); } });
        } });
    });

    /* ------------------------------------------------------------ REPLATE */
    (function () {
        var letters = $$('.replate-word span');
        if (letters.length) {
            var tl = gsap.timeline({ scrollTrigger: { trigger: '.replate-word', start: 'top 80%' } });
            letters.forEach(function (l, i) {
                // each letter drops like a plate onto a rack, then "seats" with a squash
                tl.from(l, { yPercent: -160, rotate: gsap.utils.random(-25, 25), autoAlpha: 0, duration: .55, ease: 'power3.in' }, i * .08)
                  .to(l, { scaleY: .82, scaleX: 1.1, duration: .09, ease: 'power1.out' }, i * .08 + .55)
                  .to(l, { scaleY: 1, scaleX: 1, duration: .7, ease: 'elastic.out(1.1,.35)' }, i * .08 + .64);
            });
        }
        gsap.from('.replate .p-meta, .replate .p-lede', { y: 30, autoAlpha: 0, duration: 1, ease: 'expo.out', stagger: .1, scrollTrigger: { trigger: '.replate .p-head', start: 'top 75%' } });

        var imgs = $$('.rp-screen img'), dots = $$('.rp-dots i');
        $$('.rp-step').forEach(function (step) {
            var n = +step.getAttribute('data-step');
            gsap.from(step.children, { y: 40, autoAlpha: 0, duration: 1, ease: 'expo.out', stagger: .07, scrollTrigger: { trigger: step, start: 'top 75%' } });
            ST.create({ trigger: step, start: 'top center', end: 'bottom center', onToggle: function (s) {
                if (!s.isActive) return;
                imgs.forEach(function (im) { im.classList.toggle('is-on', +im.getAttribute('data-step') === n); });
                dots.forEach(function (d, i) { d.classList.toggle('is-on', i === n); });
            } });
        });
        var phone = $('.rp-phone');
        if (phone) gsap.fromTo(phone, { rotate: -6, y: 60 }, { rotate: 4, y: -40, ease: 'none', scrollTrigger: { trigger: '.rp-scrolly', start: 'top bottom', end: 'bottom top', scrub: true } });
    })();

    /* ------------------------------------------------------------ UMPTEEN */
    (function () {
        var sec = $('.umpteen'); if (!sec) return;
        var cols = ['#7c3aed', '#ef4444', '#14b8a6', '#f59e0b', '#f97316', '#22c55e', '#ec4899'];
        var bgTl = gsap.timeline({ scrollTrigger: { trigger: sec, start: 'top bottom', end: 'bottom top', scrub: true } });
        sec.style.backgroundColor = cols[0];
        cols.slice(1).forEach(function (c) { bgTl.to(sec, { backgroundColor: c, ease: 'none' }); });

        // bouncy title
        var w = $('.um-word');
        if (w) {
            w.innerHTML = w.textContent.split('').map(function (c) { return '<span style="display:inline-block">' + c + '</span>'; }).join('');
            gsap.from(w.children, { yPercent: 120, scale: .4, rotate: function () { return gsap.utils.random(-30, 30); }, duration: 1, ease: 'elastic.out(1,.45)', stagger: .05, scrollTrigger: { trigger: w, start: 'top 85%' } });
        }
        gsap.from('.um-big', { y: 80, scale: .9, autoAlpha: 0, duration: 1.2, ease: 'back.out(1.6)', scrollTrigger: { trigger: '.um-big', start: 'top 85%' } });

        // the deck fans out as you scroll
        var cards = $$('.um-card'), n = cards.length, mid = (n - 1) / 2;
        var mm = gsap.matchMedia();
        mm.add({ wide: '(min-width: 861px)', narrow: '(max-width: 860px)' }, function (ctx) {
            var spread = ctx.conditions.wide ? Math.min(window.innerWidth * .15, 210) : window.innerWidth * .11;
            gsap.set(cards, { xPercent: -50, yPercent: -50, rotate: function (i) { return (i - mid) * 2; }, x: 0, y: 0, zIndex: function (i) { return i; } });
            gsap.to(cards, {
                x: function (i) { return (i - mid) * spread; },
                y: function (i) { return Math.pow(i - mid, 2) * (ctx.conditions.wide ? 14 : 8); },
                rotate: function (i) { return (i - mid) * (ctx.conditions.wide ? 7 : 8); },
                ease: 'none',
                scrollTrigger: { trigger: '.um-deck-wrap', start: 'top 85%', end: 'center 45%', scrub: .6 }
            });
        });
        cards.forEach(function (c) {
            c.addEventListener('mouseenter', function () { gsap.to(c.querySelector('img'), { scale: 1.06, duration: .5, ease: 'expo.out' }); c.style.zIndex = 20; });
            c.addEventListener('mouseleave', function () { gsap.to(c.querySelector('img'), { scale: 1, duration: .6, ease: 'expo.out' }); c.style.zIndex = cards.indexOf(c); });
        });

        gsap.from('.um-feat', { y: 80, rotate: function () { return gsap.utils.random(-10, 10); }, autoAlpha: 0, duration: 1, ease: 'back.out(1.8)', stagger: .08, scrollTrigger: { trigger: '.um-feats', start: 'top 85%' } });
        gsap.from('.um-cta .store', { scale: .6, autoAlpha: 0, duration: .8, ease: 'back.out(2.2)', stagger: .08, scrollTrigger: { trigger: '.um-cta', start: 'top 90%' } });
    })();

    /* ------------------------------------------------------------ BATTLED */
    (function () {
        var pin = $('#btPin'); if (!pin) return;
        var mm = gsap.matchMedia();
        mm.add({ wide: '(min-width: 861px)', narrow: '(max-width: 860px)' }, function (ctx) {
            var startClip = ctx.conditions.wide ? 'inset(24% 32% 24% 32% round 28px)' : 'inset(30% 10% 30% 10% round 22px)';
            gsap.set('#btFrame', { clipPath: startClip });
            gsap.set('#btKey', { scale: 1.4 });
            gsap.set('.bt-shade', { autoAlpha: 0 });
            gsap.set('#btOver', { autoAlpha: 0, y: 40 });
            var letters = $$('#btWord span');
            var tl = gsap.timeline({ scrollTrigger: { trigger: pin, start: 'top top', end: '+=170%', pin: true, scrub: .8, anticipatePin: 1 } });
            tl.fromTo('#btFrame', { clipPath: startClip }, { clipPath: 'inset(0% 0% 0% 0% round 0px)', ease: 'power2.inOut', duration: 1, immediateRender: true }, 0)
              .to('#btKey', { scale: 1, ease: 'power2.inOut', duration: 1 }, 0)
              .to(letters, { yPercent: function (i) { return (i % 2 ? 1 : -1) * 140; }, rotate: function (i) { return (i - 3) * 9; }, autoAlpha: 0, ease: 'power2.in', duration: .7, stagger: .03 }, .3)
              .to('.bt-shade', { autoAlpha: 1, duration: .5 }, .7)
              .to('#btOver', { autoAlpha: 1, y: 0, duration: .5, ease: 'power2.out' }, .85)
              .to({}, { duration: .3 });
            return function () { gsap.set(['#btFrame', '#btKey', '.bt-shade', '#btOver', letters], { clearProps: 'all' }); };
        });

        gsap.fromTo('.bt-browser', { rotateX: 28, y: 80, scale: .9, transformPerspective: 1400 }, { rotateX: 0, y: 0, scale: 1, ease: 'none', scrollTrigger: { trigger: '.bt-browser', start: 'top bottom', end: 'top 25%', scrub: true } });
        gsap.from('.bt-facts > div', { y: 40, autoAlpha: 0, duration: 1, ease: 'expo.out', stagger: .08, scrollTrigger: { trigger: '.bt-facts', start: 'top 88%' } });
        gsap.from('.bt-h3', { y: 50, autoAlpha: 0, duration: 1.1, ease: 'expo.out', scrollTrigger: { trigger: '.bt-h3', start: 'top 88%' } });
        gsap.from('.bt-mode', { y: 90, autoAlpha: 0, rotate: 2, duration: 1.1, ease: 'expo.out', stagger: .1, scrollTrigger: { trigger: '.bt-modes', start: 'top 85%' } });

        var roster = $('#btRoster');
        if (roster) gsap.fromTo(roster, { x: function () { return window.innerWidth * .1; } }, { x: function () { return -(roster.scrollWidth - window.innerWidth * .9); }, ease: 'none', scrollTrigger: { trigger: '.bt-roster', start: 'top bottom', end: 'bottom top', scrub: true, invalidateOnRefresh: true } });
    })();

    /* ------------------------------------------------------------ more / services / clients */
    gsap.from('.more-row', { y: 40, autoAlpha: 0, duration: 1, ease: 'expo.out', scrollTrigger: { trigger: '.more-row', start: 'top 90%' } });
    gsap.from('.bento .card', { y: 70, autoAlpha: 0, duration: 1.1, ease: 'expo.out', stagger: .08, scrollTrigger: { trigger: '#bento', start: 'top 85%' } });
    gsap.fromTo('.chart-line', { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 2, ease: 'power2.inOut', scrollTrigger: { trigger: '.vis-chart', start: 'top 90%' } });
    gsap.from('.client-row', { y: 50, autoAlpha: 0, duration: 1, ease: 'expo.out', stagger: .07, scrollTrigger: { trigger: '.client-list', start: 'top 85%' } });

    /* ------------------------------------------------------------ process */
    gsap.to('#procFill', { scaleY: 1, ease: 'none', scrollTrigger: { trigger: '#procSteps', start: 'top 60%', end: 'bottom 60%', scrub: true } });
    $$('.proc-step').forEach(function (s) {
        ST.create({ trigger: s, start: 'top 62%', onEnter: function () { s.classList.add('is-on'); }, onLeaveBack: function () { s.classList.remove('is-on'); } });
    });

    /* ------------------------------------------------------------ contact + footer */
    gsap.from('.form-panel', { y: 80, autoAlpha: 0, duration: 1.2, ease: 'expo.out', scrollTrigger: { trigger: '.contact-wrap', start: 'top 80%' } });
    gsap.from('.next-list li', { x: -30, autoAlpha: 0, duration: .9, ease: 'expo.out', stagger: .08, scrollTrigger: { trigger: '.next-list', start: 'top 90%' } });
    gsap.from('#wordmark span', { yPercent: 100, autoAlpha: 0, duration: 1.2, ease: 'expo.out', stagger: .05, scrollTrigger: { trigger: '#wordmark', start: 'top 98%' } });

    /* ------------------------------------------------------------ pointer FX */
    if (fine) {
        initCursor();
        initMagnet();
        // spotlight border on bento cards
        $$('.glow').forEach(function (c) {
            c.addEventListener('pointermove', function (e) {
                var r = c.getBoundingClientRect();
                c.style.setProperty('--mx', (e.clientX - r.left) + 'px');
                c.style.setProperty('--my', (e.clientY - r.top) + 'px');
            });
        });
        // 3D tilt on the Battled browser
        $$('[data-tilt]').forEach(function (el) {
            var rx = gsap.quickTo(el, 'rotationY', { duration: .8, ease: 'power3' }), ry = gsap.quickTo(el, 'rotationX', { duration: .8, ease: 'power3' });
            el.addEventListener('pointermove', function (e) {
                var r = el.getBoundingClientRect();
                rx(((e.clientX - r.left) / r.width - .5) * 8);
                ry(((e.clientY - r.top) / r.height - .5) * -6);
            });
            el.addEventListener('pointerleave', function () { rx(0); ry(0); });
        });
    }

    window.addEventListener('load', function () { ST.refresh(); });

    /* ========================================================== helpers */

    /* Scroll companion: the brand mark glides down a rail on the right,
       trailing the scroll slightly, and names the section in view. */
    var railState;
    function updateRail(y, max) {
        if (!railState) {
            var rail = $('#rail'); if (!rail) { railState = { off: true }; return; }
            var SECTIONS = [['top', 'Intro'], ['studio', 'Studio'], ['products', 'Products'], ['replate', 'REPLATE'], ['umpteen', 'Umpteen'], ['battled', 'Battled'], ['services', 'Services'], ['clients', 'Clients'], ['process', 'Process'], ['faq', 'FAQ'], ['contact', 'Contact']];
            railState = {
                rail: rail, fill: $('#railFill'), label: $('#railLabel'), cur: 'Intro',
                secs: SECTIONS.map(function (s) { return [document.getElementById(s[0]), s[1]]; }).filter(function (s) { return s[0]; }),
                moveY: gsap.quickTo('#railMark', 'y', { duration: reduce ? 0 : 1.1, ease: 'power3.out' }),
                fillTo: gsap.quickTo('#railFill', 'scaleY', { duration: reduce ? 0 : 1.1, ease: 'power3.out' })
            };
        }
        var st = railState; if (st.off) return;
        var p = max > 0 ? Math.min(1, y / max) : 0;
        st.rail.classList.toggle('is-on', y > window.innerHeight * .5);
        st.moveY(p * st.rail.clientHeight);
        st.fillTo(p);
        var mid = window.innerHeight * .45, name = st.secs[0][1];
        for (var i = 0; i < st.secs.length; i++) if (st.secs[i][0].getBoundingClientRect().top <= mid) name = st.secs[i][1];
        if (name !== st.cur) {
            st.cur = name; var l = st.label;
            l.classList.add('is-swap');
            setTimeout(function () { l.textContent = st.cur; l.classList.remove('is-swap'); }, 220);
        }
    }

    function initCursor() {
        var c = $('#cursor'), lbl = $('#cursorLabel');
        var xTo = gsap.quickTo(c, 'x', { duration: .35, ease: 'power3' }), yTo = gsap.quickTo(c, 'y', { duration: .35, ease: 'power3' });
        window.addEventListener('pointermove', function (e) { xTo(e.clientX); yTo(e.clientY); }, { passive: true });
        document.addEventListener('pointerleave', function () { c.classList.add('is-hidden'); });
        document.addEventListener('pointerenter', function () { c.classList.remove('is-hidden'); });
        document.addEventListener('pointerover', function (e) {
            var t = e.target.closest('[data-cursor], a, button, input, textarea, .um-card');
            c.classList.remove('is-hover', 'is-label');
            if (!t) return;
            if (t.matches('input, textarea')) { c.classList.add('is-hidden'); return; }
            c.classList.remove('is-hidden');
            var l = t.getAttribute('data-cursor');
            if (l) { lbl.textContent = l; c.classList.add('is-label'); } else c.classList.add('is-hover');
        });
    }

    function initMagnet() {
        $$('[data-magnet]').forEach(function (el) {
            var xTo = gsap.quickTo(el, 'x', { duration: .6, ease: 'elastic.out(1,.4)' }), yTo = gsap.quickTo(el, 'y', { duration: .6, ease: 'elastic.out(1,.4)' });
            el.addEventListener('pointermove', function (e) {
                var r = el.getBoundingClientRect();
                xTo((e.clientX - r.left - r.width / 2) * .3);
                yTo((e.clientY - r.top - r.height / 2) * .35);
            });
            el.addEventListener('pointerleave', function () { xTo(0); yTo(0); });
        });
    }

    function closeDrawer() {
        var d = $('#drawer'), b = $('#burger'); if (!d) return;
        d.classList.remove('is-open'); d.setAttribute('inert', ''); b.setAttribute('aria-expanded', 'false');
        if (lenis) lenis.start();
    }
    function initDrawer() {
        var b = $('#burger'), d = $('#drawer'); if (!b || !d) return;
        b.addEventListener('click', function () {
            var open = !d.classList.contains('is-open');
            d.classList.toggle('is-open', open);
            b.setAttribute('aria-expanded', String(open));
            if (open) { d.removeAttribute('inert'); if (typeof lenis !== 'undefined' && lenis) lenis.stop(); }
            else { d.setAttribute('inert', ''); if (typeof lenis !== 'undefined' && lenis) lenis.start(); }
        });
        // no-GSAP fallback: links still close the drawer
        $$('#drawer a').forEach(function (a) { a.addEventListener('click', function () { d.classList.remove('is-open'); d.setAttribute('inert', ''); b.setAttribute('aria-expanded', 'false'); }); });
        document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.classList.contains('is-open')) b.click(); });
    }

    function initForm() {
        var form = $('#contactForm'); if (!form) return;
        var typeIn = $('#cType');
        $$('.choice-btn').forEach(function (btn) {
            btn.addEventListener('click', function () {
                $$('.choice-btn').forEach(function (x) { x.classList.remove('is-on'); x.setAttribute('aria-pressed', 'false'); });
                btn.classList.add('is-on'); btn.setAttribute('aria-pressed', 'true');
                typeIn.value = btn.getAttribute('data-type');
            });
        });
        var btn = $('#submitBtn'), label = $('#submitLabel');
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            var name = $('#cName'), email = $('#cEmail'), msg = $('#cMessage');
            var company = $('#cCompany').value.trim(), type = typeIn.value || '';
            var bad = null;
            if (!name.value.trim()) bad = name;
            else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) bad = email;
            else if (!msg.value.trim()) bad = msg;
            if (bad) {
                bad.focus();
                bad.style.borderColor = 'rgba(244,63,94,.8)';
                if (window.gsap && !reduce) window.gsap.fromTo(bad, { x: -8 }, { x: 0, duration: .6, ease: 'elastic.out(1,.3)' });
                setTimeout(function () { bad.style.borderColor = ''; }, 1800);
                return;
            }
            var subject = encodeURIComponent('Project enquiry from ' + name.value.trim());
            var body = encodeURIComponent(
                'Name: ' + name.value.trim() + '\n' +
                'Email: ' + email.value.trim() + '\n' +
                (company ? 'Company: ' + company + '\n' : '') +
                (type ? 'Type: ' + type + '\n' : '') +
                '\nProject:\n' + msg.value.trim()
            );
            window.location.href = 'mailto:hello@compution.co.uk?subject=' + subject + '&body=' + body;
            label.textContent = 'Opening your email app…';
            btn.style.pointerEvents = 'none';
            setTimeout(function () { label.textContent = 'Send message'; btn.style.pointerEvents = ''; }, 4000);
        });
    }

    /* Liquid-aurora hero: domain-warped fbm in the brand colours, drifting
       toward the pointer. Rendered at reduced resolution and paused off-screen. */
    function initShader() {
        var cv = $('#heroGl'); if (!cv || reduce) return;
        var gl = cv.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' });
        if (!gl) return;
        var vs = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
        var fs = [
            'precision mediump float;uniform vec2 R;uniform float T;uniform vec2 M;',
            'float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}',
            'float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}',
            'float fbm(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<4;i++){v+=a*n(p);p=m*p;a*=.5;}return v;}',
            'void main(){vec2 uv=gl_FragCoord.xy/R.xy;vec2 p=(gl_FragCoord.xy-.5*R.xy)/R.y;',
            'float t=T*.022;vec2 m=(M-.5)*vec2(R.x/R.y,1.);',
            'p+= (m-p)*.035*exp(-length(p-m)*1.5);',
            'vec2 q=vec2(fbm(p*1.4+t),fbm(p*1.4+vec2(5.2,1.3)-t));',
            'vec2 r=vec2(fbm(p*1.3+2.2*q+vec2(1.7,9.2)+t*1.2),fbm(p*1.3+2.2*q+vec2(8.3,2.8)-t));',
            'float f=fbm(p*1.1+2.4*r);',
            'vec3 bg=vec3(.027,.031,.047);',
            'vec3 c=mix(bg,vec3(.20,.83,.60),smoothstep(.35,.95,f)*.5);',
            'c=mix(c,vec3(.23,.51,.96),smoothstep(.2,.9,length(q))*.45);',
            'c=mix(c,vec3(.55,.36,.96),smoothstep(.45,1.,r.x)*.45);',
            'c*=.22+.7*f*f;',
            'float v=smoothstep(1.25,.25,length((uv-vec2(.62,.55))*vec2(1.2,1.)));c*=mix(.35,1.,v);',
            'c+= (h(gl_FragCoord.xy+T)-.5)*.025;',
            'gl_FragColor=vec4(c,1.);}'
        ].join('\n');
        function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null; }
        var v = sh(gl.VERTEX_SHADER, vs), f = sh(gl.FRAGMENT_SHADER, fs); if (!v || !f) return;
        var pr = gl.createProgram(); gl.attachShader(pr, v); gl.attachShader(pr, f); gl.linkProgram(pr);
        if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return;
        gl.useProgram(pr);
        var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
        var loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
        var uR = gl.getUniformLocation(pr, 'R'), uT = gl.getUniformLocation(pr, 'T'), uM = gl.getUniformLocation(pr, 'M');
        var scale = Math.min(window.devicePixelRatio || 1, 2) * (window.innerWidth < 700 ? .35 : .5);
        function size() { cv.width = Math.max(2, cv.clientWidth * scale | 0); cv.height = Math.max(2, cv.clientHeight * scale | 0); gl.viewport(0, 0, cv.width, cv.height); }
        size(); window.addEventListener('resize', size);
        var mx = .6, my = .5, tx = .6, ty = .5, visible = true, t0 = performance.now();
        window.addEventListener('pointermove', function (e) { tx = e.clientX / window.innerWidth; ty = 1 - e.clientY / window.innerHeight; }, { passive: true });
        new IntersectionObserver(function (es) { visible = es[0].isIntersecting; }).observe(cv);
        (function loop() {
            requestAnimationFrame(loop);
            if (!visible || document.hidden) return;
            mx += (tx - mx) * .02; my += (ty - my) * .02;
            gl.uniform2f(uR, cv.width, cv.height);
            gl.uniform1f(uT, (performance.now() - t0) / 1000);
            gl.uniform2f(uM, mx, my);
            gl.drawArrays(gl.TRIANGLES, 0, 3);
        })();
    }
})();
