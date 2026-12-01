from pathlib import Path

p = Path("validation/run_disease_dashboard.py")
s = p.read_text(encoding="utf-8")

# 1. Replace <title>...</style>
new_head_style = '''<title>ConnectomeLab — Whole-brain perturbation explorer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #f8fafc; --card: #ffffff; --surface: #f1f5f9; --border: #e2e8f0;
    --text: #0f172a; --muted: #64748b; --accent: #2563eb; --accent-hover: #1d4ed8;
    --viz-red: #dc2626; --viz-blue: #2563eb; --viz-green: #16a34a; --viz-amber: #d97706;
    --font-sans: 'Inter', system-ui, -apple-system, sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: var(--font-sans); }
  body { background: var(--bg); color: var(--text); padding: 24px; max-width: 1480px; margin: 0 auto; font-size: 14px; line-height: 1.5; }
  code, .mono { font-family: var(--font-mono); }

  .topbar {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;
    padding: 0 0 20px 0; border-bottom: 1px solid var(--border); margin-bottom: 16px;
  }
  .brand h1 { font-size: 28px; font-weight: 600; color: var(--text); letter-spacing: -0.02em; line-height: 1.2; }
  .brand p { font-size: 14px; color: var(--muted); margin-top: 4px; }
  .top-right { display: flex; gap: 10px; align-items: center; }
  .top-right label { font-size: 12px; color: var(--muted); font-weight: 500; }
  select.seed-sel {
    background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 6px;
    padding: 6px 10px; font-size: 12px; font-family: var(--font-mono); font-weight: 500; cursor: pointer;
  }
  select.seed-sel:focus { outline: 2px solid var(--accent); outline-offset: 1px; }

  /* Top underline tab bar */
  .tabs {
    display: flex; gap: 24px; flex-wrap: wrap; border-bottom: 1px solid var(--border);
    margin-bottom: 24px;
  }
  .tab-btn {
    padding: 10px 2px; border: none; border-bottom: 2px solid transparent; background: transparent;
    color: var(--muted); font-size: 14px; font-weight: 500; cursor: pointer; margin-bottom: -1px;
  }
  .tab-btn:hover { color: var(--text); }
  .tab-btn.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }
  .panel { display: none; }
  .panel.active { display: block; }

  /* Segmented control for scenario steps + secondary auto-play */
  .controls-bar {
    display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    margin-bottom: 24px;
  }
  .seg-group {
    display: flex; flex: 1; background: var(--surface); border: 1px solid var(--border);
    border-radius: 8px; padding: 4px; gap: 4px; flex-wrap: wrap;
  }
  .step-btn {
    flex: 1; min-width: 150px; padding: 8px 12px; border-radius: 6px; border: 1px solid transparent;
    background: transparent; color: var(--muted); font-size: 14px; font-weight: 500; cursor: pointer; text-align: left;
  }
  .step-btn:hover { color: var(--text); }
  .step-btn.selected {
    background: var(--card); color: var(--text); border-color: var(--border); font-weight: 600;
  }
  .step-btn.running { opacity: 0.6; pointer-events: none; }
  .step-btn small { display: block; color: var(--muted); font-weight: 400; font-size: 12px; margin-top: 2px; }

  .autoplay-btn {
    padding: 8px 14px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--card); color: var(--text); font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap;
  }
  .autoplay-btn:hover { background: var(--surface); }
  .autoplay-btn.playing { border-color: var(--viz-red); color: var(--viz-red); background: #fef2f2; }

  /* Compact stress-test toolbar */
  .custom-lab {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 16px; align-items: end;
    background: var(--card); border: 1px solid var(--border); border-radius: 8px;
    padding: 16px 24px; margin-bottom: 24px;
  }
  .field-col { display: flex; flex-direction: column; gap: 6px; }
  .field-col label { font-size: 12px; color: var(--muted); font-weight: 500; }
  .custom-lab select {
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 7px 10px; font-size: 14px; width: 100%;
  }
  .check-col { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--text); padding-bottom: 6px; }
  .run-custom-btn {
    padding: 8px 16px; border-radius: 6px; border: 1px solid var(--accent);
    background: var(--accent); color: #ffffff; font-weight: 500; font-size: 14px; cursor: pointer;
    justify-self: start;
  }
  .run-custom-btn:hover { background: var(--accent-hover); }

  /* 12-column grid with 24px gap */
  .grid-2 { display: grid; grid-template-columns: repeat(12, 1fr); gap: 24px; margin-bottom: 24px; }
  .grid-2 > .card { grid-column: span 6; }
  @media (max-width: 1080px) { .grid-2 > .card { grid-column: span 12; } }

  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 24px;
  }
  .card-title {
    font-size: 16px; color: var(--text); font-weight: 600; margin-bottom: 16px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
  }
  .title-left { display: inline-flex; align-items: center; gap: 8px; }
  .view-toolbar { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .v-btn {
    padding: 4px 10px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--card); color: var(--muted); font-size: 12px; font-weight: 500; cursor: pointer;
  }
  .v-btn:hover { color: var(--text); background: var(--surface); }
  .v-btn.active { background: var(--accent); color: #ffffff; border-color: var(--accent); }

  /* Inline brain legend */
  .brain-legend { display: inline-flex; align-items: center; gap: 12px; font-size: 12px; color: var(--muted); font-weight: 400; }
  .leg-item { display: inline-flex; align-items: center; gap: 5px; }
  .leg-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }

  /* Tooltip (i) */
  .info-tip {
    position: relative; display: inline-flex; align-items: center; justify-content: center;
    width: 18px; height: 18px; border-radius: 50%; border: 1px solid var(--border);
    font-size: 12px; font-weight: 600; color: var(--muted); cursor: help; background: var(--surface);
  }
  .info-tip-pop {
    display: none; position: absolute; top: 24px; left: 0; z-index: 30; width: 300px;
    background: var(--text); color: #ffffff; font-size: 12px; font-weight: 400; line-height: 1.45;
    padding: 10px 12px; border-radius: 6px;
  }
  .info-tip:hover .info-tip-pop, .info-tip:focus .info-tip-pop { display: block; }

  /* Metric + neutral status pill with colored dot */
  .metric-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .hz-big { font-size: 28px; font-weight: 600; font-family: var(--font-mono); font-variant-numeric: tabular-nums; color: var(--text); }
  .hz-unit { font-size: 14px; color: var(--muted); margin-left: 4px; font-family: var(--font-mono); }
  .badge {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
    font-size: 12px; font-weight: 500; background: var(--surface); color: var(--text); border: 1px solid var(--border);
  }
  .badge::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--muted); flex-shrink: 0; }
  .badge.ok::before { background: var(--viz-green); }
  .badge.bad::before { background: var(--viz-red); }
  .badge.warn::before { background: var(--viz-amber); }

  .ids-strip { font-size: 12px; color: var(--muted); font-family: var(--font-mono); margin-bottom: 10px; }
  .note-box {
    background: var(--bg); border: 1px solid var(--border); padding: 10px 12px;
    border-radius: 6px; font-size: 14px; line-height: 1.5; margin-bottom: 12px; color: var(--text);
  }
  .brain-img {
    width: 100%; border-radius: 8px; border: 1px solid var(--border); background: #0f172a;
    display: block; min-height: 280px; object-fit: contain;
  }
  .scrubber-bar {
    display: flex; align-items: center; gap: 10px; background: var(--bg);
    padding: 8px 12px; border-radius: 6px; margin-top: 10px; border: 1px solid var(--border);
  }
  .scrubber-bar input[type="range"] { flex: 1; accent-color: var(--accent); cursor: pointer; }
  .scrubber-bar span { font-size: 12px; font-family: var(--font-mono); font-weight: 500; color: var(--muted); min-width: 96px; text-align: right; }

  .dual-video-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 12px; }
  @media (max-width: 720px) { .dual-video-grid { grid-template-columns: 1fr; } }
  video { width: 100%; border-radius: 6px; border: 1px solid var(--border); background: #000000; display: block; }
  .vid-caption { font-size: 12px; color: var(--muted); margin-top: 6px; }

  canvas { width: 100%; background: var(--card); border-radius: 6px; border: 1px solid var(--border); display: block; }
  .canvas-label { font-size: 12px; color: var(--muted); font-weight: 500; margin: 14px 0 6px; display: flex; justify-content: space-between; }
  .chart-full img { width: 100%; border-radius: 6px; border: 1px solid var(--border); margin-top: 6px; }

  /* Audit Log Table */
  .log-table { width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 8px; }
  .log-table th, .log-table td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
  .log-table th { color: var(--muted); font-weight: 600; background: var(--bg); }
  .log-table td { color: var(--text); font-variant-numeric: tabular-nums; }

  .val-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 24px; margin-bottom: 24px; }
  .paper-item { background: var(--bg); border: 1px solid var(--border); padding: 14px 16px; border-radius: 6px; margin-bottom: 12px; }
  .paper-item h4 { font-size: 14px; font-weight: 600; color: var(--text); margin-bottom: 4px; }
  .paper-item p { font-size: 14px; color: var(--muted); line-height: 1.5; }
  .stat-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 24px; margin-bottom: 24px; }
  .stat-box { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 24px; }
  .stat-box .num { font-size: 20px; font-weight: 600; font-family: var(--font-mono); color: var(--text); }
  .stat-box .lbl { font-size: 12px; color: var(--muted); margin-top: 4px; }

  .safety-banner {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    border-radius: 8px; padding: 16px 24px; margin-bottom: 24px; font-size: 14px; line-height: 1.5;
  }
  .preset-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 24px; }
  .preset-btn {
    padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--card);
    color: var(--text); font-size: 14px; font-weight: 500; cursor: pointer; text-align: left;
  }
  .preset-btn:hover { background: var(--bg); }
  .preset-btn.selected { border-color: var(--accent); background: #eff6ff; }
  .preset-btn small { display: block; font-weight: 400; color: var(--muted); margin-top: 4px; font-size: 12px; }
  .verdict-box {
    border-radius: 6px; padding: 12px 14px; margin-bottom: 12px; border: 1px solid var(--border); background: var(--bg);
  }
  .verdict-title { font-size: 16px; font-weight: 600; margin-bottom: 4px; color: var(--text); }
  .verdict-sub { font-size: 14px; color: var(--muted); line-height: 1.5; }
</style>'''

