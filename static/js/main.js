document.addEventListener('DOMContentLoaded', () => {
    initHeader();
    initBurger();
    initCountdown();
    initScrollAnimations();
    initStats();
    loadCommittees();
    initFAQ();
    initScrollTop();
    initRegistrationForm();
});

// ==================== HEADER ====================
function initHeader() {
    const header = document.getElementById('header');
    window.addEventListener('scroll', () => {
        header.classList.toggle('scrolled', window.scrollY > 50);
    });
}

// ==================== BURGER MENU ====================
function initBurger() {
    const burger = document.getElementById('burger');
    const nav = document.getElementById('nav');

    burger.addEventListener('click', () => {
        burger.classList.toggle('active');
        nav.classList.toggle('active');
    });

    nav.querySelectorAll('a').forEach(link => {
        link.addEventListener('click', () => {
            burger.classList.remove('active');
            nav.classList.remove('active');
        });
    });
}

// ==================== COUNTDOWN ====================
function initCountdown() {
    const targetDate = new Date('2026-11-20T09:00:00+03:00');

    function update() {
        const now = new Date();
        const diff = targetDate - now;

        if (diff <= 0) {
            document.getElementById('days').textContent = '00';
            document.getElementById('hours').textContent = '00';
            document.getElementById('minutes').textContent = '00';
            document.getElementById('seconds').textContent = '00';
            return;
        }

        const days = Math.floor(diff / (1000 * 60 * 60 * 24));
        const hours = Math.floor((diff / (1000 * 60 * 60)) % 24);
        const minutes = Math.floor((diff / (1000 * 60)) % 60);
        const seconds = Math.floor((diff / 1000) % 60);

        document.getElementById('days').textContent = String(days).padStart(2, '0');
        document.getElementById('hours').textContent = String(hours).padStart(2, '0');
        document.getElementById('minutes').textContent = String(minutes).padStart(2, '0');
        document.getElementById('seconds').textContent = String(seconds).padStart(2, '0');
    }

    update();
    setInterval(update, 1000);
}

// ==================== SCROLL ANIMATIONS ====================
function initScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

    document.querySelectorAll('.animate-on-scroll').forEach(el => observer.observe(el));
}

// ==================== STATS COUNTER ====================
function initStats() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const el = entry.target;
                const target = parseInt(el.getAttribute('data-target'));
                animateCounter(el, target);
                observer.unobserve(el);
            }
        });
    }, { threshold: 0.5 });

    document.querySelectorAll('.stat-number').forEach(el => observer.observe(el));
}

function animateCounter(el, target) {
    const duration = 2000;
    const start = performance.now();

    function step(timestamp) {
        const progress = Math.min((timestamp - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target) + (target >= 100 ? '+' : '');
        if (progress < 1) requestAnimationFrame(step);
    }

    requestAnimationFrame(step);
}

// ==================== COMMITTEES ====================
const committeeIcons = {
    shield: `<svg viewBox="0 0 24 24" fill="none" stroke="#4D9FFF" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
    globe: `<svg viewBox="0 0 24 24" fill="none" stroke="#4D9FFF" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`,
    chart: `<svg viewBox="0 0 24 24" fill="none" stroke="#4D9FFF" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>`,
    users: `<svg viewBox="0 0 24 24" fill="none" stroke="#4D9FFF" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`
};

function loadCommittees() {
    fetch('/api/committees')
        .then(r => r.json())
        .then(committees => {
            const grid = document.getElementById('committees-grid');
            const select = document.getElementById('committee_id');

            grid.innerHTML = '';
            committees.forEach(c => {
                const card = document.createElement('div');
                card.className = 'committee-card animate-on-scroll visible';
                card.innerHTML = `
                    <div class="committee-icon">${committeeIcons[c.icon] || committeeIcons.globe}</div>
                    <h3>${c.name}</h3>
                    <p class="committee-delegates">${c.max_delegates} делегатов</p>
                    <span class="committee-status ${c.registration_open ? 'open' : 'closed'}">
                        ${c.registration_open ? 'Набор открыт' : 'Набор закрыт'}
                    </span>
                `;
                card.addEventListener('click', () => showCommitteeModal(c));
                grid.appendChild(card);

                if (c.registration_open) {
                    const option = document.createElement('option');
                    option.value = c.id;
                    option.textContent = c.name;
                    select.appendChild(option);
                }
            });
        })
        .catch(err => console.error('Failed to load committees:', err));
}

function showCommitteeModal(committee) {
    const modal = document.getElementById('committee-modal');
    document.getElementById('modal-title').textContent = committee.name;
    document.getElementById('modal-description').textContent = committee.description || '';
    document.getElementById('modal-info').innerHTML = `
        <p>Язык: ${committee.language}</p>
        <p>Максимум делегатов: ${committee.max_delegates}</p>
        <p>Статус: ${committee.registration_open ? '🟢 Набор открыт' : '🔴 Набор закрыт'}</p>
    `;

    const btn = document.getElementById('modal-register-btn');
    if (committee.registration_open) {
        btn.style.display = 'inline-block';
        btn.addEventListener('click', () => {
            document.getElementById('committee_id').value = committee.id;
        }, { once: true });
    } else {
        btn.style.display = 'none';
    }

    modal.classList.add('active');
}

document.getElementById('modal-close').addEventListener('click', () => {
    document.getElementById('committee-modal').classList.remove('active');
});

document.getElementById('committee-modal').addEventListener('click', (e) => {
    if (e.target === e.currentTarget) {
        e.currentTarget.classList.remove('active');
    }
});

// ==================== FAQ ====================
function initFAQ() {
    document.querySelectorAll('.faq-question').forEach(btn => {
        btn.addEventListener('click', () => {
            const item = btn.parentElement;
            const answer = item.querySelector('.faq-answer');
            const isActive = item.classList.contains('active');

            document.querySelectorAll('.faq-item').forEach(i => {
                i.classList.remove('active');
                i.querySelector('.faq-answer').style.maxHeight = null;
            });

            if (!isActive) {
                item.classList.add('active');
                answer.style.maxHeight = answer.scrollHeight + 'px';
            }
        });
    });
}

// ==================== SCROLL TO TOP ====================
function initScrollTop() {
    const btn = document.getElementById('scroll-top');
    window.addEventListener('scroll', () => {
        btn.classList.toggle('visible', window.scrollY > 400);
    });
    btn.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

// ==================== REGISTRATION FORM ====================
function initRegistrationForm() {
    const form = document.getElementById('registration-form');
    const message = document.getElementById('form-message');
    const submitBtn = document.getElementById('submit-btn');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        submitBtn.disabled = true;
        submitBtn.textContent = 'Отправка...';
        message.className = 'form-message';
        message.textContent = '';

        const formData = new FormData(form);

        try {
            const response = await fetch('/api/register', {
                method: 'POST',
                body: formData,
            });

            const data = await response.json();

            if (response.ok) {
                message.className = 'form-message success';
                message.textContent = data.message || 'Заявка успешно отправлена!';
                form.reset();
            } else {
                message.className = 'form-message error';
                message.textContent = data.detail || 'Произошла ошибка. Попробуйте позже.';
            }
        } catch (err) {
            message.className = 'form-message error';
            message.textContent = 'Ошибка сети. Проверьте подключение.';
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Отправить заявку';
        }
    });
}
