/* ============================================================
   LinguaSphere 应用主逻辑
   状态管理 / 路由 / 各视图 / 学习引擎 / 成就激励
   ============================================================ */

/* ---------- 全局状态 ---------- */
const Store = {
  KEY: "linguasphere_users",
  SESSION: "linguasphere_session",

  users: JSON.parse(localStorage.getItem(this.KEY) || "{}"),
  session: JSON.parse(localStorage.getItem(this.SESSION) || "null"),

  save() { localStorage.setItem(this.KEY, JSON.stringify(this.users)); },
  saveSession() { localStorage.setItem(this.SESSION, JSON.stringify(this.session)); },

  current() { return this.session ? this.users[this.session.username] : null; },

  /* 初始化用户档案 */
  initProfile(u) {
    this.users[u.username] = {
      ...u,
      createdAt: Date.now(),
      stats: {
        wordsLearned: [],            // 已学单词 key
        quizAnswered: 0,
        quizCorrect: 0,
        quizByLang: {},              // { en: {answered, correct}, ja: {...} } 按语言统计，用于升级判定
        speakDone: 0,
        listenDone: 0,
        loginDays: [],               // ["2026-12-08", ...]
        lastVisit: null,
        dayQuizCorrectStreak: 0,
        posts: [],
        likesReceived: 0,
      },
      progress: {},                 // { en: A1, ja: A2 ... } 已解锁最高等级
      completedLessons: [],          // 完成的课程序列 id
      achievements: [],             // 已解锁成就 id
      /* 背诵打卡：学生名单 + 每个学生背完的文章记录
         students: ["张三","李四"]
         reciteLog: { "张三": { "en_a1": "2026-12-08", ... } }
      */
      students: [],
      reciteLog: {},
    };
    this.save();
  },

  /* 记录一次行为，返回新解锁成就 */
  track(action, payload = {}) {
    const me = this.current();
    if (!me) return [];
    const s = me.stats;
    const today = new Date().toISOString().slice(0, 10);

    switch (action) {
      case "login": {
        if (!s.loginDays.includes(today)) {
          s.loginDays.push(today);
          // 连击天数：若昨天有记录则延续，否则重新计为 1
          const y = new Date(Date.now() - 864e5).toISOString().slice(0, 10);
          s.streak = s.loginDays.includes(y) ? (s.streak || 1) + 1 : 1;
        }
        break;
      }
      case "word": s.wordsLearned.push(payload.key); break;
      case "quiz":
        s.quizAnswered++;
        if (payload.correct) {
          s.quizCorrect++;
          // 当日连击
          if (s._today !== today) { s._today = today; s.dayStreak = 0; }
          s.dayStreak = (s.dayStreak || 0) + 1;
        } else {
          s.dayStreak = 0;
        }
        /* 按语言单独统计（升级判定用，避免跨语言串数据） */
        if (payload.lang) {
          s.quizByLang = s.quizByLang || {};
          s.quizByLang[payload.lang] = s.quizByLang[payload.lang] || { answered: 0, correct: 0 };
          s.quizByLang[payload.lang].answered++;
          if (payload.correct) s.quizByLang[payload.lang].correct++;
        }
        break;
      case "speak": s.speakDone++; break;
      case "listen": s.listenDone++; break;
      case "unlock_level":
        me.progress[payload.lang] = payload.level;
        break;
      case "post":
        me.stats.posts.push({ content: payload.content, lang: payload.lang, likes: 0, date: today, likedBy: [] });
        break;
      case "post_like":
        // payload: {owner, idx}
        break;
    }

    this.save();
    return this.checkAchievements(me);
  },

  /* 成就检测 */
  checkAchievements(me) {
    const s = me.stats;
    const today = new Date().toISOString().slice(0, 10);
    const unlock = [];
    const has = (id) => me.achievements.includes(id);
    const give = (id) => { if (!has(id)) { me.achievements.push(id); unlock.push(id); } };

    if (me.createdAt) give("first_login");
    if (s.wordsLearned.length >= 10) give("word_10");
    if (s.wordsLearned.length >= 50) give("word_50");
    if ((s.dayStreak || 0) >= 5) give("quiz_streak");
    if (s.speakDone >= 5) give("speak_5");
    if (s.listenDone >= 5) give("listen_5");
    if (s.loginDays.length >= 3) give("day_3");
    if (Object.keys(me.progress || {}).length >= 2) give("lang_2");
    Object.values(me.progress || {}).forEach(lv => { if (lv === "B1" || LEVELS.findIndex(l => l.id === lv) >= 2) give("b1_unlock"); });
    if (s.posts.length >= 1) give("post_first");
    if ((s.likesReceived || 0) >= 50) give("post_like_50");

    this.save();
    return unlock;
  },
};

/* ---------- 工具 ---------- */
const $ = (sel) => document.querySelector(sel);
const mainView = $("#mainView");

/* HTML 转义：所有用户输入拼进 innerHTML 前必须过一遍，防 XSS */
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

function toast(msg) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  $("#toast").appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

function showAchievement(unlockIds) {
  unlockIds.forEach((id, i) => {
    const ach = ACHIEVEMENTS.find(a => a.id === id);
    if (!ach) return;
    setTimeout(() => {
      $("#achPopIcon").textContent = ach.icon;
      $("#achPopName").textContent = ach.name;
      $("#achPopDesc").textContent = ach.desc;
      $("#achievementModal").classList.remove("hidden");
    }, 400 * i);
  });
}
$("#achPopClose")?.addEventListener("click", () => $("#achievementModal").classList.add("hidden"));

/* 语音合成（口语跟读） */
function speak(text, langCode) {
  if (!("speechSynthesis" in window)) { toast("当前浏览器不支持语音合成"); return; }
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = langCode;
  u.rate = 0.9;
  speechSynthesis.speak(u);
}

/* 学习路径：根据已掌握等级，推荐下一步 */
function recommendLevel(currentLevelIdx) {
  // 当前已解锁最高索引 -> 下一个等级
  const next = currentLevelIdx + 1;
  return next < LEVELS.length ? LEVELS[next] : LEVELS[LEVELS.length - 1];
}
function currentLevelIdx(lang) {
  const me = Store.current();
  const lv = me?.progress?.[lang] || "A1";
  return Math.max(0, LEVELS.findIndex(l => l.id === lv));
}

/* ---------- 路由 ---------- */
const Router = {
  route: "home",
  go(route) {
    this.route = route;
    document.querySelectorAll(".nav-link").forEach(a =>
      a.classList.toggle("active", a.dataset.nav === route)
    );
    render();
    window.scrollTo({ top: 0 });
  },
};

/* ============================================================
   视图渲染
   ============================================================ */

function render() {
  renderNavUser();
  const me = Store.current();
  if (!me) { renderAuth(); return; }
  // 已登录
  switch (Router.route) {
    case "home":         renderHome(); break;
    case "courses":      renderCourses(); break;
    case "learn":        renderLearnHub(); break;
    case "progress":     renderProgress(); break;
    case "recite":       renderRecite(); break;
    case "teacher":      renderTeacher(); break;
    case "community":   renderCommunity(); break;
    case "achievements": renderAchievements(); break;
    default:             renderHome();
  }
}

/* ---------- 导航右侧 ---------- */
function renderNavUser() {
  const me = Store.current();
  const box = $("#navUser");
  if (!me) {
    box.innerHTML = `<button class="btn" id="navToLogin">${I18n.t("auth.login")} / ${I18n.t("auth.register")}</button>`;
    $("#navToLogin").onclick = () => Router.go("home");
    return;
  }
  box.innerHTML = `
    <div style="display:flex;align-items:center;gap:10px">
      <div class="avatar" title="${esc(me.username)}">${esc(me.username[0].toUpperCase())}</div>
      <span style="font-size:14px">${esc(me.username)}</span>
      <button class="btn-ghost btn" id="logoutBtn">${I18n.t("auth.logout")}</button>
    </div>`;
  $("#logoutBtn").onclick = () => {
    Store.session = null;
    Store.saveSession();
    toast("已退出登录");
    Router.go("home");
  };
}

