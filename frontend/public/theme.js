// Apply the theme before first paint. Light unless the person chose dark or "match system".
// Kept in its own file so the site can forbid inline scripts.
(function () {
    var t = 'light';
    try { t = localStorage.getItem('theme') || 'light'; } catch (e) {}
    if (t !== 'system') document.documentElement.dataset.theme = t;
})();