i0 = s.index('<title>ConnectomeLab')
i1 = s.index('</style>', i0) + len('</style>')
s = s[:i0] + new_head_style + s[i1:]

# 2. Replace header + tabs + Tab 1 + Tab 2 + Tab 3 up to Tab 4
h0 = s.index('<div class="topbar">')
h1 = s.index('<!-- ==================== TAB 4:')
new_body_1_to_3 = '''<div class="topbar">
  <div class="brand">
    <h1>ConnectomeLab — Whole-brain perturbation explorer</h1>
    <p>Connectome simulation, lesion analysis, and trajectory readout</p>
  </div>
  <div class="top-right">
    <label for="global-seed">Trial seed</label>
    <select id="global-seed" class="seed-sel">
      <option value="100">100 (default)</option>
      <option value="101">101</option>
      <option value="102">102</option>
      <option value="103">103</option>
      <option value="104">104</option>
    </select>
  </div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="switchTab('stroke', this)">1. Ischemic stroke</button>
  <button class="tab-btn" onclick="switchTab('pd', this)">2. Dopaminergic loss</button>
  <button class="tab-btn" onclick="switchTab('safety', this)">3. Preclinical safety screen</button>
  <button class="tab-btn" onclick="switchTab('science', this)">4. Validation &amp; audit log</button>
</div>

<!-- ==================== TAB 1: STROKE ==================== -->
<div id="panel-stroke" class="panel active">
  <div class="controls-bar">
    <div class="seg-group">
      <button id="btn-stroke_healthy" class="step-btn" onclick="manualStep('stroke_healthy', 'stroke', this)">
        1. Healthy brain <small>Sugar input drives MN9</small>
      </button>
      <button id="btn-stroke_damaged" class="step-btn" onclick="manualStep('stroke_damaged', 'stroke', this)">
        2. Hub lesion <small>3 command hubs ablated</small>
      </button>
      <button id="btn-stroke_repaired" class="step-btn" onclick="manualStep('stroke_repaired', 'stroke', this)">
        3. Detour repair <small>4 surviving detours boosted</small>
      </button>
      <button id="btn-stroke_scrambled" class="step-btn" onclick="manualStep('stroke_scrambled', 'stroke', this)">
        4. Scrambled control <small>Degree-preserving null (0.0 Hz)</small>
      </button>
    </div>
    <button id="stroke-auto" class="autoplay-btn" onclick="toggleAutoPlay('stroke')">Auto-play demo</button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="stroke-circuit">Stroke circuit</label>
      <select id="stroke-circuit" onchange="switchStrokeCircuit()">
        <option value="mn9" selected>Feeding reflex (MN9 + 3D body)</option>
        <option value="dna02">Locomotor steering (DNa02)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-stroke-mode">Attack set</label>
      <select id="custom-stroke-mode">
        <option value="3hubs">3 command hubs</option>
        <option value="1hub">1 command hub</option>
        <option value="rand10">10 random active neurons (control)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-stroke-boost">Detour membrane bias</label>
      <select id="custom-stroke-boost">
        <option value="0">0 mV (no repair)</option>
        <option value="3">+3.0 mV (half boost)</option>
        <option value="6" selected>+6.0 mV (full repair)</option>
      </select>
    </div>
    <button class="run-custom-btn" onclick="runCustomStroke()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Whole-brain circuit view</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
        </div>
        <div class="view-toolbar">
          <button class="v-btn active" onclick="setAngle('stroke', 'front', this)">Front 0°</button>
          <button class="v-btn" onclick="setAngle('stroke', 'turn_pos', this)">+30°</button>
          <button class="v-btn" onclick="setAngle('stroke', 'turn_neg', this)">-30°</button>
          <button id="zoom-stroke" class="v-btn" onclick="toggleZoom('stroke', this)">2.1× zoom</button>
        </div>
      </div>
      <div class="metric-header">
        <div><span id="stroke-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="stroke-badge" class="badge ok">Loading...</div>
      </div>
      <div id="stroke-ids" class="ids-strip">Neuron IDs: --</div>
      <div id="stroke-note" class="note-box">Initializing connectome view...</div>
      <img id="stroke-brain-img" class="brain-img" alt="Whole-brain view">
      <div class="scrubber-bar">
        <button id="wave-stroke" class="v-btn" onclick="replayWave('stroke')">Replay wave</button>
        <input id="slider-stroke" type="range" min="0" max="300" step="30" value="300" oninput="scrubTime('stroke', this.value)">
        <span id="tlabel-stroke">t = 300 / 300 ms</span>
      </div>
      <div class="canvas-label"><span>Step comparison (40 Hz feeding threshold)</span><span id="stroke-time" class="mono"></span></div>
      <canvas id="stroke-bars" width="660" height="125"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Motor readout and spike trace</span>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Evaluator control: select "10 random active neurons (control)" with 0 mV boost. MN9 remains near baseline (~90–103 Hz), whereas ablating 3 command hubs suppresses firing.</span>
          </span>
        </div>
      </div>
      <div class="dual-video-grid">
        <div class="vid-box">
          <video id="stroke-body-video" controls autoplay loop muted playsinline preload="auto">
            <source src="/media/female_healthy.mp4" type="video/mp4">
          </video>
          <div class="vid-caption">MuJoCo 3D fly body (proboscis reflex)</div>
        </div>
        <div class="vid-box">
          <video id="stroke-story-video" controls autoplay loop muted playsinline preload="auto">
            <source src="/media/stroke_brain_story.mp4" type="video/mp4">
          </video>
          <div class="vid-caption">Whole-brain lesion and detour trajectory</div>
        </div>
      </div>
      <div class="canvas-label">
        <span>MN9 motor neuron firing trace (0–300 ms)</span>
        <span id="stroke-spk-cnt" class="mono">Spikes: --</span>
      </div>
      <canvas id="stroke-osc" width="660" height="120"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-seed stroke hub lesion vs. random control benchmark</span></div>
    <img src="/media/stroke_lesion_repair.png" alt="Stroke benchmark chart">
  </div>
</div>

<!-- ==================== TAB 2: PARKINSON'S ==================== -->
<div id="panel-pd" class="panel">
  <div class="controls-bar">
    <div class="seg-group">
      <button id="btn-pd_healthy" class="step-btn" onclick="manualStep('pd_healthy', 'pd', this)">
        1. Healthy baseline <small>353 dopaminergic neurons intact</small>
      </button>
      <button id="btn-pd_damaged" class="step-btn" onclick="manualStep('pd_damaged', 'pd', this)">
        2. 30% dopaminergic loss <small>106 neurons ablated</small>
      </button>
      <button id="btn-pd_repaired" class="step-btn" onclick="manualStep('pd_repaired', 'pd', this)">
        3. Synaptic cooling <small>3 drivers scaled (0.33×)</small>
      </button>
    </div>
    <button id="pd-auto" class="autoplay-btn" onclick="toggleAutoPlay('pd')">Auto-play demo</button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="custom-pd-loss">Dopamine cell loss</label>
      <select id="custom-pd-loss">
        <option value="10">10% loss (35 DANs)</option>
        <option value="20">20% loss (71 DANs)</option>
        <option value="30" selected>30% loss (106 DANs)</option>
        <option value="50">50% loss (176 DANs)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-pd-cool">Synaptic cooling factor</label>
      <select id="custom-pd-cool">
        <option value="1.0">1.00× (none)</option>
        <option value="0.50">0.50× (mild)</option>
        <option value="0.33" selected>0.33× (standard)</option>
        <option value="0.15">0.15× (strong)</option>
      </select>
    </div>
    <button class="run-custom-btn" onclick="runCustomPD()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Dopaminergic circuit view (353 neurons)</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
        </div>
        <div class="view-toolbar">
          <button class="v-btn active" onclick="setAngle('pd', 'front', this)">Front 0°</button>
          <button class="v-btn" onclick="setAngle('pd', 'turn_pos', this)">+30°</button>
          <button class="v-btn" onclick="setAngle('pd', 'turn_neg', this)">-30°</button>
          <button id="zoom-pd" class="v-btn" onclick="toggleZoom('pd', this)">2.1× zoom</button>
        </div>
      </div>
      <div class="metric-header">
        <div><span id="pd-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="pd-badge" class="badge ok">Ready</div>
      </div>
      <div id="pd-ids" class="ids-strip">Neuron IDs: --</div>
      <div id="pd-note" class="note-box">Select a step above or configure custom ablation parameters.</div>
      <img id="pd-brain-img" class="brain-img" alt="Dopaminergic circuit view">
      <div class="scrubber-bar">
        <button id="wave-pd" class="v-btn" onclick="replayWave('pd')">Replay wave</button>
        <input id="slider-pd" type="range" min="0" max="300" step="30" value="300" oninput="scrubTime('pd', this.value)">
        <span id="tlabel-pd">t = 300 / 300 ms</span>
      </div>
      <div class="canvas-label"><span>Step comparison (130% ceiling)</span><span id="pd-time" class="mono"></span></div>
      <canvas id="pd-bars" width="660" height="125"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Trajectory playback and spike trace</span>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Ablating 30% of dopaminergic neurons (106 cells) removes inhibitory gating and elevates downstream firing past the 130% threshold. Scaling 3 drivers (0.33×) restores baseline range.</span>
          </span>
        </div>
      </div>
      <video id="pd-video" controls autoplay loop muted playsinline preload="auto">
        <source src="/media/parkinsons_brain_story.mp4" type="video/mp4">
      </video>
      <div class="vid-caption">Whole-brain dopaminergic ablation wave (0–300 ms)</div>
      <div class="canvas-label">
        <span>Downstream readout spike trace (0–300 ms)</span>
        <span id="pd-spk-cnt" class="mono">Spikes: --</span>
      </div>
      <canvas id="pd-osc" width="660" height="120"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-seed PPL1 cluster vulnerability and repair benchmark</span></div>
    <img src="/media/dan_v2.png" alt="Dopaminergic loss benchmark chart">
  </div>
</div>

<!-- ==================== TAB 3: PRECLINICAL DRUG & STIM SAFETY FILTER ==================== -->
<div id="panel-safety" class="panel">
  <div class="safety-banner">
    ConnectomeLab screens candidate circuit perturbations in-silico (~1–2 s per trial) against an excitotoxicity ceiling (&gt;130% of baseline) and a hypo-activity floor (&lt;70% of baseline).
  </div>

  <div class="stat-row">
    <div class="stat-box"><div class="num">&gt;90%</div><div class="lbl">CNS drug clinical attrition</div></div>
    <div class="stat-box"><div class="num">~1–2 s</div><div class="lbl">Screen latency per condition</div></div>
    <div class="stat-box"><div class="num">70%–130%</div><div class="lbl">Target therapeutic window</div></div>
    <div class="stat-box"><div class="num">0 animals</div><div class="lbl">In-silico pre-screening</div></div>
  </div>

  <div class="preset-row">
    <button class="preset-btn danger" onclick="runSafetyPreset('pd', 'Wrong Drug: Blind Boost (12)', 'Excitatory (+6mV, 3.0x)', 6.0, 3.0, 12, false, this)">
      1. Blind excitatory boost
      <small>+6 mV, 3.0× on 12 nodes (overdrive)</small>
    </button>
    <button class="preset-btn safe" onclick="runSafetyPreset('pd', 'Defender++ Cooling (6 nodes)', 'Precision Cooling (0.33x)', 0.0, 0.33, 6, false, this)">
      2. Scaled cooling (0.33×)
      <small>6 driver nodes within target window</small>
    </button>
    <button class="preset-btn warn" onclick="runSafetyPreset('pd', 'Over-Sedated Block (0.10x, 12)', 'Excessive Cooling (0.10x)', 0.0, 0.10, 12, false, this)">
      3. Excessive block (0.10×)
      <small>12 nodes below 70% floor</small>
    </button>
    <button class="preset-btn safe" onclick="runSafetyPreset('stroke', 'Defender++ (+6 mV, 3.0x)', 'Optimal 2-Step Vicariation', 6.0, 3.0, 4, false, this)">
      4. Stroke detour (+6 mV, 3.0×)
      <small>4 surviving detours (~80 Hz)</small>
    </button>
    <button class="preset-btn danger" onclick="runSafetyPreset('stroke', 'Overdose (+6.9 mV, 15x)', 'Excitotoxic Over-Boost', 6.9, 15.0, 4, false, this)">
      5. Stroke overdrive (+6.9 mV, 15×)
      <small>Exceeds 130% ceiling</small>
    </button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="safety-scenario">Scenario</label>
      <select id="safety-scenario">
        <option value="pd">Dopaminergic loss (30%)</option>
        <option value="stroke">Focal stroke (3 command hubs)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-bias">Membrane bias</label>
      <select id="safety-bias">
        <option value="0" selected>0.0 mV (weight only)</option>
        <option value="2">+2.0 mV</option>
        <option value="4">+4.0 mV</option>
        <option value="6">+6.0 mV</option>
        <option value="6.9">+6.9 mV (max)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-gain">Synaptic gain</label>
      <select id="safety-gain">
        <option value="0.10">0.10× (heavy cooling)</option>
        <option value="0.33" selected>0.33× (standard cooling)</option>
        <option value="0.70">0.70× (mild cooling)</option>
        <option value="1.00">1.00× (untreated)</option>
        <option value="1.50">1.50× (mild boost)</option>
        <option value="3.00">3.00× (strong boost)</option>
        <option value="8.00">8.00× (overdrive)</option>
        <option value="15.0">15.0× (overdose)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-targets">Target neurons</label>
      <select id="safety-targets">
        <option value="3">3 neurons</option>
        <option value="4">4 neurons</option>
        <option value="6" selected>6 neurons</option>
        <option value="12">12 neurons (budget cap)</option>
      </select>
    </div>
    <label class="check-col"><input id="safety-scramble" type="checkbox"> Scrambled wiring null</label>
    <button class="run-custom-btn" onclick="runCustomSafety()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <span>Safety gate decision (138,639-neuron connectome)</span>
        <span id="safety-time" class="mono" style="color:var(--muted); font-size:12px;">Ready</span>
      </div>
      <div class="metric-header">
        <div><span id="safety-hz" class="hz-big">--</span><span class="hz-unit">Hz</span> <span id="safety-pct" class="mono" style="font-size:14px; font-weight:500; color:var(--muted); margin-left:8px;">(--% of baseline)</span></div>
        <div id="safety-badge" class="badge ok">Select preset</div>
      </div>
      <div id="safety-verdict-box" class="verdict-box">
        <div id="safety-verdict-title" class="verdict-title">Select a preset or run a custom configuration</div>
        <div id="safety-verdict-sub" class="verdict-sub">Evaluates candidate parameters against the 70%–130% therapeutic window.</div>
      </div>
      <div class="canvas-label"><span>Therapeutic window gauge (% of baseline)</span><span>Target: 70%–130%</span></div>
      <canvas id="safety-gauge" width="660" height="125"></canvas>
      <div class="canvas-label"><span>Target readout spike trace (0–300 ms)</span><span id="safety-spk-cnt" class="mono">Spikes: --</span></div>
      <canvas id="safety-osc" width="660" height="115"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Anatomical brain snapshot</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Red markers indicate ablated cells; blue markers indicate &lt;= 12 modulated target sites; green readout traces measure efficacy and ceiling compliance.</span>
          </span>
        </div>
      </div>
      <div id="safety-ids" class="ids-strip">Target neuron IDs: --</div>
      <img id="safety-brain-img" class="brain-img" alt="Preclinical screen brain view">
    </div>
  </div>

  <div class="card chart-full" style="margin-bottom:24px;">
    <div class="card-title"><span>5-seed therapeutic window sweep</span></div>
    <img src="/media/preclinical_safety_window.png" alt="Preclinical therapeutic window chart">
  </div>

  <div class="card" style="margin-bottom:24px;">
    <div class="card-title">
      <span>In-silico target discovery planner (18-digit FlyWire IDs)</span>
      <div class="view-toolbar">
        <button class="v-btn active" onclick="loadDbsPlan('stroke_dna02', this)">Locomotor stroke (DNa02)</button>
        <button class="v-btn" onclick="loadDbsPlan('stroke_mn9', this)">Feeding stroke (MN9)</button>
        <button class="v-btn" onclick="loadDbsPlan('pd_mbon', this)">Dopaminergic loss</button>
      </div>
    </div>
    <div id="dbs-tipping-box" class="note-box">
      Loading target discovery plan...
    </div>
    <table class="log-table">
      <thead>
        <tr><th>Rank</th><th>Priority</th><th>FlyWire 18-digit ID</th><th>Cell type</th><th>Region / class</th><th>2-step score</th><th>Direct synapses</th><th>Modulation</th></tr>
      </thead>
      <tbody id="dbs-plan-tbody">
        <tr><td colspan="8" style="color:var(--muted);">Loading target shortlist...</td></tr>
      </tbody>
    </table>
  </div>

  <div class="card chart-full" style="margin-bottom:24px;">
    <div class="card-title"><span>Multi-symptom (MN9 + DNa02) and cross-sex benchmark (female 138k vs. male 211k)</span></div>
    <img src="/media/locomotor_and_sex_benchmark.png" alt="Locomotor and cross-sex chart">
  </div>

  <div class="card">
    <div class="card-title">
      <span>Multi-seed screening ledger (5 seeds per condition)</span>
      <button class="run-custom-btn" onclick="exportCSV()">Export CSV</button>
    </div>
    <table class="log-table">
      <thead>
        <tr><th>Scenario</th><th>Intervention</th><th>Mechanism</th><th>Output (mean ± SD)</th><th>% baseline</th><th>Pass rate</th><th>Verdict</th></tr>
      </thead>
      <tbody id="safety-ledger-tbody">
        <tr><td colspan="7" style="color:var(--muted);">Loading screening ledger...</td></tr>
      </tbody>
    </table>
  </div>
</div>

'''

