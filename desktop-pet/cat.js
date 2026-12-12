/* ========================================
   桌面小猫 · Desktop Kitty
   核心逻辑
   ======================================== */

(function () {
  'use strict';

  // ===== 配置 =====
  const CONFIG = {
    catSize: 120,
    walkSpeed: 1.5,        // 基础速度
    frameRate: 30,          // FPS
    stateChangeChance: 0.005, // 每帧切换状态的概率
    bubbleDuration: 2500,
    blinkInterval: 3000,
  };

  // ===== 状态枚举 =====
  const STATE = {
    IDLE: 'idle',
    WALK: 'walking',
    SLEEP: 'sleeping',
    PLAY: 'playing',
    DRAGGING: 'dragging',
  };

  // ===== 猫咪说的话 =====
  const MESSAGES = {
    idle:   ['喵~', '好无聊...', '在看我吗？', '今天天气不错', ''],
    walk:   ['溜达溜达~', '走走走', '去那边看看', ''],
    sleep:  ['Zzz...', '好困...', '', ''],
    play:   ['哈哈！', '再玩一次！', '好开心~', ''],
    petted: ['呼噜呼噜~', '好舒服~', '喵呜~', '再摸摸嘛~'],
    meet:   ['嗨！', '你好呀！', '一起玩吗？', ''],
  };

  // ===== 猫咪类 =====
  class DesktopCat {
    constructor(breed = 'tuxedo', id = 0) {
      this.id = id;
      this.breed = breed;
      this.x = Math.random() * (window.innerWidth - CONFIG.catSize);
      this.y = window.innerHeight - 150 - Math.random() * 200;
      this.vx = 0;
      this.vy = 0;
      this.state = STATE.IDLE;
      this.facing = Math.random() > 0.5 ? 1 : -1;
      this.blinkTimer = 0;
      this.stateTimer = 0;
      this.bubbleTimer = null;
      this.dragging = false;
      this.dragOffsetX = 0;
      this.dragOffsetY = 0;

      this.createElement();
      this.bindEvents();
      this.setState(STATE.IDLE);
    }

    createElement() {
      this.el = document.createElement('div');
      this.el.className = `cat ${this.breed}`;
      this.el.style.left = this.x + 'px';
      this.el.style.top = this.y + 'px';
      this.el.innerHTML = `
        <div class="cat-sprite">
          <div class="cat-bubble"></div>
          <div class="cat-ear left"></div>
          <div class="cat-ear right"></div>
          <div class="cat-head">
            <div class="cat-eye left"></div>
            <div class="cat-eye right"></div>
            <div class="cat-nose"></div>
            <div class="cat-mouth"></div>
          </div>
          <div class="cat-body">
            <div class="cat-leg l1"></div>
            <div class="cat-leg l2"></div>
            <div class="cat-leg l3"></div>
            <div class="cat-leg l4"></div>
          </div>
          <div class="cat-tail"></div>
        </div>
      `;
      document.getElementById('petLayer').appendChild(this.el);
      this.bubbleEl = this.el.querySelector('.cat-bubble');
    }

    bindEvents() {
      // 拖拽
      this.el.addEventListener('mousedown', (e) => this.onDragStart(e));
      this.el.addEventListener('touchstart', (e) => this.onDragStart(e.touches[0]), { passive: false });

      // 双击摸摸
      this.el.addEventListener('dblclick', () => this.onPet());

      // 跟随鼠标移动（拖拽中）
      window.addEventListener('mousemove', (e) => this.onDragMove(e));
      window.addEventListener('touchmove', (e) => this.onDragMove(e.touches[0]), { passive: false });

      // 释放
      window.addEventListener('mouseup', () => this.onDragEnd());
      window.addEventListener('touchend', () => this.onDragEnd());
    }

    onDragStart(e) {
      this.dragging = true;
      this.el.classList.add('dragging');
      this.setState(STATE.DRAGGING);
      const rect = this.el.getBoundingClientRect();
      this.dragOffsetX = e.clientX - rect.left;
      this.dragOffsetY = e.clientY - rect.top;
      e.preventDefault();
    }

    onDragMove(e) {
      if (!this.dragging) return;
      this.x = e.clientX - this.dragOffsetX;
      this.y = e.clientY - this.dragOffsetY;
      // 边界限制
      this.x = Math.max(0, Math.min(window.innerWidth - CONFIG.catSize, this.x));
      this.y = Math.max(0, Math.min(window.innerHeight - CONFIG.catSize, this.y));
      this.el.style.left = this.x + 'px';
      this.el.style.top = this.y + 'px';
      e.preventDefault();
    }

    onDragEnd() {
      if (!this.dragging) return;
      this.dragging = false;
      this.el.classList.remove('dragging');
      this.say('喵~');
      this.setState(STATE.IDLE);
    }

    onPet() {
      this.setState(STATE.PLAY);
      this.say(this.randomMsg('petted'));
      setTimeout(() => {
        if (!this.dragging) this.setState(STATE.IDLE);
      }, 1500);
    }

    randomMsg(category) {
      const arr = MESSAGES[category] || [''];
      const filtered = arr.filter(m => m);
      if (filtered.length === 0) return '';
      return filtered[Math.floor(Math.random() * filtered.length)];
    }

    say(text) {
      if (!text) return;
      this.bubbleEl.textContent = text;
      this.bubbleEl.classList.add('show');
      clearTimeout(this.bubbleTimer);
      this.bubbleTimer = setTimeout(() => {
        this.bubbleEl.classList.remove('show');
      }, CONFIG.bubbleDuration);
    }

    setState(newState) {
      // 清除所有状态类
      Object.values(STATE).forEach(s => this.el.classList.remove(s));
      this.state = newState;
      this.el.classList.add(newState);

      if (newState === STATE.WALK) {
        // 随机选择方向
        this.facing = Math.random() > 0.5 ? 1 : -1;
        this.vx = this.facing * CONFIG.walkSpeed * (0.5 + Math.random());
        this.vy = 0;
        // 翻转
        this.el.style.transform = `scaleX(${this.facing})`;
        this.say(this.randomMsg('walk'));
      } else if (newState === STATE.IDLE) {
        this.vx = 0;
        this.vy = 0;
        if (Math.random() > 0.5) this.say(this.randomMsg('idle'));
      } else if (newState === STATE.SLEEP) {
        this.vx = 0;
        this.vy = 0;
        this.say(this.randomMsg('sleep'));
      } else if (newState === STATE.PLAY) {
        this.vx = 0;
        this.vy = 0;
      }
    }

    update() {
      if (this.dragging) return;

      this.stateTimer++;

      // 随机切换状态
      if (Math.random() < CONFIG.stateChangeChance && this.state !== STATE.DRAGGING) {
        const states = [STATE.IDLE, STATE.WALK, STATE.SLEEP, STATE.IDLE, STATE.IDLE];
        this.setState(states[Math.floor(Math.random() * states.length)]);
      }

      // 走路
      if (this.state === STATE.WALK) {
        this.x += this.vx;
        // 边界反弹
        if (this.x <= 0 || this.x >= window.innerWidth - CONFIG.catSize) {
          this.facing *= -1;
          this.vx *= -1;
          this.el.style.transform = `scaleX(${this.facing})`;
        }
        this.el.style.left = this.x + 'px';
      }

      // 眨眼
      this.blinkTimer++;
      if (this.blinkTimer > CONFIG.blinkInterval / (1000 / CONFIG.frameRate)) {
        this.el.classList.add('blink');
        setTimeout(() => this.el.classList.remove('blink'), 150);
        this.blinkTimer = 0;
      }
    }

    // 两只猫相遇
    meet(otherCat) {
      const dx = otherCat.x - this.x;
      const dy = otherCat.y - this.y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < 80 && this.state !== STATE.DRAGGING && otherCat.state !== STATE.DRAGGING) {
        if (Math.random() < 0.01) {
          this.say(this.randomMsg('meet'));
          otherCat.say(this.randomMsg('meet'));
          // 面对面
          this.facing = dx > 0 ? 1 : -1;
          otherCat.facing = dx > 0 ? -1 : 1;
          this.el.style.transform = `scaleX(${this.facing})`;
          otherCat.el.style.transform = `scaleX(${otherCat.facing})`;
        }
      }
    }

    destroy() {
      this.el.remove();
    }
  }

  // ===== 管理器 =====
  class CatManager {
    constructor() {
      this.cats = [];
      this.behaviorMode = 'wander';
      this.speedMultiplier = 1;
      this.breed = 'tuxedo';
      this.loop();
    }

    addCat(breed = this.breed) {
      const cat = new DesktopCat(breed, this.cats.length);
      this.cats.push(cat);
      return cat;
    }

    removeAll() {
      this.cats.forEach(c => c.destroy());
      this.cats = [];
    }

    setSpeed(mult) {
      this.speedMultiplier = mult;
      CONFIG.walkSpeed = 1.5 * mult;
    }

    setBreed(breed) {
      this.breed = breed;
      // 更新现有猫的品种
      this.cats.forEach(c => {
        c.el.classList.remove(c.breed);
        c.breed = breed;
        c.el.classList.add(breed);
      });
    }

    loop() {
      this.cats.forEach(cat => cat.update());
      // 猫之间互动
      for (let i = 0; i < this.cats.length; i++) {
        for (let j = i + 1; j < this.cats.length; j++) {
          this.cats[i].meet(this.cats[j]);
        }
      }
      requestAnimationFrame(() => this.loop());
    }
  }

  // ===== 初始化 =====
  const manager = new CatManager();

  // 添加初始猫
  manager.addCat('tuxedo');
  manager.addCat('siamese');

  // ===== 控制面板绑定 =====
  document.getElementById('catCount').addEventListener('change', (e) => {
    const count = parseInt(e.target.value);
    manager.removeAll();
    for (let i = 0; i < count; i++) {
      manager.addCat();
    }
  });

  document.getElementById('catBreed').addEventListener('change', (e) => {
    manager.setBreed(e.target.value);
  });

  document.getElementById('catSpeed').addEventListener('input', (e) => {
    const val = e.target.value;
    document.getElementById('speedLabel').textContent = val;
    manager.setSpeed(parseInt(val));
  });

  document.getElementById('behaviorMode').addEventListener('change', (e) => {
    manager.behaviorMode = e.target.value;
  });

  document.getElementById('btnAddCat').addEventListener('click', () => {
    manager.addCat();
  });

  document.getElementById('btnClear').addEventListener('click', () => {
    manager.removeAll();
  });

  // 鼠标跟随模式
  let mouseX = window.innerWidth / 2;
  let mouseY = window.innerHeight / 2;
  document.addEventListener('mousemove', (e) => {
    mouseX = e.clientX;
    mouseY = e.clientY;
  });

  console.log('🐱 桌面小猫已启动！');
})();
