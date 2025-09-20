document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("loginForm");
    if (!form) return;
    const errorDiv = document.getElementById("error");
    const btn = form.querySelector("button");
    let waitTimeout = null;

    form.addEventListener("submit", function (e) {
        e.preventDefault();
        errorDiv.textContent = "";
        btn.disabled = true;

        const fd = new FormData(form);
        fetch("/login", {
            method: "POST",
            body: fd
        }).then(resp => {
            btn.disabled = false;
            if (resp.status === 429) {
                resp.json().then(data => {
                    errorDiv.textContent = data.msg;
                    btn.disabled = true;
                    // Espera los segundos indicados antes de habilitar el botón
                    if (waitTimeout) clearTimeout(waitTimeout);
                    waitTimeout = setTimeout(() => {
                        btn.disabled = false;
                        errorDiv.textContent = "";
                    }, (data.retry_after || 10) * 1000);
                });
            } else {
                resp.json().then(data => {
                    if (data.ok) {
                        location.reload();
                    } else {
                        errorDiv.textContent = data.msg;
                    }
                });
            }
        }).catch(() => {
            btn.disabled = false;
            errorDiv.textContent = "Error de red.";
        });
    });
});