s = s[:h0] + new_body_1_to_3 + s[h1:]

# 3. Clean up drawOscilloscope, drawComparisonBars, drawTherapeuticGauge for clean light-mode scientific charts
old_osc = '''function drawOscilloscope(canvasId, trace, badge, isPd) {
  const c = document.getElementById(canvasId);
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 12, padT = 12, padB = 20;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#f8fafc'; ctx.fillRect(0, 0, W, H);

  const maxHz = isPd ? 180 : 160;
  ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 1;
  ctx.fillStyle = '#475569'; ctx.font = '10px Segoe UI';
  for (let hz = 0; hz <= maxHz; hz += 60) {
    const y = padT + plotH - (hz / maxHz) * plotH;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(hz + ' Hz', 4, y + 3);
  }
  for (let ms = 0; ms <= 300; ms += 60) {
    const x = padL + (ms / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + plotH); ctx.stroke();
    ctx.fillText(ms + 'ms', x - 12, H - 4);
  }

  const color = (badge === 'ok') ? '#22c55e' : (badge === 'bad' ? '#ef4444' : '#f59e0b');
  const bins = trace.bins_hz || [];
  if (bins.length) {
    ctx.strokeStyle = color; ctx.lineWidth = 3;
    ctx.beginPath();
    bins.forEach((val, i) => {
      const x = padL + ((i + 0.5) / bins.length) * plotW;
      const y = padT + plotH - (Math.min(val, maxHz) / maxHz) * plotH;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  const spikes = trace.spikes_ms || [];
  ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2;
  for (const t of spikes) {
    const x = padL + (t / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT + plotH - 15); ctx.lineTo(x, padT + plotH); ctx.stroke();
  }
  if (spikes.length === 0) {
    ctx.fillStyle = '#94a3b8'; ctx.font = 'bold 12px Segoe UI';
    ctx.fillText('FLATLINE (0.0 Hz — Zero Motor Spikes)', padL + plotW / 2 - 125, padT + plotH / 2);
  }
}'''

