// 変更の提案（F6、構想書§11 Phase E）。
//
// 提案は要素ごとの変更の一覧。ここが持つのは、提案の保存（localStorage）と、変更ごとの採る・捨てるの判断。
// 変更を当てる・検証する・差分の図を作るのは、すべてバックエンド（viewer/proposals.py）。
//
// 見ている間（review）は、テキストの欄を差分に、図を差分の図に切り替える。エディタのテキストは、
// 「採った変更をテキストに入れる」を押すまで変わらない（§12-5 Human authority）。

const PROPOSAL_STORAGE_KEY = "sysmlViewerProposals";
const OP_LABELS = { insert: "足す", delete: "消す", replace: "書き直す", rename: "名前を変える", move: "動かす" };
const DIFF_MARKS = { added: ["＋", "#1e6b32"], removed: ["−", "#b3261e"], changed: ["～", "#7a4a00"] };

let proposals = []; // [{id, title, summary, source, intent, elementIds, baseText, problems, changes}]
// changes: [{change, reason, decision: open|accepted|rejected|applied, decidedAt}]
let activeProposalId = null;
let proposalScope = new Set(); // Ctrl+クリックで選んだ範囲。空なら、選択中の要素
let reviewing = false;
let reviewMode = "remaining"; // remaining: 捨てていない変更すべて / accepted: 採ったものだけ / 数: その変更だけ
let diffEditor = null;
let reviewSequence = 0; // 古い応答で新しい表示を上書きしないため（updateModelNow と同じ）
let effects = {}; // 変更の番号 → 採ったときの結果
let latestPreview = null;
let revealChange = false; // 次に描いたとき、最初の変更の所まで動かす
let proposalMessage = ""; // 頼む欄の下に出す文
let asking = false;

