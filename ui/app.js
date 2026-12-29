const $ = (s) => document.querySelector(s)
const esc = (v) =>
  String(v ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const pages = { projects: 'プロジェクト', templates: 'テンプレート', themes: 'テーマ', assets: '資産', orgs: '組織' }
const icons = [
  'M3 6h7l2 2h9v12H3z',
  'M4 4h16v16H4z M4 10h16 M10 10v10',
  'M12 3a9 9 0 1 0 0 18a3 3 0 0 0 0-6h4a5 5 0 0 0 5-5q0-7-9-7 M8 9h1 M14 8h1 M6 14h1',
  'M12 2L2 7l10 5 10-5-10-5z M2 17l10 5 10-5 M2 12l10 5 10-5',
  'M4 21V4h11v17M15 10h5v11M8 8h3 M8 13h3 M2 21h20',
]
const colors = {
  bg: '背景',
  surface: 'パネル',
  raised: '選択背景',
  border: '境界線',
  fg: '本文',
  muted: '補助文字',
  accent: '主色',
  'accent-fg': '主色上の文字',
  secondary: '副色',
}
let data,
  org,
  page = 'projects',
  selected = '',
  pick = '',
  mode = 'light',
  timer
const byId = (arr, id) => arr.find((x) => x.id === id)
const options = (arr, id) =>
  arr
    .map((x) => `<option value="${esc(x.id)}" ${id === x.id ? 'selected' : ''}>${esc(x.name)}</option>`)
    .join('')
const swatches = (t) =>
  `<div class="swatches">${['accent', 'secondary', 'fg', 'raised', 'bg'].map((k) => `<i style="--swatch:${t[mode][k]}"></i>`).join('')}</div>`
function notice(message) {
  const el = $('dialog').open ? $('#error') : $('#notice')
  el.textContent = message
  el.hidden = false
  clearTimeout(timer)
  if (el.id === 'notice') timer = setTimeout(() => (el.hidden = true), 4800)
}
async function api(path, body) {
  const res = await fetch(
    '/api/' + path,
    body
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ...body, revisionCatalog: data.revision }),
        }
      : {},
  )
  const value = await res.json()
  if (!res.ok) throw Error(value.error)
  return value
}
async function load(id = org?.id) {
  data = await api('state')
  org = byId(data.orgs, id) || data.orgs[0]
  render()
}
function render() {
  $('#project-list').replaceChildren()
  $('#toggle-list').hidden = true
  $('#org').innerHTML = options(data.orgs, org.id)
  $('nav').innerHTML = Object.entries(pages)
    .map(
      ([key, label], i) =>
        `<button class="ir-item" data-page="${key}" ${key === page ? 'aria-current="page"' : ''}><svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[i]}"/></svg>${label}</button>`,
    )
    .join('')
  $('#crumb').textContent = org.name + ' / ' + pages[page]
  $('h1').textContent = pages[page]
  $('#add').hidden = page === 'assets'
  $('#add').textContent = page === 'projects' ? 'テーマを管理' : '＋ ' + pages[page] + 'を追加'
  if (page === 'projects') return projects()
  if (page === 'assets') return renderAssets()
  const items = page === 'orgs' ? data.orgs : org[page]
  $('#content').innerHTML =
    '<div class="grid">' +
    items
      .map((item) => {
        let summary =
          page === 'themes'
            ? swatches(item) +
              '<small>' +
              ['accent', 'secondary', 'fg'].map((k) => item[mode][k].toUpperCase()).join('　') +
              '</small>'
            : page === 'orgs'
              ? `<p>テーマ ${item.themes.length} 件　テンプレート ${item.templates.length} 件</p>`
              : `<p>${esc(item.description)}</p><small>${esc(item.base)} / ${esc(byId(org.themes, item.theme)?.name)}<br>${data.versions[org.id + '/' + item.id]}</small>`
        return `<section class="item"><h2>${esc(item.name)}</h2>${summary}<div class="row">${page === 'themes' ? `<button data-preview="${item.id}">見本</button>` : `<small>${esc(item.id)}</small>`}<div>${page === 'orgs' ? '' : `<button data-copy="${item.id}">複製</button> `}<button data-edit="${item.id}">編集</button></div></div></section>`
      })
      .join('') +
    '</div>' +
    (items.length ? '' : '<p>右上から追加してください。</p>')
}
function preview(theme) {
  const vars = Object.entries(theme[mode])
    .map(([k, c]) => '--' + k + ':' + c)
    .join(';')
  return `<div class="preview" style="${vars};--radius:${theme.radius}px"><div class="sample">
  <div><em>今日の作業</em><em>今週の計画</em><em>完了済み</em></div>
  <div><div class="row"><b>タスク</b><strong>＋ 追加</strong></div><div class="line"></div>
  <div class="row"><span>✓　仕様の確認</span><span>完了</span></div>
  <div class="row"><span>○　変更をレビュー</span><span>今日</span></div></div></div></div>`
}
function renderAssets() {
  const groups = [
    ['skills', 'AI Skills（Claude Code / Codex / agy 同期対象）', data.assets?.skills || []],
    ['prompts', 'プロンプト集（Workspace / Management 連携）', data.assets?.prompts || []],
    ['typst', 'Typst テンプレート（Workspace Docs 用）', data.assets?.typst || []],
  ]
  $('#content').innerHTML = groups
    .map(
      ([kind, heading, list]) =>
        `<section class="asset-group"><div class="bar"><h2>${esc(heading)}</h2><small class="ir-num">${list.length} 件</small></div>` +
        (list.length
          ? '<div class="grid">' +
            list
              .map(
                (item) =>
                  `<section class="item"><h3>${esc(item.name)}</h3><p>${esc(item.description || '')}</p><div class="row"><small>${esc(item.path)}</small><button data-asset-kind="${esc(kind)}" data-asset-id="${esc(item.id)}">内容を見る</button></div></section>`,
              )
              .join('') +
            '</div>'
          : '<p class="ir-empty">まだ登録されていません。</p>') +
        '</section>',
    )
    .join('')
}
function projects() {
  const list = data.projects.filter((x) => x.org === org.id)
  const p = list.find((x) => x.path === selected) || list[0]
  if (!p) {
    $('#content').innerHTML =
      '<div class="empty"><h2>登録済みプロジェクトはありません</h2><p>Workspace の「新しいプロジェクト」で組織とテンプレートを選ぶと、ここに表示されます。</p><button data-page="templates">テンプレートを見る</button></div>'
    return
  }
  selected = p.path
  const theme = byId(org.themes, pick) || byId(org.themes, p.theme)
  const dual = ['web', 'library', 'study'].includes(p.adapter)
  if (!dual) mode = 'light'
  const update = p.template && p.version !== data.versions[org.id + '/' + p.template]
  $('#toggle-list').hidden = false
  $('#project-list').innerHTML =
    `<div class="list"><input type="search" class="ir-field" placeholder="プロジェクトを検索" aria-label="検索">
  ${list.map((x) => `<button data-project="${esc(x.path)}" class="ir-item" ${x === p ? 'aria-current="page"' : ''}><i class="dot" style="--swatch:${byId(org.themes, x.theme)?.light.accent}"></i><span>${esc(x.path)}<small>${x.adapter ? esc(byId(org.themes, x.theme)?.name) : 'UI なし'}</small></span></button>`).join('')}</div>`
  $('#content').innerHTML = `<section class="detail"><div class="pad">
  <div class="bar"><div><h2>${esc(p.path)}</h2><p>${esc(byId(org.templates, p.template)?.name || '既存プロジェクト')} ${esc(p.version)}</p></div>
  ${dual ? '<div class="mode">' + ['ライト', 'ダーク'].map((n, i) => `<button data-mode="${i ? 'dark' : 'light'}" class="${(mode === 'dark') === !!i ? 'active' : ''}">${n}</button>`).join('') + '</div>' : ''}</div>
  ${
    p.adapter && theme
      ? preview(theme) +
        `<div class="bar" style="margin-top:20px"><h3>テーマを選択</h3><small>共通部品のプレビュー</small></div>
  <div class="options">${org.themes.map((t) => `<button data-theme="${t.id}" class="${t === theme ? 'active' : ''}" aria-pressed="${t === theme}">${swatches(t)}${esc(t.name)} ${t === theme ? '✓' : ''}</button>`).join('')}</div>
  <p>${['web', 'library'].includes(p.adapter) ? '配信中の画面には再ビルド後に反映されます。' : 'この画面はライト配色に対応しています。'}</p>`
      : '<p>このプロジェクトに画面テーマはありません。</p>'
  }
  </div><div class="actions">${update ? '<button data-action="update">テンプレート更新</button>' : ''}${p.undo ? '<button data-action="undo">前のテーマに戻す</button>' : ''}${p.adapter ? '<button class="ir-action primary" data-action="theme">差分を確認</button>' : ''}</div></section>`
  $('.list input').oninput = (e) =>
    document
      .querySelectorAll('[data-project]')
      .forEach((b) => (b.hidden = !b.dataset.project.toLowerCase().includes(e.target.value.toLowerCase())))
}
function modal(title, html, submit, save) {
  $('#modal').innerHTML =
    `<form><h2>${esc(title)}</h2>${html}<p id="error" class="error" role="alert"></p><div class="actions"><button type="button" id="cancel">閉じる</button>${submit ? `<button class="ir-action primary">${submit}</button>` : ''}</div></form>`
  $('#cancel').onclick = () => $('dialog').close()
  $('form').onsubmit = async (e) => {
    e.preventDefault()
    if (!submit) return
    e.submitter.disabled = true
    try {
      await save(Object.fromEntries(new FormData(e.target)))
      $('dialog').close()
      notice('保存しました')
    } catch (err) {
      notice(err.message)
    } finally {
      e.submitter.disabled = false
    }
  }
  $('dialog').showModal()
}
async function change(action) {
  const p = data.projects.find((x) => x.path === selected)
  const body = { path: selected, action, theme: pick || p.theme }
  const result = await api('change', body)
  const blocked = result.conflicts.length
  modal(
    body.path + ' の変更',
    `<p>${blocked ? '個別の変更を検出したため更新を中止しました。' : result.files + ' ファイルの変更'}</p><pre>${esc(blocked ? result.conflicts.join('\n') : result.diff || 'ファイルの内容は同じです。')}</pre>`,
    blocked || !result.changed ? null : '反映する',
    async () => {
      await api('change', { ...body, apply: true, revision: result.revision })
      pick = ''
      await load()
      if (p.adapter === 'studio') location.reload()
    },
  )
}
function edit(id, copy = false) {
  const items = page === 'orgs' ? data.orgs : org[page]
  const item = byId(items, id),
    updating = item && !copy
  const value = item || {}
  let fields = `<div class="columns"><label>名前<input name="name" required maxlength="64" value="${esc(value.name)}${copy ? ' コピー' : ''}"></label><label>ID（英小文字・数字・-）<input name="id" required pattern="[a-z][a-z0-9\\-]{0,47}" value="${updating ? id : ''}" ${updating ? 'readonly' : ''}></label></div>`
  if (page === 'templates') {
    fields += `<div class="columns"><label>構成<select name="base" ${updating ? 'disabled' : ''}>${options(
      [
        { id: 'web', name: 'React + FastAPI' },
        { id: 'cli', name: 'Python CLI' },
        { id: 'minimal', name: 'ドキュメントのみ' },
      ],
      value.base,
    )}</select></label><label>既定のテーマ<select name="theme">${options(org.themes, value.theme)}</select></label></div>
    <label>説明<input name="description" maxlength="250" value="${esc(value.description)}"></label><label>固有の開発ルール（docs/PROJECT.md）<textarea name="rules" rows="6" maxlength="6000">${esc(value.rules)}</textarea></label>`
  } else if (page === 'themes') {
    const t = item || org.themes[0]
    for (const k of ['light', 'dark'])
      fields += `<h3>${k === 'light' ? 'ライト' : 'ダーク'}</h3><div class="colors">${Object.entries(colors)
        .map(
          ([key, name]) =>
            `<label>${name}<input type="color" name="${k}.${key}" value="${t[k][key]}"></label>`,
        )
        .join('')}</div>`
    fields += `<label>角丸<select name="radius">${options(
      [0, 4, 8, 12, 16].map((n) => ({ id: n, name: n + ' px' })),
      t.radius,
    )}</select></label><p>テーマの保存後、各プロジェクトで差分を確認して反映できます。</p>`
  } else if (!updating)
    fields += '<p>現在の組織のテーマとテンプレートを複製します。以降は独立して編集できます。</p>'
  modal(pages[page] + (updating ? 'を編集' : 'を追加'), fields, '保存', async (form) => {
    const orgs = structuredClone(data.orgs)
    const rows = page === 'orgs' ? orgs : byId(orgs, org.id)[page]
    let next = { name: form.name.trim(), id: form.id }
    if (page === 'orgs') next = { ...structuredClone(item || org), ...next }
    if (page === 'templates')
      Object.assign(next, {
        theme: form.theme,
        base: form.base || item.base,
        description: form.description,
        rules: form.rules,
      })
    if (page === 'themes') {
      for (const k of ['light', 'dark'])
        next[k] = Object.fromEntries(Object.keys(colors).map((c) => [c, form[k + '.' + c]]))
      next.radius = Number(form.radius)
    }
    if (updating) rows[items.indexOf(item)] = next
    else rows.push(next)
    data = await api('catalog', { orgs })
    org = byId(data.orgs, org.id)
    render()
  })
}
function toggleList(open) {
  document.body.classList.toggle('show-list', open)
  $('#toggle-list').setAttribute('aria-expanded', String(open))
  $('#toggle-list').textContent = open ? '詳細へ戻る' : 'プロジェクト一覧'
  if (open) $('.list input')?.focus()
}
$('#toggle-list').onclick = () => toggleList(!document.body.classList.contains('show-list'))
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !$('dialog').open) toggleList(false)
})
$('#org').onchange = (e) => {
  toggleList(false)
  org = byId(data.orgs, e.target.value)
  selected = pick = ''
  render()
}
$('#refresh').onclick = async () => {
  try {
    data = await api('refresh', {})
    org = byId(data.orgs, org.id) || data.orgs[0]
    render()
    notice('再読込しました')
  } catch (e) {
    notice(e.message)
  }
}
$('#add').onclick = () => {
  if (page === 'projects') {
    page = 'themes'
    render()
  } else edit()
}
document.addEventListener('click', (e) => {
  const d = e.target.closest('button')?.dataset
  if (!d) return
  if (d.assetKind && d.assetId) {
    const item = (data.assets?.[d.assetKind] || []).find((x) => x.id === d.assetId)
    if (item) {
      modal(item.name, `<p>${esc(item.path)}</p><pre>${esc(item.content || '')}</pre>`, '内容をコピー', async () => {
        await navigator.clipboard.writeText(item.content || '')
      })
    }
    return
  }
  if (d.preview) {
    const theme = byId(org.themes, d.preview)
    const previous = mode
    const html = ['light', 'dark']
      .map((k) => {
        mode = k
        return '<h3>' + (k === 'light' ? 'ライト' : 'ダーク') + '</h3>' + preview(theme)
      })
      .join('<br>')
    mode = previous
    return modal(theme.name, html, null)
  }
  if (d.action) return change(d.action).catch((e) => notice(e.message))
  if (d.edit || d.copy) return edit(d.edit || d.copy, !!d.copy)
  if (d.page || d.project) toggleList(false)
  if (d.page) page = d.page
  else if (d.project) {
    selected = d.project
    pick = ''
  } else if (d.theme) pick = d.theme
  else if (d.mode) mode = d.mode
  else return
  render()
})
load().catch((e) => notice(e.message))