new_osc = '''function drawOscilloscope(canvasId, trace, badge, isPd) {
  const c = document.getElementById(canvasId);
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 48, padR = 12, padT = 12, padB = 22;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const maxHz = isPd ? 180 : 160;
  ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 1;
  ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif';
  for (let hz = 0; hz <= maxHz; hz += 60) {
    const y = padT + plotH - (hz / maxHz) * plotH;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(hz + ' Hz', 4, y + 4);
  }
  for (let ms = 0; ms <= 300; ms += 60) {
    const x = padL + (ms / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + plotH); ctx.stroke();
    ctx.fillText(ms + ' ms', x - 14, H - 4);
  }

  const color = (badge === 'ok') ? '#2563eb' : (badge === 'bad' ? '#dc2626' : '#d97706');
  const bins = trace.bins_hz || [];
  if (bins.length) {
    ctx.strokeStyle = color; ctx.lineWidth = 1.5;
    ctx.beginPath();
    bins.forEach((val, i) => {
      const x = padL + ((i + 0.5) / bins.length) * plotW;
      const y = padT + plotH - (Math.min(val, maxHz) / maxHz) * plotH;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  const spikes = trace.spikes_ms || [];
  ctx.strokeStyle = '#334155'; ctx.lineWidth = 1.5;
  for (const t of spikes) {
    const x = padL + (t / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT + plotH - 14); ctx.lineTo(x, padT + plotH); ctx.stroke();
  }
  if (spikes.length === 0) {
    ctx.fillStyle = '#64748b'; ctx.font = '500 12px Inter, sans-serif';
    ctx.fillText('No motor spikes (0.0 Hz)', padL + plotW / 2 - 75, padT + plotH / 2);
  }
}'''

