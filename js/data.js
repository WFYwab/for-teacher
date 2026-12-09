/* ============================================================
   LinguaSphere 数据层
   含：语种、CEFR 分级课程、单词卡、语法题、口语句、听力句、社区种子帖、成就定义
   ============================================================ */

const LANGS = [
  { code: "en", name: "英语", flag: "🇬🇧", banner: "linear-gradient(135deg,#4f6df5,#2d9cdb)", speechLang: "en-US" },
  { code: "ja", name: "日语", flag: "🇯🇵", banner: "linear-gradient(135deg,#ff5d8f,#ff8f6b)", speechLang: "ja-JP" },
  { code: "ko", name: "韩语", flag: "🇰🇷", banner: "linear-gradient(135deg,#7b5cf0,#4f6df5)", speechLang: "ko-KR" },
  { code: "zh", name: "中文", flag: "🇨🇳", banner: "linear-gradient(135deg,#e74c3c,#f39c12)", speechLang: "zh-CN" },
];

/* CEFR 分级 */
const LEVELS = [
  { id: "A1", name: "入门级", desc: "掌握日常最简单问候与基础词汇" },
  { id: "A2", name: "初级",   desc: "能进行简单自我介绍与购物点餐" },
  { id: "B1", name: "中级",   desc: "能讨论工作、旅行等常见话题" },
  { id: "B2", name: "中高级", desc: "能流畅表达观点、看懂影视内容" },
  { id: "C1", name: "高级",   desc: "灵活高效运用于学术与专业场景" },
  { id: "C2", name: "精通级", desc: "接近母语者的自如表达" },
];

/* ---- 单词库（按语言 + 等级） ---- */
const VOCAB = {
  en: {
    A1: [
      { w: "hello", p: "həˈləʊ", m: "你好", ex: "Hello, nice to meet you." },
      { w: "water", p: "ˈwɔːtə",  m: "水",   ex: "Can I have a glass of water?" },
      { w: "friend",p: "frend",   m: "朋友", ex: "She is my best friend." },
      { w: "apple", p: "ˈæpl",    m: "苹果", ex: "I eat an apple every day." },
      { w: "school",p: "skuːl",   m: "学校", ex: "The school is near the park." },
    ],
    A2: [
      { w: "journey", p: "ˈdʒɜːni", m: "旅程",   ex: "The journey took three hours." },
      { w: "decide",  p: "dɪˈsaɪd", m: "决定",   ex: "I decided to learn English." },
      { w: "receive", p: "rɪˈsiːv", m: "收到",   ex: "I received your email." },
      { w: "weather",  p: "ˈweðə",   m: "天气",   ex: "The weather is lovely today." },
    ],
    B1: [
      { w: "achievement", p: "əˈtʃiːvmənt", m: "成就",   ex: "Graduating was a great achievement." },
      { w: "challenge",   p: "ˈtʃælɪndʒ",  m: "挑战",   ex: "Learning a language is a challenge." },
      { w: "improve",      p: "ɪmˈpruːv",    m: "提升",   ex: "Reading helps improve vocabulary." },
    ],
  },
  ja: {
    A1: [
      { w: "こんにちは", p: "konnichiwa", m: "你好（午安）", ex: "こんにちは、はじめまして。" },
      { w: "水（みず）", p: "mizu",       m: "水",           ex: "水をください。" },
      { w: "友達（ともだち）", p: "tomodachi", m: "朋友",     ex: "彼は私の友達です。" },
      { w: "ありがとう", p: "arigatō",    m: "谢谢",         ex: "ありがとうございます。" },
    ],
    A2: [
      { w: "旅行（りょこう）", p: "ryokō",   m: "旅行", ex: "日本へ旅行に行きたい。" },
      { w: "食べる（たべる）", p: "taberu",  m: "吃",   ex: "朝ごはんを食べます。" },
      { w: "勉強（べんきょう）", p: "benkyō", m: "学习", ex: "毎日日本語を勉強します。" },
    ],
    B1: [
      { w: "挑戦（ちょうせん）", p: "chōsen", m: "挑战", ex: "新しい挑戦が好きです。" },
      { w: "経験（けいけん）",   p: "keiken", m: "经验", ex: "いい経験になりました。" },
    ],
  },
  ko: {
    A1: [
      { w: "안녕하세요", p: "annyeonghaseyo", m: "你好",   ex: "안녕하세요, 만나서 반갑습니다." },
      { w: "물",         p: "mul",            m: "水",     ex: "물 주세요." },
      { w: "친구",       p: "chingu",          m: "朋友",   ex: "그는 제 친구예요." },
      { w: "사과",       p: "sagwa",           m: "苹果",   ex: "사과를 먹어요." },
    ],
    A2: [
      { w: "여행", p: "yeohaeng", m: "旅行", ex: "한국으로 여행 가고 싶어요." },
      { w: "공부", p: "gongbu",   m: "学习", ex: "한국어를 공부해요." },
      { w: "음식", p: "eumsik",   m: "食物", ex: "한국 음식이 맛있어요." },
    ],
    B1: [
      { w: "도전",   p: "dojeon",   m: "挑战", ex: "새로운 도전을 좋아해요." },
      { w: "경험",   p: "gyeongheom",m: "经验", ex: "좋은 경험이었어요." },
    ],
  },
  zh: {
    A1: [
      { w: "你好", p: "nǐ hǎo",    m: "hello",        ex: "你好，很高兴认识你。" },
      { w: "谢谢", p: "xiè xie",   m: "thank you",    ex: "谢谢你的帮助。" },
      { w: "水",   p: "shuǐ",      m: "water",        ex: "请给我一杯水。" },
      { w: "朋友", p: "péng you",  m: "friend",       ex: "他是我的好朋友。" },
      { w: "苹果", p: "píng guǒ",  m: "apple",        ex: "我每天吃一个苹果。" },
      { w: "学校", p: "xué xiào",  m: "school",       ex: "学校在公园附近。" },
    ],
    A2: [
      { w: "旅行", p: "lǚ xíng",   m: "travel / trip",   ex: "我想去中国旅行。" },
      { w: "吃饭", p: "chī fàn",    m: "to eat a meal",  ex: "我们一起去吃饭吧。" },
      { w: "学习", p: "xué xíng",   m: "to study / learn", ex: "我每天学习中文。" },
      { w: "天气", p: "tiān qì",    m: "weather",        ex: "今天天气很好。" },
    ],
    B1: [
      { w: "挑战", p: "tiǎo zhàn",  m: "challenge",   ex: "学习中文是一个挑战。" },
      { w: "经验", p: "jīng yàn",   m: "experience", ex: "这是一次宝贵的经验。" },
      { w: "文化", p: "wén huà",    m: "culture",     ex: "我对中国文化很感兴趣。" },
    ],
  },
};

