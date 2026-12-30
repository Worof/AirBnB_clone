"use strict";

const $ = (query, within = document) => within.querySelector(query);
const $$ = (query, within = document) => [...within.querySelectorAll(query)];
const DAY = 864e5;
const plus = (date, days) => new Date(Date.parse(date) + days * DAY).toISOString().slice(0, 10);

/* Texts in the language of the page. The English text is the key. */
const words = JSON.parse($("#words")?.textContent || "{}");
const t = (text, ...values) => (words[text] || text).replace(/{}/g, () => values.shift());

/* Sends JSON and returns the answer, or throws the reason in plain words. */
async function post(address, data = {}) {
    let answer;
    try {
        const response = await fetch(address, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
        answer = await response.json();
        if (response.ok) return answer;
    } catch {
        throw new Error(t("That didn't reach the site. Check your connection and try again."));
    }
    throw new Error(answer.error || t("That didn't work. Try again."));
}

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
        if (word) word.textContent = saved ? t("Saved") : t("Save");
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
        last.setCustomValidity(taken && nights > 0 ? t("Some of these nights are taken.") : "");
        sums.hidden = !(nights > 0);
        if (sums.hidden) return;
        const stay = nights * Number(reserve.dataset.price), cleaning = Number(reserve.dataset.cleaning);
        const row = (name, amount, type = "") => make("div", { class: type }, make("dt", {}, name), make("dd", {}, amount));
        sums.replaceChildren(...(taken
            ? [make("div", { class: "error" }, t("Some of these nights are taken."))]
            : [row(t("Nights: {}", nights), money(stay)), row(t("Cleaning"), money(cleaning)), row(t("Total"), money(stay + cleaning), "total")]));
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
        $("p", viewer).textContent = t("{} of {}: {}", at + 1, shots.length, picture.alt);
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
        if (!button) { fail(t("Open a demo account below first.")); return; }
        problem.hidden = true;
        button.disabled = true;
        button.textContent = t("The agents are working");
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
            if (problem.hidden) fail(t("The connection dropped. Try again."));
        } catch (error) {
            fail(error instanceof TypeError || error instanceof SyntaxError || !error.message ? t("The planner can't be reached. Try again.") : error.message);
        }
        button.disabled = false;
        button.textContent = t("Make my plan");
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
        make("span", {}, make("b", {}, place.name), t("{}, ${} a night", place.where, place.price)))));
    /* A card for something the assistant prepared. Only the button does it. */
    const offer = (target, proposal, message) => {
        const button = make("button", { type: "button", class: proposal.danger ? "danger" : "" }, proposal.button);
        const result = make("p", { role: "status" });
        const card = make("div", { class: "offer" }, make("b", {}, proposal.title),
            ...proposal.lines.map((line) => make("p", { dir: "auto" }, line)), button, result);
        const finish = ({ done, go, label }) => {
            button.remove();
            card.classList.add("done");
            result.replaceChildren(done, " ", make("a", { href: go }, label));
        };
        if (proposal.result) finish(proposal.result);
        button.addEventListener("click", async () => {
            button.disabled = true;
            result.className = "";
            result.textContent = t("One moment");
            try {
                proposal.result = await post("/api/act", proposal.data);
                message.text += ` (${proposal.result.done})`;
                finish(proposal.result);
                store();
            } catch (error) {
                result.className = "error";
                result.textContent = error.message;
                button.disabled = false;
            }
            toEnd();
        });
        target.append(card);
    };
    const add = (role, text, places = [], proposals = [], message = {}) => {
        const bubble = make("div", { class: role === "user" ? "mine" : "theirs", dir: "auto" });
        if (role === "user") bubble.textContent = text;
        else { write(bubble, text); cards(bubble, places); proposals.forEach((one) => offer(bubble, one, message)); }
        chat.append(bubble);
        toEnd();
        return bubble;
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
        const status = make("p", { class: "status" }, t("Thinking"));
        const reply = add("assistant", "");
        reply.after(status);
        let answer = "", places = [], proposals = [], error = "";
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
                    if (line.proposals) proposals = line.proposals;
                    if (line.error) error = line.error;
                    toEnd();
                });
            }
        } catch {
            error = t("The assistant can't be reached. Check your connection and try again.");
        }
        status.remove();
        if ((answer || proposals.length) && !error) {
            const message = { role: "assistant", text: answer || proposals[0].title, places, proposals };
            proposals.forEach((one) => offer(reply, one, message));
            past.push(message);
        } else {
            past.pop();
            reply.append(make("p", { class: "error" }, error || t("No answer came back. Try again.")));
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
    $$("[data-ask]").forEach((button) => {
        button.hidden = false;
        button.addEventListener("click", () => { toggle(true); toEnd(); box.focus(); });
    });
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
        past.forEach((message) => add(message.role, message.text, message.places || [], message.proposals || [], message));
        hello.hidden = past.length > 0;
    } catch { past = []; }
    let open = false;
    try { open = sessionStorage.getItem("chat-open") === "yes" && matchMedia("(min-width: 900px)").matches; } catch { /* Private mode. */ }
    toggle(open);
}

