local M = {}

---@class blocked.Alternative
---@field want string What I was probably trying to do, e.g. "Move down".
---@field press string What does that instead, e.g. "j".

-- A ban that doesn't say what to press instead just leaves me stuck, so a block without alternatives refuses to exist.
---@param alternatives blocked.Alternative[]
---@return blocked.Alternative[]
function M.check(alternatives)
  assert(type(alternatives) == "table" and #alternatives > 0, "blocked: a block needs at least one alternative")
  for _, a in ipairs(alternatives) do
    assert(
      type(a.want) == "string" and a.want ~= "" and type(a.press) == "string" and a.press ~= "",
      "blocked: every alternative needs a non-empty `want` and `press`"
    )
  end
  return alternatives
end

local function line(a)
  return a.want .. ": " .. a.press
end

---@param title string
---@param alternatives blocked.Alternative[]
function M.nag(title, alternatives)
  M.check(alternatives)
  local bar = string.rep("█", 54)
  local text = { "", bar, "" }
  for _, a in ipairs(alternatives) do
    text[#text + 1] = "  [" .. line(a) .. "]"
  end
  vim.list_extend(text, { "", bar, "" })
  vim.notify(table.concat(text, "\n"), vim.log.levels.ERROR, { title = title })
end

---@param modes string|string[]
---@param key string
---@param title string
---@param alternatives blocked.Alternative[]
function M.map(modes, key, title, alternatives)
  M.check(alternatives)
  vim.keymap.set(modes, key, function()
    M.nag(title, alternatives)
  end, { desc = "Blocked: " .. table.concat(vim.tbl_map(line, alternatives), "; ") })
end

return M