/* ---- 语法 / 选择题库 ---- */
const GRAMMAR_QUIZ = {
  en: {
    A1: [
      { q: "选择正确的冠词：She is ___ English teacher.", opts: ["a", "an", "the", "/"], ans: 1, note: "English 以元音音素开头，用 an。" },
      { q: "选择正确的 be 动词：They ___ students.", opts: ["am", "is", "are", "be"], ans: 2, note: "复数主语 they 用 are。" },
      { q: "“我有一本书” 的正确表达：", opts: ["I has a book.", "I have a book.", "I am a book.", "I having a book."], ans: 1, note: "I 后接动词原形 have。" },
    ],
    A2: [
      { q: "过去式：Yesterday I ___ to the park.", opts: ["go", "goes", "went", "going"], ans: 2, note: "yesterday 提示一般过去时，go→went。" },
      { q: "选择恰当介词：She is good ___ math.", opts: ["in", "at", "on", "with"], ans: 1, note: "be good at 表示“擅长……”。" },
    ],
    B1: [
      { q: "宾语从句：I don't know ___ he will come.", opts: ["that", "if", "what", "which"], ans: 1, note: "whether/if 引导宾语从句表“是否”。" },
      { q: "虚拟语气：If I ___ rich, I would travel the world.", opts: ["am", "was", "were", "be"], ans: 2, note: "与现在事实相反的虚拟，be 动词统一用 were。" },
    ],
  },
  ja: {
    A1: [
      { q: "选择正确助词：私 ___ 学生です。", opts: ["は", "を", "に", "で"], ans: 0, note: "提示主题用 は。" },
      { q: "“我喝水” 的正确组合：", opts: ["水を飲みます", "水は飲みます", "水で飲みます", "水が飲みます"], ans: 0, note: "他动词 飲む 的宾语用 を。" },
    ],
    A2: [
      { q: "选择动词た形：行く → 过去式", opts: ["行きました", "行った", "行て", "行いた"], ans: 1, note: "行く 是不规则五段动词，た形为 行った。" },
    ],
    B1: [
      { q: "选择正确语法：日本へ行きたいです。“想做某事” 用：", opts: ["〜たい", "〜ながら", "〜ことができる", "〜てもいい"], ans: 0, note: "ます形去掉ます + たい 表示第一人称愿望。" },
    ],
  },
  ko: {
    A1: [
      { q: "选择助词：저 ___ 학생이에요.（我是学生）", opts: ["는", "를", "에", "의"], ans: 0, note: "저는 表示主题“我”。" },
      { q: "“吃米饭” 的宾格助词：", opts: ["밥을 먹어요", "밥는 먹어요", "밥가 먹어요", "밥에 먹어요"], ans: 0, note: "宾语搭配 을/를。" },
    ],
    A2: [
      { q: "过去式：어제 학교 ___ (가다).", opts: ["갔어요", "가요", "갈래요", "가고"], ans: 0, note: "가다 的过去式为 갔어요。" },
    ],
    B1: [
      { q: "“想学韩语” 的正确表达：", opts: ["한국어를 배우고 싶어요", "한국어를 배워요", "한국어를 배우러", "한국어를 배우면"], ans: 0, note: "动词词干 + 고 싶다 表示“想做……”。" },
    ],
  },
  zh: {
    A1: [
      { q: "“你是学生吗？”应该用哪个疑问词？", opts: ["吗", "呢", "吧", "啊"], ans: 0, note: "陈述句变一般疑问句，句末加“吗”。" },
      { q: "选择正确量词：我买三 ___ 苹果。", opts: ["个", "只", "条", "本"], ans: 0, note: "苹果的量词用“个”。" },
      { q: "“我 ___ 学生” 正确的词是：", opts: ["是", "在", "有", "很"], ans: 0, note: "表示身份用动词“是”。" },
    ],
    A2: [
      { q: "“他现在在睡觉” 用的是哪个结构？", opts: ["在 + 动词", "是 + 动词", "有 + 动词", "很 + 动词"], ans: 0, note: "“在 + 动词”表示动作正在进行。" },
      { q: "选择正确结构：我早上八点 ___ 起床。", opts: ["就", "才", "把", "被"], ans: 0, note: "“就”表示动作早于预期。" },
    ],
    B1: [
      { q: "“把”字句：请 ___ 窗户关上。", opts: ["把", "被", "让", "给"], ans: 0, note: "“把”字句：主语 + 把 + 宾语 + 动词。" },
      { q: "程度副词：今天天气 ___ 好。", opts: ["很", "是", "有", "在"], ans: 0, note: "“很 + 形容词”表示程度高。" },
    ],
  },
};

