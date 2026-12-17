"use strict";

const STORAGE_KEY = "astrology-app.v1";
const ZODIAC_SIGNS = [
  "牡羊座",
  "牡牛座",
  "双子座",
  "蟹座",
  "獅子座",
  "乙女座",
  "天秤座",
  "蠍座",
  "射手座",
  "山羊座",
  "水瓶座",
  "魚座",
];
const japanDateFormatter = new Intl.DateTimeFormat("en-US", {
  timeZone: "Asia/Tokyo",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

const elements = {
  error: document.querySelector("#app-error"),
  birthdateScreen: document.querySelector("#birthdate-screen"),
  birthdateTitle: document.querySelector("#birthdate-title"),
  birthdateForm: document.querySelector("#birthdate-form"),
  month: document.querySelector("#birth-month"),
  day: document.querySelector("#birth-day"),
  cancelSettings: document.querySelector("#cancel-settings"),
  settingsButton: document.querySelector("#settings-button"),
  fortuneScreen: document.querySelector("#fortune-screen"),
  fortuneDate: document.querySelector("#fortune-date"),
  fortuneMessage: document.querySelector("#fortune-message"),
  historyRows: document.querySelector("#history-rows"),
  emptyHistory: document.querySelector("#empty-history"),
  submitButton: document.querySelector("#birthdate-form button[type='submit']"),
};

let messages;
let zodiacRanges;
let state;

function showError(message) {
  elements.error.textContent = message;
  elements.error.hidden = false;
}

function clearError() {
  elements.error.textContent = "";
  elements.error.hidden = true;
}

async function loadPublicData() {
  const [messagesResponse, rangesResponse] = await Promise.all([
    fetch("./data/messages.txt"),
    fetch("./data/zodiac_ranges.json"),
  ]);
  if (!messagesResponse.ok || !rangesResponse.ok) {
    throw new Error("公開データを読み込めませんでした。時間をおいて再読み込みしてください。");
  }

  const [messagesText, ranges] = await Promise.all([
    messagesResponse.text(),
    rangesResponse.json(),
  ]);
  const parsedMessages = messagesText
    .split(/\r?\n/)
    .map((message) => message.trim())
    .filter(Boolean);
  if (parsedMessages.length !== 366) {
    throw new Error("メッセージデータの形式が正しくありません。");
  }
  if (
    !ranges ||
    typeof ranges !== "object" ||
    Array.isArray(ranges) ||
    ZODIAC_SIGNS.some((sign) => !Object.hasOwn(ranges, sign))
  ) {
    throw new Error("星座範囲データの形式が正しくありません。");
  }
  return { messages: parsedMessages, zodiacRanges: ranges };
}

function isValidBirthdate(month, day) {
  if (!Number.isInteger(month) || !Number.isInteger(day)) {
    return false;
  }
  const candidate = new Date(Date.UTC(2000, month - 1, day));
  return (
    candidate.getUTCFullYear() === 2000 &&
    candidate.getUTCMonth() === month - 1 &&
    candidate.getUTCDate() === day
  );
}

function validateStoredState(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }
  if (
    value.birthdate !== null &&
    (!value.birthdate ||
      !isValidBirthdate(value.birthdate.month, value.birthdate.day))
  ) {
    return false;
  }
  if (!Array.isArray(value.history)) {
    return false;
  }
  return value.history.every(
    (record) =>
      record &&
      typeof record === "object" &&
      /^\d{4}-\d{2}-\d{2}$/.test(record.date) &&
      ZODIAC_SIGNS.includes(record.zodiac) &&
      typeof record.message === "string",
  );
}

function loadState() {
  const storedValue = window.localStorage.getItem(STORAGE_KEY);
  if (storedValue === null) {
    return { birthdate: null, history: [] };
  }

  let parsedValue;
  try {
    parsedValue = JSON.parse(storedValue);
  } catch {
    throw new Error("このブラウザに保存されたデータを読み取れません。保存データを確認してください。");
  }
  if (!validateStoredState(parsedValue)) {
    throw new Error("このブラウザに保存されたデータの形式が正しくありません。");
  }
  return parsedValue;
}

function saveState() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    return true;
  } catch {
    showError("ブラウザにデータを保存できません。ブラウザの保存設定を確認してください。");
    return false;
  }
}

function getJapanDate() {
  const dateParts = {};
  for (const part of japanDateFormatter.formatToParts(new Date())) {
    dateParts[part.type] = part.value;
  }
  return `${dateParts.year}-${dateParts.month}-${dateParts.day}`;
}