/* ---------- 登录 / 注册 ---------- */
let authMode = "login";
function renderAuth() {
  mainView.innerHTML = `
  <div class="auth-wrap">
    <div class="auth-card">
      <h2>${authMode === "login" ? (I18n.current === "en" ? "Welcome back 👋" : I18n.current === "ja" ? "おかえりなさい 👋" : "欢迎回来 👋") : I18n.t("auth.registerTitle")}</h2>
      <p class="sub">${authMode === "login" ? (I18n.current === "en" ? "Login to continue your language journey" : I18n.current === "ja" ? "ログインして学習を続けましょう" : "登录继续你的语言学习之旅") : (I18n.current === "en" ? "Join LinguaSphere, start immersive learning" : I18n.current === "ja" ? "LinguaSphereに参加して、没入型学習を始めましょう" : "加入 LinguaSphere，开启多语种沉浸学习")}</p>
      <div class="field">
        <label>${I18n.t("auth.username")}</label>
        <input id="auUser" placeholder="${I18n.current === "en" ? "Pick a username" : I18n.current === "ja" ? "ユーザー名を入力" : "给自己起个名字"}" maxlength="20">
      </div>
      <div class="field">
        <label>${I18n.t("auth.password")}</label>
        <input id="auPass" type="password" placeholder="${I18n.current === "en" ? "At least 4 chars" : I18n.current === "ja" ? "4文字以上" : "至少 4 位"}">
      </div>
      ${authMode === "register" ? `
      <div class="field">
        <label>${I18n.t("auth.preferLang")}</label>
        <select id="auLang">
          ${LANGS.map(l => `<option value="${l.code}">${l.flag} ${l.name}</option>`).join("")}
        </select>
      </div>` : ""}
      <button class="btn btn-primary btn-lg" style="width:100%" id="auSubmit">
        ${authMode === "login" ? I18n.t("auth.loginBtn") : I18n.t("auth.registerBtn")}
      </button>
      <p class="auth-switch">
        ${authMode === "login" ? (I18n.current === "en" ? "No account yet? " : I18n.current === "ja" ? "アカウントがない方は " : "还没有账号？") : (I18n.current === "en" ? "Already have an account? " : I18n.current === "ja" ? "すでにアカウントをお持ちの方は " : "已有账号？")}
        <a id="auSwitch">${authMode === "login" ? I18n.t("auth.register") : I18n.t("auth.login")}</a>
      </p>
    </div>
  </div>`;

  $("#auSwitch").onclick = () => { authMode = authMode === "login" ? "register" : "login"; render(); };
  $("#auSubmit").onclick = submitAuth;
  $("#auPass").addEventListener("keydown", e => { if (e.key === "Enter") submitAuth(); });
}

function submitAuth() {
  const u = $("#auUser").value.trim();
  const p = $("#auPass").value.trim();
  if (!u || !p) return toast("请填写用户名和密码");
  if (authMode === "register") {
    if (Store.users[u]) return toast("该用户名已被占用");
    if (p.length < 4) return toast("密码至少 4 位");
    const lang = $("#auLang").value;
    Store.initProfile({ username: u, password: p, preferLang: lang });
    Store.session = { username: u };
    Store.saveSession();
    Store.track("login");
    toast(`欢迎，${u}！已为你规划 ${LANGS.find(l => l.code === lang).name} 学习路径`);
  } else {
    const rec = Store.users[u];
    if (!rec || rec.password !== p) return toast("用户名或密码错误");
    Store.session = { username: u };
    Store.saveSession();
    const unlocked = Store.track("login");
    toast(`欢迎回来，${u}！`);
    showAchievement(unlocked);
  }
  Router.go("home");
  /* 首次登录/注册时弹出使用引导 */
  const cur = Store.current();
  if (cur && !cur.stats.guideShown) { cur.stats.guideShown = true; Store.save(); setTimeout(showGuide, 400); }
}

/* ---------- 使用引导弹窗（首次进入自动弹出，也可随时从首页打开） ---------- */
function showGuide() {
  const old = $("#guideModal"); if (old) old.remove();
  const items = [
    ["🎓 分级课程", "切换语言（英/日/韩），从 A1 逐级解锁。某等级做满 3 题且正确率≥60% 自动升到下一级，数据按语言独立统计。"],
    ["🃏 单词记忆", "「学习模块 → 单词」：点击卡片翻转看释义，会的点「已掌握」，不会的继续刷。"],
    ["🧩 语法练习", "「学习模块 → 语法」：四选一选择题，答错会自动进错题记忆，可反复练。"],
    ["🎤 口语跟读", "「学习模块 → 口语」：先点喇叭听标准发音，再点录音按钮跟读，停止后可左右对比回放。录音中切走页面会自动停止。"],
    ["🎧 听力训练", "「学习模块 → 听力」：点喇叭听句子，从 4 个翻译里选出正确含义。"],
    ["📊 进度追踪", "「进度」页查看单词数、正确率、跟读/听力次数，以及 24 天学习热力图（有登录的天才会点亮）。"],
    ["📝 背诵打卡", "「背诵打卡」页：老师先在「学生名单」添加学生，然后在学生×文章矩阵里点单元格 = 记录该生背完此文，再点一次撤销。"],
    ["🧑‍🏫 教师后台", "查看全班背诵明细表、导出 CSV、生成学习周报（可打印存 PDF）；「导出班级数据」生成 JSON 发给学生，学生「导入班级数据」即可合并查看。"],
    ["👥 社区成就", "「社区」发帖/点赞，「成就」页查看已解锁的徽章，共 11 个等你收集。"],
  ];
  const box = document.createElement("div");
  box.id = "guideModal";
  box.style.cssText = "position:fixed;inset:0;background:rgba(20,20,40,.55);display:flex;align-items:center;justify-content:center;z-index:9999;padding:16px";
  box.innerHTML = `
    <div style="background:#fff;border-radius:16px;max-width:560px;width:100%;max-height:85vh;overflow-y:auto;padding:24px;box-shadow:0 20px 60px rgba(0,0,0,.3)">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <h2 style="margin:0">👋 欢迎使用 LinguaSphere</h2>
        <button id="guideClose" style="border:none;background:none;font-size:22px;cursor:pointer">✕</button>
      </div>
      <p style="color:#666;margin:0 0 16px;font-size:14px">30 秒了解各功能怎么用 👇</p>
      ${items.map(([t, d]) => `
        <div style="padding:12px 0;border-bottom:1px solid #f0f0f0">
          <div style="font-weight:600;margin-bottom:4px">${t}</div>
          <div style="font-size:13px;color:#555;line-height:1.6">${d}</div>
        </div>`).join("")}
      <button id="guideOk" style="margin-top:16px;width:100%;padding:12px;border:none;border-radius:10px;background:linear-gradient(135deg,#FF6B6B,#FFB347);color:#fff;font-size:15px;font-weight:600;cursor:pointer">开始学习 🚀</button>
    </div>`;
  document.body.appendChild(box);
  const close = () => box.remove();
  box.querySelector("#guideClose").onclick = close;
  box.querySelector("#guideOk").onclick = close;
  box.onclick = e => { if (e.target === box) close(); };
}

