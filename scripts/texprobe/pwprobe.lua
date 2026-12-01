-- pwprobe.lua: the Lua half of pwprobe.sty (see there). Environment, set by tex_cache.py:
--   PWPROBE_INJECT  a Lua file returning {files = {[abs path] = {[line] = {old, new}}},
--                   parent = {[id] = parent id}}: the lines to rewrite with markers
--   PWPROBE_OUT     the JSON file written at the end of the run
local M = {}
local inject = dofile(os.getenv("PWPROBE_INJECT"))
local attr = luatexbase.new_attribute("pwprobe@call")
local UNSET = -0x7FFFFFFF
local parent = inject.parent or {}

local begun, events = {}, {}
local injected, mismatched = 0, {}

-- Global, so a call whose output spans table cells (each cell is a group) keeps its id; the end
-- marker gives back the id of the call around it.
function M.b(id)
  begun[id] = true
  tex.setattribute("global", attr, id)
end

function M.e(id)
  tex.setattribute("global", attr, parent[id] or UNSET)
end

local function rstrip(s) return (s:gsub("[%s\r]+$", "")) end

local function file_lines(name)
  if not name then return nil end
  local lines = inject.files[name]
  if lines then return lines end
  name = name:gsub("^%./", "")
  if name:sub(1, 1) ~= "/" then name = lfs.currentdir() .. "/" .. name end
  return inject.files[name]
end

luatexbase.add_to_callback("process_input_buffer", function(line)
  local lines = file_lines(status.filename)
  if not lines then return nil end
  local entry = lines[tex.inputlineno]
  if not entry then return nil end
  if rstrip(line) ~= rstrip(entry[1]) then
    mismatched[#mismatched + 1] = status.filename .. ":" .. tex.inputlineno
    return nil
  end
  injected = injected + 1
  return entry[2]
end, "pwprobe.inject")

local GLYPH, GLUE, KERN, DISC, MATH = node.id("glyph"), node.id("glue"), node.id("kern"),
  node.id("disc"), node.id("math")
local HLIST, VLIST = node.id("hlist"), node.id("vlist")
local SPACE_GLUE = {[0] = true, [13] = true, [14] = true}    -- userskip, spaceskip, xspaceskip
local LINE = 1                                               -- hlist subtype of a paragraph line
local REGULAR = 3                                            -- disc subtype from hyphenation

-- Text typeset by the output routine (running heads, footers, line numbers) carries no call:
-- the output routine can start in the middle of a call (a \section adds a penalty, the page
-- builder runs), and what it builds is not that call's output. Every glyph is shaped through
-- luaotfload, which calls pre_shaping_filter first.
luatexbase.add_to_callback("pre_shaping_filter", function(head)
  if status.output_active then
    for n in node.traverse(head) do node.unset_attribute(n, attr) end
  end
  return true
end, "pwprobe.output")

-- A shaped glyph's text, from the font: a ligature's glyph maps back to its characters.
local font_chars = {}
local function glyph_text(n)
  local chars = font_chars[n.font]
  if chars == nil then
    local f = font.getfont(n.font)
    chars = f and f.characters or false
    font_chars[n.font] = chars
  end
  local ch = chars and chars[n.char]
  local u = ch and ch.unicode
  if type(u) == "table" then
    local t = {}
    for i, c in ipairs(u) do t[i] = utf8.char(c) end
    return table.concat(t)
  elseif type(u) == "number" then
    return utf8.char(u)
  elseif n.char < 0xE000 or (n.char > 0xF8FF and n.char < 0xF0000) then
    return utf8.char(n.char)
  end
  return "?"
end

-- Each page as it is shipped out: every character once, in reading order, with its call id.
local function capture_page(head)
  local runs, cur, buf = {}, nil, {}
  local function emit(a, s)
    if a ~= cur then
      if cur and #buf > 0 then runs[#runs + 1] = {cur, table.concat(buf)} end
      cur, buf = a, {}
    end
    buf[#buf + 1] = s
  end
  local last_a, last_hyphen = nil, false
  local function walk(list)
    local inmath = false
    for n in node.traverse(list) do
      local a = node.has_attribute(n, attr)
      local t = n.id
      if t == MATH then
        if n.subtype == 0 then emit(a, "?"); inmath = true else inmath = false end
      elseif not inmath then
        if t == GLYPH then
          local s = glyph_text(n)
          emit(a, s)
          last_a, last_hyphen = a, (s == "-")
        elseif t == GLUE then
          if SPACE_GLUE[n.subtype] then emit(a, " "); last_hyphen = false end
        elseif t == KERN then
          if n.subtype == 1 and n.kern > 0 then emit(a, " ") end
        elseif t == DISC then
          if not n.pre and not n.post and not n.replace then
            -- the line was broken here, inside a word: the word goes on on the next line
            if n.subtype == REGULAR and last_hyphen and buf[#buf] == "-" then
              buf[#buf] = ""               -- the hyphen hyphenation added
            end
            last_hyphen = "broken"
          else
            for g in node.traverse_id(GLYPH, n.replace) do emit(a, glyph_text(g)) end
          end
        elseif t == HLIST or t == VLIST then
          walk(n.list)
          if t == HLIST and n.subtype == LINE then
            -- a line also continues a word when it was broken after _ or / (identifiers and
            -- URLs break there without a hyphen and leave no discretionary behind)
            local tail = buf[#buf]
            if last_hyphen ~= "broken" and tail ~= "_" and tail ~= "/" then emit(last_a, " ") end
            last_hyphen = false
          end
        end
      end
    end
  end
  walk(head)
  if cur and #buf > 0 then runs[#runs + 1] = {cur, table.concat(buf)} end
  if #runs > 0 then events[#events + 1] = runs end
end

luatexbase.add_to_callback("pre_shipout_filter", function(head)
  capture_page(head)
  return true
end, "pwprobe.capture")

local function q(s)
  return '"' .. s:gsub('[%c"\\]', function(c)
    if c == '"' then return '\\"' elseif c == "\\" then return "\\\\" end
    return string.format("\\u%04x", c:byte())
  end) .. '"'
end

luatexbase.add_to_callback("wrapup_run", function()
  local out = {}
  out[#out + 1] = '{"injected_lines": ' .. injected .. ', "mismatched_lines": ['
  for i, m in ipairs(mismatched) do out[#out + 1] = (i > 1 and "," or "") .. q(m) end
  out[#out + 1] = '], "begun": ['
  local ids = {}
  for id in pairs(begun) do ids[#ids + 1] = id end
  table.sort(ids)
  for i, id in ipairs(ids) do out[#out + 1] = (i > 1 and "," or "") .. id end
  out[#out + 1] = '], "events": ['
  for i, runs in ipairs(events) do
    local parts = {}
    for j, r in ipairs(runs) do parts[j] = "[" .. r[1] .. "," .. q(r[2]) .. "]" end
    out[#out + 1] = (i > 1 and ",\n" or "\n") .. "[" .. table.concat(parts, ",") .. "]"
  end
  out[#out + 1] = "]}\n"
  local f = assert(io.open(os.getenv("PWPROBE_OUT"), "w"))
  f:write(table.concat(out))
  f:close()
end, "pwprobe.write")

return M
