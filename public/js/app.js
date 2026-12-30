"use strict";

const $ = (query, within = document) => within.querySelector(query);
const $$ = (query, within = document) => [...within.querySelectorAll(query)];
const DAY = 864e5;
const plus = (date, days) => new Date(Date.parse(date) + days * DAY).toISOString().slice(0, 10);

function make(tag, attributes = {}, ...children) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...children);
    return element;
}

/* Reads an answer that arrives as lines of JSON. */
async function readLines(response, use) {
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "";
    for (;;) {
        const { value, done } = await reader.read();
        rest += value || "";
        const lines = rest.split("\n");
        rest = lines.pop();
        lines.filter(Boolean).forEach((line) => use(JSON.parse(line)));
        if (done) return;
    }
}

/* Forms: ask before deleting, and don't send twice. */
document.addEventListener("submit", (event) => {
    const form = event.target;
    if (event.defaultPrevented) return;
    if (form.dataset.confirm && !confirm(form.dataset.confirm)) {
        event.preventDefault();
        return;
    }
    if (form.method === "post") {
        if (form.dataset.sent) event.preventDefault();
        form.dataset.sent = "yes";
        setTimeout(() => delete form.dataset.sent, 8000);
    } else {
        $$("input", form).filter((i) => !i.value).forEach((i) => { i.disabled = true; });
        setTimeout(() => $$("input", form).forEach((i) => { i.disabled = false; }), 500);
    }
});

/* Dates: check-out is always after check-in. */
$$("[data-in]").forEach((first) => {
    const last = $("[data-out]", first.form);
    const follow = () => {
        if (!first.value) return;
        last.min = plus(first.value, 1);
        if (!last.value || last.value <= first.value) last.value = plus(first.value, first.form.matches(".search") ? 2 : 1);
    };
    first.addEventListener("change", () => { follow(); last.dispatchEvent(new Event("change")); });
    if (first.value) follow();
});

/* Filters apply as soon as something changes. */
$$("[data-auto]").forEach((form) => {
    $("button", form).hidden = true;
    form.addEventListener("change", () => form.requestSubmit());
});

/* Saving a place without leaving the page. */
$$(".save").forEach((form) => form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = $("button", form);
    try {
        const response = await fetch(form.action, { method: "POST", headers: { Accept: "application/json" } });
        if (response.redirected) { location.href = response.url; return; }
        if (!response.ok) throw new Error(response.status);
        const { saved } = await response.json();
        button.setAttribute("aria-pressed", saved);
        const word = $("span", button);
        if (word) word.textContent = saved ? "Saved" : "Save";
    } catch {
        form.submit();
    }
}));

/* The booking form and its calendar. */
const reserve = $(".reserve");
if (reserve) {
    const first = $("[data-in]", reserve), last = $("[data-out]", reserve), sums = $(".sums", reserve);
    const days = $$("[data-day]");
    const money = (amount) => "$" + amount.toLocaleString("en-US");
    const show = () => {
        const nights = Math.round((Date.parse(last.value) - Date.parse(first.value)) / DAY);
        days.forEach((button) => {
            const day = button.dataset.day;
            button.classList.toggle("end", day === first.value || day === last.value);
            button.classList.toggle("in", Boolean(first.value && last.value) && day > first.value && day < last.value);
        });
        const taken = days.some((b) => "taken" in b.dataset && b.dataset.day >= first.value && b.dataset.day < last.value);
        last.setCustomValidity(taken && nights > 0 ? "Some of these nights are taken." : "");
        sums.hidden = !(nights > 0);
        if (sums.hidden) return;
        const stay = nights * Number(reserve.dataset.price), cleaning = Number(reserve.dataset.cleaning);
        const row = (name, amount, type = "") => make("div", { class: type }, make("dt", {}, name), make("dd", {}, amount));
        sums.replaceChildren(...(taken
            ? [make("div", { class: "error" }, "Some of these nights are taken.")]
            : [row(`${nights} ${nights === 1 ? "night" : "nights"}`, money(stay)), row("Cleaning", money(cleaning)), row("Total", money(stay + cleaning), "total")]));
    };
    let picking = false;
    days.forEach((button) => button.addEventListener("click", () => {
        const day = button.dataset.day;
        if (picking && day > first.value) {
            last.value = day;
            picking = false;
        } else {
            if ("taken" in button.dataset) return;
            first.value = day;
            last.min = plus(day, 1);
            last.value = "";
            picking = true;
        }
        show();
    }));
    [first, last].forEach((input) => input.addEventListener("change", show));
    show();
}

