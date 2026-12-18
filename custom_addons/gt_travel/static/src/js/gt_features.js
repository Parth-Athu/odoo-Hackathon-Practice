(function () {
    "use strict";

    function postReorder(tripId, stopIds, statusEl) {
        if (statusEl) {
            statusEl.textContent = "Saving order...";
        }
        fetch("/api/trips/" + tripId + "/stops/reorder", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                jsonrpc: "2.0",
                method: "call",
                params: { stop_ids: stopIds },
                id: Date.now(),
            }),
        })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                var res = data && data.result;
                if (res && res.ok) {
                    if (statusEl) {
                        statusEl.textContent = "Order saved";
                        setTimeout(function () { statusEl.textContent = ""; }, 1800);
                    }
                } else if (statusEl) {
                    statusEl.textContent = (res && res.error) || "Could not save order";
                }
            })
            .catch(function () {
                if (statusEl) {
                    statusEl.textContent = "Offline - order not saved";
                }
            });
    }

    function initStopReorder() {
        var list = document.getElementById("gt-stop-list");
        if (!list) return;
        var tripId = list.dataset.tripId;
        var statusEl = document.getElementById("gt-reorder-status");
        var dragged = null;

        function getOrder() {
            return Array.prototype.map.call(
                list.querySelectorAll("[data-stop-id]"),
                function (el) { return parseInt(el.dataset.stopId, 10); }
            );
        }

        list.addEventListener("dragstart", function (e) {
            var card = e.target.closest("[data-stop-id]");
            if (!card) return;
            dragged = card;
            card.classList.add("opacity-50");
        });

        list.addEventListener("dragend", function () {
            if (dragged) {
                dragged.classList.remove("opacity-50");
                dragged = null;
            }
        });

        list.addEventListener("dragover", function (e) {
            if (!dragged) return;
            e.preventDefault();
            var target = e.target.closest("[data-stop-id]");
            if (!target || target === dragged) return;
            var rect = target.getBoundingClientRect();
            var after = (e.clientY - rect.top) > rect.height / 2;
            list.insertBefore(dragged, after ? target.nextSibling : target);
        });

        list.addEventListener("drop", function (e) {
            if (!dragged) return;
            e.preventDefault();
            postReorder(tripId, getOrder(), statusEl);
        });

        list.addEventListener("click", function (e) {
            var btn = e.target.closest(".gt-move-btn");
            if (!btn) return;
            var card = btn.closest("[data-stop-id]");
            if (!card) return;
            if (btn.dataset.dir === "up" && card.previousElementSibling) {
                list.insertBefore(card, card.previousElementSibling);
                postReorder(tripId, getOrder(), statusEl);
            } else if (btn.dataset.dir === "down" && card.nextElementSibling) {
                list.insertBefore(card.nextElementSibling, card);
                postReorder(tripId, getOrder(), statusEl);
            }
        });
    }

    function initCopyButtons() {
        document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var target = document.getElementById(btn.dataset.copyTarget);
                if (!target) return;
                var val = target.value || target.textContent || "";
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(val).then(function () {
                        var orig = btn.textContent;
                        btn.textContent = "Copied!";
                        setTimeout(function () { btn.textContent = orig; }, 1600);
                    });
                } else {
                    target.select && target.select();
                    document.execCommand("copy");
                }
            });
        });
    }

    function initBudgetCharts() {
        var dataEl = document.getElementById("gt-budget-chart-data");
        if (!dataEl || !dataEl.dataset.chartJson) return;
        if (typeof window.Chart === "undefined") {
            return;
        }
        var payload;
        try {
            payload = JSON.parse(dataEl.dataset.chartJson);
        } catch (err) {
            return;
        }

        var catCanvas = document.getElementById("gt-cat-chart");
        if (catCanvas && payload.categories) {
            var catSum = payload.categories.values.reduce(function (a, b) { return a + b; }, 0);
            if (catSum > 0) {
                new window.Chart(catCanvas.getContext("2d"), {
                    type: "doughnut",
                    data: {
                        labels: payload.categories.labels,
                        datasets: [{
                            data: payload.categories.values,
                            backgroundColor: ["#0F2A3D", "#0D9488", "#D97706", "#0284C7", "#64748B"],
                        }],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { position: "bottom" } },
                    },
                });
            }
        }

        var dayCanvas = document.getElementById("gt-daily-chart");
        if (dayCanvas && payload.daily && payload.daily.labels.length > 0) {
            var barColors = payload.daily.values.map(function (v) {
                return (payload.daily.limit && v > payload.daily.limit) ? "#DC2626" : "#0D9488";
            });
            new window.Chart(dayCanvas.getContext("2d"), {
                type: "bar",
                data: {
                    labels: payload.daily.labels,
                    datasets: [{
                        label: "Spend (" + payload.currency + ")",
                        data: payload.daily.values,
                        backgroundColor: barColors,
                        borderRadius: 6,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true } },
                },
            });
        }
    }

    function boot() {
        initStopReorder();
        initCopyButtons();
        initBudgetCharts();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();