/* Maps. The tiles come from OpenStreetMap. */
const COLORS = ["#0B5D57", "#D9482B", "#4B2142", "#A85F00", "#2B6CB0", "#B83280", "#3F6212"];
function drawMap(box) {
    if (!window.L || box.dataset.drawn) return;
    box.dataset.drawn = "yes";
    const data = JSON.parse($("script", box).textContent);
    const map = L.map(box, { scrollWheelZoom: false, attributionControl: true });
    map.attributionControl.setPrefix(false);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    const all = [];
    const pin = (at, text, type, color) => {
        const label = make("span", {}, text);
        if (color) label.style.background = color;
        all.push(at);
        return L.marker(at, { icon: L.divIcon({ className: "pin " + type, html: label, iconSize: null }), title: text, alt: text }).addTo(map);
    };
    if (Array.isArray(data)) {
        const single = data.length === 1;
        data.forEach((place) => {
            const marker = pin(place.at, place.price, "price");
            const card = $(`[data-place="${place.id}"]`);
            if (!single) marker.bindPopup(make("a", { href: `/places/${place.id}` }, place.name));
            if (!card) return;
            const light = (on) => { marker.getElement().classList.toggle("on", on); marker.setZIndexOffset(on ? 1000 : 0); };
            card.addEventListener("pointerenter", () => light(true));
            card.addEventListener("pointerleave", () => light(false));
        });
    } else {
        data.days.forEach((stops, day) => {
            const color = COLORS[day % COLORS.length];
            const line = [data.stay.at, ...stops.map((stop) => stop.at)].filter(Boolean);
            if (stops.length) L.polyline(line, { color, weight: 4, opacity: .8 }).addTo(map);
            stops.forEach((stop, index) => pin(stop.at, `${day + 1}.${index + 1}`, "stop", color).bindPopup(make("span", { dir: "auto" }, stop.name)));
        });
        if (data.stay.at) pin(data.stay.at, "\u2302", "stay").bindPopup(make("span", { dir: "auto" }, data.stay.name));
    }
    if (all.length > 1) map.fitBounds(all, { padding: [48, 48], maxZoom: 14 });
    else map.setView(all[0], 14);
}
const mapToggle = $("[data-map-toggle]");
$$("[data-map]").forEach((box) => {
    const watch = new IntersectionObserver(([seen]) => {
        if (seen.isIntersecting) { watch.disconnect(); drawMap(box); }
    }, { rootMargin: "200px" });
    watch.observe(box);
});
if (mapToggle) {
    mapToggle.addEventListener("click", () => {
        const open = mapToggle.parentElement.classList.toggle("open");
        mapToggle.setAttribute("aria-expanded", open);
        mapToggle.textContent = open ? t("Hide the map") : t("Show the map");
    });
}

/* A plan: asking the agents to change it, and copying its link. */
const tell = $("[data-tell]");
if (tell) {
    tell.addEventListener("submit", async (event) => {
        event.preventDefault();
        const button = $("button", tell), result = $("[role=status]", tell);
        button.disabled = true;
        result.className = "";
        result.textContent = t("The agents are working");
        try {
            const { note } = await post(tell.dataset.tell, { text: $("input", tell).value });
            try { sessionStorage.setItem("note", note); } catch { /* Private mode. */ }
            location.reload();
        } catch (error) {
            result.className = "error";
            result.textContent = error.message;
            button.disabled = false;
        }
    });
    try {
        $("[role=status]", tell).textContent = sessionStorage.getItem("note") || "";
        sessionStorage.removeItem("note");
    } catch { /* Private mode. */ }
}
$$("[data-copy]").forEach((button) => button.addEventListener("click", async () => {
    const link = $("input", button.parentElement);
    link.select();
    try { await navigator.clipboard.writeText(link.value); } catch { return; }
    button.textContent = t("Copied");
}));

/* Messages: the made-up host answers, and hosts can ask for a draft. */
const talk = $("[data-answer]");
if (talk) {
    const typing = make("p", { class: "hint" }, t("The host is typing"));
    talk.append(typing);
    post(talk.dataset.answer).then(() => location.reload(), (error) => { typing.textContent = error.message; });
}
$$("[data-draft]").forEach((button) => button.addEventListener("click", async () => {
    const box = $("textarea", button.form), name = button.textContent;
    if (box.value.trim() && !confirm(t("Replace what you wrote with a draft?"))) return;
    button.disabled = true;
    button.textContent = t("Writing");
    try { box.value = (await post(button.dataset.draft)).text; box.focus(); } catch (error) { alert(error.message); }
    button.disabled = false;
    button.textContent = name;
}));

/* The price agent on the hosting page. */
$$("[data-price]:not(form)").forEach((button) => button.addEventListener("click", async () => {
    const box = $(".advice", button.closest(".stub"));
    box.hidden = false;
    box.textContent = t("Comparing with places nearby");
    button.disabled = true;
    try {
        const { price, now, reason } = await post(`/api/hosting/${button.dataset.price}/price`);
        const use = make("form", { method: "post", action: `/hosting/${button.dataset.price}/price` },
            make("input", { type: "hidden", name: "price", value: price }), make("button", {}, t("Use ${}", price)));
        box.replaceChildren(make("b", {}, t("${} a night, now ${}", price, now)), make("p", { dir: "auto" }, reason), ...(price === now ? [] : [use]));
    } catch (error) { box.textContent = error.message; }
    button.disabled = false;
}));

/* The quality check for admins: one question after the other. */
const checks = $("[data-checks]");
if (checks) {
    const button = $("button", checks), sum = $("[role=status]", checks), items = $$("li", checks);
    button.addEventListener("click", async () => {
        button.disabled = true;
        let right = 0;
        for (const [number, item] of items.entries()) {
            const note = $("p", item);
            item.className = "";
            note.textContent = t("Thinking");
            try {
                const { problems, seconds, answer } = await post(`/api/checks/${number}`);
                item.className = problems.length ? "wrong" : "right";
                right += !problems.length;
                note.textContent = problems.length ? `${problems.join("; ")}. ${answer}` : t("Right, in {} seconds", seconds);
            } catch (error) { item.className = "wrong"; note.textContent = error.message; }
            sum.textContent = t("{} of {} right", right, number + 1);
            await new Promise((next) => { setTimeout(next, 4000); });
        }
        button.disabled = false;
    });
}
