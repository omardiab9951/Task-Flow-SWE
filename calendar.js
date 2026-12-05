/*
 * Calendar page (owner: Member 1).
 *
 * Loads GET /api/calendar?year=Y&month=M, draws the month grid, and shows the tasks
 * of the selected day. Clicking a task shows its details. All text goes in with
 * textContent, never innerHTML, so task titles cannot inject HTML.
 */
(function () {
  "use strict";

  var root = document.getElementById("calendar-app");
  if (!root) { return; }

  var MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];
  var WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

  var el = {
    title: document.getElementById("cal-title"),
    grid: document.getElementById("cal-grid"),
    prev: document.getElementById("cal-prev"),
    next: document.getElementById("cal-next"),
    today: document.getElementById("cal-today"),
    status: document.getElementById("cal-status"),
    dayTitle: document.getElementById("cal-day-title"),
    dayTasks: document.getElementById("cal-day-tasks"),
    dayEmpty: document.getElementById("cal-day-empty"),
    details: document.getElementById("cal-details")
  };

  var todayKey = root.getAttribute("data-today");   // "YYYY-MM-DD" (Cairo time)
  var todayParts = todayKey.split("-");

  var state = {
    year: parseInt(todayParts[0], 10),
    month: parseInt(todayParts[1], 10),            // 1 to 12
    selected: todayKey,
    byDate: {},                                     // "YYYY-MM-DD" -> [task, ...]
    requestId: 0                                    // ignores slow, outdated responses
  };

  function pad(number) {
    return number < 10 ? "0" + number : String(number);
  }

  function dateKey(year, month, day) {
    return year + "-" + pad(month) + "-" + pad(day);
  }

  function prettyDate(key) {
    var p = key.split("-");
    return parseInt(p[2], 10) + " " + MONTHS[parseInt(p[1], 10) - 1] + " " + p[0];
  }

  function setStatus(message) {
    el.status.textContent = message || "";
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  /* ---------- Data ---------- */

  function groupByDate(tasks) {
    var groups = {};
    tasks.forEach(function (task) {
      var key = task.deadline.slice(0, 10);
      if (!groups[key]) { groups[key] = []; }
      groups[key].push(task);
    });
    return groups;
  }

  function loadMonth() {
    var thisRequest = ++state.requestId;
    var url = "/api/calendar?year=" + state.year + "&month=" + state.month;

    setStatus("Loading...");

    return fetch(url, {
      credentials: "same-origin",
      headers: { "Accept": "application/json" }
    })
      .then(function (response) {
        if (response.status === 401) {
          window.location.href = "/login";
          return null;
        }
        if (!response.ok) { throw new Error("Request failed"); }
        return response.json();
      })
      .then(function (data) {
        if (!data || thisRequest !== state.requestId) { return; }
        state.byDate = groupByDate(data.tasks || []);
        setStatus("");
        render();
      })
      .catch(function () {
        if (thisRequest !== state.requestId) { return; }
        state.byDate = {};
        setStatus("Could not load tasks. Please try again.");
        render();
      });
  }

  /* ---------- Rendering ---------- */

  function render() {
    renderGrid();
    renderDay();
  }

  function renderGrid() {
    el.title.textContent = MONTHS[state.month - 1] + " " + state.year;
    el.grid.replaceChildren();

    WEEKDAYS.forEach(function (name) {
      el.grid.appendChild(make("div", "cal-weekday", name));
    });

    var firstWeekday = new Date(state.year, state.month - 1, 1).getDay();
    var daysInMonth = new Date(state.year, state.month, 0).getDate();
    var i;

    for (i = 0; i < firstWeekday; i++) {
      el.grid.appendChild(make("div", "cal-day empty"));
    }

    for (i = 1; i <= daysInMonth; i++) {
      el.grid.appendChild(buildDayButton(i));
    }
  }

  function buildDayButton(day) {
    var key = dateKey(state.year, state.month, day);
    var count = (state.byDate[key] || []).length;
    var button = make("button", "cal-day");

    button.type = "button";
    button.setAttribute("data-date", key);
    button.setAttribute(
      "aria-label",
      prettyDate(key) + ", " + count + (count === 1 ? " task" : " tasks")
    );

    if (key === todayKey) { button.classList.add("today"); }
    if (key === state.selected) {
      button.classList.add("selected");
      button.setAttribute("aria-pressed", "true");
    } else {
      button.setAttribute("aria-pressed", "false");
    }

    button.appendChild(make("span", "", String(day)));
    if (count > 0) { button.appendChild(make("span", "cal-count", String(count))); }

    button.addEventListener("click", function () {
      state.selected = key;
      render();
    });

    return button;
  }

  function renderDay() {
    var tasks = state.byDate[state.selected] || [];

    el.dayTitle.textContent = prettyDate(state.selected);
    el.dayTasks.replaceChildren();
    hideDetails();

    el.dayEmpty.hidden = tasks.length > 0;

    tasks.forEach(function (task) {
      var item = make("li");
      var button = make("button", "cal-task-btn");

      button.type = "button";
      button.setAttribute("aria-expanded", "false");
      button.setAttribute("data-task-id", String(task.id));

      button.appendChild(make("div", "cal-task-time", task.deadline.slice(11)));
      button.appendChild(make("div", "", task.title));
      button.appendChild(make("div", "cal-task-time", task.priority + " | " + task.status));

      button.addEventListener("click", function () {
        showDetails(task, button);
      });

      item.appendChild(button);
      el.dayTasks.appendChild(item);
    });
  }

  function showDetails(task, clickedButton) {
    Array.prototype.forEach.call(el.dayTasks.querySelectorAll("button"), function (b) {
      b.setAttribute("aria-expanded", b === clickedButton ? "true" : "false");
    });

    var rows = [
      ["Title", task.title],
      ["Description", task.description || "No description."],
      ["Category", task.category],
      ["Priority", task.priority],
      ["Status", task.status + (task.is_overdue ? " (overdue)" : "")],
      ["Deadline", task.deadline],
      ["Created", task.created_at]
    ];
    var list = make("dl");

    rows.forEach(function (row) {
      list.appendChild(make("dt", "", row[0]));
      list.appendChild(make("dd", "", row[1]));
    });

    el.details.replaceChildren(make("h3", "", "Task details"), list);
    el.details.hidden = false;
  }

  function hideDetails() {
    el.details.replaceChildren();
    el.details.hidden = true;
  }

  /* ---------- Navigation ---------- */

  function goToMonth(year, month, selectedKey) {
    state.year = year;
    state.month = month;
    state.selected = selectedKey;
    state.byDate = {};
    render();
    loadMonth();
  }

  function shiftMonth(delta) {
    var year = state.year;
    var month = state.month + delta;

    if (month < 1) { month = 12; year -= 1; }
    if (month > 12) { month = 1; year += 1; }

    goToMonth(year, month, dateKey(year, month, 1));
  }

  el.prev.addEventListener("click", function () { shiftMonth(-1); });
  el.next.addEventListener("click", function () { shiftMonth(1); });
  el.today.addEventListener("click", function () {
    goToMonth(parseInt(todayParts[0], 10), parseInt(todayParts[1], 10), todayKey);
  });

  render();
  loadMonth();
})();