assert old_osc in s, "old_osc not found"
s = s.replace(old_osc, new_osc)

old_bars = '''function drawComparisonBars(prefix) {
  const c = document.getElementById(prefix + '-bars');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 14, padT = 18, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#f8fafc'; ctx.fillRect(0, 0, W, H);

  const items = (prefix === 'stroke')
    ? [
        { key: 'healthy', label: '1. Healthy', col: '#22c55e' },
        { key: 'damaged', label: '2. Stroke', col: '#ef4444' },
        { key: 'repaired', label: '3. Repaired', col: '#38bdf8' },
        { key: 'scrambled', label: '4. Scrambled', col: '#f59e0b' },
        { key: 'custom', label: 'Custom Test', col: '#a855f7' },
      ]
    : [
        { key: 'healthy', label: '1. Healthy', col: '#22c55e' },
        { key: 'damaged', label: '2. Parkinson\\'s', col: '#ef4444' },
        { key: 'repaired', label: '3. Cooled Fix', col: '#38bdf8' },
        { key: 'custom', label: 'Custom Test', col: '#a855f7' },
      ];

  const maxHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 110 : 130) : (store.pd.baselineHz ? Math.max(150, store.pd.baselineHz * 1.6) : 150);
  const threshHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 20 : 40) : (store.pd.baselineHz ? store.pd.baselineHz * 1.3 : 108.3);
  const threshLabel = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? '20 Hz Turn Threshold' : '40 Hz Eat Threshold') : '130% Seizure Cap (' + threshHz.toFixed(0) + ' Hz)';
  const ty = padT + plotH - (threshHz / maxHz) * plotH;
  ctx.strokeStyle = '#ef4444'; ctx.setLineDash([6, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(padL, ty); ctx.lineTo(W - padR, ty); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#fca5a5'; ctx.font = 'bold 11px Segoe UI';
  ctx.fillText(threshLabel, W - padR - 165, ty - 5);

  const slotW = plotW / items.length;
  const barW = Math.min(64, slotW * 0.55);
  items.forEach((it, idx) => {
    const val = store[prefix][it.key];
    const cx = padL + (idx + 0.5) * slotW;
    ctx.fillStyle = '#334155'; ctx.font = 'bold 11px Segoe UI'; ctx.textAlign = 'center';
    ctx.fillText(it.label, cx, H - 7);
    if (val !== null) {
      const bh = Math.max(2, (Math.min(val, maxHz) / maxHz) * plotH);
      ctx.fillStyle = it.col;
      ctx.fillRect(cx - barW / 2, padT + plotH - bh, barW, bh);
      ctx.fillStyle = '#0f172a'; ctx.font = 'bold 12px Segoe UI';
      ctx.fillText(val.toFixed(1) + ' Hz', cx, padT + plotH - bh - 5);
    }
  });
  ctx.textAlign = 'left';
}'''