/* ---- 口语跟读 & 听力句子 ---- */
const SPEAK_LINES = {
  en: [
    { s: "Good morning, everyone. Let's start our lesson.", t: "大家早上好，我们开始上课吧。" },
    { s: "Could you please repeat that more slowly?", t: "您能再慢一点重复一遍吗？" },
    { s: "I have been learning English for two years.", t: "我学英语已经两年了。" },
  ],
  ja: [
    { s: "はじめまして、どうぞよろしくお願いします。", t: "初次见面，请多关照。" },
    { s: "もう一度ゆっくり話していただけますか。", t: "能请您再慢一点说一遍吗？" },
    { s: "日本語を勉強して二年になりました。", t: "我学日语已经两年了。" },
  ],
  ko: [
    { s: "처음 뵙겠습니다, 잘 부탁드립니다.", t: "初次见面，请多关照。" },
    { s: "다시 천천히 말씀해 주시겠어요?", t: "能请您再慢一点说一遍吗？" },
    { s: "한국어를 공부한 지 2년 되었어요.", t: "我学韩语已经两年了。" },
  ],
  zh: [
    { s: "你好，很高兴认识你。", t: "Hello, nice to meet you." },
    { s: "能请你再说一遍吗？", t: "Could you please say it again?" },
    { s: "我学中文已经两年了。", t: "I have been learning Chinese for two years." },
    { s: "谢谢你的帮助。", t: "Thank you for your help." },
  ],
};