/* ---------- 首页 ---------- */
function renderHome() {
  const me = Store.current();
  const s = me.stats;
  const prefer = LANGS.find(l => l.code === me.preferLang);

  mainView.innerHTML = `
    <section class="hero">
      <h1>${I18n.t("auth.welcome")}${esc(me.username)}${I18n.t("auth.welcomeSuffix")}</h1>
      <p>${I18n.current === "en" ? "Immersive platform: graded courses + 4 interactive modules + progress tracking. Start with " : I18n.current === "ja" ? "没入型プラットフォーム：レベル別コース＋4つのモジュール。まずは " : "沉浸式多语种学习平台：分级课程 + 四大互动模块 + 进度追踪。建议从 "}${prefer.flag} ${prefer.name}${I18n.current === "zh" ? " 开始。" : ""}</p>
      <div class="hero-actions">
        <button class="btn btn-lg" id="heroStart">${I18n.current === "en" ? "Start today" : I18n.current === "ja" ? "今日の学習を開始" : "开始今日学习"}</button>
        <button class="btn btn-lg btn-ghost" id="heroPath">${I18n.current === "en" ? "View recommended path" : I18n.current === "ja" ? "おすすめパスを見る" : "查看个性化路径"}</button>
        <button class="btn btn-lg btn-ghost" id="heroGuide">${I18n.t("home.guideBtn")}</button>
      </div>
    </section>

    <div class="quick-grid">
      <div class="quick-card" data-g="learn">
        <div class="q-icon">🎴</div><h3>${I18n.t("learn.words")}</h3>
        <p>${I18n.current === "en" ? "Flip cards, spaced repetition" : I18n.current === "ja" ? "カードをめくって暗記" : "翻转卡片，间隔重复巩固词汇"}</p>
      </div>
      <div class="quick-card" data-g="learn">
        <div class="q-icon">🧩</div><h3>${I18n.t("learn.grammar")}</h3>
        <p>${I18n.current === "en" ? "Quizzes with explanations" : I18n.current === "ja" ? "解説付き文法問題" : "选择+解析，攻克语法难点"}</p>
      </div>
      <div class="quick-card" data-g="learn">
        <div class="q-icon">🎤</div><h3>${I18n.t("learn.speak")}</h3>
        <p>${I18n.current === "en" ? "Listen & imitate" : I18n.current === "ja" ? "音声を聞いて真似する" : "语音合成示范，开口模仿"}</p>
      </div>
      <div class="quick-card" data-g="learn">
        <div class="q-icon">🎧</div><h3>${I18n.t("learn.listen")}</h3>
        <p>${I18n.current === "en" ? "Listen & choose meaning" : I18n.current === "ja" ? "聞いて意味を選ぶ" : "听句选义，磨出耳朵"}</p>
      </div>
    </div>

    <section class="section">
      <div class="section-head"><h2>${I18n.current === "en" ? "Your Overview" : I18n.current === "ja" ? "あなたの概要" : "你的概览"}</h2><small>${I18n.current === "en" ? "Live data" : I18n.current === "ja" ? "リアルタイム" : "实时数据"}</small></div>
      <div class="stat-grid">
        <div class="stat-card"><div class="num">${s.wordsLearned.length}</div><div class="lbl">${I18n.t("progress.wordsLearned")}</div></div>
        <div class="stat-card"><div class="num">${s.quizAnswered}</div><div class="lbl">${I18n.current === "en" ? "Quiz count" : I18n.current === "ja" ? "問題数" : "语法题数"}</div></div>
        <div class="stat-card"><div class="num">${s.speakDone}</div><div class="lbl">${I18n.t("progress.speakCount")}</div></div>
        <div class="stat-card"><div class="num">${s.listenDone}</div><div class="lbl">${I18n.t("progress.listenCount")}</div></div>
        <div class="stat-card"><div class="num">${s.loginDays.length}</div><div class="lbl">${I18n.current === "en" ? "Day streak" : I18n.current === "ja" ? "連続日数" : "坚持天数"}</div></div>
      </div>
    </section>

    <section class="section">
      <div class="section-head"><h2>${I18n.t("home.recommend")}</h2><small>${I18n.current === "en" ? "Based on your level" : I18n.current === "ja" ? "習熟度に基づく" : "基于你的掌握情况"}</small></div>
      ${renderPathBox(me)}
    </section>
  `;

  $("#heroStart").onclick = () => Router.go("learn");
  $("#heroPath").onclick = () => Router.go("courses");
  $("#heroGuide").onclick = showGuide;
  document.querySelectorAll(".quick-card").forEach(c =>
    c.onclick = () => Router.go(c.dataset.g)
  );
}

/* 个性化推荐盒子 */
function renderPathBox(me) {
  const items = LANGS.map(l => {
    const idx = currentLevelIdx(l.code);
    const next = recommendLevel(idx);
    const masteredPct = Math.round(((idx + 1) / LEVELS.length) * 100);
    return `
      <div class="bar-row">
        <div class="bar-lbl">
          <span>${l.flag} <b>${l.name}</b> · 当前 ${LEVELS[idx].id}（${LEVELS[idx].name}）</span>
          <span>推荐下一阶段：${next.id} ${next.name}</span>
        </div>
        <div class="progress-bar"><div class="progress-fill" style="width:${masteredPct}%"></div></div>
      </div>`;
  }).join("");
  return `<div class="panel">${items}
    <p style="margin-top:12px;color:var(--ink-soft);font-size:13.5px">
      💡 推荐逻辑：当你在某语种累计完成 ≥ 3 个语法练习并正确率 ≥ 60%，系统自动解锁下一级别课程。
    </p></div>`;
}

/* ---------- 课程页 ---------- */
let selectedLang = null;
function renderCourses() {
  const me = Store.current();
  mainView.innerHTML = `
    <section class="section">
      <div class="section-head"><h2>选择语言</h2><small>3 门主流语言 × 6 个 CEFR 等级</small></div>
      <div class="lang-grid">
        ${LANGS.map(l => {
          const idx = currentLevelIdx(l.code);
          const mastered = Math.round(((idx + 1) / LEVELS.length) * 100);
          return `
          <div class="lang-card" data-lang="${l.code}">
            <div class="lang-banner" style="background:${l.banner}">${l.flag}</div>
            <div class="lang-body">
              <h3>${l.name}</h3>
              <p class="lang-meta">已解锁：${LEVELS[idx].id} ${LEVELS[idx].name}</p>
              <div class="progress-bar"><div class="progress-fill" style="width:${mastered}%"></div></div>
              <div class="lang-progress-row"><span>整体进度 ${mastered}%</span><span>共 ${LEVELS.length} 级</span></div>
            </div>
          </div>`;
        }).join("")}
      </div>
    </section>

    <section class="section" id="levelSection"></section>
  `;
  document.querySelectorAll(".lang-card").forEach(c =>
    c.onclick = () => { selectedLang = c.dataset.lang; renderLevelSection(); }
  );
}

function renderLevelSection() {
  const l = LANGS.find(x => x.code === selectedLang);
  const idx = currentLevelIdx(selectedLang);
  $("#levelSection").innerHTML = `
    <div class="section-head"><h2>${l.flag} ${l.name} · 分级课程</h2>
      <button class="btn-ghost btn" id="closeLang">收起</button></div>
    <div class="lang-grid">
      ${LEVELS.map((lv, i) => {
        const locked = i > idx;
        return `
        <div class="lang-card" style="${locked ? "filter:grayscale(1);opacity:.6" : ""}"
             data-level="${lv.id}">
          <div class="lang-banner" style="background:${locked ? "#9aa4bf" : l.banner};font-size:34px">
            ${locked ? "🔒" : lv.id}
          </div>
          <div class="lang-body">
            <h3>${lv.id} · ${lv.name}</h3>
            <p class="lang-meta">${lv.desc}</p>
            ${locked
              ? `<button class="btn" disabled style="width:100%">请先通过上一级</button>`
              : `<button class="btn btn-primary" style="width:100%">进入此级别</button>`}
          </div>
        </div>`;
      }).join("")}
    </div>
  `;
  $("#closeLang").onclick = () => { selectedLang = null; renderCourses(); };
  document.querySelectorAll(".lang-card[data-level]").forEach(c => {
    const btn = c.querySelector("button");
    if (btn && !btn.disabled) btn.onclick = () => {
      goLesson(selectedLang, c.dataset.level);
    };
  });
}

/* ---------- 学习模块中心 ---------- */
let learnLang = "en";
let learnModule = "word";
function renderLearnHub() {
  const me = Store.current();
  mainView.innerHTML = `
    <section class="section">
      <div class="section-head"><h2>互动学习模块</h2>
        <small>选择语言 → 选择模块 → 开始练习</small></div>

      <div class="panel">
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px">
          ${LANGS.map(l => `
            <button class="btn ${learnLang === l.code ? "btn-primary" : "btn-ghost"}" data-ll="${l.code}">
              ${l.flag} ${l.name}
            </button>`).join("")}
        </div>

        <div class="module-tabs">
          ${[["word","🎴 单词记忆"],["quiz","🧩 语法练习"],["speak","🎤 口语跟读"],["listen","🎧 听力训练"]]
            .map(([k, v]) => `<button class="module-tab ${learnModule === k ? "active" : ""}" data-mod="${k}">${v}</button>`)
            .join("")}
        </div>

        <div id="moduleBody" style="min-height:300px"></div>
      </div>
    </section>
  `;

  document.querySelectorAll("[data-ll]").forEach(b => b.onclick = () => {
    learnLang = b.dataset.ll; switchRecIfActive(); render();
  });
  document.querySelectorAll(".module-tab").forEach(t => t.onclick = () => {
    learnModule = t.dataset.mod; switchRecIfActive(); render();
  });

  renderModuleBody();
}

