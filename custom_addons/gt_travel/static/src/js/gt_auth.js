(function () {
    "use strict";

    function initPasswordToggles() {
        document.querySelectorAll("[data-gt-toggle-pw]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var target = document.getElementById(btn.dataset.gtTogglePw);
                if (!target) return;
                var show = target.type === "password";
                target.type = show ? "text" : "password";
                btn.textContent = show ? "Hide" : "Show";
                btn.setAttribute("aria-pressed", show ? "true" : "false");
            });
        });
    }

    function initQuickLogin() {
        var buttons = document.querySelectorAll("[data-gt-quick-login]");
        var otherBtn = document.getElementById("gt-use-another-user");
        var loginInput = document.getElementById("gt_login_email");
        var pwInput = document.getElementById("gt_login_password");
        var avatar = document.getElementById("gt-login-avatar");
        var caption = document.getElementById("gt-login-caption");
        if (!loginInput || !avatar) return;

        var defaultHtml = avatar.innerHTML;

        function resetAvatar() {
            avatar.classList.remove("is-avatar-active");
            avatar.style.backgroundColor = "";
            avatar.innerHTML = defaultHtml;
            if (caption) caption.textContent = "Sign in to your account";
            buttons.forEach(function (b) { b.classList.remove("active"); });
        }

        buttons.forEach(function (btn) {
            btn.addEventListener("click", function () {
                buttons.forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                loginInput.value = btn.dataset.gtQuickLogin || "";
                if (pwInput) pwInput.value = "";
                avatar.classList.add("is-avatar-active");
                avatar.style.backgroundColor = btn.dataset.gtQuickBg || "#7C361E";
                avatar.textContent = btn.dataset.gtQuickInitial || "U";
                if (caption) {
                    caption.textContent = "Selected: " + (btn.dataset.gtQuickName || btn.dataset.gtQuickLogin);
                }
                if (pwInput) pwInput.focus();
            });
        });

        if (otherBtn) {
            otherBtn.addEventListener("click", function () {
                loginInput.value = "";
                if (pwInput) pwInput.value = "";
                resetAvatar();
                loginInput.focus();
            });
        }
    }

    function initRegisterPhotoPreview() {
        var input = document.getElementById("gt_reg_photo");
        var circle = document.getElementById("gt-reg-photo-circle");
        var errEl = document.getElementById("gt-photo-error");
        if (!input || !circle) return;

        input.addEventListener("change", function () {
            if (errEl) errEl.textContent = "";
            var file = input.files && input.files[0];
            if (!file) return;
            var allowed = ["image/png", "image/jpeg", "image/webp"];
            if (allowed.indexOf(file.type) === -1) {
                if (errEl) errEl.textContent = "Please choose a PNG, JPEG, or WEBP image.";
                input.value = "";
                return;
            }
            if (file.size > 2 * 1024 * 1024) {
                if (errEl) errEl.textContent = "Photo must be 2 MB or smaller.";
                input.value = "";
                return;
            }
            var reader = new FileReader();
            reader.onload = function (ev) {
                circle.innerHTML = "";
                var img = document.createElement("img");
                img.src = ev.target.result;
                img.alt = "Profile preview";
                circle.appendChild(img);
                circle.style.borderStyle = "solid";
                circle.style.borderColor = "#7C361E";
            };
            reader.readAsDataURL(file);
        });
    }

    function initSignupChecks() {
        var pw = document.getElementById("gt_signup_password");
        var confirmPw = document.getElementById("gt_signup_confirm");
        var bar = document.getElementById("gt-pw-bar");
        var matchMsg = document.getElementById("gt-pw-match");
        if (!pw) return;

        function setRule(id, ok) {
            var el = document.getElementById(id);
            if (el) el.classList.toggle("ok", ok);
        }

        function checkMatch() {
            if (!confirmPw || !matchMsg) return;
            if (!confirmPw.value) {
                matchMsg.textContent = "";
                matchMsg.className = "small mt-1";
                return;
            }
            var same = pw.value === confirmPw.value;
            matchMsg.textContent = same ? "Passwords match" : "Passwords do not match";
            matchMsg.className = same
                ? "small mt-1 text-success fw-semibold"
                : "small mt-1 text-danger fw-semibold";
        }

        pw.addEventListener("input", function () {
            var val = pw.value || "";
            var rLen = val.length >= 8;
            var rUp = /[A-Z]/.test(val);
            var rLo = /[a-z]/.test(val);
            var rNum = /\d/.test(val);
            setRule("gt-rule-len", rLen);
            setRule("gt-rule-upper", rUp);
            setRule("gt-rule-lower", rLo);
            setRule("gt-rule-num", rNum);
            var score = (rLen ? 1 : 0) + (rUp ? 1 : 0) + (rLo ? 1 : 0) + (rNum ? 1 : 0);
            if (bar) {
                var colors = ["#E6DED4", "#B42318", "#B4693C", "#3F5B6B", "#4B6A58"];
                bar.style.width = (score * 25) + "%";
                bar.style.backgroundColor = colors[score];
            }
            checkMatch();
        });

        if (confirmPw) {
            confirmPw.addEventListener("input", checkMatch);
        }
    }

    function initSubmitLock() {
        document.querySelectorAll(".gt-auth-form").forEach(function (form) {
            form.addEventListener("submit", function () {
                if (form.checkValidity && !form.checkValidity()) return;
                var btn = form.querySelector("button[type='submit']");
                if (!btn || btn.disabled) return;
                btn.disabled = true;
                if (btn.dataset.loadingLabel) {
                    btn.textContent = btn.dataset.loadingLabel;
                }
            });
        });
    }

    function boot() {
        if (!document.querySelector(".gt-auth-split, .gt-auth-page")) return;
        initPasswordToggles();
        initQuickLogin();
        initRegisterPhotoPreview();
        initSignupChecks();
        initSubmitLock();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();