/* ---- 背诵文章库（用于学生背书打卡表） ---- */
const RECITE_ARTICLES = {
  en: [
    { id: "en_a1", title: "Unit 1 · My Family", level: "A1",
      text: "My name is Anna. I have a small family. My father is a teacher, and my mother is a doctor. I have one little brother. We live in a big city near the sea." },
    { id: "en_a2", title: "Unit 3 · A Trip to Remember", level: "A2",
      text: "Last summer, my family travelled to the mountains. We got up early and took the train. The weather was sunny, and the air was fresh. It was the best trip I have ever had." },
    { id: "en_b1", title: "Unit 6 · Why We Learn Languages", level: "B1",
      text: "Learning a new language opens doors to new cultures and friendships. It trains our memory and makes our mind sharper. Even fifteen minutes a day can make a big difference over time." },
  ],
  ja: [
    { id: "ja_a1", title: "第1課 · 自己紹介", level: "A1",
      text: "はじめまして。田中と申します。東京の大学で日本語を勉強しています。趣味は読書と音楽です。どうぞよろしくお願いします。" },
    { id: "ja_a2", title: "第3課 · 夏休みの思い出", level: "A2",
      text: "夏休みに家族で海へ行きました。朝早く起きて電車に乗りました。天気は晴れで、海はとてもきれいでした。いい思い出になりました。" },
    { id: "ja_b1", title: "第6課 · 言葉を学ぶ意味", level: "B1",
      text: "新しい言葉を学ぶことは、新しい文化や友達と出会うことです。記憶力も鍛えられ、心も豊かになります。一日十五分でも、続ければ大きな力になります。" },
  ],
  ko: [
    { id: "ko_a1", title: "1과 · 자기소개", level: "A1",
      text: "처음 뵙겠습니다. 저는 Anna예요. 서울 대학교에서 한국어를 공부해요. 취미는 책 읽기와 음악이에요. 잘 부탁드립니다." },
    { id: "ko_a2", title: "3과 · 여름방학 추억", level: "A2",
      text: "지난여름, 가족과 함께 바다에 갔어요. 일찍 일어나 기차를 탔어요. 날씨가 맑았고 바다가 아주 깨끗했어요. 좋은 추억이 되었어요." },
    { id: "ko_b1", title: "6과 · 언어를 배우는 이유", level: "B1",
      text: "새로운 언어를 배우면 새로운 문화와 친구들을 만날 수 있어요. 기억력도 좋아지고 마음도 풍부해져요. 하루에 15분씩만 꾸준히 해도 큰 힘이 됩니다." },
  ],
  zh: [
    { id: "zh_a1", title: "第1课 · 自我介绍", level: "A1",
      text: "我叫安娜。我家有三口人。爸爸是老师，妈妈是医生。我还有一个弟弟。我们住在海边的一个大城市里。" },
    { id: "zh_a2", title: "第3课 · 一次难忘的旅行", level: "A2",
      text: "去年夏天，我们全家去了山里。我们起得很早，坐火车出发。天气晴朗，空气很新鲜。那是我最难忘的一次旅行。" },
    { id: "zh_b1", title: "第6课 · 我们为什么学语言", level: "B1",
      text: "学习一门新语言，能打开了解新文化、结交新朋友的大门。它锻炼我们的记忆力，让大脑更灵活。即使每天只学十五分钟，坚持下来也会有很大的收获。" },
  ],
};

/* ---- 社区种子帖 ---- */
const SEED_POSTS = [
  { author: "Emma 🇬🇧", content: "坚持打卡第 30 天！每天 15 分钟单词，词汇量肉眼可见地涨了，推荐大家用早晚各复习一次的节奏 🌟", lang: "en", likes: 128, tag: "英语·打卡" },
  { author: "Haruki 🇯🇵", content: "分享一个日语听力小技巧：先盲听一遍，再看字幕，最后脱稿跟读，三轮下来语感提升超明显！", lang: "ja", likes: 96, tag: "日语·听力" },
  { author: "Minji 🇰🇷", content: "看韩剧学韩语真的上头，这周把《请回答1988》经典台词都抄下来跟读，发音自然了很多", lang: "ko", likes: 210, tag: "韩语·跟读" },
  { author: "Leo", content: "B1 终于过了！从 A2 到 B1 花了 4 个月，最关键的是每天雷打不动做 5 道语法题", lang: "en", likes: 74, tag: "进阶·经验" },
];

/* ---- 成就定义 ---- */
const ACHIEVEMENTS = [
  { id: "first_login",  icon: "🚀", name: "初来乍到",   desc: "首次登录平台" },
  { id: "word_10",      icon: "📇", name: "单词新手",   desc: "累计学习 10 张单词卡" },
  { id: "word_50",      icon: "📚", name: "词汇达人",   desc: "累计学习 50 张单词卡" },
  { id: "quiz_streak",  icon: "🔥", name: "连击火焰",   desc: "单日连续答对 5 道语法题" },
  { id: "speak_5",     icon: "🎤", name: "开口说",     desc: "完成 5 次口语跟读" },
  { id: "listen_5",      icon: "🎧", name: "顺风耳",     desc: "完成 5 次听力训练" },
  { id: "day_3",        icon: "📅", name: "三日坚持",   desc: "连续 3 天登录学习" },
  { id: "lang_2",       icon: "🌐", name: "跨界学习者", desc: "同时学习两门以上语言" },
  { id: "b1_unlock",    icon: "🎓", name: "进阶学士",   desc: "解锁 B1 中级课程" },
  { id: "post_first",   icon: "✍️", name: "社区之声",   desc: "在社区发布第一条动态" },
  { id: "post_like_50", icon: "💜", name: "人气博主",   desc: "发布的帖子累计被点赞 50 次" },
];