/* Photos, large. */
const viewer = $(".viewer"), shots = $$("[data-photo]");
if (viewer && shots.length && viewer.showModal) {
    let at = 0;
    const open = (index) => {
        at = (index + shots.length) % shots.length;
        const picture = $("img", viewer);
        picture.src = shots[at].href;
        picture.alt = $("img", shots[at]).alt;
        $("p", viewer).textContent = `${at + 1} of ${shots.length}: ${picture.alt}`;
    };
    shots.forEach((link, index) => link.addEventListener("click", (event) => {
        event.preventDefault();
        open(index);
        viewer.showModal();
    }));
    $("[data-prev]", viewer).addEventListener("click", () => open(at - 1));
    $("[data-next]", viewer).addEventListener("click", () => open(at + 1));
    $("[data-shut]", viewer).addEventListener("click", () => viewer.close());
    viewer.addEventListener("click", (event) => { if (event.target === viewer) viewer.close(); });
    viewer.addEventListener("keydown", (event) => {
        if (event.key === "ArrowLeft") open(at - 1);
        if (event.key === "ArrowRight") open(at + 1);
    });
}

/* The trip planner. */
const planner = $("[data-planner]");
if (planner) {
    const problem = $(".error", planner), button = $("button", planner);
    const arrive = $("#check_in", planner);
    if (!arrive.value) arrive.value = plus(new Date().toISOString().slice(0, 10), 14);
    const jobs = new Map($$("[data-agent]").map((item) => [item.dataset.agent, item]));
    const texts = new Map([...jobs].map(([name, item]) => [name, $("p", item).textContent]));
    const fail = (text) => { problem.textContent = text; problem.hidden = false; };
    planner.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!button) { fail("Open a demo account below first."); return; }
        problem.hidden = true;
        button.disabled = true;
        button.textContent = "The agents are working";
        jobs.forEach((item, name) => { item.className = ""; $("p", item).textContent = texts.get(name); });
        jobs.get("calendar").scrollIntoView({ block: "center" });
        let trip = "";
        try {
            const response = await fetch(planner.action, { method: "POST", body: new FormData(planner) });
            if (!response.ok) throw new Error((await response.json()).error);
            await readLines(response, (line) => {
                if (line.agent) {
                    const item = jobs.get(line.agent);
                    item.className = line.state;
                    $("p", item).textContent = line.note;
                }
                if (line.error) fail(line.error);
                if (line.trip) trip = line.trip;
            });
            if (trip) { location.href = trip; return; }
            if (problem.hidden) fail("The connection dropped. Try again.");
        } catch (error) {
            fail(error instanceof TypeError || error instanceof SyntaxError || !error.message ? "The planner can't be reached. Try again." : error.message);
        }
        button.disabled = false;
        button.textContent = "Make my plan";
    });
}

