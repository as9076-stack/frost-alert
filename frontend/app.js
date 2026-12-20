(() => {
  "use strict";

  const API_BASE = (window.FROST_ALERT_API_BASE || "").replace(/\/$/, "");
  const USER_ID_KEY = "frost_alert_user_id";

  const I18N = {
    hi: {
      brand: "पाला चेतावनी",
      brandSub: "Frost Alert · आलू / सरसों",
      setupTitle: "आज रात पाले का खतरा जांचें",
      setupDesc: "अपना शहर/गाँव और फसल चुनें। हम रात 8 से सुबह 8 बजे के बीच पाले का अनुमान दिखाते हैं।",
      locationLabel: "गाँव या शहर चुनें",
      searchLabel: "या किसी भी जगह का नाम खोजें (Open-Meteo)",
      searchPlaceholder: "जगह का नाम लिखें, जैसे शिमला",
      searchBtn: "खोजें",
      searchingText: "जगह खोज रहे हैं...",
      searchEmpty: "कृपया कम से कम 2 अक्षर का नाम लिखें।",
      searchNoResults: "भारत या दुनिया में कोई मिलती-जुलती जगह नहीं मिली। कृपया स्पेलिंग जांचें या ड्रॉपडाउन / अक्षांश-देशांतर का उपयोग करें।",
      searchNetworkError: "जगह खोजने में नेटवर्क त्रुटि हुई। कृपया इंटरनेट जांचें या ड्रॉपडाउन / अक्षांश-देशांतर का उपयोग करें।",
      searchTimeout: "खोज में बहुत समय लग रहा है (धीमा नेटवर्क)। कृपया दोबारा कोशिश करें या ड्रॉपडाउन चुनें।",
      searchSelectedPrefix: "चुना गया स्थान:",
      searchGlobalFallback: "भारत में कोई परिणाम नहीं मिला; अन्य देशों के परिणाम दिखाए जा रहे हैं:",
      toggleManualShow: "+ अक्षांश और देशांतर खुद लिखें (Manual Lat/Lon)",
      toggleManualHide: "− मैनुअल निर्देशांक छुपाएं",
      latLabel: "अक्षांश (Latitude)",
      lonLabel: "देशांतर (Longitude)",
      locNameLabel: "जगह का नाम (वैकल्पिक)",
      cropLabel: "फसल",
      checkBtn: "आज रात की जांच करें",
      checkingBtn: "जांच हो रही है...",
      demoBtn: "डेमो: एक पुरानी ठंडी रात दिखाएं",
      retryBtn: "↻ दोबारा कोशिश करें",
      errorDemoBtn: "🧪 डेमो मोड आज़माएं",
      liveWeatherError: "लाइव मौसम डेटा अभी नहीं मिल सका। कृपया दोबारा कोशिश करें या नीचे दिए गए डेमो मोड से पूरी ऐप देखें।",
      subBtn: "शाम 4 बजे के अलर्ट के लिए यह स्थान सहेजें",
      subSaved: "स्थान सहेज लिया गया है (शाम 4 बजे दैनिक जांच के लिए)।",
      compareTitle: "यह मेघदूत (Meghdoot) और IMD सलाह से कैसे अलग है?",
      compareItems: [
        "जिला स्तर पर हफ्ते में दो बार की बजाय रोज़ गाँव/शहर स्तर का पूर्वानुमान।",
        "सिर्फ एक सीधा सवाल: क्या आज रात मेरी फसल पर पाले का खतरा है?",
        "खतरा होने पर ही छोटा संदेश और हिंदी ऑडियो सलाह।",
        "हर चेतावनी के बाद किसान से सुबह का फीडबैक (पाला पड़ा या नहीं)।",
        "यह IMD से अधिक सटीक होने का दावा नहीं करता — केवल सहायक अनुमान है।",
      ],
      backBtn: "स्थान बदलें",
      replayBtn: "Demo Replay",
      demoBanner: "यह सहेजी गई उदाहरण वाली ठंडी रात है, लाइव मौसम नहीं।",
      minTempLabel: "न्यूनतम अनुमानित तापमान",
      hourLabel: "सबसे ठंडा समय",
      adviceHeading: "किसान सलाह",
      audioBtn: "सलाह ऑडियो में सुनें",
      audioLoading: "ऑडियो तैयार हो रहा है...",
      audioPolly: "ऑडियो स्रोत: Amazon Polly",
      audioBrowser: "ऑडियो स्रोत: ब्राउज़र आवाज़ (Polly उपलब्ध नहीं)",
      audioUnsupported: "इस ब्राउज़र में स्पीच सिंथेसिस उपलब्ध नहीं है।",
      reasonsHeading: "यह जोखिम क्यों दिखाया गया?",
      feedbackHeading: "क्या अगली सुबह पाला पड़ा?",
      feedbackDesc: "आपका जवाब बताता है कि हमारी चेतावनी सही थी या नहीं।",
      fbYes: "हाँ, पाला पड़ा",
      fbNo: "नहीं, पाला नहीं पड़ा",
      fbSavedFrost: "धन्यवाद! दर्ज किया गया: सुबह पाला पड़ा।",
      fbSavedNo: "धन्यवाद! दर्ज किया गया: पाला नहीं पड़ा।",
      disclaimerTitle: "महत्वपूर्ण सूचना:",
      disclaimerBody: "यह मौसम डेटा पर आधारित एक जोखिम अनुमान है, गारंटी या आधिकारिक IMD चेतावनी नहीं है।",
      historyHeading: "पिछले अलर्ट (History)",
      historyEmpty: "अभी कोई अलर्ट सहेजा नहीं गया है।",
      metricDew: "ओस अंतर",
      metricWind: "हवा",
      metricCloud: "बादल",
      metricSoil: "ज़मीन की सतह",
      tsPrefix: "डेटा समय:",
      fbLabelFrost: "पाला पड़ा",
      fbLabelNo: "पाला नहीं",
      riskTitles: { HIGH: "अधिक पाला जोखिम", MEDIUM: "मध्यम पाला जोखिम", LOW: "कम पाला जोखिम" },
    },
    en: {
      brand: "Frost Alert",
      brandSub: "Potato / Mustard · Evening Risk Check",
      setupTitle: "Check tonight's frost risk",
      setupDesc: "Pick your town or village and crop. We inspect tonight's 8 PM to 8 AM forecast window.",
      locationLabel: "Choose village or town",
      searchLabel: "Or search any place by name (Open-Meteo)",
      searchPlaceholder: "Type a place, e.g. Shimla",
      searchBtn: "Search",
      searchingText: "Searching places...",
      searchEmpty: "Please type at least 2 characters to search.",
      searchNoResults: "No matching place found. Check the spelling or use the dropdown / manual coordinates.",
      searchNetworkError: "Network error while searching places. Check your connection or use the dropdown / manual coordinates.",
      searchTimeout: "Place search took too long (slow response). Please try again or pick from the dropdown.",
      searchSelectedPrefix: "Selected place:",
      searchGlobalFallback: "No matches in India; showing results from other countries:",
      toggleManualShow: "+ Enter latitude & longitude manually",
      toggleManualHide: "− Hide manual coordinates",
      latLabel: "Latitude",
      lonLabel: "Longitude",
      locNameLabel: "Place name (optional)",
      cropLabel: "Crop",
      checkBtn: "Check tonight",
      checkingBtn: "Checking forecast...",
      demoBtn: "Demo: replay a past cold night",
      retryBtn: "↻ Try again",
      errorDemoBtn: "🧪 Try Demo mode",
      liveWeatherError: "Could not load live weather right now (the forecast API failed or timed out). Please try again or use Demo mode below.",
      subBtn: "Save this location for daily 4 PM IST alert",
      subSaved: "Saved for daily 4 PM IST forecast check.",
      compareTitle: "How this differs from Meghdoot & IMD advisories",
      compareItems: [
        "Village/town forecast checked daily, not district-level advice twice a week.",
        "Answers one question: is frost likely tonight for my crop?",
        "Alerts only when there is risk, with short Hindi audio.",
        "Collects farmer feedback on every warning the next morning.",
        "Does NOT claim to be more accurate than IMD — it is a risk estimate.",
      ],
      backBtn: "Change location",
      replayBtn: "Demo Replay",
      demoBanner: "Saved illustrative cold night, not live weather.",
      minTempLabel: "Minimum forecast temp",
      hourLabel: "Coldest hour",
      adviceHeading: "Farmer Advice",
      audioBtn: "Play Audio Alert",
      audioLoading: "Preparing audio...",
      audioPolly: "Audio source: Amazon Polly",
      audioBrowser: "Audio source: Browser speech synthesis (Polly unavailable)",
      audioUnsupported: "Browser speech synthesis is not supported on this device.",
      reasonsHeading: "Why this risk level?",
      feedbackHeading: "Did frost happen?",
      feedbackDesc: "Tap next morning so we can track whether warnings were right or wrong.",
      fbYes: "Frost happened",
      fbNo: "No frost",
      fbSavedFrost: "Saved! Reported: Frost happened.",
      fbSavedNo: "Saved! Reported: No frost.",
      disclaimerTitle: "Important:",
      disclaimerBody: "This is a weather-based risk estimate, not a guarantee or an official IMD warning.",
      historyHeading: "Recent Alerts",
      historyEmpty: "No alerts checked yet.",
      metricDew: "Dew gap",
      metricWind: "Wind",
      metricCloud: "Cloud cover",
      metricSoil: "Surface soil",
      tsPrefix: "Data timestamp:",
      fbLabelFrost: "Frost happened",
      fbLabelNo: "No frost",
      riskTitles: { HIGH: "High Frost Risk", MEDIUM: "Medium Frost Risk", LOW: "Low Frost Risk" },
    },
  };

  const GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search";
  const SEARCH_TIMEOUT_MS = 7000;

  let state = {
    lang: "hi",
    useManual: false,
    selectedPlace: null,
    searchStatusKey: null,
    config: null,
    lastResult: null,
    lastErrorWasLive: false,
    userId: getOrCreateUserId(),
  };

  function getOrCreateUserId() {
    let id = localStorage.getItem(USER_ID_KEY);
    if (!id) {
      id = "farmer-" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem(USER_ID_KEY, id);
    }
    return id;
  }

  function $(id) {
    return document.getElementById(id);
  }

  function showError(msg, options = {}) {
    const el = $("error-banner");
    const txt = $("error-text");
    const actions = $("error-actions");
    if (!msg) {
      el.classList.add("hidden");
      txt.textContent = "";
      actions.classList.add("hidden");
      state.lastErrorWasLive = false;
      return;
    }
    txt.textContent = msg;
    const showRecovery = Boolean(options.showRetry || options.showDemo);
    state.lastErrorWasLive = showRecovery;
    actions.classList.toggle("hidden", !showRecovery);
    $("btn-error-retry").classList.toggle("hidden", !options.showRetry);
    $("btn-error-demo").classList.toggle("hidden", !options.showDemo);
    el.classList.remove("hidden");
  }

  function setText(id, value) {
    const el = $(id);
    if (el) el.textContent = value;
  }

  function applyLanguage() {
    const t = I18N[state.lang];
    document.documentElement.lang = state.lang;
    $("btn-lang-hi").classList.toggle("active", state.lang === "hi");
    $("btn-lang-en").classList.toggle("active", state.lang === "en");

    setText("txt-brand", t.brand);
    setText("txt-brand-sub", t.brandSub);
    setText("txt-setup-title", t.setupTitle);
    setText("txt-setup-desc", t.setupDesc);
    setText("txt-location-label", t.locationLabel);
    setText("txt-search-label", t.searchLabel);
    $("input-place-search").placeholder = t.searchPlaceholder;
    setText("txt-search-btn", t.searchBtn);
    if (state.searchStatusKey && t[state.searchStatusKey]) {
      setText("search-status", t[state.searchStatusKey]);
    }
    setText("btn-error-retry", t.retryBtn);
    setText("btn-error-demo", t.errorDemoBtn);
    setText("btn-toggle-manual", state.useManual ? t.toggleManualHide : t.toggleManualShow);
    setText("txt-lat-label", t.latLabel);
    setText("txt-lon-label", t.lonLabel);
    setText("txt-loc-name-label", t.locNameLabel);
    setText("txt-crop-label", t.cropLabel);
    setText("txt-check-btn", t.checkBtn);
    setText("txt-demo-btn", t.demoBtn);
    setText("txt-sub-btn", t.subBtn);
    setText("txt-compare-title", t.compareTitle);
    setText("txt-back-btn", t.backBtn);
    setText("txt-replay-btn", t.replayBtn);
    setText("txt-demo-banner", t.demoBanner);
    setText("txt-min-temp-label", t.minTempLabel);
    setText("txt-hour-label", t.hourLabel);
    setText("txt-advice-heading", t.adviceHeading);
    setText("txt-audio-btn", t.audioBtn);
    setText("txt-reasons-heading", t.reasonsHeading);
    setText("txt-feedback-heading", t.feedbackHeading);
    setText("txt-feedback-desc", t.feedbackDesc);
    setText("txt-fb-yes", t.fbYes);
    setText("txt-fb-no", t.fbNo);
    setText("txt-disclaimer-title", t.disclaimerTitle);
    setText("txt-disclaimer-body", t.disclaimerBody);
    setText("txt-history-heading", t.historyHeading);

    const compareUl = $("list-compare");
    compareUl.innerHTML = "";
    t.compareItems.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      compareUl.appendChild(li);
    });

    populateSelectors();
    if (state.lastResult) renderResult(state.lastResult);
    loadHistory();
  }

  function populateSelectors() {
    if (!state.config) return;
    const locSelect = $("select-location");
    const prevLoc = locSelect.value;
    locSelect.innerHTML = "";
    (state.config.locations?.locations || []).forEach((loc) => {
      const opt = document.createElement("option");
      opt.value = loc.id;
      opt.textContent = state.lang === "hi" ? `${loc.name_hi} (${loc.name_en})` : `${loc.name_en} (${loc.district})`;
      locSelect.appendChild(opt);
    });
    if (prevLoc) locSelect.value = prevLoc;

    const cropSelect = $("select-crop");
    const prevCrop = cropSelect.value;
    cropSelect.innerHTML = "";
    (state.config.crops?.crops || []).forEach((crop) => {
      const opt = document.createElement("option");
      opt.value = crop.id;
      opt.disabled = !crop.enabled;
      opt.textContent = state.lang === "hi" ? crop.name_hi : crop.name_en;
      cropSelect.appendChild(opt);
    });
    if (prevCrop) cropSelect.value = prevCrop;
    updateCropVerificationNote();
    updateSelectedPlaceChip();
  }

  function updateCropVerificationNote() {
    const noteEl = $("crop-verification-note");
    if (!state.config || !noteEl) return;
    const cropId = $("select-crop").value || "potato";
    const crop = (state.config.crops?.crops || []).find((c) => c.id === cropId);
    if (!crop) {
      noteEl.classList.add("hidden");
      return;
    }
    const text =
      state.lang === "hi"
        ? crop.notes_hi || (crop.verification_status ? `नोट: ${crop.verification_status}` : "")
        : crop.notes_en || (crop.verification_status ? `Note: ${crop.verification_status}` : "");
    if (!text) {
      noteEl.classList.add("hidden");
      return;
    }
    noteEl.textContent = `ℹ️ ${text}`;
    noteEl.classList.remove("hidden");
  }

  function updateSelectedPlaceChip() {
    const chip = $("selected-search-chip");
    const textEl = $("selected-search-text");
    const t = I18N[state.lang];
    if (!state.selectedPlace) {
      chip.classList.add("hidden");
      textEl.textContent = "";
      return;
    }
    const p = state.selectedPlace;
    const parts = [p.name, p.admin1, p.country].filter(Boolean).join(", ");
    textEl.textContent = `${t.searchSelectedPrefix} ${parts} (${p.latitude.toFixed(3)}, ${p.longitude.toFixed(3)})`;
    chip.classList.remove("hidden");
  }

  function setSearchStatus(keyOrMsg, isKey = false) {
    const el = $("search-status");
    if (!keyOrMsg) {
      state.searchStatusKey = null;
      el.classList.add("hidden");
      el.textContent = "";
      return;
    }
    if (isKey) {
      state.searchStatusKey = keyOrMsg;
      el.textContent = I18N[state.lang][keyOrMsg] || "";
    } else {
      state.searchStatusKey = null;
      el.textContent = keyOrMsg;
    }
    el.classList.remove("hidden");
  }

  async function fetchGeocoding(query, countryCode) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), SEARCH_TIMEOUT_MS);
    try {
      const params = new URLSearchParams({
        name: query,
        count: "10",
        language: "en",
        format: "json",
      });
      if (countryCode) params.set("countryCode", countryCode);
      const res = await fetch(`${GEOCODING_URL}?${params.toString()}`, {
        signal: controller.signal,
      });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      return Array.isArray(data.results) ? data.results : [];
    } finally {
      clearTimeout(timer);
    }
  }

  async function searchPlaces() {
    const t = I18N[state.lang];
    const query = $("input-place-search").value.trim();
    const resultsEl = $("search-results");
    const btn = $("btn-place-search");

    resultsEl.innerHTML = "";
    resultsEl.classList.add("hidden");

    if (query.length < 2) {
      setSearchStatus("searchEmpty", true);
      return;
    }

    btn.disabled = true;
    setSearchStatus("searchingText", true);
    try {
      // Restrict/prefer India first
      let results = await fetchGeocoding(query, "IN");
      let usedGlobalFallback = false;
      if (!results.length) {
        const globalResults = await fetchGeocoding(query, null);
        if (globalResults.length) {
          usedGlobalFallback = true;
          results = globalResults.sort((a, b) => {
            const aIn = a.country_code === "IN" ? 0 : 1;
            const bIn = b.country_code === "IN" ? 0 : 1;
            return aIn - bIn;
          });
        }
      }

      if (!results.length) {
        setSearchStatus("searchNoResults", true);
        return;
      }

      setSearchStatus(usedGlobalFallback ? "searchGlobalFallback" : "", usedGlobalFallback);
      resultsEl.innerHTML = "";
      results.slice(0, 8).forEach((item) => {
        const row = document.createElement("button");
        row.type = "button";
        row.className = "search-result-item";
        const subtitleParts = [item.admin1, item.country].filter(Boolean);
        const coords = `${Number(item.latitude).toFixed(3)}, ${Number(item.longitude).toFixed(3)}`;
        row.innerHTML = `<strong>${item.name}</strong><span class="search-result-sub">${subtitleParts.join(", ")} · ${coords}</span>`;
        row.addEventListener("click", () => {
          state.selectedPlace = {
            name: item.name,
            admin1: item.admin1 || "",
            country: item.country || "",
            latitude: Number(item.latitude),
            longitude: Number(item.longitude),
          };
          state.useManual = false;
          $("manual-coords").classList.add("hidden");
          resultsEl.classList.add("hidden");
          setSearchStatus("");
          updateSelectedPlaceChip();
          applyLanguage();
        });
        resultsEl.appendChild(row);
      });
      resultsEl.classList.remove("hidden");
    } catch (err) {
      if (err && err.name === "AbortError") {
        setSearchStatus("searchTimeout", true);
      } else {
        setSearchStatus("searchNetworkError", true);
      }
    } finally {
      btn.disabled = false;
    }
  }

  async function apiFetch(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  function getSelectedLocationPayload() {
    if (state.useManual) {
      const lat = parseFloat($("input-lat").value);
      const lon = parseFloat($("input-lon").value);
      if (Number.isNaN(lat) || Number.isNaN(lon)) {
        throw new Error(
          state.lang === "hi"
            ? "कृपया सही अक्षांश और देशांतर दर्ज करें।"
            : "Please enter valid latitude and longitude values."
        );
      }
      return {
        location_id: "manual",
        latitude: lat,
        longitude: lon,
        location_name: $("input-loc-name").value.trim() || `${lat.toFixed(3)}, ${lon.toFixed(3)}`,
      };
    }
    if (state.selectedPlace) {
      const label = [state.selectedPlace.name, state.selectedPlace.admin1]
        .filter(Boolean)
        .join(", ");
      return {
        location_id: "manual",
        latitude: state.selectedPlace.latitude,
        longitude: state.selectedPlace.longitude,
        location_name: label || `${state.selectedPlace.latitude.toFixed(3)}, ${state.selectedPlace.longitude.toFixed(3)}`,
      };
    }
    return { location_id: $("select-location").value };
  }

  async function checkRisk(demoMode) {
    showError("");
    const t = I18N[state.lang];
    const btnLive = $("btn-check-live");
    const btnDemo = $("btn-check-demo");
    btnLive.disabled = true;
    btnDemo.disabled = true;
    setText("txt-check-btn", t.checkingBtn);
    $("feedback-status").classList.add("hidden");
    $("audio-status").textContent = "";
    $("audio-player").classList.add("hidden");
    if (window.speechSynthesis) window.speechSynthesis.cancel();

    try {
      const locPayload = demoMode
        ? { location_id: $("select-location").value || "agra" }
        : getSelectedLocationPayload();
      const body = {
        ...locPayload,
        crop: $("select-crop").value || "potato",
        language: state.lang,
        user_id: state.userId,
        demo: demoMode,
        include_audio: false,
      };
      const result = await apiFetch("/api/check-risk", {
        method: "POST",
        body: JSON.stringify(body),
      });
      state.lastResult = result;
      renderResult(result);
      $("screen-setup").classList.add("hidden");
      $("screen-result").classList.remove("hidden");
      window.scrollTo({ top: 0, behavior: "smooth" });
      await loadHistory();
    } catch (err) {
      if (!demoMode) {
        showError(`${t.liveWeatherError} (${err.message})`, { showRetry: true, showDemo: true });
      } else {
        showError(err.message);
      }
    } finally {
      btnLive.disabled = false;
      btnDemo.disabled = false;
      setText("txt-check-btn", t.checkBtn);
    }
  }

  function renderResult(data) {
    const t = I18N[state.lang];
    const risk = data.risk;
    const advice = data.advice;
    const loc = data.location;
    const level = (risk.level || "LOW").toUpperCase();

    $("demo-banner").classList.toggle("hidden", !risk.is_demo);

    const card = $("risk-card");
    card.classList.remove("risk-low", "risk-medium", "risk-high");
    card.classList.add(level === "HIGH" ? "risk-high" : level === "MEDIUM" ? "risk-medium" : "risk-low");

    setText("risk-badge", level);
    setText("risk-location", state.lang === "hi" ? loc.name_hi : loc.name_en);
    setText("risk-title", state.lang === "hi" ? advice.title_hi : advice.title_en);
    setText("risk-temp", `${risk.min_temp_c}°C`);
    setText("risk-hour", state.lang === "hi" ? risk.min_temp_hour_hi : risk.min_temp_hour);

    const m = risk.metrics || {};
    const chips = [];
    if (m.min_dew_point_spread_c !== null && m.min_dew_point_spread_c !== undefined) {
      chips.push([t.metricDew, `${m.min_dew_point_spread_c}°C`]);
    }
    if (m.avg_wind_kmh !== null && m.avg_wind_kmh !== undefined) {
      chips.push([t.metricWind, `${m.avg_wind_kmh} km/h`]);
    }
    if (m.avg_cloud_pct !== null && m.avg_cloud_pct !== undefined) {
      chips.push([t.metricCloud, `${m.avg_cloud_pct}%`]);
    }
    if (m.min_soil_temp_0cm_c !== null && m.min_soil_temp_0cm_c !== undefined) {
      chips.push([t.metricSoil, `${m.min_soil_temp_0cm_c}°C`]);
    }

    const grid = $("metrics-grid");
    grid.innerHTML = "";
    chips.forEach(([label, val]) => {
      const div = document.createElement("div");
      div.className = "metric-chip";
      div.innerHTML = `<span>${label}</span><strong>${val}</strong>`;
      grid.appendChild(div);
    });

    setText("advice-text", state.lang === "hi" ? advice.text_hi : advice.text_en);
    const verifyNoteEl = $("advice-verification-note");
    const verifyNote = state.lang === "hi" ? advice.verification_note_hi : advice.verification_note_en;
    if (verifyNote) {
      verifyNoteEl.textContent = `ℹ️ ${verifyNote}`;
      verifyNoteEl.classList.remove("hidden");
    } else if (advice.verification_status) {
      verifyNoteEl.textContent = `ℹ️ ${advice.verification_status}`;
      verifyNoteEl.classList.remove("hidden");
    } else {
      verifyNoteEl.classList.add("hidden");
    }
    setText("advice-source", advice.ai_note || "");

    const reasonsUl = $("reasons-list");
    reasonsUl.innerHTML = "";
    const reasons = state.lang === "hi" ? risk.reasons_hi : risk.reasons;
    (reasons || []).forEach((r) => {
      const li = document.createElement("li");
      li.textContent = r;
      reasonsUl.appendChild(li);
    });

    const tsNote = `${t.tsPrefix} ${risk.data_timestamp || "N/A"} | Source: ${risk.source} | Thresholds: ${risk.thresholds_status}`;
    setText("data-timestamp", tsNote);
  }

  function speakInBrowser(text, langCode) {
    const t = I18N[state.lang];
    if (!("speechSynthesis" in window)) {
      setText("audio-status", t.audioUnsupported);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = langCode || (state.lang === "hi" ? "hi-IN" : "en-IN");
    utter.rate = 0.92;
    const voices = window.speechSynthesis.getVoices();
    const match = voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(utter.lang.slice(0, 2)));
    if (match) utter.voice = match;
    window.speechSynthesis.speak(utter);
    setText("audio-status", t.audioBrowser);
  }

  async function playAudio() {
    if (!state.lastResult) return;
    const t = I18N[state.lang];
    const advice = state.lastResult.advice;
    const spokenText = state.lang === "hi" ? advice.spoken_hi : advice.text_en;
    const btn = $("btn-play-audio");
    const player = $("audio-player");
    btn.disabled = true;
    setText("audio-status", t.audioLoading);

    try {
      const resp = await apiFetch("/api/audio", {
        method: "POST",
        body: JSON.stringify({
          text: spokenText,
          language: state.lang,
          alert_id: state.lastResult.alert_id,
        }),
      });
      if (resp.available && resp.audio_url) {
        player.src = resp.audio_url;
        player.classList.remove("hidden");
        await player.play().catch(() => {});
        setText("audio-status", `${t.audioPolly} (${resp.voice_id || "Kajal"})`);
      } else {
        player.classList.add("hidden");
        speakInBrowser(spokenText, resp.lang);
      }
    } catch (_err) {
      player.classList.add("hidden");
      speakInBrowser(spokenText, state.lang === "hi" ? "hi-IN" : "en-IN");
    } finally {
      btn.disabled = false;
    }
  }

  async function submitFeedback(outcome) {
    if (!state.lastResult) return;
    const t = I18N[state.lang];
    showError("");
    try {
      await apiFetch("/api/feedback", {
        method: "POST",
        body: JSON.stringify({
          alert_id: state.lastResult.alert_id,
          user_id: state.userId,
          outcome,
        }),
      });
      const status = $("feedback-status");
      status.textContent = outcome === "frost" ? t.fbSavedFrost : t.fbSavedNo;
      status.classList.remove("hidden");
      await loadHistory();
    } catch (err) {
      showError(err.message);
    }
  }

  async function saveSubscription() {
    showError("");
    const t = I18N[state.lang];
    try {
      const locPayload = getSelectedLocationPayload();
      await apiFetch("/api/subscriptions", {
        method: "POST",
        body: JSON.stringify({
          ...locPayload,
          user_id: state.userId,
          crop: $("select-crop").value || "potato",
          language: state.lang,
        }),
      });
      const el = $("sub-status");
      el.textContent = t.subSaved;
      el.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    }
  }

  async function loadHistory() {
    const t = I18N[state.lang];
    const container = $("history-list");
    try {
      const data = await apiFetch(`/api/history?user_id=${encodeURIComponent(state.userId)}&limit=8`);
      const alerts = data.alerts || [];
      container.innerHTML = "";
      if (!alerts.length) {
        container.innerHTML = `<p class="meta-note">${t.historyEmpty}</p>`;
        return;
      }
      alerts.forEach((item) => {
        const div = document.createElement("div");
        div.className = "history-item";
        const level = (item.risk_level || "LOW").toUpperCase();
        const pillClass = level === "HIGH" ? "pill-high" : level === "MEDIUM" ? "pill-medium" : "pill-low";
        const summary = item.forecast_summary || {};
        const dt = item.timestamp ? new Date(item.timestamp).toLocaleString(state.lang === "hi" ? "hi-IN" : "en-IN", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "";
        const locLabel = state.lang === "hi" ? (summary.location_name_hi || item.location_name) : item.location_name;
        const demoPill = item.is_demo ? `<span class="pill pill-demo">DEMO</span>` : "";
        const fbPill = item.feedback
          ? `<div class="pill pill-fb">${item.feedback === "frost" ? t.fbLabelFrost : t.fbLabelNo}</div>`
          : "";

        div.innerHTML = `
          <div>
            <strong>${locLabel || "—"}</strong>${demoPill}
            <div class="history-meta">${dt} · ${summary.min_temp_c ?? "--"}°C (${state.lang === "hi" ? (summary.min_temp_hour_hi || "") : (summary.min_temp_hour || "")})</div>
            ${fbPill}
          </div>
          <span class="pill ${pillClass}">${level}</span>
        `;
        container.appendChild(div);
      });
    } catch (_err) {
      // Keep UI quiet on initial history load failures
    }
  }

  function wireEvents() {
    $("btn-lang-hi").addEventListener("click", () => {
      state.lang = "hi";
      applyLanguage();
    });
    $("btn-lang-en").addEventListener("click", () => {
      state.lang = "en";
      applyLanguage();
    });
    $("btn-toggle-manual").addEventListener("click", () => {
      state.useManual = !state.useManual;
      if (state.useManual) {
        state.selectedPlace = null;
        updateSelectedPlaceChip();
      }
      $("manual-coords").classList.toggle("hidden", !state.useManual);
      applyLanguage();
    });
    $("select-location").addEventListener("change", () => {
      state.selectedPlace = null;
      updateSelectedPlaceChip();
    });
    $("select-crop").addEventListener("change", updateCropVerificationNote);
    $("btn-place-search").addEventListener("click", searchPlaces);
    $("input-place-search").addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        searchPlaces();
      }
    });
    $("btn-clear-search").addEventListener("click", () => {
      state.selectedPlace = null;
      $("input-place-search").value = "";
      $("search-results").classList.add("hidden");
      setSearchStatus("");
      updateSelectedPlaceChip();
    });
    $("btn-error-retry").addEventListener("click", () => checkRisk(false));
    $("btn-error-demo").addEventListener("click", () => checkRisk(true));
    $("btn-check-live").addEventListener("click", () => checkRisk(false));
    $("btn-check-demo").addEventListener("click", () => checkRisk(true));
    $("btn-replay-demo").addEventListener("click", () => checkRisk(true));
    $("btn-save-sub").addEventListener("click", saveSubscription);
    $("btn-back").addEventListener("click", () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      $("screen-result").classList.add("hidden");
      $("screen-setup").classList.remove("hidden");
    });
    $("btn-play-audio").addEventListener("click", playAudio);
    $("btn-fb-frost").addEventListener("click", () => submitFeedback("frost"));
    $("btn-fb-no").addEventListener("click", () => submitFeedback("no frost"));
    $("btn-refresh-history").addEventListener("click", loadHistory);
  }

  async function init() {
    wireEvents();
    applyLanguage();
    try {
      state.config = await apiFetch("/api/config");
      populateSelectors();
    } catch (err) {
      showError(`Could not load config from API (${err.message}). Make sure the backend server is running.`);
    }
    await loadHistory();
  }

  init();
})();
