// Mode clair / sombre + bouton « afficher le mot de passe »
(function () {
    var root = document.documentElement;
    var btn = document.getElementById('theme-toggle');
    var systemDark = window.matchMedia('(prefers-color-scheme: dark)');

    function current() { return root.getAttribute('data-theme') || (systemDark.matches ? 'dark' : 'light'); }
    function refresh() {
        if (!btn) return;
        var dark = current() === 'dark';
        btn.querySelector('span').textContent = dark ? 'Clair' : 'Sombre';
        btn.setAttribute('aria-label', dark ? 'Passer en mode clair' : 'Passer en mode sombre');
    }
    if (btn) {
        btn.addEventListener('click', function () {
            var next = current() === 'dark' ? 'light' : 'dark';
            root.setAttribute('data-theme', next);
            try { localStorage.setItem('theme', next); } catch (e) {}
            refresh();
        });
        systemDark.addEventListener('change', refresh);
        refresh();
    }

    document.querySelectorAll('.pw-toggle').forEach(function (b) {
        b.addEventListener('click', function () {
            var input = document.getElementById(b.dataset.target);
            if (!input) return;
            var show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            b.classList.toggle('on', show);
            b.setAttribute('aria-label', show ? 'Masquer le mot de passe' : 'Afficher le mot de passe');
        });
    });
})();