function el(tag, options = {}, ...children) {
  const node = document.createElement(tag);
  const { onclick, className, text, ...attributes } = options;
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  if (onclick) node.addEventListener("click", onclick);
  if (tag === "button") node.type = "button";
  for (const [name, value] of Object.entries(attributes)) {
    if (value === true) node.setAttribute(name, "");
    else if (value !== false && value !== null && value !== undefined) node.setAttribute(name, value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

function loadProposals() {
  try {
    const stored = JSON.parse(localStorage.getItem(PROPOSAL_STORAGE_KEY) || "{}");
    proposals = Array.isArray(stored.proposals) ? stored.proposals : [];
    activeProposalId = stored.activeProposalId || null;
  } catch (e) {
    proposals = [];
  }
}

function saveProposals() {
  try {
    localStorage.setItem(PROPOSAL_STORAGE_KEY, JSON.stringify({ proposals, activeProposalId }));
  } catch (e) {
    proposalMessage = "ブラウザに保存できませんでした。ページを閉じると、提案と判断は消えます。";
  }
}

function activeProposal() {
  return proposals.find((p) => p.id === activeProposalId) || null;
}

function indicesOf(proposal, ...decisions) {
  return proposal.changes.map((c, n) => (decisions.includes(c.decision) ? n : -1)).filter((n) => n >= 0);
}

function requestPreview(proposal, selected, viewType) {
  return postJson("/api/proposal/preview", {
    text: editor.getValue(),
    changes: proposal.changes.map((c) => c.change),
    selected,
    view_type: viewType || null,
    pinned_positions: viewType ? getPinnedPositionsForView(viewType) : {},
    element_ids: proposal.elementIds,
  });
}

// 指摘の増減だけを見るときの結果。変更ごとに同じ組み合わせを何度も見るので、テキストと案が同じ間は覚えておく
const effectCache = { key: null, results: new Map() };

function requestEffect(proposal, selected) {
  const key = `${proposal.id}\n${editor.getValue()}`;
  if (effectCache.key !== key) Object.assign(effectCache, { key, results: new Map() });
  const { results } = effectCache;
  const name = selected.join(",");
  if (!results.has(name)) {
    const result = requestPreview(proposal, selected);
    results.set(name, result);
    result.catch(() => results.delete(name));
  }
  return results.get(name);
}

// ---------------------------------------------------------------- 範囲

function currentScope() {
  if (proposalScope.size > 0) return [...proposalScope];
  return selectedElementId ? [selectedElementId] : [];
}

function toggleProposalScope(elementId) {
  if (proposalScope.has(elementId)) proposalScope.delete(elementId);
  else proposalScope.add(elementId);
  markProposalScope();
  showBottomPanel("proposal-panel");
  renderProposalPanel();
}

function markProposalScope() {
  document.querySelectorAll("#diagram-container .sysml-node").forEach((g) => {
    g.classList.toggle("proposal-scope", !reviewing && proposalScope.has(g.getAttribute("data-element-id")));
  });
}

function onElementSelected() {
  if (!document.getElementById("proposal-panel").hidden) renderProposalPanel();
}

// ---------------------------------------------------------------- 頼む・読み込む

function addProposals(found, { source, intent = "", elementIds = [], baseText, problems = [] }) {
  const stamp = Date.now();
  found.forEach((p, n) => {
    proposals.push({
      id: `${stamp}-${n}`,
      title: p.title,
      summary: p.summary,
      source,
      intent,
      elementIds,
      baseText,
      problems,
      changes: p.changes.map((c) => ({ ...c, decision: "open", decidedAt: null })),
    });
  });
  openProposal(`${stamp}-0`);
}

async function askForProposals(intent, count) {
  const elementIds = currentScope();
  const baseText = editor.getValue();
  // 案は 1 つずつ作る。前の案を伝えて、考え方の違うものにする
  const avoid = [];
  asking = true;
  try {
    for (let n = 1; n <= count; n++) {
      proposalMessage = `提案を作っています（${n} / ${count}）…`;
      renderProposalPanel();
      const data = await postJson("/api/propose", { text: baseText, intent, element_ids: elementIds, avoid });
      if (!data.available) {
        proposalMessage = `提案を作れませんでした: ${data.error}`;
        return;
      }
      avoid.push(`${data.proposal.title}: ${data.proposal.summary}`);
      proposalMessage = `${n} 案できました（最後の案は往復 ${data.rounds} 回、${data.tokens} トークン）。`;
      addProposals([data.proposal], { source: "viewer", intent, elementIds, baseText, problems: data.problems });
    }
  } catch (e) {
    proposalMessage = `提案を作れませんでした: ${e.message}`;
  } finally {
    asking = false;
    renderProposalPanel();
  }
}

async function copyRequest(intent) {
  try {
    const data = await postJson("/api/proposal/request", {
      text: editor.getValue(),
      intent,
      element_ids: currentScope(),
    });
    if (data.error) {
      proposalMessage = data.error;
    } else {
      await navigator.clipboard.writeText(data.request);
      proposalMessage = "依頼文をコピーしました。LLM の答えを下の欄に貼り付けてください。";
    }
  } catch (e) {
    proposalMessage = `依頼文をコピーできませんでした: ${e.message}`;
  }
  renderProposalPanel();
}

async function readAnswer(answer, intent) {
  try {
    const data = await postJson("/api/proposal/read", { answer });
    if (data.error) {
      proposalMessage = `読み込めませんでした: ${data.error}`;
    } else {
      proposalMessage = `${data.proposals.length} 案を読み込みました。`;
      proposalDrafts.answer = "";
      addProposals(data.proposals, { source: "貼り付け", intent, elementIds: currentScope(), baseText: editor.getValue() });
    }
  } catch (e) {
    proposalMessage = `読み込めませんでした: ${e.message}`;
  }
  renderProposalPanel();
}

// ---------------------------------------------------------------- 見る

function openProposal(id) {
  activeProposalId = id;
  reviewMode = "remaining";
  effects = {};
  saveProposals();
  showBottomPanel("proposal-panel");
  startReview();
}

function startReview() {
  reviewing = true;
  revealChange = true;
  document.getElementById("monaco-container").hidden = true;
  document.getElementById("monaco-diff-container").hidden = false;
  if (!diffEditor) {
    diffEditor = monaco.editor.createDiffEditor(document.getElementById("monaco-diff-container"), {
      readOnly: true,
      renderSideBySide: false,
      minimap: { enabled: false },
      automaticLayout: true,
    });
    diffEditor.setModel({
      original: monaco.editor.createModel("", "plaintext"),
      modified: monaco.editor.createModel("", "plaintext"),
    });
  }
  refreshReview();
}

function stopReview() {
  reviewing = false;
  reviewSequence++;
  document.getElementById("monaco-container").hidden = false;
  document.getElementById("monaco-diff-container").hidden = true;
  document.getElementById("review-banner").hidden = true;
  if (latestModel) {
    renderDiagram(latestModel.svg);
    applyFindingsOverlay(latestFindings);
    applyNodeFilters();
    markProposalScope();
  }
  renderProposalPanel();
}

function onModelRefreshed() {
  if (reviewing) refreshReview();
  else markProposalScope();
}

function shownIndices(proposal) {
  if (typeof reviewMode === "number") return [reviewMode];
  return reviewMode === "accepted" ? indicesOf(proposal, "accepted") : indicesOf(proposal, "accepted", "open");
}

// 差分と図を作り直し、続けて、まだ入れていない変更ごとに「採ると指摘がどう変わるか」を求める。
async function refreshReview() {
  const proposal = activeProposal();
  if (!proposal) {
    stopReview();
    return;
  }
  const sequence = ++reviewSequence;
  latestPreview = null;
  effects = {};
  renderProposalPanel();
  try {
    const data = await requestPreview(proposal, shownIndices(proposal), currentViewType);
    if (sequence !== reviewSequence) return;
    latestPreview = data;
    renderReview(proposal, data);
    renderProposalPanel();
    const accepted = indicesOf(proposal, "accepted");
    for (const n of indicesOf(proposal, "open", "accepted", "rejected")) {
      // その変更を採る前と後の差。採ったほかの変更は、当ててあるものとして比べる
      const others = accepted.filter((k) => k !== n);
      const [without, withIt] = await Promise.all([
        requestEffect(proposal, others),
        requestEffect(proposal, [...others, n].sort((a, b) => a - b)),
      ]);
      if (sequence !== reviewSequence) return;
      effects[n] = { without, withIt };
      renderProposalPanel();
    }
  } catch (e) {
    if (sequence !== reviewSequence) return;
    latestPreview = { error: `確かめられませんでした: ${e.message}` };
    renderReview(proposal, latestPreview);
    renderProposalPanel();
  }
}

function renderReview(proposal, data) {
  const banner = document.getElementById("review-banner");
  banner.hidden = false;
  banner.textContent = "";
  const shown = typeof reviewMode === "number" ? `変更 ${reviewMode + 1} だけ`
    : reviewMode === "accepted" ? "採った変更だけ" : "捨てていない変更すべて";
  banner.append(
    el("strong", { text: `「${proposal.title}」を当てた場合（${shown}）` }),
    el("span", { className: "diff-legend-added", text: "＋ 足した" }),
    el("span", { className: "diff-legend-removed", text: "− 消した" }),
    el("span", { className: "diff-legend-changed", text: "～ 変えた" }),
    el("button", { text: "元の表示に戻す", onclick: stopReview })
  );
  const text = editor.getValue();
  const reveal = revealChange;
  revealChange = false;
  if (reveal && !data.error) {
    const once = diffEditor.onDidUpdateDiff(() => {
      once.dispose();
      diffEditor.revealFirstDiff();
    });
  }
  diffEditor.getModel().original.setValue(text);
  diffEditor.getModel().modified.setValue(data.error ? text : data.text);
  if (data.error) {
    banner.append(el("span", { className: "proposal-problem", text: `当てられません: ${data.error}` }));
    if (latestModel) renderDiagram(latestModel.svg);
    return;
  }
  const container = document.getElementById("diagram-container");
  container.innerHTML = data.diagram.svg;
  applyDiagramZoom();
  markDiff(container, data.diagram);
  container.querySelectorAll(".sysml-node").forEach((g) => {
    g.addEventListener("click", (event) => {
      event.stopPropagation();
      const id = g.getAttribute("data-element-id");
      const before = id.startsWith("-") ? id.slice(1) : data.diagram.before_ids[id];
      if (before) selectElement(before);
    });
  });
  const first = container.querySelector(".diff-added, .diff-removed, .diff-changed");
  if (reveal && first) first.scrollIntoView({ block: "center", inline: "center" });
}

function markDiff(container, diagram) {
  container.querySelectorAll(".sysml-node").forEach((g) => {
    const status = diagram.nodes[g.getAttribute("data-element-id")];
    if (!status) return;
    g.classList.add(`diff-${status}`);
    const rect = g.querySelector("rect");
    if (!rect) return; // 線で描く要素（色は線に付く）
    const [mark, color] = DIFF_MARKS[status];
    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", parseFloat(rect.getAttribute("x")) + parseFloat(rect.getAttribute("width")) - 14);
    text.setAttribute("y", parseFloat(rect.getAttribute("y")) + 13);
    text.setAttribute("class", "diff-mark");
    text.setAttribute("fill", color);
    text.textContent = mark;
    rect.after(text);
  });
  container.querySelectorAll(".sysml-edge").forEach((line) => {
    const status = diagram.edges[line.getAttribute("data-edge-id")];
    if (status) line.classList.add(`diff-${status}`);
  });
}

// ---------------------------------------------------------------- 決める・入れる

function decide(proposal, n, decision) {
  const change = proposal.changes[n];
  change.decision = change.decision === decision ? "open" : decision; // もう一度押すと取り消す
  change.decidedAt = change.decision === "open" ? null : new Date().toISOString();
  saveProposals();
  if (reviewing) refreshReview();
  else startReview(); // 変わる所を見ないまま決めることのないように
}

async function applyAccepted(proposal) {
  const accepted = indicesOf(proposal, "accepted");
  const before = editor.getValue();
  let data;
  try {
    data = await requestPreview(proposal, accepted);
  } catch (e) {
    data = { error: e.message };
  }
  if (data.error || editor.getValue() !== before) {
    proposalMessage = `入れられませんでした: ${data.error || "テキストが変わりました"}`;
    renderProposalPanel();
    return;
  }
  replaceEditorText(data.text);
  const now = new Date().toISOString();
  for (const n of accepted) Object.assign(proposal.changes[n], { decision: "applied", decidedAt: now });
  proposal.baseText = editor.getValue();
  proposal.problems = [];
  reviewMode = "remaining";
  saveProposals();
  proposalMessage = `${accepted.length} 件の変更をテキストに入れました（エディタで Ctrl+Z を押すと戻せます）。`;
  stopReview();
}

// ---------------------------------------------------------------- 表示

const proposalDrafts = { intent: "", count: "1", answer: "" }; // 描き直しても、書きかけを消さない

function describeChange(change) {
  const where = change.after ? `（${change.after} の後）` : change.before ? `（${change.before} の前）` : "";
  const label = OP_LABELS[change.op] || String(change.op);
  if (change.op === "insert") return `${label}: ${change.parent} の中に${where}`;
  if (change.op === "rename") return `${label}: ${change.target} → ${change.name}`;
  if (change.op === "move") return `${label}: ${change.target} → ${change.parent} の中${where}`;
  return `${label}: ${change.target}`;
}

function describeFindings(before, after, removed, added) {
  return `指摘 ${before}件 → ${after}件（消える ${removed}、増える ${added}）`;
}

function effectElement(n) {
  const effect = effects[n];
  if (!effect) return el("div", { className: "proposal-note", text: "採った場合を確かめています…" });
  if (effect.withIt.error) {
    return el("div", { className: "proposal-problem", text: `採れません: ${effect.withIt.error}` });
  }
  if (effect.without.error) {
    return el("div", { className: "proposal-problem", text: "採ったほかの変更どうしが合わないので、比べられません" });
  }
  const key = (f) => `${f.severity} ${f.message}`;
  const minus = (a, b) => {
    const rest = b.map(key);
    return a.filter((f) => {
      const at = rest.indexOf(key(f));
      if (at >= 0) rest.splice(at, 1);
      return at < 0;
    });
  };
  const x = effect.without.findings;
  const y = effect.withIt.findings;
  // 元のテキストからの増減どうしを比べて、この変更の分だけにする
  const added = [...minus(y.added, x.added), ...minus(x.removed, y.removed)];
  const removed = [...minus(y.removed, x.removed), ...minus(x.added, y.added)];
  const box = el("div", {
    className: added.length ? "proposal-problem" : removed.length ? "proposal-good" : "proposal-note",
    text: `採ると: ${describeFindings(x.after, y.after, removed.length, added.length)}`,
  });
  for (const f of added) box.append(el("div", { text: `＋ [${f.severity}] ${f.message}` }));
  for (const f of removed) box.append(el("div", { text: `− [${f.severity}] ${f.message}` }));
  for (const u of effect.withIt.unverified) {
    box.append(el("div", { className: "proposal-problem", text: `確かめられない参照（${u.line} 行目）: ${u.text}` }));
  }
  return box;
}

function changeElement(proposal, item, n) {
  const outside = latestPreview && (latestPreview.outside_scope || []).includes(n);
  const applied = item.decision === "applied";
  const button = (decision, label) =>
    el("button", {
      text: label,
      "aria-pressed": String(item.decision === decision),
      onclick: () => decide(proposal, n, decision),
    });
  return el(
    "li",
    { className: `proposal-change ${item.decision}${reviewMode === n ? " focused" : ""}` },
    el(
      "div",
      {},
      el("div", { className: "proposal-what", text: `${n + 1}. ${describeChange(item.change)}` }),
      item.reason ? el("div", { text: `理由: ${item.reason}` }) : null,
      typeof item.change.text === "string" ? el("pre", { text: item.change.text }) : null,
      outside ? el("div", { className: "proposal-problem", text: "頼んだ範囲の外を変えます" }) : null,
      applied
        ? el("div", { className: "proposal-good", text: `テキストに入れました（${new Date(item.decidedAt).toLocaleString()}）` })
        : reviewing ? effectElement(n) : null
    ),
    applied
      ? el("div", {}, el("button", { text: "まだ決めていない状態に戻す", onclick: () => decide(proposal, n, "open") }))
      : el(
          "div",
          { className: "proposal-row proposal-decision" },
          button("accepted", "採る"),
          button("rejected", "捨てる"),
          el("button", {
            text: "これだけ見る",
            "aria-pressed": String(reviewing && reviewMode === n),
            onclick: () => {
              reviewMode = reviewMode === n ? "remaining" : n;
              startReview();
            },
          })
        )
  );
}

function reviewElement() {
  const proposal = activeProposal();
  const box = el("div", { className: "proposal-review" });
  if (!proposal) {
    box.append(el("p", { className: "proposal-note", text: "提案はまだありません。左の欄で頼むか、LLM の答えを貼り付けてください。" }));
    return box;
  }
  const select = el("select", { "aria-label": "見る案" });
  proposals.forEach((p, n) => {
    select.append(el("option", { value: p.id, text: `${n + 1}. ${p.title}`, selected: p.id === activeProposalId }));
  });
  select.addEventListener("change", () => openProposal(select.value));
  const accepted = indicesOf(proposal, "accepted");
  box.append(
    el(
      "div",
      { className: "proposal-row" },
      select,
      reviewing ? null : el("button", { text: "差分を見る", onclick: startReview }),
      el("button", { text: "案を比べる", disabled: proposals.length < 2, onclick: compareProposals }),
      el("button", {
        text: "この案を消す",
        onclick: () => {
          proposals = proposals.filter((p) => p !== proposal);
          activeProposalId = proposals.length ? proposals[proposals.length - 1].id : null;
          saveProposals();
          stopReview();
        },
      })
    )
  );
  if (proposal.summary) box.append(el("div", { text: proposal.summary }));
  if (proposal.intent) box.append(el("div", { className: "proposal-note", text: `頼んだこと: ${proposal.intent}` }));
  for (const p of proposal.problems) {
    box.append(el("div", { className: "proposal-problem", text: `直し切れなかった問題: ${p}` }));
  }
  if (proposal.baseText !== editor.getValue()) {
    box.append(
      el(
        "div",
        { className: "proposal-row proposal-problem" },
        "提案を作ったときと、今のテキストが違います。今のテキストに当てて確かめます。",
        el("button", {
          text: "提案のときのテキストを開く",
          onclick: () => {
            replaceEditorText(proposal.baseText);
            renderProposalPanel();
          },
        })
      )
    );
  }
  if (reviewing) {
    const mode = (value, label) =>
      el("button", {
        text: label,
        "aria-pressed": String(reviewMode === value),
        onclick: () => {
          reviewMode = value;
          refreshReview();
        },
      });
    box.append(
      el("div", { className: "proposal-row proposal-decision" }, "見る範囲:", mode("remaining", "捨てていない変更すべて"), mode("accepted", "採った変更だけ"))
    );
    if (latestPreview === null) {
      box.append(el("div", { className: "proposal-note", text: "確かめています…" }));
    } else if (latestPreview.error) {
      box.append(el("div", { className: "proposal-problem", text: `当てられません: ${latestPreview.error}` }));
    } else {
      const f = latestPreview.findings;
      box.append(el("div", {
        className: f.added.length ? "proposal-problem" : "proposal-good",
        text: `見ている変更を当てると: ${describeFindings(f.before, f.after, f.removed.length, f.added.length)}`,
      }));
    }
  }
  const list = el("ol", { className: "proposal-changes" });
  proposal.changes.forEach((c, n) => list.append(changeElement(proposal, c, n)));
  box.append(
    list,
    el("button", {
      text: `採った変更をテキストに入れる（${accepted.length} 件）`,
      disabled: accepted.length === 0,
      onclick: () => applyAccepted(proposal),
    })
  );
  return box;
}

function askElement() {
  const scope = currentScope();
  const intent = el("textarea", { rows: 3, placeholder: "例: タンクの容量と、あふれを検知するセンサーを足す", "aria-label": "頼みたいこと" });
  intent.value = proposalDrafts.intent;
  const answer = el("textarea", { rows: 3, placeholder: "LLM の答え（JSON）", "aria-label": "LLM の答え" });
  answer.value = proposalDrafts.answer;
  const count = el("select", { "aria-label": "案の数" });
  for (const n of ["1", "2", "3"]) count.append(el("option", { value: n, text: `${n} 案`, selected: n === proposalDrafts.count }));
  const ask = el("button", { text: "提案を作る", onclick: () => askForProposals(intent.value, Number(count.value)) });
  const copy = el("button", { text: "依頼文をコピー", onclick: () => copyRequest(intent.value) });
  const read = el("button", { text: "読み込む", onclick: () => readAnswer(answer.value, intent.value) });
  const update = () => {
    Object.assign(proposalDrafts, { intent: intent.value, answer: answer.value, count: count.value });
    ask.disabled = copy.disabled = asking || !intent.value.trim();
    read.disabled = asking || !answer.value.trim();
  };
  for (const input of [intent, answer, count]) input.addEventListener("input", update);
  update();
  return el(
    "div",
    { className: "proposal-ask" },
    el("div", { text: `範囲: ${scope.length ? scope.join("、") : "モデル全体"}` }),
    el(
      "div",
      { className: "proposal-row proposal-note" },
      "図の要素を選ぶと、その中に限ります（Ctrl+クリックで複数）。",
      scope.length
        ? el("button", {
            text: "範囲を外す",
            onclick: () => {
              proposalScope.clear();
              selectedElementId = null;
              document.querySelectorAll(".selected, .impacted").forEach((e) => e.classList.remove("selected", "impacted"));
              renderInspector(null);
              markProposalScope();
              renderProposalPanel();
            },
          })
        : null
    ),
    intent,
    el("div", { className: "proposal-row" }, count, ask, copy),
    el("div", { className: "proposal-note", text: "「提案を作る」は OpenAI の API を呼びます（1 案につき最大 3 回）。" }),
    answer,
    el("div", { className: "proposal-row" }, read),
    el("div", { role: "status", text: proposalMessage })
  );
}

function renderProposalPanel() {
  const panel = document.getElementById("proposal-panel");
  const pane = document.getElementById("inspector");
  const focused = panel.contains(document.activeElement) ? document.activeElement : null;
  const label = focused && focused.getAttribute("aria-label");
  const range = focused && focused.tagName === "TEXTAREA" ? [focused.selectionStart, focused.selectionEnd] : null;
  const scrollTop = pane.scrollTop;
  panel.textContent = "";
  panel.append(el("div", { className: "proposal-columns" }, askElement(), reviewElement()));
  pane.scrollTop = scrollTop;
  if (label) {
    const again = panel.querySelector(`[aria-label="${label}"]`);
    again.focus();
    if (range) again.setSelectionRange(...range);
  }
}

function showBottomPanel(id) {
  document.querySelectorAll(".bottom-tab").forEach((tab) => {
    const selected = tab.dataset.panel === id;
    tab.setAttribute("aria-selected", String(selected));
    document.getElementById(tab.dataset.panel).hidden = !selected;
  });
}

// ---------------------------------------------------------------- 案を比べる

async function compareProposals() {
  const dialog = document.getElementById("proposal-compare");
  const columns = el("div", { className: "compare-columns" });
  dialog.textContent = "";
  dialog.append(
    el("div", { className: "proposal-row" }, el("strong", { text: "案を比べる（捨てていない変更をすべて当てた場合）" }),
      el("button", { text: "閉じる", onclick: () => dialog.close() })),
    columns
  );
  dialog.showModal();
  for (const proposal of proposals) {
    const body = el("div", { text: "確かめています…" });
    const diagram = el("div", { className: "compare-diagram" });
    columns.append(
      el(
        "section",
        { className: "compare-column" },
        el("h3", { text: proposal.title }),
        proposal.summary ? el("div", { text: proposal.summary }) : null,
        body,
        el("div", {}, el("button", {
          text: "この案を見る",
          onclick: () => {
            dialog.close();
            openProposal(proposal.id);
          },
        })),
        diagram
      )
    );
    requestPreview(proposal, indicesOf(proposal, "open", "accepted"), currentViewType)
      .then((data) => {
        body.textContent = "";
        if (data.error) {
          body.append(el("div", { className: "proposal-problem", text: `当てられません: ${data.error}` }));
          return;
        }
        const count = (status) => Object.values(data.diagram.nodes).filter((s) => s === status).length;
        const f = data.findings;
        body.append(
          el("div", { text: `変更 ${proposal.changes.length} 件。図の要素: 足す ${count("added")}、消す ${count("removed")}、変える ${count("changed")}` }),
          el("div", {
            className: f.added.length ? "proposal-problem" : "proposal-good",
            text: describeFindings(f.before, f.after, f.removed.length, f.added.length),
          }),
          ...f.added.map((x) => el("div", { className: "proposal-problem", text: `＋ [${x.severity}] ${x.message}` }))
        );
        diagram.innerHTML = data.diagram.svg;
        markDiff(diagram, data.diagram);
        const first = diagram.querySelector(".diff-added, .diff-removed, .diff-changed");
        if (first) first.scrollIntoView({ block: "center", inline: "nearest" });
      })
      .catch((e) => {
        body.textContent = `確かめられませんでした: ${e.message}`;
      });
  }
}

function setupProposals() {
  loadProposals();
  document.querySelectorAll(".bottom-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      showBottomPanel(tab.dataset.panel);
      if (tab.dataset.panel === "proposal-panel") renderProposalPanel();
    });
  });
}