/* 模块内渲染分发 */
function renderModuleBody() {
  const body = $("#moduleBody");
  if (!body) return;
  if (learnModule === "word") renderWordModule(body);
  else if (learnModule === "quiz") renderQuizModule(body);
  else if (learnModule === "speak") renderSpeakModule(body);
  else if (learnModule === "listen") renderListenModule(body);
}

/* ---- 1. 单词记忆 ---- */
function renderWordModule(body) {
  const lv = LEVELS[currentLevelIdx(learnLang)];
  const list = (VOCAB[learnLang]?.[lv.id]) || VOCAB[learnLang]?.A1 || [];
  if (!list.length) { body.innerHTML = "<p>该等级暂未开放单词库，去课程页升级吧。</p>"; return; }
  const me = Store.current();
  const idx = me._wIdx?.[learnLang] ?? 0;
  const item = list[idx % list.length];

  body.innerHTML = `
    <div class="quiz-meta">
      <span class="pill">${LANGS.find(l => l.code === learnLang).flag} ${lv.id}</span>
      <span class="pill">第 ${(idx % list.length) + 1} / ${list.length} 张</span>
      <span class="pill">已累计 ${me.stats.wordsLearned.length} 词</span>
    </div>
    <div class="flashcard" id="flash">
      <div class="flashcard-inner">
        <div class="flash-face front">
          <div class="flash-word">${item.w}</div>
          <div class="flash-sub">/ ${item.p} · 点击翻面看释义</div>
        </div>
        <div class="flash-face back">
          <div class="flash-word" style="font-size:26px">${item.m}</div>
          <div class="flash-sub">${item.ex}</div>
        </div>
      </div>
    </div>
    <div style="display:flex;gap:10px;justify-content:center">
      <button class="btn" id="wKnow">😎 记住了</button>
      <button class="btn btn-primary" id="wNext">下一张 →</button>
    </div>
  `;

  $("#flash").onclick = () => $("#flash").classList.toggle("flipped");

  const next = () => {
    const key = `${learnLang}:${lv.id}:${item.w}`;
    const unlocked = Store.track("word", { key });
    showAchievement(unlocked);
    me._wIdx = me._wIdx || {};
    me._wIdx[learnLang] = (idx + 1) % list.length;
    localStorage.setItem(Store.KEY, JSON.stringify(Store.users));
    render();
  };
  $("#wNext").onclick = next;
  $("#wKnow").onclick = () => { toast("已加入你的“已掌握”列表"); next(); };
}

/* ---- 2. 语法练习 ---- */
let quizState = {};
function renderQuizModule(body) {
  const lv = LEVELS[currentLevelIdx(learnLang)];
  const list = GRAMMAR_QUIZ[learnLang]?.[lv.id] || GRAMMAR_QUIZ[learnLang]?.A1 || [];
  if (!list.length) { body.innerHTML = "<p>该等级暂无语法题，先去低一级打基础吧。</p>"; return; }

  const me = Store.current();
  const qi = quizState[learnLang]?.idx ?? 0;
  const item = list[qi % list.length];

  body.innerHTML = `
    <div class="quiz-meta">
      <span class="pill">${LANGS.find(l => l.code === learnLang).flag} ${lv.id}</span>
      <span class="pill">正确率 ${me.stats.quizAnswered ? Math.round(me.stats.quizCorrect / me.stats.quizAnswered * 100) : 0}%</span>
      <span class="pill ${(me.stats.dayStreak || 0) >= 3 ? "hp" : ""}">🔥 连对 ${me.stats.dayStreak || 0}</span>
    </div>
    <h3 style="font-size:17px;margin-bottom:14px">${item.q}</h3>
    <div id="opts">
      ${item.opts.map((o, i) => `<button class="option-btn" data-i="${i}">${String.fromCharCode(65 + i)}. ${o}</button>`).join("")}
    </div>
    <div id="quizFeed" style="margin-top:14px;min-height:50px"></div>
  `;

  document.querySelectorAll("#opts .option-btn").forEach(b => {
    b.onclick = () => {
      const chosen = +b.dataset.i;
      const correct = chosen === item.ans;
      document.querySelectorAll("#opts .option-btn").forEach(x => {
        x.disabled = true;
        if (+x.dataset.i === item.ans) x.classList.add("correct");
        else if (+x.dataset.i === chosen && !correct) x.classList.add("wrong");
      });
      $("#quizFeed").innerHTML = correct
        ? `<div class="panel" style="padding:12px"><b style="color:var(--success)">✅ 回答正确！</b><p style="font-size:13.5px;color:var(--ink-soft);margin-top:4px">${item.note}</p></div>
           <button class="btn btn-primary" style="margin-top:10px" id="qNext">下一题 →</button>`
        : `<div class="panel" style="padding:12px"><b style="color:var(--danger)">❌ 再想想</b><p style="font-size:13.5px;color:var(--ink-soft);margin-top:4px">${item.note}</p></div>
           <button class="btn btn-primary" style="margin-top:10px" id="qNext">下一题 →</button>`;

      const unlocked = Store.track("quiz", { correct, lang: learnLang });
      showAchievement(unlocked);

      /* 升级判定：某语种累计正确完成 ≥ 3 题且本等级就是当前等级，尝试升级 */
      maybePromoteLevel(learnLang);

      $("#qNext").onclick = () => {
        quizState[learnLang] = { idx: (qi + 1) % list.length };
        render();
      };
    };
  });
}

/* 升级规则（个性化路径推荐引擎）
   关键：按当前语种单独统计答题数/正确率，避免英语数据污染日语升级判定 */
function maybePromoteLevel(lang) {
  const me = Store.current();
  const idx = currentLevelIdx(lang);
  if (idx >= LEVELS.length - 1) return;
  const byLang = (me.stats.quizByLang || {})[lang];
  /* 该语种累计答题 >= 3 且该语种正确率 >= 60% */
  if (byLang && byLang.answered >= 3 && byLang.correct / byLang.answered >= 0.6) {
    const nextLv = LEVELS[idx + 1].id;
    if (me.progress[lang] !== nextLv) {
      me.progress[lang] = nextLv;
      Store.save();
      setTimeout(() => {
        toast(`🎉 恭喜！已为你解锁 ${LANGS.find(l => l.code === lang).name} 的 ${nextLv} 等级`);
        showAchievement(Store.checkAchievements(me));
      }, 600);
    }
  }
}

/* ---- 3. 口语跟读 ---- */
/* 录音模块全局状态（避免切句时残留 recorder） */
let rec = { recorder: null, stream: null, chunks: [], url: null, recording: false, boundKey: null };

/* 统一释放录音资源：停止 recorder、关闭麦克风、清掉 blob URL */
function releaseRec(clearUrl = true) {
  try { rec.recorder?.stop(); } catch (e) {}   /* 触发 onstop 走丢弃分支 */
  try { rec.stream?.getTracks().forEach(t => t.stop()); } catch (e) {}
  rec.stream = null;
  rec.recorder = null;
  rec.recording = false;
  if (clearUrl) {
    if (rec.url) { try { URL.revokeObjectURL(rec.url); } catch (e) {} }
    rec.url = null;
    rec.chunks = [];
    rec.boundKey = null;
  }
}

/* 切换语言/模块时，若正在录音则提示并安全停止 */
function switchRecIfActive() {
  if (rec.recording) {
    try { rec.recorder?.stop(); } catch (e) {}
    releaseRec(true);
    toast("已自动停止录音（切出了口语跟读）");
  }
}

