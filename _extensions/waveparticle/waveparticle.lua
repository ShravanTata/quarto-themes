-- Runtime features for `waveparticle-revealjs` documents.
--
-- Document options:
--   theme-mode:      light (default) | dark | auto   -- auto follows the OS setting
--   theme-toggle:    true (default) | false          -- on-screen light/dark button
--   mode-line:       true (default) | false          -- Emacs-style status line footer
--   section-nav:     false (default) | true          -- ◀ prev | Contents | next ▶ links
--   section-numbers: true (default) | false          -- 02 on section slides, §2.3 labels
--   mode-line-cat:   true (default) | false          -- the logo rides the mode-line as progress
--   animations:      auto (default) | true | false   -- auto follows reduce-motion settings
--   title-motif:     wave (default) | bar           -- accent above the deck title
--   short-title:     text for the mode-line (default: footer text, then title)
--   palette-light:   colours for light mode from a built-in reveal.js theme:
--                    beige | default | serif | simple | sky | solarized
--   palette-dark:    colours for dark mode: blood | dark | dracula | league | moon | night
--                    (fonts, layout and features stay waveparticle's)
--   base-font-size:  body text size in px (default 36); e.g. 30 for dense decks.
--                    Everything else (headings, tables, code) scales with it.
--   title-logo:      image on the title and `{.closing}` slides: `cat` (default,
--                    the bundled logo), a path relative to the document, or false.
--                    The image is embedded, so it works with any output-dir.
--
-- Also: `## Title {.section-slide}` and `## Title {.closing}` are vertically centred,
-- and `![](fig/x.png){.themed}` shows fig/x-light.png or fig/x-dark.png to match
-- the current mode (see matplotlib/waveparticle_mpl.py: save_themed).

local valid_modes = { light = true, dark = true, auto = true }
local light_palettes = { beige = true, default = true, serif = true, simple = true, sky = true, solarized = true }
local dark_palettes = { blood = true, dark = true, dracula = true, league = true, moon = true, night = true }

-- Returns the palette name if valid for that mode, else nil (with a warning).
local function palette(meta, key, valid, other)
  if meta[key] == nil then
    return nil
  end
  local name = pandoc.utils.stringify(meta[key])
  if name == "waveparticle" or name == "" then
    return nil
  end
  if valid[name] then
    return name
  end
  local hint = other[name] and " (that is a " .. (key == "palette-light" and "dark" or "light") .. " theme)" or ""
  quarto.log.warning("waveparticle theme: " .. key .. ": '" .. name .. "' is not available" .. hint)
  return nil
end

local function read_file(path)
  local f = assert(io.open(path, "r"))
  local content = f:read("a")
  f:close()
  return content
end

local function script(name)
  return read_file(quarto.utils.resolve_path(name))
end

local mime_types = {
  png = "image/png", jpg = "image/jpeg", jpeg = "image/jpeg",
  gif = "image/gif", webp = "image/webp", svg = "image/svg+xml",
}

-- Returns a data URI for the logo, or nil.
local function logo_uri(value)
  local path
  if value == "cat" then
    path = quarto.utils.resolve_path("waveparticle-logo.png")
  else
    path = value
    if not pandoc.path.is_absolute(path) then
      path = pandoc.path.join({ pandoc.path.directory(quarto.doc.input_file), path })
    end
  end
  local f = io.open(path, "rb")
  if not f then
    quarto.log.warning("waveparticle theme: title-logo not found: " .. value)
    return nil
  end
  local data = f:read("a")
  f:close()
  local ext = (path:match("%.([%w]+)$") or ""):lower()
  local mime = mime_types[ext] or "application/octet-stream"
  return "data:" .. mime .. ";base64," .. quarto.base64.encode(data)
end

local function flag(meta, key, default)
  local value = meta[key]
  if value == nil then
    return default
  end
  return value == true
end

local function Meta(meta)
  local mode = "light"
  if meta["theme-mode"] ~= nil then
    mode = pandoc.utils.stringify(meta["theme-mode"])
  end
  if not valid_modes[mode] then
    quarto.log.warning("waveparticle theme: unknown theme-mode '" .. mode .. "', using 'light'")
    mode = "light"
  end

  local config = {
    mode = mode,
    toggle = flag(meta, "theme-toggle", true),
    modeLine = flag(meta, "mode-line", true),
    sectionNav = flag(meta, "section-nav", false),
    sectionNumbers = flag(meta, "section-numbers", true),
    modeLineCat = flag(meta, "mode-line-cat", true),
    paletteLight = palette(meta, "palette-light", light_palettes, dark_palettes),
    paletteDark = palette(meta, "palette-dark", dark_palettes, light_palettes),
  }
  local animations = meta["animations"]
  if animations == true then
    config.animations = "on"
  elseif animations == false then
    config.animations = "off"
  elseif animations ~= nil and pandoc.utils.stringify(animations) ~= "auto" then
    quarto.log.warning("waveparticle theme: animations should be auto, true or false")
  end
  if meta["title-motif"] ~= nil then
    local motif = pandoc.utils.stringify(meta["title-motif"])
    if motif == "wave" or motif == "bar" then
      config.titleMotif = motif
    else
      quarto.log.warning("waveparticle theme: title-motif should be 'wave' or 'bar', got '" .. motif .. "'")
    end
  end
  if meta["title-logo"] ~= nil and meta["title-logo"] ~= false then
    config.logo = logo_uri(pandoc.utils.stringify(meta["title-logo"]))
  end
  if meta["short-title"] ~= nil then
    config.shortTitle = pandoc.utils.stringify(meta["short-title"])
  end

  -- Bundled fonts: copied next to the output (or inlined with embed-resources),
  -- so nothing is fetched from the network.
  quarto.doc.add_html_dependency({
    name = "waveparticle-fonts",
    version = "1.0.0",
    stylesheets = { "fonts/waveparticle-fonts.css" },
    resources = {
      "fonts/IBMPlexSans-Regular.woff2",
      "fonts/IBMPlexSans-Italic.woff2",
      "fonts/IBMPlexSans-Medium.woff2",
      "fonts/IBMPlexSans-SemiBold.woff2",
      "fonts/IBMPlexSans-SemiBoldItalic.woff2",
      "fonts/IBMPlexSans-Bold.woff2",
      "fonts/IBMPlexMath-Regular.woff2",
      "fonts/JetBrainsMono-Regular.woff2",
      "fonts/JetBrainsMono-Italic.woff2",
      "fonts/JetBrainsMono-SemiBold.woff2",
      "fonts/IBMPlex-OFL.txt",
      "fonts/JetBrainsMono-OFL.txt",
    },
  })

  if meta["base-font-size"] ~= nil then
    local size = tonumber((pandoc.utils.stringify(meta["base-font-size"]):gsub("px$", "")))
    if size and size > 0 then
      -- `:root:root` outranks the theme's own :root rule regardless of order.
      quarto.doc.include_text("in-header",
        string.format("<style>:root:root { --r-main-font-size: %gpx; }</style>", size))
    else
      quarto.log.warning("waveparticle theme: base-font-size should be a number of px")
    end
  end

  -- `</` would end the inline <script> early.
  local json = pandoc.json.encode(config):gsub("</", "<\\/")

  quarto.doc.include_text(
    "in-header",
    "<script>window.WAVEPARTICLE = " .. json .. ";\n"
      .. script("waveparticle-mode.js") .. "\n"
      .. script("waveparticle-deck.js") .. "</script>"
  )
  return nil
end

local function Header(el)
  local centred = el.classes:includes("section-slide") or el.classes:includes("closing")
  if centred and not el.classes:includes("center") then
    el.classes:insert("center")
    return el
  end
  return nil
end

local function themed_variant(img, mode)
  local variant = img:clone()
  local stem, ext = img.src:match("^(.*)(%.[^./]+)$")
  if not stem then
    stem, ext = img.src, ""
  end
  variant.src = stem .. "-" .. mode .. ext
  variant.classes = variant.classes:filter(function(c) return c ~= "themed" end)
  variant.classes:insert(mode .. "-only")
  return variant
end

local function Image(img)
  if not img.classes:includes("themed") then
    return nil
  end
  return { themed_variant(img, "light"), themed_variant(img, "dark") }
end

-- PowerPoint export (`format: waveparticle-pptx`): no scripts or CSS, but
-- keep the markup working. `{.themed}` figures pick one variant (dark when
-- `theme-mode: dark`), and `## Title {.section-slide}` becomes a real section
-- header slide (Pandoc uses the "Section Header" layout for level-1 headings).
-- Colour roles as PowerPoint runs. Scheme colours follow the reference
-- document (light or dark); the rest are the palette values for `mode`.
local pptx_roles = {
  salient = { color = '<a:schemeClr val="accent1"/>' },
  accent = { color = '<a:schemeClr val="accent1"/>' },
  popout = { color = '<a:schemeClr val="accent2"/>' },
  ["accent-2"] = { color = '<a:schemeClr val="accent2"/>' },
  faded = { color = '<a:schemeClr val="tx2"/>' },
  muted = { color = '<a:schemeClr val="tx2"/>' },
  critical = { color = { light = "C92A2A", dark = "F38BA8" }, bold = true },
  highlight = { highlight = { light = "E5BEAB", dark = "634A41" } },
  subtle = { highlight = { light = "F1F1EF", dark = "1E1E2E" } },
}

local function xml_escape(text)
  return (text:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"))
end

local function role_run(span, mode)
  for _, cls in ipairs(span.classes) do
    local role = pptx_roles[cls]
    if role then
      local props = role.bold and ' b="1"' or ""
      local inner = ""
      if role.color then
        local c = role.color
        if type(c) == "table" then
          c = '<a:srgbClr val="' .. c[mode] .. '"/>'
        end
        inner = inner .. "<a:solidFill>" .. c .. "</a:solidFill>"
      end
      if role.highlight then
        inner = inner .. '<a:highlight><a:srgbClr val="' .. role.highlight[mode] .. '"/></a:highlight>'
      end
      local text = xml_escape(pandoc.utils.stringify(span))
      return pandoc.RawInline("openxml",
        "<a:r><a:rPr" .. props .. ">" .. inner .. "</a:rPr><a:t>" .. text .. "</a:t></a:r>")
    end
  end
  return nil
end

local function pptx_filter(doc)
  local mode = "light"
  if doc.meta["theme-mode"] ~= nil and pandoc.utils.stringify(doc.meta["theme-mode"]) == "dark" then
    mode = "dark"
  end
  local other = mode == "dark" and "light-only" or "dark-only"

  -- Drop `## Slide {visibility="hidden"}` slides, as Reveal does: the heading
  -- and everything up to the next slide or section heading.
  local kept, skipping = pandoc.Blocks({}), false
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" and block.level <= 2 then
      skipping = block.attributes["visibility"] == "hidden"
    end
    if not skipping then
      kept:insert(block)
    end
  end

  -- Section slides: Pandoc puts text written under a `#` heading on a separate,
  -- untitled slide. Fold short paragraphs into the section slide instead, as a
  -- smaller faded line under the title (as in the Reveal theme).
  local folded, i = pandoc.Blocks({}), 1
  while i <= #kept do
    local block = kept[i]
    if block.t == "Header" and block.level == 2 and block.classes:includes("section-slide") then
      block.level = 1
    end
    if block.t == "Header" and block.level == 1 then
      local texts, j = {}, i + 1
      while j <= #kept and (kept[j].t == "Para" or kept[j].t == "Plain") do
        table.insert(texts, pandoc.utils.stringify(kept[j]))
        j = j + 1
      end
      if #texts > 0 then
        block.content:insert(pandoc.RawInline("openxml",
          '<a:br/><a:r><a:rPr sz="1700" b="0"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill>'
          .. "</a:rPr><a:t>" .. xml_escape(table.concat(texts, " ")) .. "</a:t></a:r>"))
      end
      folded:insert(block)
      i = j
    else
      folded:insert(block)
      i = i + 1
    end
  end
  doc.blocks = folded

  -- Pandoc moves text that follows a figure or table onto a separate, untitled
  -- slide. Treat such trailing paragraphs as the figure's/table's caption.
  local function is_image_para(block)
    if block.t ~= "Para" and block.t ~= "Plain" then
      return false
    end
    local images, others = 0, 0
    for _, inline in ipairs(block.content) do
      if inline.t == "Image" then
        images = images + 1
      elseif inline.t ~= "Space" and inline.t ~= "SoftBreak" then
        others = others + 1
      end
    end
    return images == 1 and others == 0
  end

  local captioned, k = pandoc.Blocks({}), 1
  while k <= #folded do
    local block = folded[k]
    local is_float = block.t == "Figure" or block.t == "Table" or is_image_para(block)
    local texts, j = pandoc.Inlines({}), k + 1
    if is_float then
      while j <= #folded and (folded[j].t == "Para" or folded[j].t == "Plain")
          and not is_image_para(folded[j]) do
        if #texts > 0 then
          texts:insert(pandoc.Space())
        end
        texts:extend(folded[j].content)
        j = j + 1
      end
    end
    if is_float and #texts > 0 then
      if block.t == "Table" or block.t == "Figure" then
        local long = block.caption.long or pandoc.Blocks({})
        if #long > 0 then
          long[#long].content:insert(pandoc.Space())
          long[#long].content:extend(texts)
        else
          long:insert(pandoc.Plain(texts))
        end
        block.caption.long = long
        captioned:insert(block)
      else
        local img
        for _, inline in ipairs(block.content) do
          if inline.t == "Image" then img = inline end
        end
        captioned:insert(pandoc.Figure({ pandoc.Plain({ img }) }, { long = { pandoc.Plain(texts) } }))
      end
      k = j
    else
      captioned:insert(block)
      k = k + 1
    end
  end
  doc.blocks = captioned

  return doc:walk({
    Span = function(span)
      if span.classes:includes(other) then
        return {}
      end
      return role_run(span, mode)
    end,
    Div = function(div)
      if div.classes:includes(other) then
        return {}
      end
      -- Pandoc stacks a column's text above its figure/table properly, but
      -- draws a figure that comes *before* text on top of that text. Move a
      -- column's text ahead of its figures and tables.
      if div.classes:includes("column") then
        local text, floats, float_first = pandoc.Blocks({}), pandoc.Blocks({}), false
        for _, b in ipairs(div.content) do
          if b.t == "Figure" or b.t == "Table" or is_image_para(b) then
            floats:insert(b)
          else
            if #floats > 0 then
              float_first = true
            end
            text:insert(b)
          end
        end
        if float_first then
          text:extend(floats)
          div.content = text
          return div
        end
      end
      return nil
    end,
    Image = function(img)
      if img.classes:includes(other) then
        return {}
      end
      if not img.classes:includes("themed") then
        return nil
      end
      local variant = themed_variant(img, mode)
      variant.classes = variant.classes:filter(function(c) return c ~= mode .. "-only" end)
      return variant
    end,
    Header = function(el)
      if el.level == 2 and el.classes:includes("section-slide") then
        el.level = 1
        return el
      end
      return nil
    end,
  })
end

if quarto.doc.is_format("revealjs") then
  return { { Meta = Meta, Header = Header, Image = Image } }
elseif quarto.doc.is_format("pptx") then
  -- Callouts: Quarto renders them for PowerPoint at a fixed 20 pt, which clashes
  -- with the template's sizes. Flatten to "Title: text" in the body size, with
  -- the title in the callout's colour. (Callouts are Quarto custom nodes, so
  -- they need their own handler.)
  local callout_colors = { note = "accent1", tip = "accent3", warning = "accent2",
                           caution = "accent2", important = "accent2" }
  local function pptx_callout(el)
    local kind = el.type or "note"
    local title = el.title and pandoc.utils.stringify(el.title) or ""
    if title == "" then
      title = kind:sub(1, 1):upper() .. kind:sub(2)
    end
    -- Quarto hands over the content as Blocks, a single Block (often a Div)
    -- or Inlines depending on the callout; normalise to Blocks.
    local blocks
    local content, kind_of = el.content, pandoc.utils.type(el.content)
    if content == nil then
      blocks = pandoc.Blocks({})
    elseif kind_of == "Block" then
      blocks = content.t == "Div" and pandoc.Blocks(content.content) or pandoc.Blocks({ content })
    elseif kind_of == "Inlines" then
      blocks = pandoc.Blocks({ pandoc.Plain(content) })
    else
      blocks = pandoc.Blocks(content)
    end
    -- Untitled "simple"/"minimal" callouts show no label in Reveal either.
    local plain = (el.title == nil or pandoc.utils.stringify(el.title) == "")
      and (el.appearance == "simple" or el.appearance == "minimal")
    if plain then
      return blocks
    end
    local run = pandoc.RawInline("openxml",
      '<a:r><a:rPr b="1"><a:solidFill><a:schemeClr val="' .. (callout_colors[kind] or "accent1")
      .. '"/></a:solidFill></a:rPr><a:t>' .. xml_escape(title) .. ":</a:t></a:r>")
    if #blocks > 0 and (blocks[1].t == "Para" or blocks[1].t == "Plain") then
      blocks[1].content:insert(1, pandoc.Space())
      blocks[1].content:insert(1, run)
    else
      blocks:insert(1, pandoc.Para({ run }))
    end
    return blocks
  end
  return { { Pandoc = pptx_filter }, { Callout = pptx_callout } }
end
return {}