/* The assistant. The conversation stays in this tab. */
const ask = $(".ask"), panel = $(".assistant");
if (ask && panel) {
    const chat = $(".chat", panel), box = $("textarea", panel), form = $("form", panel), hello = $(".hello", chat);
    let past = [], busy = false;
    const store = () => { try { sessionStorage.setItem("chat", JSON.stringify(past.slice(-14))); } catch { /* Private mode. */ } };
    const toEnd = () => { chat.scrollTop = chat.scrollHeight; };

    /* Shows links, bold and slanted words and lists. Everything else is plain text. */
    const inline = (text) => {
        const parts = [], pattern = /\[([^\]\n]+)\]\(((?:https?:\/\/|\/)[^\s)]+)\)|\*\*([^*\n]+)\*\*|\*([^*\s](?:[^*\n]*[^*\s])?)\*/g;
        let from = 0;
        for (const found of text.matchAll(pattern)) {
            parts.push(text.slice(from, found.index));
            if (found[3]) parts.push(make("b", {}, found[3]));
            else if (found[4]) parts.push(make("em", {}, found[4]));
            else if (found[2].startsWith("//")) parts.push(found[1]);
            else parts.push(make("a", found[2].startsWith("/") ? { href: found[2] } : { href: found[2], target: "_blank", rel: "noopener nofollow" }, found[1]));
            from = found.index + found[0].length;
        }
        return [...parts, text.slice(from)];
    };
    const write = (target, text) => {
        const blocks = [];
        let list = null;
        for (const raw of text.split("\n")) {
            const line = raw.trim().replace(/^#+\s*/, "");
            const item = line.match(/^(?:[-*•]|\d+\.)\s+(.*)/);
            if (item) {
                if (!list) blocks.push(list = make("ul"));
                list.append(make("li", {}, ...inline(item[1])));
            } else {
                list = null;
                if (line) blocks.push(make("p", {}, ...inline(line)));
            }
        }
        target.replaceChildren(...blocks);
    };
    const cards = (target, places) => places.forEach((place) => target.append(make("a", { class: "mini", href: `/places/${place.id}` },
        ...(place.photo ? [make("img", { src: place.photo, alt: "" })] : []),
        make("span", {}, make("b", {}, place.name), `${place.where}, $${place.price} a night`))));
    const add = (role, text, places = []) => {
        const message = make("div", { class: role === "user" ? "mine" : "theirs", dir: "auto" });
        if (role === "user") message.textContent = text;
        else { write(message, text); cards(message, places); }
        chat.append(message);
        toEnd();
        return message;
    };
    const toggle = (open) => {
        panel.hidden = !open;
        ask.hidden = open;
        ask.setAttribute("aria-expanded", open);
        try { sessionStorage.setItem("chat-open", open ? "yes" : ""); } catch { /* Private mode. */ }
    };

    const send = async (text) => {
        if (busy || !text.trim()) return;
        busy = true;
        hello.hidden = true;
        box.value = "";
        past.push({ role: "user", text });
        add("user", text);
        const status = make("p", { class: "status" }, "Thinking");
        const reply = add("assistant", "");
        reply.after(status);
        let answer = "", places = [], error = "";
        try {
            const response = await fetch("/api/assistant", {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ messages: past.slice(-14).map(({ role, text: said }) => ({ role, text: said })), page: location.pathname }),
            });
            if (!response.ok) error = (await response.json()).error;
            else {
                await readLines(response, (line) => {
                    if (line.status) { status.textContent = line.status; status.hidden = false; }
                    if (line.text) { answer += line.text; status.hidden = true; write(reply, answer); }
                    if (line.places) { places = line.places; cards(reply, places); }
                    if (line.error) error = line.error;
                    toEnd();
                });
            }
        } catch {
            error = "The assistant can't be reached. Check your connection and try again.";
        }
        status.remove();
        if (answer && !error) past.push({ role: "assistant", text: answer, places });
        else {
            past.pop();
            reply.append(make("p", { class: "error" }, error || "No answer came back. Try again."));
            box.value = text;
        }
        store();
        busy = false;
        toEnd();
    };

    form.addEventListener("submit", (event) => { event.preventDefault(); send(box.value); });
    box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); send(box.value); }
    });
    $$(".chip", panel).forEach((chip) => chip.addEventListener("click", () => send(chip.textContent)));
    ask.addEventListener("click", () => { toggle(true); toEnd(); box.focus(); });
    $("[data-close]", panel).addEventListener("click", () => { toggle(false); ask.focus(); });
    panel.addEventListener("keydown", (event) => { if (event.key === "Escape") { toggle(false); ask.focus(); } });
    $("[data-clear]", panel).addEventListener("click", () => {
        if (busy) return;
        past = [];
        store();
        chat.replaceChildren(hello);
        hello.hidden = false;
    });
    try {
        past = JSON.parse(sessionStorage.getItem("chat")) || [];
        past.forEach((message) => add(message.role, message.text, message.places || []));
        hello.hidden = past.length > 0;
    } catch { past = []; }
    let open = false;
    try { open = sessionStorage.getItem("chat-open") === "yes" && matchMedia("(min-width: 900px)").matches; } catch { /* Private mode. */ }
    toggle(open);
}
