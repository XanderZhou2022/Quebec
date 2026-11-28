(() => {
  "use strict";
  const data = window.QUEBEC_DATA;
  const $ = (selector) => document.querySelector(selector);
  $("#professor-total").textContent = data.professors.length;
  $("#school-total").textContent = data.universities.length;
  const escape = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  const normalize = (value) =>
    String(value)
      .normalize("NFD")
      .replace(/\p{Diacritic}/gu, "")
      .toLowerCase();
  const link = (url, label) =>
    /^https:\/\//.test(url)
      ? `<a href="${escape(
          url,
        )}" target="_blank" rel="noopener noreferrer">${escape(label)} ↗</a>`
      : "";
  const schoolNames = {
    "McGill University": { short: "McGill", key: "mcgill" },
    "Université de Montréal": { short: "UdeM", key: "montreal" },
    "Université Laval": { short: "Laval", key: "laval" },
    "Université de Sherbrooke": {
      short: "Sherbrooke",
      key: "sherbrooke",
    },
    UQAM: { short: "UQAM", key: "uqam" },
  };
  const bookmarkIcon =
    '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 4h12v17l-6-4-6 4z"/></svg>';
  const globeIcon =
    '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg>';
  let storageAvailable = true;
  let stored = {};
  try {
    stored = JSON.parse(localStorage.getItem("quebec-csc-v1") || "{}") || {};
  } catch {
    storageAvailable = false;
  }
  const ids = new Set(data.professors.map((p) => p.id));
  const saved = new Set(
    Array.isArray(stored.saved) ? stored.saved.filter((id) => ids.has(id)) : [],
  );
  const notes =
    stored.notes &&
    typeof stored.notes === "object" &&
    !Array.isArray(stored.notes)
      ? stored.notes
      : {};
  const state = {
    view: "explore",
    university: "",
    rank: "",
    direction: "",
    csc: "",
    priorities: new Set(),
    query: "",
    sort: "priority",
  };
  let currentProfile = null;
  let toastTimer;
  const cscFilters = [
    { value: "", label: "全部", matches: () => true },
    {
      value: "school",
      label: "校级提及 CSC",
      matches: (person) => person.schoolCscMentioned,
    },
    {
      value: "mentioned",
      label: "导师提及 CSC",
      matches: (person) => person.cscMentioned,
    },
    {
      value: "experience",
      label: "导师 CSC 经历",
      matches: (person) => person.cscExperience,
    },
  ];
  const cscLines = (person) => person.cscEvidence.map((item) => item.text);
  const highlightCsc = (text) =>
    /\bCSC\b/i.test(text)
      ? `<mark class="csc-highlight">${escape(text)}</mark>`
      : escape(text);
  const evidenceLine = (person, text) => {
    const evidence = person.cscEvidence.find((item) => item.text === text);
    if (!evidence) return escape(text);
    const isSchool = evidence.scope === "school";
    const source = evidence.quote
      ? `${evidence.source}#:~:text=${encodeURIComponent(evidence.quote)}`
      : evidence.source;
    return `${highlightCsc(text)} <span class="csc-source">${link(
      source,
      isSchool ? "项目来源" : "来源",
    )}</span>`;
  };

  function toast(message) {
    $("#toast").textContent = message;
    $("#toast").classList.add("visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(
      () => $("#toast").classList.remove("visible"),
      2600,
    );
  }
  function persist() {
    try {
      localStorage.setItem(
        "quebec-csc-v1",
        JSON.stringify({ saved: [...saved], notes }),
      );
      storageAvailable = true;
      return true;
    } catch {
      storageAvailable = false;
      toast("浏览器无法保存，当前记录仅在本次页面中保留");
      return false;
    }
  }
  function bookmarkButton(person, extraClass = "") {
    return `<button class="bookmark ${extraClass}" data-bookmark="${
      person.id
    }" aria-label="${saved.has(person.id) ? "取消收藏" : "收藏"} ${escape(
      person.name,
    )}" aria-pressed="${saved.has(person.id)}">${bookmarkIcon}</button>`;
  }
  function toggleSaved(id) {
    const wasSaved = saved.has(id);
    wasSaved ? saved.delete(id) : saved.add(id);
    const didSave = persist();
    renderResults();
    $("#saved-count").textContent = saved.size;
    document.querySelectorAll(`[data-bookmark="${id}"]`).forEach((button) => {
      const person = data.professors.find((p) => p.id === id);
      button.setAttribute("aria-pressed", String(saved.has(id)));
      button.setAttribute(
        "aria-label",
        `${saved.has(id) ? "取消收藏" : "收藏"} ${person.name}`,
      );
    });
    if (didSave) toast(wasSaved ? "已取消收藏" : "已加入我的收藏");
  }
  function matches(person, ignoreSchool = false, ignoreCsc = false) {
    return (
      (state.view !== "saved" || saved.has(person.id)) &&
      (ignoreSchool ||
        !state.university ||
        person.university === state.university) &&
      (!state.rank || person.rank === state.rank) &&
      (!state.direction || person.directions.includes(state.direction)) &&
      (ignoreCsc ||
        cscFilters
          .find((filter) => filter.value === state.csc)
          .matches(person)) &&
      (!state.priorities.size || state.priorities.has(person.priority)) &&
      (!state.query ||
        normalize(
          [
            person.name,
            person.university,
            person.position,
            person.field,
            person.match,
            person.proposal,
            person.language,
            person.email,
            ...cscLines(person),
          ].join(" "),
        ).includes(normalize(state.query.trim())))
    );
  }
  function languageShort(person) {
    if (person.language.includes("中文")) return "中文 / 英语 / 法语";
    if (
      person.language.includes("英语/法语") ||
      person.language.includes("英文/法文")
    )
      return "英语 / 法语";
    return person.language.includes("法语为主") ? "法语为主" : person.language;
  }
  function renderResults() {
    const people = data.professors
      .filter((p) => matches(p))
      .sort((a, b) => {
        if (state.sort === "name") return a.name.localeCompare(b.name, "fr");
        if (state.sort === "school")
          return a.university.localeCompare(b.university, "fr") || a.id - b.id;
        return a.priority.localeCompare(b.priority) || a.id - b.id;
      });
    $("#school-tabs").innerHTML = [
      { name: "", label: "全部院校" },
      ...data.universities.map((s) => ({
        name: s.name,
        label: schoolNames[s.name].short,
      })),
    ]
      .map((s) => {
        const count = data.professors.filter(
          (p) => matches(p, true) && (!s.name || p.university === s.name),
        ).length;
        return `<button class="school-tab ${
          state.university === s.name ? "active" : ""
        }" data-university="${escape(s.name)}" aria-pressed="${
          state.university === s.name
        }">${s.label}<span>${count}</span></button>`;
      })
      .join("");
    $("#results-count").innerHTML = `找到 <strong>${people.length}</strong> 位${
      state.view === "saved" ? "已收藏" : ""
    }研究导师`;
    $("#directory-total").textContent =
      state.view === "saved" ? saved.size : data.professors.length;
    const selected = [
      state.direction,
      state.rank,
      state.csc
        ? cscFilters.find((filter) => filter.value === state.csc).label
        : "",
      ...[...state.priorities].sort().map((p) => `${p} 类`),
    ];
    $("#filter-summary").textContent =
      selected.filter(Boolean).join(" · ") || "全部研究方向";
    $("#professor-grid").innerHTML = people
      .map(
        (person) => `<article class="professor-card" aria-labelledby="person-${
          person.id
        }">
      <div class="card-top"><span class="school-label" data-school="${
        schoolNames[person.university].key
      }"><i></i>${escape(
        person.university,
      )}</span><span class="priority-badge ${person.priority.toLowerCase()}">${
        person.priority
      } · ${
        { A: "优先联系", B: "扩展探索", C: "专项备选" }[person.priority]
      }</span></div>
      <div class="card-name-row"><h3 id="person-${
        person.id
      }"><button class="name-button" data-profile="${person.id}">${escape(
        person.name,
      )}</button></h3>${bookmarkButton(person)}</div>
      <p class="position">${escape(
        person.position,
      )}</p><div class="field-tags">${person.directions
        .map((t) => `<span class="field-tag">${escape(t)}</span>`)
        .join("")}</div>
      <p class="card-description">${escape(person.match)}</p>${
        cscLines(person).length
          ? `<p class="card-csc">${evidenceLine(
              person,
              cscLines(person)[0],
            )}</p>`
          : ""
      }<div class="card-bottom"><span class="language">${globeIcon}${escape(
        languageShort(person),
      )}</span><button class="details-button" data-profile="${
        person.id
      }" aria-label="查看 ${escape(
        person.name,
      )} 的详情">查看详情<span>↗</span></button></div></article>`,
      )
      .join("");
    $("#empty-state").hidden = people.length > 0;
    const emptySaved = state.view === "saved" && saved.size === 0;
    $("#empty-state h3").textContent = emptySaved
      ? "把感兴趣的导师，留在这里"
      : "暂时没有匹配的导师";
    $("#empty-state p").textContent = emptySaved
      ? "点击导师卡片右上角的收藏图标，逐步建立你的联系名单。"
      : "试试其他关键词，或放宽筛选条件。";
    $("#empty-reset").textContent = emptySaved ? "去探索导师" : "清除筛选";
    $("#csc-tabs").innerHTML = cscFilters
      .map((filter) => {
        const count = data.professors.filter(
          (person) => matches(person, false, true) && filter.matches(person),
        ).length;
        return `<button class="csc-tab ${
          state.csc === filter.value ? "active" : ""
        }" data-csc="${filter.value}" aria-pressed="${
          state.csc === filter.value
        }">${filter.label}<span>${count}</span></button>`;
      })
      .join("");
    document
      .querySelectorAll("[data-direction]")
      .forEach((b) =>
        b.setAttribute(
          "aria-pressed",
          String(b.dataset.direction === state.direction),
        ),
      );
    document
      .querySelectorAll("[data-direction]")
      .forEach((b) =>
        b.classList.toggle("active", b.dataset.direction === state.direction),
      );
    document
      .querySelectorAll("[data-priority]")
      .forEach((b) =>
        b.setAttribute(
          "aria-pressed",
          String(state.priorities.has(b.dataset.priority)),
        ),
      );
  }
  function resetFilters() {
    Object.assign(state, {
      university: "",
      rank: "",
      direction: "",
      csc: "",
      query: "",
      sort: "priority",
    });
    state.priorities.clear();
    $("#rank-filter").value = "";
    $("#direction-filter").value = "";
    $("#search").value = "";
    $("#sort").value = "priority";
    renderResults();
  }
  function showView(view, scroll = false) {
    state.view = ["schools", "guide", "saved"].includes(view)
      ? view
      : "explore";
    document
      .querySelectorAll(".view")
      .forEach((panel) => (panel.hidden = true));
    $(
      `#${
        ["saved", "explore"].includes(state.view) ? "explore" : state.view
      }-view`,
    ).hidden = false;
    document.querySelectorAll("[data-view]").forEach((button) => {
      button.classList.toggle("active", button.dataset.view === state.view);
      if (button.dataset.view === state.view)
        button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    // The title keeps its count node so filtering can update it independently.
    $("#directory-title").childNodes[0].textContent =
      state.view === "saved" ? "我的收藏" : "探索研究导师";
    if (["saved", "explore"].includes(state.view)) renderResults();
    if (scroll)
      document
        .querySelector(".view:not([hidden])")
        .scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function profile(id) {
    const person = data.professors.find((p) => p.id === id);
    if (!person) return;
    currentProfile = id;
    const note = notes[id] || {};
    const original = data.tracking.find((p) => p.id === id) || {};
    const statuses = [
      "未联系",
      "准备中",
      "已发送",
      "已跟进",
      "收到回复",
      "同意接收",
      "暂不接收",
    ];
    const section = (title, content) =>
      `<section class="dialog-section"><h3>${title}</h3>${content}</section>`;
    $("#dialog-content").innerHTML =
      `<h2 id="dialog-title" class="dialog-name">${escape(
        person.name,
      )}</h2><p class="dialog-subtitle">${escape(person.university)} · ${escape(
        person.position,
      )}</p>
      <div class="dialog-actions">${link(
        person.url,
        "官方个人主页",
      )}<a href="mailto:${escape(
        person.email,
      )}">联系邮箱 ↗</a><button id="copy-email">复制邮箱</button>${bookmarkButton(
        person,
      )}</div>
      ${section(
        "研究方向与匹配",
        `<div class="field-tags">${person.directions
          .map((t) => `<span class="field-tag">${escape(t)}</span>`)
          .join("")}</div><p>${escape(person.match)}</p>`,
      )}
      ${section("建议套磁切入点", `<p>${escape(person.proposal)}</p>`)}
      ${section(
        "代表成果与近期动态",
        `<p>${escape(person.work1)}</p><p>${escape(person.work2)}</p><p>${link(
          person.source,
          "补充来源 / 成果链接",
        )}</p>`,
      )}
      ${section(
        "工作语言与访问身份",
        `<div class="profile-facts"><div><p class="detail-label">研究工作语言</p><p>${escape(
          person.language,
        )}</p></div><div><p class="detail-label">四个月访问路径</p><p>${escape(
          person.path,
        )}</p></div></div>`,
      )}
      ${section(
        "学校项目与学术经历",
        [person.csc, person.schoolEvidence, person.china]
          .filter(Boolean)
          .map((text) => `<p>${evidenceLine(person, text)}</p>`)
          .join(""),
      )}
      ${
        person.students
          ? `<details class="dialog-section"><summary>公开研究生指导记录</summary><p>${escape(
              person.students,
            )}</p></details>`
          : ""
      }
      <section class="local-note"><h3>我的联系记录</h3><p>记录保存在当前浏览器。</p><form id="note-form"><div class="local-fields"><label>联系状态<select id="note-status">${statuses
        .map(
          (s) =>
            `<option ${
              s === (note.status || original.status) ? "selected" : ""
            }>${s}</option>`,
        )
        .join(
          "",
        )}</select></label><label>首封邮件日期<input id="note-date" type="date" value="${escape(
        note.date || "",
      )}" /></label><label class="wide">跟进与备注<textarea id="note-text" rows="3" placeholder="记录回复、语言确认、邀请函进度…">${escape(
        note.text || "",
      )}</textarea></label></div><button class="primary-button save-note" type="submit">保存联系记录</button></form></section>`;
    $("#copy-email").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(person.email);
        toast("邮箱已复制");
      } catch {
        toast(`邮箱：${person.email}`);
      }
    });
    $("#note-form").addEventListener("submit", (event) => {
      event.preventDefault();
      notes[id] = {
        status: $("#note-status").value,
        date: $("#note-date").value,
        text: $("#note-text").value,
      };
      if (persist()) toast("联系记录已保存在此浏览器");
    });
    $("#professor-dialog").showModal();
  }
  function renderSchools() {
    $("#schools-grid").innerHTML = data.universities
      .map(
        (s) =>
          `<article class="school-card"><div class="school-card-header"><div><h3>${escape(
            s.name,
          )}</h3><span class="city">${escape(s.city)} · ${
            data.professors.filter((p) => p.university === s.name).length
          } 位研究导师</span></div><img class="school-logo" src="assets/schools/${
            schoolNames[s.name].key
          }.webp" alt="${escape(
            s.name,
          )} 标识" width="64" height="64" loading="lazy" decoding="async" /></div><p class="detail-label">访问身份与关键条件</p><p>${escape(
            s.path,
          )}</p><p class="detail-label">CSC 合作与研究实习</p><p>${escape(
            s.evidence,
          )}</p><p class="detail-label">行政咨询</p><p class="school-contact">${escape(
            s.contact,
          )}</p><p class="detail-label">申请提示</p><p>${escape(
            s.note,
          )}</p><div class="school-links">${link(s.url, "访学官方入口")}${link(
            s.evidenceUrl,
            "CSC / 相关依据",
          )}${link(s.source, "相关资料")}</div></article>`,
      )
      .join("");
    $("#guide-list").innerHTML = data.steps
      .map(
        (s) =>
          `<article class="guide-step"><span class="step-number">${escape(
            s.id,
          )}</span><div><p class="step-time">${escape(s.time)}</p><h3>${escape(
            s.title,
          )}</h3><p class="step-detail">${escape(
            s.detail,
          )}</p><p class="step-note">${escape(
            s.note,
          )}</p><div class="step-source">${link(
            s.url,
            s.basis,
          )}</div></div></article>`,
      )
      .join("");
  }
  const directions = [
    ...new Set(data.professors.flatMap((p) => p.directions)),
  ].sort((a, b) => a.localeCompare(b, "zh-CN"));
  directions.forEach((direction) =>
    $("#direction-filter").add(new Option(direction, direction)),
  );
  $("#popular-directions").innerHTML = [
    "合同法",
    "消费者法",
    "公司法",
    "比较私法",
    "国际私法",
    "数字商法",
  ]
    .map(
      (d) =>
        `<button class="direction-chip" data-direction="${d}" aria-pressed="false">${d}</button>`,
    )
    .join("");
  $("#rank-filter").addEventListener("change", (event) => {
    state.rank = event.target.value;
    renderResults();
  });
  $("#direction-filter").addEventListener("change", (event) => {
    state.direction = event.target.value;
    renderResults();
  });
  $("#search").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderResults();
  });
  $("#sort").addEventListener("change", (event) => {
    state.sort = event.target.value;
    renderResults();
  });
  $("#reset-filters").addEventListener("click", resetFilters);
  $("#empty-reset").addEventListener("click", () => {
    if (state.view === "saved" && saved.size === 0) location.hash = "explore";
    resetFilters();
  });
  $("#close-dialog").addEventListener("click", () =>
    $("#professor-dialog").close(),
  );
  $("#professor-dialog").addEventListener("click", (event) => {
    if (event.target === $("#professor-dialog")) {
      const rect = event.target.getBoundingClientRect();
      if (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      )
        event.target.close();
    }
  });
  $("#professor-dialog").addEventListener("close", () => {
    const trigger = document.querySelector(
      `[data-profile="${currentProfile}"]`,
    );
    trigger?.focus({ preventScroll: true });
  });
  document.addEventListener("click", (event) => {
    const view = event.target.closest("[data-view]");
    if (view) {
      if (location.hash.slice(1) === view.dataset.view)
        showView(view.dataset.view, true);
      else location.hash = view.dataset.view;
      return;
    }
    const school = event.target.closest("[data-university]");
    if (school) {
      state.university = school.dataset.university;
      renderResults();
      return;
    }
    const csc = event.target.closest("[data-csc]");
    if (csc) {
      state.csc = csc.dataset.csc;
      renderResults();
      return;
    }
    const priority = event.target.closest("[data-priority]");
    if (priority) {
      const p = priority.dataset.priority;
      state.priorities.has(p)
        ? state.priorities.delete(p)
        : state.priorities.add(p);
      renderResults();
      return;
    }
    const direction = event.target.closest("[data-direction]");
    if (direction) {
      state.direction =
        state.direction === direction.dataset.direction
          ? ""
          : direction.dataset.direction;
      $("#direction-filter").value = state.direction;
      renderResults();
      return;
    }
    const bookmark = event.target.closest("[data-bookmark]");
    if (bookmark) {
      toggleSaved(Number(bookmark.dataset.bookmark));
      return;
    }
    const detail = event.target.closest("[data-profile]");
    if (detail) profile(Number(detail.dataset.profile));
  });
  document.addEventListener("keydown", (event) => {
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      !["INPUT", "TEXTAREA", "SELECT"].includes(
        document.activeElement.tagName,
      ) &&
      !$("#professor-dialog").open &&
      ["explore", "saved"].includes(state.view)
    ) {
      event.preventDefault();
      $("#search").focus();
    }
  });
  window.addEventListener("hashchange", () =>
    showView(location.hash.slice(1), true),
  );
  renderSchools();
  showView(location.hash.slice(1));
  $("#saved-count").textContent = saved.size;
  if (!storageAvailable) toast("本次收藏与备注可能无法持久保存");
})();