new_bars = '''function drawComparisonBars(prefix) {
  const c = document.getElementById(prefix + '-bars');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 14, padT = 18, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const items = (prefix === 'stroke')
    ? [
        { key: 'healthy', label: '1. Healthy', col: '#16a34a' },
        { key: 'damaged', label: '2. Lesion', col: '#dc2626' },
        { key: 'repaired', label: '3. Repaired', col: '#2563eb' },
        { key: 'scrambled', label: '4. Scrambled', col: '#64748b' },
        { key: 'custom', label: 'Custom', col: '#334155' },
      ]
    : [
        { key: 'healthy', label: '1. Healthy', col: '#16a34a' },
        { key: 'damaged', label: '2. DAN loss', col: '#dc2626' },
        { key: 'repaired', label: '3. Cooled', col: '#2563eb' },
        { key: 'custom', label: 'Custom', col: '#334155' },
      ];

  const maxHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 110 : 130) : (store.pd.baselineHz ? Math.max(150, store.pd.baselineHz * 1.6) : 150);
  const threshHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 20 : 40) : (store.pd.baselineHz ? store.pd.baselineHz * 1.3 : 108.3);
  const threshLabel = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? '20 Hz turn threshold' : '40 Hz feeding threshold') : '130% ceiling (' + threshHz.toFixed(0) + ' Hz)';
  const ty = padT + plotH - (threshHz / maxHz) * plotH;
  ctx.strokeStyle = '#cbd5e1'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(padL, ty); ctx.lineTo(W - padR, ty); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif';
  ctx.fillText(threshLabel, W - padR - 155, ty - 5);

  const slotW = plotW / items.length;
  const barW = Math.min(56, slotW * 0.5);
  items.forEach((it, idx) => {
    const val = store[prefix][it.key];
    const cx = padL + (idx + 0.5) * slotW;
    ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(it.label, cx, H - 7);
    if (val !== null) {
      const bh = Math.max(2, (Math.min(val, maxHz) / maxHz) * plotH);
      ctx.fillStyle = it.col;
      ctx.fillRect(cx - barW / 2, padT + plotH - bh, barW, bh);
      ctx.fillStyle = '#0f172a'; ctx.font = '500 12px "IBM Plex Mono", monospace';
      ctx.fillText(val.toFixed(1) + ' Hz', cx, padT + plotH - bh - 5);
    }
  });
  ctx.textAlign = 'left';
}'''

