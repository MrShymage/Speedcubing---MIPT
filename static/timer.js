(() => {
    const display = document.getElementById("timer");
    const toggle = document.getElementById("timer-toggle");
    const timeInput = document.getElementById("solve-time");
    const save = document.getElementById("save-solve");
    let startedAt = 0;
    let interval = null;
    let elapsed = 0;

    function startOrStop() {
        if (interval !== null) {
            elapsed = (performance.now() - startedAt) / 1000;
            clearInterval(interval);
            interval = null;
            display.value = elapsed.toFixed(2);
            timeInput.value = elapsed.toFixed(2);
            toggle.textContent = "Старт";
            save.disabled = false;
            return;
        }
        save.disabled = true;
        timeInput.value = "";
        startedAt = performance.now();
        toggle.textContent = "Стоп";
        interval = setInterval(() => {
            display.value = ((performance.now() - startedAt) / 1000).toFixed(2);
        }, 10);
    }

    toggle.addEventListener("click", startOrStop);
    document.addEventListener("keydown", (event) => {
        if (event.code !== "Space" || event.repeat ||
            event.target.matches("input, select, textarea") ||
            (event.target.matches("button") && event.target !== toggle)) return;
        event.preventDefault();
        startOrStop();
    });
})();