function dateOneYearAgo(dateText) {
  const [year, month, day] = dateText.split("-").map(Number);
  const cutoff = new Date(Date.UTC(year - 1, month - 1, day));
  if (cutoff.getUTCMonth() !== month - 1) {
    cutoff.setUTCDate(0);
  }
  return [
    cutoff.getUTCFullYear(),
    String(cutoff.getUTCMonth() + 1).padStart(2, "0"),
    String(cutoff.getUTCDate()).padStart(2, "0"),
  ].join("-");
}

function pruneHistory(history, today) {
  const cutoff = dateOneYearAgo(today);
  return history.filter((record) => record.date >= cutoff);
}

function zodiacForBirthdate(month, day) {
  const birthdate = month * 100 + day;
  const matches = ZODIAC_SIGNS.filter((sign) => {
    const bounds = zodiacRanges[sign];
    const startDate = new Date(`2000-${bounds.start}T00:00:00Z`);
    const endDate = new Date(`2000-${bounds.end}T00:00:00Z`);
    const start = (startDate.getUTCMonth() + 1) * 100 + startDate.getUTCDate();
    const end = (endDate.getUTCMonth() + 1) * 100 + endDate.getUTCDate();
    return start <= end
      ? birthdate >= start && birthdate <= end
      : birthdate >= start || birthdate <= end;
  });
  if (matches.length !== 1) {
    throw new Error("星座範囲データから星座を判定できませんでした。");
  }
  return matches[0];
}

function showBirthdateScreen(isSettings) {
  clearError();
  elements.birthdateScreen.hidden = false;
  elements.fortuneScreen.hidden = true;
  elements.settingsButton.hidden = true;
  elements.birthdateTitle.textContent = isSettings ? "誕生日を変更" : "誕生日を設定";
  elements.submitButton.textContent = isSettings ? "保存" : "保存して続ける";
  elements.cancelSettings.hidden = !isSettings;
  elements.month.value = state.birthdate ? String(state.birthdate.month) : "";
  elements.day.value = state.birthdate ? String(state.birthdate.day) : "";
}

function ensureTodayRecord() {
  const today = getJapanDate();
  state.history = pruneHistory(state.history, today);
  const zodiac = zodiacForBirthdate(state.birthdate.month, state.birthdate.day);
  let record = state.history.find(
    (entry) => entry.date === today && entry.zodiac === zodiac,
  );
  if (!record) {
    record = {
      date: today,
      zodiac,
      message: messages[Math.floor(Math.random() * messages.length)],
    };
    state.history.push(record);
  }
  return record;
}

function renderHistory() {
  elements.historyRows.replaceChildren();
  const orderedHistory = [...state.history].sort((first, second) =>
    first.date.localeCompare(second.date),
  );
  for (const record of orderedHistory) {
    const row = document.createElement("tr");
    for (const value of [record.date, record.zodiac, record.message]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    elements.historyRows.append(row);
  }
  elements.emptyHistory.hidden = orderedHistory.length > 0;
}

function showMainScreen() {
  clearError();
  const record = ensureTodayRecord();
  if (!saveState()) {
    return;
  }
  elements.birthdateScreen.hidden = true;
  elements.fortuneScreen.hidden = false;
  elements.settingsButton.hidden = false;
  elements.fortuneDate.textContent = `${record.date}　${record.zodiac}`;
  elements.fortuneMessage.textContent = record.message;
  renderHistory();
}

function saveBirthdate(event) {
  event.preventDefault();
  clearError();
  const month = Number(elements.month.value);
  const day = Number(elements.day.value);
  if (!isValidBirthdate(month, day)) {
    showError("有効な誕生月と誕生日を入力してください。");
    return;
  }
  state.birthdate = { month, day };
  showMainScreen();
}

async function start() {
  try {
    ({ messages, zodiacRanges } = await loadPublicData());
    state = loadState();
    if (state.birthdate) {
      showMainScreen();
    } else {
      showBirthdateScreen(false);
    }
  } catch (error) {
    showError(
      error instanceof Error
        ? error.message
        : "アプリを起動できませんでした。再読み込みしてください。",
    );
  }
}

elements.birthdateForm.addEventListener("submit", saveBirthdate);
elements.settingsButton.addEventListener("click", () => showBirthdateScreen(true));
elements.cancelSettings.addEventListener("click", showMainScreen);
start();
