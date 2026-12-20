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
                    if (target.select) target.select();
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
                            backgroundColor: ["#7C361E", "#B4693C", "#4B6A58", "#3F5B6B", "#9A8F84"],
                            borderColor: "#FFFFFF",
                            borderWidth: 2,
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
                return (payload.daily.limit && v > payload.daily.limit) ? "#B42318" : "#7C361E";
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

    function initDiscoverToolbar() {
        var searchInput = document.getElementById("gt-discover-search");
        var seasonSelect = document.getElementById("gt-filter-season");
        var sortSelect = document.getElementById("gt-sort-select");
        var groupSelect = document.getElementById("gt-group-select");
        var regionGrid = document.getElementById("gt-regions-grid");
        var tripGrid = document.getElementById("gt-trips-grid");
        var regionCount = document.getElementById("gt-regions-count");
        var tripCount = document.getElementById("gt-trips-count");

        if (!searchInput || !regionGrid) return;

        var regionCards = Array.prototype.slice.call(regionGrid.querySelectorAll("[data-gt-card]"));
        var tripCards = tripGrid ? Array.prototype.slice.call(tripGrid.querySelectorAll("[data-gt-card]")) : [];

        function sortCards(cards, mode) {
            return cards.slice().sort(function (a, b) {
                if (mode === "name") {
                    return (a.dataset.title || "").localeCompare(b.dataset.title || "");
                }
                if (mode === "stops") {
                    return parseInt(b.dataset.stops || "0", 10) - parseInt(a.dataset.stops || "0", 10);
                }
                return parseInt(a.dataset.order || "0", 10) - parseInt(b.dataset.order || "0", 10);
            });
        }

        function applyFilters() {
            var q = (searchInput.value || "").trim().toLowerCase();
            var season = seasonSelect ? seasonSelect.value : "all";
            var sortMode = sortSelect ? sortSelect.value : "recent";
            var groupMode = groupSelect ? groupSelect.value : "none";

            var visibleRegions = regionCards.filter(function (card) {
                var hay = (card.dataset.search || "").toLowerCase();
                var cardSeason = (card.dataset.season || "all").toLowerCase();
                var matchQ = !q || hay.indexOf(q) !== -1;
                var matchS = season === "all" || cardSeason === season || cardSeason === "all";
                card.style.display = (matchQ && matchS) ? "" : "none";
                return matchQ && matchS;
            });

            var sortedRegions = sortCards(visibleRegions, sortMode);
            sortedRegions.forEach(function (card) {
                regionGrid.appendChild(card);
            });
            if (regionCount) {
                regionCount.textContent = sortedRegions.length + (sortedRegions.length === 1 ? " curated region" : " curated regions");
            }

            if (groupMode !== "none" && groupMode !== "region") {
                var grouped = {};
                sortedRegions.forEach(function (card) {
                    var key = (groupMode === "season" ? card.dataset.season : card.dataset.continent) || "Other";
                    if (!grouped[key]) grouped[key] = [];
                    grouped[key].push(card);
                });
                var oldHeaders = regionGrid.parentNode.querySelectorAll(".gt-dynamic-group-wrap");
                oldHeaders.forEach(function (n) { n.remove(); });
                regionGrid.style.display = "none";
                Object.keys(grouped).sort().forEach(function (gKey) {
                    var wrap = document.createElement("div");
                    wrap.className = "gt-dynamic-group-wrap mb-3";
                    var lbl = document.createElement("div");
                    lbl.className = "gt-group-label text-capitalize";
                    lbl.textContent = gKey;
                    var grid = document.createElement("div");
                    grid.className = "gt-regions-grid";
                    grouped[gKey].forEach(function (c) {
                        var clone = c.cloneNode(true);
                        clone.style.display = "";
                        grid.appendChild(clone);
                    });
                    wrap.appendChild(lbl);
                    wrap.appendChild(grid);
                    regionGrid.parentNode.insertBefore(wrap, regionGrid.nextSibling);
                });
            } else {
                var existing = regionGrid.parentNode.querySelectorAll(".gt-dynamic-group-wrap");
                existing.forEach(function (n) { n.remove(); });
                regionGrid.style.display = "";
            }

            if (tripGrid) {
                var visibleTrips = tripCards.filter(function (card) {
                    var hay = (card.dataset.search || "").toLowerCase();
                    var cardSeason = (card.dataset.season || "all").toLowerCase();
                    var matchQ = !q || hay.indexOf(q) !== -1;
                    var matchS = season === "all" || cardSeason === season || cardSeason === "all";
                    card.style.display = (matchQ && matchS) ? "" : "none";
                    return matchQ && matchS;
                });
                var sortedTrips = sortCards(visibleTrips, sortMode);
                sortedTrips.forEach(function (card) {
                    tripGrid.appendChild(card);
                });
                if (tripCount) {
                    var noun = tripGrid.dataset.tripNoun || "journey";
                    tripCount.textContent = sortedTrips.length + " " + noun + (sortedTrips.length === 1 ? "" : "s");
                }
            }
        }

        searchInput.addEventListener("input", applyFilters);
        if (seasonSelect) seasonSelect.addEventListener("change", applyFilters);
        if (sortSelect) sortSelect.addEventListener("change", applyFilters);
        if (groupSelect) groupSelect.addEventListener("change", applyFilters);
    }

    function initPlanSuggestions() {
        var grid = document.getElementById("gt-suggestions-grid");
        var placeInput = document.getElementById("gt_place");
        var nameInput = document.getElementById("gt_name");
        var descInput = document.getElementById("gt_desc");
        var startInput = document.getElementById("gt_start");
        var endInput = document.getElementById("gt_end");
        var budgetInput = document.getElementById("gt_budget");
        var slugInput = document.getElementById("gt_template_slug");
        var selectedCount = document.getElementById("gt-selected-count");
        var hiddenPicks = document.getElementById("gt_selected_suggestions");
        var previewBox = document.getElementById("gt-auto-preview");
        var previewTitle = document.getElementById("gt-preview-title");
        var previewSubtitle = document.getElementById("gt-preview-subtitle");
        var previewSteps = document.getElementById("gt-preview-steps");

        var templates = {};
        if (previewBox && previewBox.dataset.templatesJson) {
            try {
                templates = JSON.parse(previewBox.dataset.templatesJson);
            } catch (err) {
                templates = {};
            }
        }

        function addDays(isoDate, delta) {
            if (!isoDate) return "";
            var dt = new Date(isoDate + "T00:00:00");
            if (isNaN(dt.getTime())) return "";
            dt.setDate(dt.getDate() + delta);
            return dt.toISOString().slice(0, 10);
        }

        function renderPreview(slug, updateInputs) {
            var tpl = templates[slug];
            if (!tpl || !previewBox) {
                if (previewBox) previewBox.classList.add("d-none");
                return;
            }
            if (slugInput) slugInput.value = slug;
            document.querySelectorAll("[data-gt-place-chip]").forEach(function (c) {
                c.classList.toggle("active", c.dataset.gtSlug === slug);
            });
            if (updateInputs) {
                if (placeInput) placeInput.value = tpl.title;
                if (nameInput) nameInput.value = tpl.title + " Itinerary";
                if (budgetInput) budgetInput.value = tpl.est_budget;
                if (startInput && startInput.value && endInput) {
                    endInput.value = addDays(startInput.value, Math.max(0, (tpl.default_days || 6) - 1));
                }
            }
            if (previewTitle) previewTitle.textContent = tpl.title + " (" + tpl.country + ")";
            if (previewSubtitle) {
                previewSubtitle.textContent = "Auto-builds " + tpl.sections.length + " itinerary sections, dates, budgets & activities on create.";
            }
            if (previewSteps) {
                previewSteps.innerHTML = "";
                tpl.sections.forEach(function (sec) {
                    var card = document.createElement("div");
                    card.className = "gt-preview-step";
                    card.innerHTML =
                        '<div class="gt-preview-step-num">Section ' + sec.num + ' · ' + sec.city + '</div>' +
                        '<div class="gt-preview-step-title"></div>' +
                        '<div class="gt-preview-step-meta"></div>';
                    card.querySelector(".gt-preview-step-title").textContent = sec.title;
                    card.querySelector(".gt-preview-step-meta").textContent =
                        sec.activities.join(" · ") + " · Est. " + sec.budget.toLocaleString();
                    previewSteps.appendChild(card);
                });
            }
            previewBox.classList.remove("d-none");
        }

        document.querySelectorAll("[data-gt-place-chip]").forEach(function (chip) {
            chip.addEventListener("click", function () {
                var slug = chip.dataset.gtSlug;
                if (slug && templates[slug]) {
                    renderPreview(slug, true);
                } else {
                    document.querySelectorAll("[data-gt-place-chip]").forEach(function (c) {
                        c.classList.remove("active");
                    });
                    chip.classList.add("active");
                    if (placeInput) placeInput.value = chip.dataset.gtPlaceChip;
                }
            });
        });

        // Initial preview if preselected via ?slug= or ?place=
        if (slugInput && slugInput.value && templates[slugInput.value]) {
            renderPreview(slugInput.value, false);
        }

        // Scope filter tabs for Screen 4 suggestions (All / India / World)
        document.querySelectorAll("[data-gt-scope-btn]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var scope = btn.dataset.gtScopeBtn;
                document.querySelectorAll("[data-gt-scope-btn]").forEach(function (b) {
                    b.classList.toggle("active", b === btn);
                });
                if (!grid) return;
                grid.querySelectorAll("[data-gt-suggestion]").forEach(function (card) {
                    var cardScope = card.dataset.gtScope || "world";
                    card.style.display = (scope === "all" || cardScope === scope) ? "" : "none";
                });
            });
        });

        if (!grid) return;
        var selected = [];

        function syncSelectionUI() {
            if (selectedCount) {
                selectedCount.textContent = selected.length + " selected";
            }
            if (hiddenPicks) {
                hiddenPicks.value = selected.join("; ");
            }
        }

        grid.addEventListener("click", function (e) {
            var card = e.target.closest("[data-gt-suggestion]");
            if (!card) return;
            var title = card.dataset.gtSuggestion;
            var place = card.dataset.gtPlace || "";
            var slug = card.dataset.gtSlug || "";
            var idx = selected.indexOf(title);
            if (idx === -1) {
                selected.push(title);
                card.classList.add("is-selected");
                if (slug && templates[slug]) {
                    renderPreview(slug, true);
                } else {
                    if (placeInput && !placeInput.value.trim() && place) placeInput.value = place;
                    if (nameInput && !nameInput.value.trim() && place) nameInput.value = place + " Journey";
                }
                if (descInput && descInput.value.indexOf(title) === -1) {
                    descInput.value = (descInput.value.trim() ? descInput.value.trim() + " · " : "Planned highlights: ") + title;
                }
            } else {
                selected.splice(idx, 1);
                card.classList.remove("is-selected");
            }
            syncSelectionUI();
        });
    }

    function initTripListingToolbar() {
        var searchInput = document.getElementById("gt-listing-search");
        var filterSelect = document.getElementById("gt-listing-filter");
        var sortSelect = document.getElementById("gt-listing-sort");
        var groupSelect = document.getElementById("gt-listing-group");
        var sections = Array.prototype.slice.call(document.querySelectorAll("[data-gt-trip-section]"));
        if (!searchInput || !sections.length) return;

        function applyListing() {
            var q = (searchInput.value || "").trim().toLowerCase();
            var filter = filterSelect ? filterSelect.value : "all";
            var sortMode = sortSelect ? sortSelect.value : "recent";
            var groupMode = groupSelect ? groupSelect.value : "status";

            sections.forEach(function (sec) {
                var secKey = sec.dataset.gtTripSection;
                var listEl = sec.querySelector(".gt-trip-overview-list");
                var cards = Array.prototype.slice.call(sec.querySelectorAll("[data-gt-trip-card]"));
                var countEl = sec.querySelector(".gt-section-meta");

                var sectionMatchFilter = (filter === "all") ||
                    (filter === secKey) ||
                    (filter === "upcoming" && secKey === "upcoming") ||
                    (filter === "draft" && secKey === "upcoming");

                var visible = [];
                cards.forEach(function (card) {
                    var hay = (card.dataset.search || "").toLowerCase();
                    var state = card.dataset.state || "";
                    var matchQ = !q || hay.indexOf(q) !== -1;
                    var matchF = (filter === "all") ||
                        (filter === "upcoming" ? (state === "upcoming" || state === "draft") : state === filter);
                    var show = matchQ && matchF && (sectionMatchFilter || groupMode === "all");
                    card.style.display = show ? "" : "none";
                    if (show) visible.push(card);
                });

                visible.sort(function (a, b) {
                    if (sortMode === "name") return (a.dataset.title || "").localeCompare(b.dataset.title || "");
                    if (sortMode === "budget") return parseFloat(b.dataset.budget || "0") - parseFloat(a.dataset.budget || "0");
                    if (sortMode === "duration") return parseInt(b.dataset.days || "0", 10) - parseInt(a.dataset.days || "0", 10);
                    return parseInt(a.dataset.order || "0", 10) - parseInt(b.dataset.order || "0", 10);
                });
                if (listEl) {
                    visible.forEach(function (c) { listEl.appendChild(c); });
                }
                if (countEl) {
                    countEl.textContent = visible.length + (visible.length === 1 ? " trip" : " trips");
                }
                sec.style.display = (filter === "all" || visible.length > 0 || sectionMatchFilter) ? "" : "none";
            });
        }

        searchInput.addEventListener("input", applyListing);
        if (filterSelect) filterSelect.addEventListener("change", applyListing);
        if (sortSelect) sortSelect.addEventListener("change", applyListing);
        if (groupSelect) groupSelect.addEventListener("change", applyListing);
    }

    function initScreen9Toolbar() {
        var searchInput = document.getElementById("gt-flow-search");
        var filterSelect = document.getElementById("gt-flow-filter");
        var sortSelect = document.getElementById("gt-flow-sort");
        var groupSelect = document.getElementById("gt-flow-group");
        var dayBlocks = Array.prototype.slice.call(document.querySelectorAll("[data-gt-day-block]"));
        if (!searchInput || !dayBlocks.length) return;

        function applyFlow() {
            var q = (searchInput.value || "").trim().toLowerCase();
            var filter = filterSelect ? filterSelect.value : "all";
            var sortMode = sortSelect ? sortSelect.value : "day";
            var groupMode = groupSelect ? groupSelect.value : "day";

            dayBlocks.forEach(function (block) {
                var items = Array.prototype.slice.call(block.querySelectorAll("[data-gt-flow-item]"));
                var visibleCount = 0;
                items.forEach(function (row) {
                    var hay = (row.dataset.search || "").toLowerCase();
                    var kind = row.dataset.kind || "other";
                    var matchQ = !q || hay.indexOf(q) !== -1;
                    var matchF = (filter === "all") || (filter === kind);
                    var show = matchQ && matchF;
                    row.style.display = show ? "" : "none";
                    if (row.nextElementSibling && row.nextElementSibling.classList.contains("gt-flow-arrow-row")) {
                        row.nextElementSibling.style.display = show ? "" : "none";
                    }
                    if (show) visibleCount += 1;
                });
                var listEl = block.querySelector(".gt-flow-list");
                if (listEl && (sortMode === "cost_desc" || sortMode === "cost_asc")) {
                    var pairs = [];
                    items.forEach(function (row) {
                        var arrow = (row.nextElementSibling && row.nextElementSibling.classList.contains("gt-flow-arrow-row")) ? row.nextElementSibling : null;
                        pairs.push({ row: row, arrow: arrow, cost: parseFloat(row.dataset.cost || "0") });
                    });
                    pairs.sort(function (a, b) {
                        return sortMode === "cost_desc" ? (b.cost - a.cost) : (a.cost - b.cost);
                    });
                    pairs.forEach(function (p) {
                        listEl.appendChild(p.row);
                        if (p.arrow) listEl.appendChild(p.arrow);
                    });
                }
                block.style.display = (visibleCount > 0 || groupMode === "all") ? "" : "none";
            });
        }

        searchInput.addEventListener("input", applyFlow);
        if (filterSelect) filterSelect.addEventListener("change", applyFlow);
        if (sortSelect) sortSelect.addEventListener("change", applyFlow);
        if (groupSelect) groupSelect.addEventListener("change", applyFlow);
    }

    function initCommunityToolbar() {
        var searchInput = document.getElementById("gt-comm-search");
        var groupSelect = document.getElementById("gt-comm-group");
        var filterSelect = document.getElementById("gt-comm-filter");
        var sortSelect = document.getElementById("gt-comm-sort");
        var stack = document.getElementById("gt-community-stack");
        var countEl = document.getElementById("gt-comm-count");
        if (!searchInput || !stack) return;

        var rows = Array.prototype.slice.call(stack.querySelectorAll("[data-gt-comm-row]"));

        function applyComm() {
            var q = (searchInput.value || "").trim().toLowerCase();
            var group = groupSelect ? groupSelect.value : "none";
            var filter = filterSelect ? filterSelect.value : "all";
            var sortMode = sortSelect ? sortSelect.value : "recent";

            var visible = rows.filter(function (row) {
                var hay = (row.dataset.search || "").toLowerCase();
                var scope = row.dataset.scope || "india";
                var ptype = row.dataset.ptype || "trip";
                var matchQ = !q || hay.indexOf(q) !== -1;
                var matchF = (filter === "all") || (filter === scope) || (filter === ptype);
                row.style.display = (matchQ && matchF) ? "" : "none";
                return matchQ && matchF;
            });

            visible.sort(function (a, b) {
                if (sortMode === "helpful") {
                    return parseInt(b.dataset.helpful || "0", 10) - parseInt(a.dataset.helpful || "0", 10);
                }
                if (sortMode === "rating") {
                    return parseInt(b.dataset.rating || "0", 10) - parseInt(a.dataset.rating || "0", 10);
                }
                if (sortMode === "name") {
                    return (a.dataset.dest || "").localeCompare(b.dataset.dest || "");
                }
                return parseInt(a.dataset.order || "0", 10) - parseInt(b.dataset.order || "0", 10);
            });

            var oldGroups = stack.parentNode.querySelectorAll(".gt-comm-group-wrap");
            oldGroups.forEach(function (g) { g.remove(); });

            if (group !== "none") {
                var grouped = {};
                visible.forEach(function (row) {
                    var key = group === "scope" ? (row.dataset.scope === "india" ? "India" : "World")
                        : group === "type" ? (row.dataset.typeLabel || "Story")
                        : (row.dataset.dest || "Other");
                    if (!grouped[key]) grouped[key] = [];
                    grouped[key].push(row);
                });
                stack.style.display = "none";
                Object.keys(grouped).sort().forEach(function (gKey) {
                    var wrap = document.createElement("div");
                    wrap.className = "gt-comm-group-wrap mb-4";
                    var lbl = document.createElement("div");
                    lbl.className = "gt-group-label";
                    lbl.textContent = gKey;
                    var list = document.createElement("div");
                    list.className = "gt-community-stack";
                    grouped[gKey].forEach(function (r) {
                        var clone = r.cloneNode(true);
                        clone.style.display = "";
                        list.appendChild(clone);
                    });
                    wrap.appendChild(lbl);
                    wrap.appendChild(list);
                    stack.parentNode.insertBefore(wrap, stack.nextSibling);
                });
            } else {
                stack.style.display = "";
                visible.forEach(function (r) { stack.appendChild(r); });
            }

            if (countEl) {
                countEl.textContent = visible.length + (visible.length === 1 ? " story" : " stories");
            }
        }

        searchInput.addEventListener("input", applyComm);
        if (groupSelect) groupSelect.addEventListener("change", applyComm);
        if (filterSelect) filterSelect.addEventListener("change", applyComm);
        if (sortSelect) sortSelect.addEventListener("change", applyComm);
    }

    function initDestinationDetail() {
        var priceEl = document.getElementById("gt-book-price");
        var hubEl = document.getElementById("gt-book-hub");
        var dateLbl = document.getElementById("gt-book-date-lbl");
        var dateInput = document.getElementById("gt-book-date-input");
        var hubInput = document.getElementById("gt-book-hub-input");
        var budgetInput = document.getElementById("gt-book-budget-input");

        var symbol = priceEl ? priceEl.textContent.trim().charAt(0) : "₹";

        document.querySelectorAll("[data-gt-hub]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("[data-gt-hub]").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                var price = parseInt(btn.dataset.gtPrice || "0", 10);
                if (priceEl && price > 0) priceEl.textContent = symbol + price.toLocaleString();
                if (hubEl) hubEl.textContent = btn.dataset.gtHub;
                if (hubInput) hubInput.value = btn.dataset.gtHub;
                if (budgetInput && price > 0) budgetInput.value = price;
            });
        });

        document.querySelectorAll("[data-gt-month-btn]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var key = btn.dataset.gtMonthBtn;
                document.querySelectorAll("[data-gt-month-btn]").forEach(function (b) { b.classList.toggle("active", b === btn); });
                document.querySelectorAll("[data-gt-month-dates]").forEach(function (box) {
                    box.classList.toggle("d-none", box.dataset.gtMonthDates !== key);
                });
            });
        });

        document.querySelectorAll("[data-gt-start-iso]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("[data-gt-start-iso]").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                if (dateInput) dateInput.value = btn.dataset.gtStartIso;
                if (dateLbl) dateLbl.textContent = btn.dataset.gtStartLabel;
            });
        });
    }

    function initGlobalCalendar() {
        var searchInput = document.getElementById("gt-gcal-search");
        var filterSelect = document.getElementById("gt-gcal-filter");
        var bars = Array.prototype.slice.call(document.querySelectorAll("[data-cal-name]"));
        if (!bars.length) return;

        function applyCal() {
            var q = searchInput ? (searchInput.value || "").trim().toLowerCase() : "";
            var st = filterSelect ? filterSelect.value : "all";
            bars.forEach(function (bar) {
                var name = (bar.dataset.calName || "").toLowerCase();
                var state = bar.dataset.calState || "";
                var matchQ = !q || name.indexOf(q) !== -1;
                var matchS = (st === "all") || (st === state);
                bar.style.display = (matchQ && matchS) ? "" : "none";
            });
        }

        if (searchInput) searchInput.addEventListener("input", applyCal);
        if (filterSelect) filterSelect.addEventListener("change", applyCal);
    }

    function initAdminPanel() {
        var searchInput = document.getElementById("gt-admin-search");
        if (searchInput) {
            searchInput.addEventListener("input", function () {
                var q = (searchInput.value || "").trim().toLowerCase();
                document.querySelectorAll("[data-admin-search]").forEach(function (row) {
                    var hay = (row.dataset.adminSearch || "").toLowerCase();
                    row.style.display = (!q || hay.indexOf(q) !== -1) ? "" : "none";
                });
            });
        }

        var dataEl = document.getElementById("gt-admin-chart-data");
        if (!dataEl || !dataEl.dataset.analyticsJson || typeof window.Chart === "undefined") return;
        var payload;
        try { payload = JSON.parse(dataEl.dataset.analyticsJson); } catch (e) { return; }

        var pieEl = document.getElementById("gt-admin-pie-chart");
        if (pieEl && payload.pie) {
            new window.Chart(pieEl.getContext("2d"), {
                type: "doughnut",
                data: {
                    labels: payload.pie.labels,
                    datasets: [{
                        data: payload.pie.values,
                        backgroundColor: ["#9A8F84", "#3F5B6B", "#4B6A58", "#7C361E"],
                        borderColor: "#FFFFFF",
                        borderWidth: 2,
                    }],
                },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
            });
        }

        var lineEl = document.getElementById("gt-admin-line-chart");
        if (lineEl && payload.line) {
            new window.Chart(lineEl.getContext("2d"), {
                type: "line",
                data: {
                    labels: payload.line.labels,
                    datasets: [{
                        label: "Trips Planned",
                        data: payload.line.values,
                        borderColor: "#7C361E",
                        backgroundColor: "rgba(124, 54, 30, 0.12)",
                        fill: true,
                        tension: 0.35,
                        pointRadius: 5,
                        pointBackgroundColor: "#7C361E",
                    }],
                },
                options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
            });
        }

        var barEl = document.getElementById("gt-admin-bar-chart");
        if (barEl && payload.bar) {
            new window.Chart(barEl.getContext("2d"), {
                type: "bar",
                data: {
                    labels: payload.bar.labels,
                    datasets: [{
                        label: "Popularity / Stops",
                        data: payload.bar.values,
                        backgroundColor: ["#7C361E", "#B4693C", "#4B6A58", "#3F5B6B", "#9A8F84", "#5E4B56"],
                        borderRadius: 6,
                    }],
                },
                options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
            });
        }
    }

    function initAdventuresCatalog() {
        var grid = document.getElementById("gt-ev-grid");
        if (!grid) return;

        var searchInput = document.getElementById("gt-ev-search");
        var priceRange = document.getElementById("gt-ev-price");
        var priceLabel = document.getElementById("gt-ev-price-lbl");
        var countEl = document.getElementById("gt-ev-count");
        var emptyEl = document.getElementById("gt-ev-empty");
        var resetBtn = document.getElementById("gt-ev-reset");
        var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-gt-ev-card]"));

        function getCheckedValues(cls) {
            return Array.prototype.filter.call(
                document.querySelectorAll(cls),
                function (el) { return el.checked; }
            ).map(function (el) { return el.value; });
        }

        function applyEvents() {
            var q = searchInput ? (searchInput.value || "").trim().toLowerCase() : "";
            var maxPrice = priceRange ? parseInt(priceRange.value || "25000", 10) : 25000;
            if (priceLabel) {
                priceLabel.textContent = "₹0 – ₹" + maxPrice.toLocaleString();
            }
            var types = getCheckedValues(".gt-ev-type");
            var regions = getCheckedValues(".gt-ev-region");
            var diffs = getCheckedValues(".gt-ev-diff");
            var sortEl = document.querySelector("input[name='ev_sort']:checked");
            var sortMode = sortEl ? sortEl.value : "popular";

            var visible = cards.filter(function (card) {
                var hay = (card.dataset.search || "").toLowerCase();
                var price = parseInt(card.dataset.price || "0", 10);
                var matchQ = !q || hay.indexOf(q) !== -1;
                var matchT = !types.length || types.indexOf(card.dataset.type) !== -1;
                var matchR = !regions.length || regions.indexOf(card.dataset.region) !== -1;
                var matchD = !diffs.length || diffs.indexOf(card.dataset.diff) !== -1;
                var matchP = price <= maxPrice;
                var show = matchQ && matchT && matchR && matchD && matchP;
                card.style.display = show ? "" : "none";
                return show;
            });

            visible.sort(function (a, b) {
                if (sortMode === "price_asc") return parseInt(a.dataset.price || "0", 10) - parseInt(b.dataset.price || "0", 10);
                if (sortMode === "price_desc") return parseInt(b.dataset.price || "0", 10) - parseInt(a.dataset.price || "0", 10);
                if (sortMode === "name") return (a.dataset.title || "").localeCompare(b.dataset.title || "");
                if (sortMode === "newest") return parseInt(b.dataset.order || "0", 10) - parseInt(a.dataset.order || "0", 10);
                return parseInt(b.dataset.pop || "0", 10) - parseInt(a.dataset.pop || "0", 10);
            });
            visible.forEach(function (card) { grid.appendChild(card); });

            if (countEl) {
                countEl.textContent = visible.length + (visible.length === 1 ? " adventure" : " adventures");
            }
            if (emptyEl) {
                emptyEl.classList.toggle("d-none", visible.length > 0);
            }
        }

        if (searchInput) searchInput.addEventListener("input", applyEvents);
        if (priceRange) priceRange.addEventListener("input", applyEvents);
        document.querySelectorAll(".gt-ev-type, .gt-ev-region, .gt-ev-diff, input[name='ev_sort']").forEach(function (el) {
            el.addEventListener("change", applyEvents);
        });
        if (resetBtn) {
            resetBtn.addEventListener("click", function () {
                if (searchInput) searchInput.value = "";
                if (priceRange) priceRange.value = "25000";
                document.querySelectorAll(".gt-ev-type, .gt-ev-region, .gt-ev-diff").forEach(function (el) { el.checked = false; });
                var pop = document.querySelector("input[name='ev_sort'][value='popular']");
                if (pop) pop.checked = true;
                applyEvents();
            });
        }
        applyEvents();
    }

    function initCalendarItemReorder() {
        var lists = document.querySelectorAll(".gt-cal-item-list");
        if (!lists.length) return;
        var statusEl = document.getElementById("gt-cal-reorder-status");
        var expandAllBtn = document.getElementById("gt-cal-expand-all");
        var collapseAllBtn = document.getElementById("gt-cal-collapse-all");
        var dragged = null;

        if (expandAllBtn) {
            expandAllBtn.addEventListener("click", function () {
                document.querySelectorAll(".gt-day-collapse").forEach(function (el) { el.classList.add("show"); });
            });
        }
        if (collapseAllBtn) {
            collapseAllBtn.addEventListener("click", function () {
                document.querySelectorAll(".gt-day-collapse").forEach(function (el) { el.classList.remove("show"); });
            });
        }

        function saveListOrder(list, movedItemId, targetDate) {
            var tripId = list.dataset.tripId;
            var ids = Array.prototype.map.call(
                list.querySelectorAll("[data-item-id]"),
                function (el) { return parseInt(el.dataset.itemId, 10); }
            );
            var params = { item_ids: ids };
            if (movedItemId && targetDate) {
                params.moved_item_id = movedItemId;
                params.target_date = targetDate;
            }
            if (statusEl) statusEl.textContent = "Saving activity order...";
            fetch("/api/trips/" + tripId + "/items/reorder", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    jsonrpc: "2.0",
                    method: "call",
                    params: params,
                    id: Date.now(),
                }),
            })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    var res = data && data.result;
                    if (statusEl) {
                        statusEl.textContent = (res && res.ok) ? "Activity schedule saved" : ((res && res.error) || "Could not save");
                        if (res && res.ok) setTimeout(function () { statusEl.textContent = ""; }, 1800);
                    }
                })
                .catch(function () {
                    if (statusEl) statusEl.textContent = "Offline - order not saved";
                });
        }

        lists.forEach(function (list) {
            list.addEventListener("dragstart", function (e) {
                var card = e.target.closest("[data-item-id]");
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
                var target = e.target.closest("[data-item-id]");
                if (target && target !== dragged && target.parentNode === list) {
                    var rect = target.getBoundingClientRect();
                    var after = (e.clientY - rect.top) > rect.height / 2;
                    list.insertBefore(dragged, after ? target.nextSibling : target);
                } else if (!target && dragged.parentNode !== list) {
                    list.appendChild(dragged);
                }
            });

            list.addEventListener("drop", function (e) {
                if (!dragged) return;
                e.preventDefault();
                var movedId = parseInt(dragged.dataset.itemId, 10);
                var targetDate = list.dataset.dayDate || "";
                if (dragged.parentNode !== list) {
                    list.appendChild(dragged);
                }
                saveListOrder(list, movedId, targetDate);
            });

            list.addEventListener("click", function (e) {
                var btn = e.target.closest(".gt-item-move-btn");
                if (!btn) return;
                var card = btn.closest("[data-item-id]");
                if (!card) return;
                if (btn.dataset.dir === "up" && card.previousElementSibling && card.previousElementSibling.dataset.itemId) {
                    list.insertBefore(card, card.previousElementSibling);
                    saveListOrder(list);
                } else if (btn.dataset.dir === "down" && card.nextElementSibling && card.nextElementSibling.dataset.itemId) {
                    list.insertBefore(card.nextElementSibling, card);
                    saveListOrder(list);
                }
            });
        });
    }

    function boot() {
        initStopReorder();
        initCopyButtons();
        initBudgetCharts();
        initDiscoverToolbar();
        initPlanSuggestions();
        initTripListingToolbar();
        initScreen9Toolbar();
        initCommunityToolbar();
        initDestinationDetail();
        initGlobalCalendar();
        initAdminPanel();
        initAdventuresCatalog();
        initCalendarItemReorder();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