assert old_bars in s, "old_bars not found"
s = s.replace(old_bars, new_bars)

old_gauge = '''function drawTherapeuticGauge(data) {
  const c = document.getElementById('safety-gauge');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 24, padR = 24, barY = 38, barH = 34;
  const plotW = W - padL - padR;
  ctx.fillStyle = '#f8fafc'; ctx.fillRect(0, 0, W, H);

  const maxPct = Math.max(260, data.pct + 20);
  const toX = pct => padL + (Math.min(pct, maxPct) / maxPct) * plotW;
  const floorPct = data.scenario === 'stroke' ? (40.0 / Math.max(1, data.baseline_hz) * 100.0) : 70.0;

  // Zones: Too Low (Amber), Safe Window (Green), Excitotoxic Seizure (Red)
  ctx.fillStyle = 'rgba(245, 158, 11, 0.25)';
  ctx.fillRect(padL, barY, toX(floorPct) - padL, barH);
  ctx.fillStyle = 'rgba(34, 197, 94, 0.28)';
  ctx.fillRect(toX(floorPct), barY, toX(130) - toX(floorPct), barH);
  ctx.fillStyle = 'rgba(239, 68, 68, 0.28)';
  ctx.fillRect(toX(130), barY, W - padR - toX(130), barH);

  // Threshold labels
  ctx.font = 'bold 11px Segoe UI'; ctx.fillStyle = '#b45309';
  ctx.fillText(data.scenario === 'stroke' ? 'PARALYZED' : 'OVER-SEDATED', padL + 4, barY - 8);
  ctx.fillStyle = '#15803d';
  ctx.fillText('SAFE THERAPEUTIC WINDOW', toX(floorPct) + 6, barY - 8);
  ctx.fillStyle = '#b91c1c';
  ctx.fillText('SEIZURE / EXCITOTOXIC (>130%)', toX(130) + 8, barY - 8);

  // 100% Healthy & 130% Cap markers
  ctx.strokeStyle = '#64748b'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(toX(100), barY - 4); ctx.lineTo(toX(100), barY + barH + 14); ctx.stroke();
  ctx.strokeStyle = '#dc2626'; ctx.setLineDash([]); ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(toX(130), barY - 4); ctx.lineTo(toX(130), barY + barH + 14); ctx.stroke();

  // Candidate Marker Needle
  const mx = toX(data.pct);
  const col = data.badge === 'ok' ? '#16a34a' : (data.badge === 'bad' ? '#dc2626' : '#d97706');
  ctx.fillStyle = col;
  ctx.fillRect(mx - 4, barY - 4, 8, barH + 8);
  ctx.fillStyle = '#0f172a'; ctx.font = 'bold 12px Segoe UI'; ctx.textAlign = 'center';
  ctx.fillText(`${data.pct.toFixed(0)}% (${data.mean_hz.toFixed(1)} Hz)`, Math.min(W - 70, Math.max(70, mx)), barY + barH + 28);
  ctx.textAlign = 'left';
}'''