function renderSpeakModule(body) {
  const lines = SPEAK_LINES[learnLang] || SPEAK_LINES.en;
  const me = Store.current();
  const si = me._sIdx?.[learnLang] ?? 0;
  const item = lines[si % lines.length];
  const lang = LANGS.find(l => l.code === learnLang).speechLang;
  const micOk = !!(navigator.mediaDevices && window.MediaRecorder);
  /* 当前句子唯一标识：语言+句子序号 */
  const myKey = `${learnLang}#${si}`;
  /* 若录音绑定的不是当前句子（切了句/切了语言），先清空旧录音 */
  if (rec.boundKey !== myKey) releaseRec(true);

  body.innerHTML = `
    <div class="quiz-meta"><span class="pill">${LANGS.find(l => l.code === learnLang).flag} 跟读 · 录音对比</span>
      <span class="pill">已跟读 ${me.stats.speakDone} 句</span></div>
    <div class="speak-box">
      <div style="font-size:13px;color:var(--ink-soft)">三步：① 听示范 → ② 点录音跟读 → ③ 回放对比</div>
      <div class="speak-sentence">${item.s}</div>
      <div class="speak-trans">${item.t}</div>

      <div class="compare-row">
        <div class="compare-col">
          <div class="compare-label">🔊 标准示范</div>
          <button class="btn btn-primary" id="playTts">播放示范</button>
        </div>
        <div class="vs">VS</div>
        <div class="compare-col">
          <div class="compare-label">🎙 你的录音</div>
          <button class="round-btn" id="toggleRec" title="点击开始/停止录音">${rec.recording ? "⏺" : "🎤"}</button>
          <audio id="myPlayback" controls style="width:100%;margin-top:8px;${rec.url ? "display:block" : "display:none"}" ${rec.url ? `src="${rec.url}"` : ""}></audio>
        </div>
      </div>

      <div id="recStatus" class="rec-status">${rec.recording ? "🔴 录音中… 再点一次停止" : (rec.url ? "✅ 已录好，点上方播放器回听" : (micOk ? "点击 🎤 开始录你的跟读" : "⚠️ 当前环境不支持麦克风录音（需要 HTTPS 或 localhost）"))}</div>

      <div style="margin-top:14px;display:flex;gap:10px;justify-content:center;flex-wrap:wrap">
        <button class="btn btn-success" id="markSpeakDone">✅ 我读好了，记录</button>
        <button class="btn" id="sNext">下一句 →</button>
      </div>
    </div>
  `;

  /* 播放示范 */
  $("#playTts").onclick = () => speak(item.s, lang);

  /* 录音开关 */
  const toggle = $("#toggleRec");
  toggle.onclick = async () => {
    if (!micOk) return toast("当前浏览器/环境不支持录音");
    if (!rec.recording) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        rec.chunks = [];
        rec.stream = stream;
        rec.boundKey = myKey;               /* 绑定到当前句子 */
        rec.recorder = new MediaRecorder(stream);
        rec.recorder.ondataavailable = e => { if (e.data.size) rec.chunks.push(e.data); };
        rec.recorder.onstop = () => {
          /* 先释放麦克风，无论如何都要关 */
          try { rec.stream?.getTracks().forEach(t => t.stop()); } catch (e) {}
          rec.stream = null;
          rec.recording = false;
          /* 只有当 recorder 仍绑定当前句子时，才保留录音并刷新；
             若已切句/切走，则静默丢弃这段录音，避免错配 */
          if (rec.boundKey === myKey) {
            if (rec.url) URL.revokeObjectURL(rec.url);
            rec.url = URL.createObjectURL(new Blob(rec.chunks, { type: "audio/webm" }));
            /* 仅当当前仍在口语跟读模块时才刷新，避免切到别的 tab 被意外重置 */
            if (Router.route === "learn" && learnModule === "speak") render();
          } else {
            rec.chunks = [];
          }
        };
        rec.recorder.start();
        rec.recording = true;
        render();
      } catch (err) {
        toast("无法访问麦克风：" + err.message);
        releaseRec(true);
      }
    } else {
      rec.recorder?.stop();
    }
  };

  /* 记录完成 */
  $("#markSpeakDone").onclick = () => {
    if (rec.recording) return toast("请先停止录音再记录");
    const unlocked = Store.track("speak");
    showAchievement(unlocked);
    toast("已记录一次跟读 ✅");
  };

  /* 下一句 */
  $("#sNext").onclick = () => {
    /* 统一释放：releaseRec 内部会停 recorder + 关麦克风 + 置空 boundKey */
    releaseRec(true);
    me._sIdx = me._sIdx || {};
    me._sIdx[learnLang] = (si + 1) % lines.length;
    Store.save();
    render();
  };
}

/* ---- 4. 听力训练 ---- */
function renderListenModule(body) {
  const lines = SPEAK_LINES[learnLang] || SPEAK_LINES.en;
  const me = Store.current();
  const li = me._lIdx?.[learnLang] ?? 0;
  const item = lines[li % lines.length];
  const lang = LANGS.find(l => l.code === learnLang).speechLang;

  /* 生成 4 个选项（正确 + 3 个干扰）。
     注意：每语言翻译池只有 3 条，若强行凑 4 个「不同」值会死循环，
     所以干扰项按「先去重、不够再允许重复」填充 */
  const pool = lines.map(x => x.t);
  const correct = item.t;
  const distractors = pool.filter(t => t !== correct);
  const opts = [correct];
  /* 先用不重复的干扰项 */
  for (const d of distractors) { if (opts.length < 4) opts.push(d); }
  /* 仍不足 4 个，则随机补允许重复（仅当池极小时才发生） */
  while (opts.length < 4) { opts.push(distractors[Math.floor(Math.random() * distractors.length)]); }
  opts.sort(() => Math.random() - 0.5);

  body.innerHTML = `
    <div class="quiz-meta"><span class="pill">${LANGS.find(l => l.code === learnLang).flag} 听力</span>
      <span class="pill">已完成 ${me.stats.listenDone} 次</span></div>
    <div class="audio-row">
      <button class="btn btn-primary" id="lPlay">▶️ 播放句子</button>
      <span style="font-size:13px;color:var(--ink-soft)">点击播放，然后选出你听到的中文意思</span>
    </div>
    <h3 style="font-size:16px;margin:14px 0 8px">你听到的句子是什么意思？</h3>
    <div id="lOpts">
      ${opts.map(o => `<button class="option-btn" data-t="${o}">${o}</button>`).join("")}
    </div>
    <div id="lFeed" style="margin-top:12px"></div>
  `;

  $("#lPlay").onclick = () => speak(item.s, lang);
  document.querySelectorAll("#lOpts .option-btn").forEach(b => {
    b.onclick = () => {
      const ok = b.dataset.t === correct;
      document.querySelectorAll("#lOpts .option-btn").forEach(x => {
        x.disabled = true;
        if (x.dataset.t === correct) x.classList.add("correct");
        else if (x === b && !ok) x.classList.add("wrong");
      });
      const unlocked = Store.track("listen");
      showAchievement(unlocked);
      $("#lFeed").innerHTML = ok
        ? `<b style="color:var(--success)">✅ 听力正确！</b>`
        : `<b style="color:var(--danger)">❌ 正确意思已高亮</b>`;
      setTimeout(() => {
        me._lIdx = me._lIdx || {};
        me._lIdx[learnLang] = (li + 1) % lines.length;
        Store.save();
        render();
      }, 1600);
    };
  });
}

/* ---------- 进度追踪 ---------- */
function renderProgress() {
  const me = Store.current();
  const s = me.stats;
  const acc = s.quizAnswered ? Math.round(s.quizCorrect / s.quizAnswered * 100) : 0;

  /* 生成 24 天热力图：基于真实登录记录，无随机假数据 */
  const today = new Date();
  const heat = [];
  for (let i = 23; i >= 0; i--) {
    const d = new Date(today - i * 864e5);
    const key = d.toISOString().slice(0, 10);
    const active = s.loginDays.includes(key);
    /* 有登录记录的天显示 l2 中度活跃（确定性，不依赖随机数） */
    const level = active ? 2 : 0;
    heat.push(`<div class="heat-cell ${level ? "l" + level : ""}" title="${key}"></div>`);
  }

  mainView.innerHTML = `
    <section class="section">
      <div class="section-head"><h2>学习进度追踪</h2><small>数据会自动保存到本地</small></div>

      <div class="stat-grid">
        <div class="stat-card"><div class="num">${s.wordsLearned.length}</div><div class="lbl">已学单词</div></div>
        <div class="stat-card"><div class="num">${acc}%</div><div class="lbl">语法正确率</div></div>
        <div class="stat-card"><div class="num">${s.speakDone}</div><div class="lbl">跟读次数</div></div>
        <div class="stat-card"><div class="num">${s.listenDone}</div><div class="lbl">听力次数</div></div>
        <div class="stat-card"><div class="num">${s.loginDays.length}</div><div class="lbl">累计学习天数</div></div>
      </div>

      <div class="panel">
        <h3>24 天活跃度</h3>
        <div class="heatmap">${heat.join("")}</div>
        <p style="font-size:12px;color:var(--ink-soft);margin-top:8px">颜色越深表示当天学习越活跃</p>
      </div>

      <div class="panel" style="margin-top:18px">
        <h3>各语种掌握度</h3>
        ${LANGS.map(l => {
          const idx = currentLevelIdx(l.code);
          const pct = Math.round(((idx + 1) / LEVELS.length) * 100);
          return `
          <div class="bar-row">
            <div class="bar-lbl">
              <span>${l.flag} ${l.name}</span>
              <span>${LEVELS[idx].id} · ${pct}%</span>
            </div>
            <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
          </div>`;
        }).join("")}
      </div>
    </section>
  `;
}

