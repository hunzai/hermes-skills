-- divs-to-environments.lua
--
-- Pandoc Lua filter that handles fenced-Div blocks in chapter.md.
--
-- Two behaviours:
--
-- 1. The `bilingual` Div is special-cased. It expects two child Divs
--    classed `en` and `de`. The filter writes BOTH children's inner
--    content as LaTeX strings, then emits ONE raw LaTeX `tabular` block
--    with two p-columns of equal width:
--
--        \begin{tabular}{@{}p{0.48\linewidth}@{\hspace{4mm}}p{0.48\linewidth}@{}}
--          ...EN content... & ...DE content... \\
--        \end{tabular}
--
--    This produces reliable side-by-side text that paginates as a single
--    table row. Paragraphs inside each cell render correctly because
--    p-columns are vertical-mode.
--
-- 2. Any OTHER classed Div is wrapped in `\begin{<class>}...\end{<class>}`
--    so existing LaTeX environments (e.g. raw passthrough) still work.
--
-- Source-side syntax:
--
--     ::: bilingual
--     ::: en
--     English text...
--     :::
--     ::: de
--     Deutscher Text...
--     :::
--     :::

local function find_child_div(el, class_name)
  for _, block in ipairs(el.content) do
    if block.t == 'Div' and block.classes and block.classes[1] == class_name then
      return block.content
    end
  end
  return nil
end

local function blocks_to_latex(blocks)
  if blocks == nil then return '' end
  -- Wrap blocks into a Pandoc document and ask pandoc to render the body
  -- as LaTeX. We then strip nothing — the resulting LaTeX is whatever
  -- pandoc would have produced for that content normally (paragraphs,
  -- bold, italic, links, footnotes, etc.).
  local doc = pandoc.Pandoc(blocks)
  return pandoc.write(doc, 'latex')
end

-- IMPORTANT: traverse top-down so that when we hit a `bilingual` Div we
-- still see its inner `en` and `de` Divs as Divs (not as already-rewritten
-- RawBlocks from the generic fallback branch). Default pandoc filter order
-- processes children first; that would erase the inner Divs before the
-- bilingual handler runs.
local Filter = {traverse = 'topdown'}

function Filter.Div(el)
  if not el.classes or #el.classes == 0 then
    return nil  -- pass through untouched
  end
  local class_name = el.classes[1]

  if class_name == 'bilingual' then
    local en_blocks = find_child_div(el, 'en')
    local en_latex = blocks_to_latex(en_blocks)

    -- EN + Urdu (RTL) variant. If an `ur` child Div is present, build an
    -- EN-left / Urdu-right row: the Urdu cell is wrapped in the bidi `RTL`
    -- environment (right-to-left, right-aligned) and set in \urdufont. Both
    -- the `bidi` package and \urdufont are loaded by book.latex ONLY for an
    -- Urdu edition (guarded by the `has_urdu` template var), so the default
    -- EN/DE path below is completely unaffected.
    local ur_blocks = find_child_div(el, 'ur')
    if ur_blocks ~= nil then
      local ur_latex = blocks_to_latex(ur_blocks)
      local tex =
        '\\par\\bigskip\\noindent' ..
        '\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{0.45\\linewidth}' ..
        '@{\\hspace{3mm}}!{\\color{earthTan}\\vrule width 0.4pt}@{\\hspace{3mm}}' ..
        '>{\\raggedright\\arraybackslash}p{0.45\\linewidth}@{}}\n' ..
        '\\textbf{\\textcolor{charcoalBrown}{EN}}\\par\\smallskip ' ..
        en_latex ..
        ' & ' ..
        '\\textbf{\\textcolor{charcoalBrown}{UR}}\\par\\smallskip ' ..
        '\\begin{RTL}{\\urdufont ' .. ur_latex .. '}\\end{RTL}' ..
        ' \\\\\n' ..
        '\\end{tabular}\\par\\bigskip'
      return pandoc.RawBlock('latex', tex)
    end

    local de_blocks = find_child_div(el, 'de')
    local de_latex = blocks_to_latex(de_blocks)

    -- Build the tabular row. Two equal p-columns separated by a thin
    -- earth-tan vertical rule (the `!{...}` inserts a full-row-height rule
    -- between the columns). Columns are 0.45\linewidth each with a 3mm gap
    -- on either side of the rule. Column labels are the ISO locale codes
    -- "EN" / "DE" in charcoal (dark, print-safe) — never the words
    -- "English" / "Deutsch".
    local tex =
      '\\par\\bigskip\\noindent' ..
      '\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{0.45\\linewidth}' ..
      '@{\\hspace{3mm}}!{\\color{earthTan}\\vrule width 0.4pt}@{\\hspace{3mm}}' ..
      '>{\\raggedright\\arraybackslash}p{0.45\\linewidth}@{}}\n' ..
      '\\textbf{\\textcolor{charcoalBrown}{EN}}\\par\\smallskip ' ..
      en_latex ..
      ' & ' ..
      '\\textbf{\\textcolor{charcoalBrown}{DE}}\\par\\smallskip ' ..
      de_latex ..
      ' \\\\\n' ..
      '\\end{tabular}\\par\\bigskip'
    return pandoc.RawBlock('latex', tex)
  end

  if class_name == 'oknotok' then
    -- Two images side by side (✅ OK | ❌ NOT OK) sized to the upper portion
    -- so the bilingual text follows below on the same page. Additive: does
    -- not touch the bilingual / generic paths. Author syntax:
    --     ::: oknotok
    --     ![ok ...](images/x-ok.jpg)
    --     ![not ok ...](images/x-not-ok.jpg)
    --     :::
    local srcs = {}
    pandoc.walk_block(el, {Image = function(im) srcs[#srcs + 1] = im.src end})
    local function cell(src)
      if not src then return '' end
      return '\\includegraphics[width=0.46\\linewidth,height=0.32\\textheight,keepaspectratio]{' .. src .. '}'
    end
    if #srcs == 0 then return nil end
    local tex =
      '\\par\\medskip\\noindent\\begin{center}' ..
      '\\begin{tabular}{@{}c@{\\hspace{5mm}}c@{}}\n' ..
      cell(srcs[1]) .. ' & ' .. cell(srcs[2]) .. ' \\\\\n' ..
      '\\end{tabular}\\end{center}\\par\\smallskip'
    return pandoc.RawBlock('latex', tex)
  end

  -- Generic fallback: wrap the Div as a matching LaTeX environment.
  -- Skip `en` / `de` here — they are only meaningful inside `bilingual`
  -- and are handled by that branch. If we see one outside a bilingual
  -- wrapper, just pass through unchanged (no env wrapping).
  if class_name == 'en' or class_name == 'de' or class_name == 'ur' then
    return nil
  end
  local result = {pandoc.RawBlock('latex', '\\begin{' .. class_name .. '}')}
  for _, block in ipairs(el.content) do
    result[#result + 1] = block
  end
  result[#result + 1] = pandoc.RawBlock('latex', '\\end{' .. class_name .. '}')
  return result
end

return {Filter}