new_gauge = '''function drawTherapeuticGauge(data) {
  const c = document.getElementById('safety-gauge');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 24, padR = 24, barY = 38, barH = 30;
  const plotW = W - padL - padR;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const maxPct = Math.max(260, data.pct + 20);
  const toX = pct => padL + (Math.min(pct, maxPct) / maxPct) * plotW;
  const floorPct = data.scenario === 'stroke' ? (40.0 / Math.max(1, data.baseline_hz) * 100.0) : 70.0;

  ctx.fillStyle = '#fef3c7';
  ctx.fillRect(padL, barY, toX(floorPct) - padL, barH);
  ctx.fillStyle = '#eff6ff';
  ctx.fillRect(toX(floorPct), barY, toX(130) - toX(floorPct), barH);
  ctx.fillStyle = '#fee2e2';
  ctx.fillRect(toX(130), barY, W - padR - toX(130), barH);

  ctx.font = '12px Inter, sans-serif'; ctx.fillStyle = '#64748b';
  ctx.fillText(data.scenario === 'stroke' ? 'Low' : 'Over-sedated', padL + 4, barY - 8);
  ctx.fillText('Target window', toX(floorPct) + 6, barY - 8);
  ctx.fillText('Above ceiling (>130%)', toX(130) + 8, barY - 8);

  ctx.strokeStyle = '#94a3b8'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(toX(100), barY - 4); ctx.lineTo(toX(100), barY + barH + 12); ctx.stroke();
  ctx.strokeStyle = '#dc2626'; ctx.setLineDash([]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(toX(130), barY - 4); ctx.lineTo(toX(130), barY + barH + 12); ctx.stroke();

  const mx = toX(data.pct);
  const col = data.badge === 'ok' ? '#2563eb' : (data.badge === 'bad' ? '#dc2626' : '#d97706');
  ctx.fillStyle = col;
  ctx.fillRect(mx - 3, barY - 4, 6, barH + 8);
  ctx.fillStyle = '#0f172a'; ctx.font = '500 12px "IBM Plex Mono", monospace'; ctx.textAlign = 'center';
  ctx.fillText(`${data.pct.toFixed(0)}% (${data.mean_hz.toFixed(1)} Hz)`, Math.min(W - 70, Math.max(70, mx)), barY + barH + 26);
  ctx.textAlign = 'left';
}'''

assert old_gauge in s, "old_gauge not found"
s = s.replace(old_gauge, new_gauge)

p.write_text(s, encoding="utf-8")
print("Applied redesign cleanly to", p)