/* ---------- 背诵打卡（老师视角的学生背书情况表） ---------- */
let reciteLang = "en";
function renderRecite() {
  const me = Store.current();
  /* 兼容老用户档案：确保背诵相关字段存在 */
  if (!Array.isArray(me.students)) me.students = [];
  if (!me.reciteLog) me.reciteLog = {};
  const articles = RECITE_ARTICLES[reciteLang] || [];
  const students = me.students;
  const log = me.reciteLog;

  mainView.innerHTML = `
    <section class="section">
      <div class="section-head">
        <h2>📖 学生背书打卡表</h2>
        <small>记录每位学生背完了哪篇文章</small>
      </div>

      <!-- 语言切换 -->
      <div class="panel" style="margin-bottom:16px">
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
          <span style="font-size:13.5px;color:var(--ink-soft)">选择语言：</span>
          ${LANGS.map(l => `
            <button class="btn ${reciteLang === l.code ? "btn-primary" : "btn-ghost"}" data-rl="${l.code}">
              ${l.flag} ${l.name}
            </button>`).join("")}
        </div>
      </div>

      <div style="display:grid;grid-template-columns:320px 1fr;gap:18px" class="recite-grid">
        <!-- 左：学生名单管理 -->
        <div class="panel">
          <h3>👥 学生名单（${students.length} 人）</h3>
          <div class="field">
            <input id="newStudent" placeholder="输入学生姓名，回车添加">
          </div>
          <button class="btn btn-primary" id="addStudentBtn" style="width:100%">＋ 添加学生</button>
          <div id="studentList" style="margin-top:14px;max-height:300px;overflow:auto">
            ${students.length === 0
              ? `<p style="color:var(--ink-soft);font-size:13.5px">还没有学生，先在上方添加吧。</p>`
              : students.map((name, i) => `
                <div class="student-row" data-i="${i}">
                  <span>${esc(name)}</span>
                  <button class="mini-del" data-del="${i}" title="删除该学生">✕</button>
                </div>`).join("")}
          </div>
        </div>

        <!-- 右：背诵情况矩阵 -->
        <div class="panel">
          <h3>📋 背诵情况矩阵</h3>
          ${students.length === 0
            ? `<p style="color:var(--ink-soft);font-size:13.5px">添加学生后，这里会出现「学生 × 文章」的打卡表。</p>`
            : `
            <div style="overflow-x:auto">
            <table class="recite-table">
              <thead>
                <tr>
                  <th>学生 ＼ 文章</th>
                  ${articles.map(a => `<th title="${a.text.replace(/"/g,"&quot;")}">${a.title}<br><small>${a.level}</small></th>`).join("")}
                  <th>完成数</th>
                </tr>
              </thead>
              <tbody>
                ${students.map(name => {
                  const rec = log[name] || {};
                  const done = articles.filter(a => rec[a.id]).length;
                  return `
                  <tr>
                    <td class="stu-name">${esc(name)}</td>
                    ${articles.map(a => {
                      const d = rec[a.id];
                      return `<td>
                        <button class="cell-btn ${d ? "done" : ""}"
                                data-stu="${esc(name)}" data-art="${a.id}" title="${d ? "背于 " + d + "，点击撤销" : "点击标记为已背完"}">
                          ${d ? "✅" : "⭕"}
                        </button>
                      </td>`;
                    }).join("")}
                    <td class="done-count">${done} / ${articles.length}</td>
                  </tr>`;
                }).join("")}
              </tbody>
            </table>
            </div>
            <p style="margin-top:10px;font-size:12.5px;color:var(--ink-soft)">
              💡 点击 ⭕ 即标记为该生已背完此文章；点击 ✅ 可撤销。
            </p>`}
        </div>
      </div>

      <!-- 背诵文章详情 -->
      <div class="panel" style="margin-top:18px">
        <h3>📚 当前语言背诵文章列表</h3>
        <div class="article-list">
          ${articles.map(a => `
            <div class="article-card">
              <div class="article-head"><b>${a.title}</b><span class="level-chip">${a.level}</span></div>
              <p class="article-text">${a.text}</p>
              <button class="btn-ghost btn" data-listen="${a.id}">🔊 朗读示范</button>
            </div>`).join("")}
        </div>
      </div>
    </section>
  `;

  /* 语言切换 */
  document.querySelectorAll("[data-rl]").forEach(b => b.onclick = () => {
    reciteLang = b.dataset.rl; renderRecite();
  });

  /* 添加学生 */
  const addStudent = () => {
    const name = $("#newStudent").value.trim();
    if (!name) return;
    if (me.students.includes(name)) return toast("该学生已在名单中");
    me.students.push(name);
    Store.save();
    renderRecite();
  };
  $("#addStudentBtn").onclick = addStudent;
  $("#newStudent").addEventListener("keydown", e => { if (e.key === "Enter") addStudent(); });

  /* 删除学生 */
  document.querySelectorAll("[data-del]").forEach(b => b.onclick = () => {
    const i = +b.dataset.del;
    const name = me.students[i];
    if (!confirm(`确定删除学生「${name}」吗？其背诵记录也将一并删除。`)) return;
    me.students.splice(i, 1);
    delete me.reciteLog[name];
    Store.save();
    renderRecite();
  });

  /* 打卡单元格 */
  document.querySelectorAll(".cell-btn").forEach(b => b.onclick = () => {
    const stu = b.dataset.stu;
    const art = b.dataset.art;
    me.reciteLog[stu] = me.reciteLog[stu] || {};
    if (me.reciteLog[stu][art]) {
      delete me.reciteLog[stu][art];   // 撤销
      toast(`已撤销 ${stu} 的背诵记录`);
    } else {
      me.reciteLog[stu][art] = new Date().toISOString().slice(0, 10);
      toast(`✅ 已记录：${stu} 背完此文`);
    }
    Store.save();
    renderRecite();
  });

  /* 朗读示范 */
  document.querySelectorAll("[data-listen]").forEach(b => b.onclick = () => {
    const art = articles.find(a => a.id === b.dataset.listen);
    if (art) speak(art.text, LANGS.find(l => l.code === reciteLang).speechLang);
  });
}

