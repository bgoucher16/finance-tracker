document.addEventListener("DOMContentLoaded", function () {

    // Auto-hide flash messages
    const flashes = document.querySelectorAll(".flash");

    flashes.forEach((flash) => {
        setTimeout(() => {
            flash.style.transition = "opacity 0.5s";
            flash.style.opacity = "0";

            setTimeout(() => {
                flash.remove();
            }, 500);

        }, 3000);
    });

    // Delete confirmation
    const deleteForms = document.querySelectorAll(".delete-expense-form");

    deleteForms.forEach((form) => {
        form.addEventListener("submit", function (event) {

            const confirmed = confirm("Are you sure you want to delete this expense?");

            if (!confirmed) {
                event.preventDefault();
            }

        });
    });

    // Budget overage animation
    const progressBar = document.querySelector(".progress-fill.progress-over");

    if (progressBar) {
        progressBar.style.animation = "pulseRed 1s infinite alternate";
    }

});