/* ---------- 教师后台 ---------- */
function renderTeacher() {
  const me = Store.current();
  if (!Array.isArray(me.students)) me.students = [];
  if (!me.reciteLog) me.reciteLog = {};
  const students = me.students;

  /* 汇总每语言每文章总数 */
  const totalByLang = {};
  Object.keys(RECITE_ARTICLES).forEach(lg => totalByLang[lg] = RECITE_ARTICLES[lg].length);

  /* 每学生背诵总数（跨语言） */
  const stuRows = students.map(name => {
    const rec = me.reciteLog[name] || {};
    const doneIds = Object.keys(rec);
    /* 分语言统计 */
    const perLang = {};
    Object.keys(totalByLang).forEach(lg => {
      perLang[lg] = RECITE_ARTICLES[lg].filter(a => rec[a.id]).length;
    });
    const doneTotal = doneIds.length;
    const allTotal = Object.values(totalByLang).reduce((a, b) => a + b, 0);
    const pct = allTotal ? Math.round(doneTotal / allTotal * 100) : 0;
    return { name, doneTotal, allTotal, pct, perLang, lastDate: doneIds.map(id => rec[id]).sort().pop() || "—" };
  });

  /* 班级整体统计 */
  const avgPct = stuRows.length ? Math.round(stuRows.reduce((s, r) => s + r.pct, 0) / stuRows.length) : 0;
  const allDone = stuRows.reduce((s, r) => s + r.doneTotal, 0);

  mainView.innerHTML = `
    <section class="section">
      <div class="section-head">
        <h2>🧑‍🏫 教师后台</h2>
        <small>班级背诵 & 学习情况总览</small>
      </div>

      <div class="stat-grid">
        <div class="stat-card"><div class="num">${students.length}</div><div class="lbl">在册学生</div></div>
        <div class="stat-card"><div class="num">${avgPct}%</div><div class="lbl">班级平均背诵完成度</div></div>
        <div class="stat-card"><div class="num">${allDone}</div><div class="lbl">累计背诵完成次数</div></div>
        <div class="stat-card"><div class="num">${me.stats.loginDays.length}</div><div class="lbl">教师本人活跃天数</div></div>
      </div>

      <div class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px">
          <h3>📊 学生背诵明细表</h3>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn btn-ghost" id="exportCsv">⬇️ 导出 CSV</button>
            <button class="btn btn-ghost" id="genReport">📰 生成学习周报</button>
            <button class="btn btn-ghost" id="exportClass">📤 导出班级数据</button>
            <button class="btn btn-ghost" id="importClass">📥 导入班级数据</button>
          </div>
        </div>
        ${students.length === 0
          ? `<p style="color:var(--ink-soft)">还没有学生。请到「背诵打卡」页先添加学生名单。</p>`
          : `
          <div style="overflow-x:auto">
          <table class="recite-table">
            <thead>
              <tr>
                <th>学生</th>
                ${Object.keys(totalByLang).map(lg => `<th>${LANGS.find(l => l.code === lg).flag} ${LANGS.find(l => l.code === lg).name}<br><small>已背/共</small></th>`).join("")}
                <th>总完成度</th>
                <th>最近背诵日期</th>
              </tr>
            </thead>
            <tbody>
              ${stuRows.map(r => `
                <tr>
                  <td class="stu-name">${esc(r.name)}</td>
                  ${Object.keys(totalByLang).map(lg => `<td>${r.perLang[lg]} / ${totalByLang[lg]}</td>`).join("")}
                  <td>
                    <div style="display:flex;align-items:center;gap:8px;justify-content:center">
                      <div class="progress-bar" style="width:80px"><div class="progress-fill" style="width:${r.pct}%"></div></div>
                      <span style="font-weight:700">${r.pct}%</span>
                    </div>
                  </td>
                  <td style="font-size:12.5px">${r.lastDate}</td>
                </tr>`).join("")}
            </tbody>
          </table>
          </div>`}
      </div>

      <div class="panel" style="margin-top:18px">
        <h3>💡 教学建议（系统自动生成）</h3>
        <ul style="line-height:2;font-size:14px;color:var(--ink)">
          ${stuRows.length === 0 ? `<li>先在「背诵打卡」页添加学生名单。</li>` : ""}
          ${stuRows.some(r => r.pct < 30) ? `<li>⚠️ <b>${stuRows.filter(r => r.pct < 30).map(r => esc(r.name)).join("、")}</b> 背诵完成度不足 30%，建议单独跟进。</li>` : `<li>✅ 所有学生背诵完成度都不低于 30%。</li>`}
          <li>📚 当前共 ${Object.values(totalByLang).reduce((a, b) => a + b, 0)} 篇背诵文章（英/日/韩分级短文）。</li>
          <li>🎤 学生口语跟读录音可在「学习模块 → 口语跟读」中现场回放对比示范。</li>
        </ul>
      </div>
    </section>
  `;

  /* 导出 CSV */
  $("#exportCsv")?.addEventListener("click", () => {
    if (!stuRows.length) return toast("没有可导出的学生数据");
    const header = ["学生", ...Object.keys(totalByLang).map(lg => `${LANGS.find(l => l.code === lg).name}已背`), "总完成度%", "最近背诵日期"];
    const lines = stuRows.map(r => [r.name, ...Object.keys(totalByLang).map(lg => `${r.perLang[lg]}/${totalByLang[lg]}`), r.pct, r.lastDate]);
    /* CSV 字段转义：含逗号/双引号/换行(\r或\n)时包双引号，内部双引号翻倍 */
    const escCsv = v => { const s = String(v ?? ""); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    const csv = [header, ...lines].map(row => row.map(escCsv).join(",")).join("\n");
    const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `班级背诵明细_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    toast("已导出 CSV ✅");
  });

  /* 📤 导出班级数据（JSON 文件，发给学生导入） */
  $("#exportClass")?.addEventListener("click", () => {
    if (!students.length) return toast("没有学生数据可导出");
    const data = {
      version: 1,
      exportDate: new Date().toISOString(),
      students: students,
      reciteLog: me.reciteLog,
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `班级数据_${new Date().toISOString().slice(0,10)}.json`;
    a.click();
    toast("已导出班级数据 JSON ✅，可发给学生导入");
  });

  /* 📥 导入班级数据（学生从教师处拿到的 JSON 文件） */
  $("#importClass")?.addEventListener("click", () => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".json";
    input.onchange = () => {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const data = JSON.parse(reader.result);
          if (!data.students || !Array.isArray(data.students)) {
            return toast("文件格式不对，不是有效的班级数据");
          }
          /* 合并导入：学生名单取并集，背诵记录按"谁背得多"保留 */
          const importedStudents = data.students;
          const importedLog = data.reciteLog || {};

          let addedStu = 0, addedRecite = 0;
          importedStudents.forEach(name => {
            if (!me.students.includes(name)) {
              me.students.push(name);
              addedStu++;
            }
          });
          Object.keys(importedLog).forEach(stu => {
            if (!me.reciteLog[stu]) me.reciteLog[stu] = {};
            Object.keys(importedLog[stu]).forEach(art => {
              if (!me.reciteLog[stu][art]) {
                me.reciteLog[stu][art] = importedLog[stu][art];
                addedRecite++;
              }
            });
          });
          Store.save();
          renderTeacher();
          toast(`导入成功：新增 ${addedStu} 名学生、${addedRecite} 条背诵记录`);
        } catch (e) {
          toast("JSON 解析失败，文件可能已损坏");
        }
      };
      reader.readAsText(file);
    };
    input.click();
  });

  /* 生成学习周报（精美 HTML 卡片，可打印导出 PDF） */
  $("#genReport")?.addEventListener("click", () => {
    if (!stuRows.length) return toast("没有学生数据，无法生成周报");
    const sorted = [...stuRows].sort((a, b) => b.pct - a.pct);
    const top3 = sorted.slice(0, 3);
    const atRisk = sorted.filter(r => r.pct < 30);
    const weekStart = new Date(Date.now() - 6 * 864e5).toISOString().slice(0, 10);
    const weekEnd = new Date().toISOString().slice(0, 10);

    /* 弹出周报卡片 */
    const modal = document.createElement("div");
    modal.className = "report-modal";
    modal.innerHTML = `
      <div class="report-card">
        <div class="report-head">
          <div>
            <h2 style="margin:0;font-size:22px">📰 班级学习周报</h2>
            <p style="margin:4px 0 0;color:#666;font-size:13px">${weekStart} ~ ${weekEnd}</p>
          </div>
          <div style="display:flex;gap:8px">
            <button class="btn btn-ghost" id="reportPrint">🖨️ 打印 / 存 PDF</button>
            <button class="btn btn-ghost" id="reportClose">✕ 关闭</button>
          </div>
        </div>

        <div class="report-stats">
          <div class="report-stat"><b>${students.length}</b><span>在册学生</span></div>
          <div class="report-stat"><b>${avgPct}%</b><span>班级平均完成度</span></div>
          <div class="report-stat"><b>${allDone}</b><span>累计背诵次数</span></div>
          <div class="report-stat"><b>${atRisk.length}</b><span>需关注学生</span></div>
        </div>

        ${top3.length ? `
        <div class="report-section">
          <h3>🌟 本周活跃 Top 3</h3>
          <ol>
            ${top3.map((r, i) => `<li><b>${esc(r.name)}</b> — 背诵完成度 ${r.pct}%（${r.doneTotal}/${r.allTotal}）</li>`).join("")}
          </ol>
        </div>` : ""}

        ${atRisk.length ? `
        <div class="report-section" style="border-left:4px solid #e74c3c;padding-left:12px">
          <h3>⚠️ 需关注（完成度 &lt;30%）</h3>
          <p>${atRisk.map(r => esc(r.name)).join("、")} 的背诵完成度偏低，建议下周重点跟进。</p>
        </div>` : `
        <div class="report-section" style="border-left:4px solid #27ae60;padding-left:12px">
          <h3>✅ 班级整体状态良好</h3>
          <p>所有学生背诵完成度均不低于 30%，继续保持。</p>
        </div>`}

        <div class="report-section">
          <h3>📋 全班级背诵明细</h3>
          <table style="width:100%;border-collapse:collapse;font-size:13px">
            <thead>
              <tr style="background:#f5f7fa">
                <th style="padding:6px;text-align:left">学生</th>
                ${Object.keys(totalByLang).map(lg => `<th style="padding:6px">${LANGS.find(l => l.code === lg).name}</th>`).join("")}
                <th style="padding:6px">完成度</th>
                <th style="padding:6px">最近背诵</th>
              </tr>
            </thead>
            <tbody>
              ${sorted.map(r => `<tr style="border-bottom:1px solid #eee">
                <td style="padding:6px">${esc(r.name)}</td>
                ${Object.keys(totalByLang).map(lg => `<td style="padding:6px;text-align:center">${r.perLang[lg]}/${totalByLang[lg]}</td>`).join("")}
                <td style="padding:6px;text-align:center;font-weight:600">${r.pct}%</td>
                <td style="padding:6px;text-align:center;font-size:12px">${r.lastDate}</td>
              </tr>`).join("")}
            </tbody>
          </table>
        </div>

        <div class="report-footer">
          <p style="font-size:12px;color:#999;margin:0">由 LinguaSphere 多语种学习平台自动生成 · 数据来源于背诵打卡记录</p>
        </div>
      </div>`;

    document.body.appendChild(modal);

    /* 绑定事件 */
    modal.querySelector("#reportClose").onclick = () => modal.remove();
    modal.querySelector("#reportPrint").onclick = () => window.print();
    modal.onclick = (e) => { if (e.target === modal) modal.remove(); };
  });
}

/* ---------- 社区 ---------- */
let communityPosts = [...SEED_POSTS];
function renderCommunity() {
  const me = Store.current();
  mainView.innerHTML = `
    <section class="section">
      <div class="section-head"><h2>学习社区</h2><small>分享你的学习心得</small></div>

      <div class="panel" style="margin-bottom:18px">
        <h3>发布动态</h3>
        <div class="field">
          <textarea id="postContent" rows="3" placeholder="今天你学到了什么？"></textarea>
        </div>
        <div style="display:flex;gap:10px;align-items:center">
          <select id="postLang" class="field" style="padding:9px 12px;border-radius:10px;border:1.5px solid var(--line)">
            ${LANGS.map(l => `<option value="${l.code}">${l.flag} ${l.name}</option>`).join("")}
          </select>
          <button class="btn btn-primary" id="postBtn">发布</button>
        </div>
      </div>

      <div id="postList"></div>
    </section>
  `;

  $("#postBtn").onclick = () => {
    const c = $("#postContent").value.trim();
    if (!c) return toast("内容不能为空");
    /* 帖子直接持久化进 me.stats.posts，渲染时从那里读，刷新不丢失 */
    Store.track("post", { content: c, lang: $("#postLang").value });
    toast("发布成功！");
    renderCommunity();
  };

  /* 渲染列表：把种子帖 + 当前用户持久化的帖子（me.stats.posts）合并显示，
     解决刷新后用户自己的帖子丢失问题 */
  const myPosts = (me.stats.posts || []).map(p => ({
    author: me.username, content: p.content, lang: p.lang,
    likes: p.likes || 0, tag: `${LANGS.find(l => l.code === p.lang)?.name || ""}·我的分享`, mine: true,
  }));
  const allPosts = [...myPosts, ...communityPosts];

  const list = $("#postList");
  list.innerHTML = allPosts.map((p, i) => `
    <div class="post">
      <div class="post-head">
        <div class="avatar">${esc(p.author[0])}</div>
        <div>
          <div style="font-weight:600">${esc(p.author)}</div>
          <div style="font-size:12px;color:var(--ink-soft)">${p.mine ? "我发布的" : "社区推荐"}</div>
        </div>
      </div>
      <p style="font-size:14.5px;line-height:1.6">${esc(p.content)}</p>
      <div class="post-tags"><span class="tag"># ${esc(p.tag)}</span></div>
      <button class="like-btn ${p._liked ? "liked" : ""}" data-i="${i}">
        ${p._liked ? "💜" : "🤍"} 点赞 ${p.likes}
      </button>
    </div>
  `).join("");

  document.querySelectorAll(".like-btn").forEach(b => {
    b.onclick = () => {
      const i = +b.dataset.i;
      const p = allPosts[i];
      const cur = Store.current();
      /* 定位该用户帖子在 stats.posts 中的索引（mine 的帖子前面就是 myPosts） */
      const myIdx = i;   // myPosts 在前，索引即 stats.posts 里的位置（最新发帖 unshift 进 track，顺序需对齐）
      if (!p._liked) {
        p.likes++; p._liked = true;
        /* 若点赞的是「我自己发的帖子」，计入被点赞数，触发 post_like_50 成就 */
        if (p.mine && cur) {
          cur.stats.likesReceived = (cur.stats.likesReceived || 0) + 1;
          /* 持久化该帖子的点赞数到对应的 stats.posts */
          const sp = (cur.stats.posts || [])[myIdx];
          if (sp) sp.likes = p.likes;
          const unlocked = Store.checkAchievements(cur);
          showAchievement(unlocked);
        }
      } else {
        p.likes--; p._liked = false;
        if (p.mine && cur && cur.stats.likesReceived > 0) cur.stats.likesReceived--;
        const sp2 = (cur.stats.posts || [])[myIdx];
        if (sp2) sp2.likes = p.likes;
      }
      Store.save();
      renderCommunity();
    };
  });
}

/* ---------- 成就 ---------- */
function renderAchievements() {
  const me = Store.current();
  const unlocked = new Set(me.achievements);
  mainView.innerHTML = `
    <section class="section">
      <div class="section-head">
        <h2>成就徽章</h2>
        <small>已解锁 ${unlocked.size} / ${ACHIEVEMENTS.length}</small>
      </div>
      <div class="panel" style="margin-bottom:18px">
        <div class="progress-bar"><div class="progress-fill" style="width:${Math.round(unlocked.size / ACHIEVEMENTS.length * 100)}%"></div></div>
      </div>
      <div class="ach-grid">
        ${ACHIEVEMENTS.map(a => `
          <div class="ach-card ${unlocked.has(a.id) ? "unlocked" : "locked"}">
            <div class="a-icon">${a.icon}</div>
            <h4>${a.name}</h4>
            <p style="font-size:12.5px;color:var(--ink-soft);margin-top:6px">${a.desc}</p>
            <p style="margin-top:8px;font-size:12px;font-weight:700;color:${unlocked.has(a.id) ? "var(--success)" : "var(--ink-soft)"}">
              ${unlocked.has(a.id) ? "✅ 已解锁" : "🔒 未解锁"}
            </p>
          </div>
        `).join("")}
      </div>
    </section>
  `;
}

/* ---------- 启动 ---------- */
function goLesson(langCode, levelId) {
  // 进入对应语种的学习模块
  learnLang = langCode;
  toast(`已进入 ${LANGS.find(l => l.code === langCode).flag} ${levelId} 等级，开始练习吧`);
  Router.go("learn");
}

/* 绑定导航 */
document.querySelectorAll(".nav-link, .nav-brand").forEach(el => {
  el.addEventListener("click", (e) => {
    e.preventDefault();
    const r = el.dataset.nav;
    /* 切走页面前，若正在录音则安全停止 */
    if (r && typeof switchRecIfActive === "function") switchRecIfActive();
    if (r) Router.go(r);
  });
});

/* 绑定语言切换器（界面多语言） */
(function initLangSwitch() {
  const sel = document.getElementById("langSelect");
  if (!sel) return;
  sel.value = I18n.current;
  sel.onchange = () => {
    I18n.set(sel.value);
    I18n.applyStatic();   // 静态导航文本立即更新（render 也会重渲动态部分）
  };
})();

/* 若已登录则记录今日登录 */
if (Store.current()) {
  Store.track("login");
}
I18n.applyStatic();   /* 首次加载：把导航等静态文案按当前语言渲染 */
render();
