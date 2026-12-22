local blocked = require("config.blocked")

-- The arrows would scroll the completion menu and undo the hjkl habit, so it is ctrl + n / ctrl + p only.
local function block(arrow, item, key)
  local alternatives = blocked.check({
    { want = "Pick the " .. item .. " item", press = key },
    { want = "Move the cursor", press = "ctrl + e closes the menu, then the " .. arrow .. " arrow works" },
  })
  return {
    function(cmp)
      if cmp.is_menu_visible() then
        blocked.nag("NO ARROWS", alternatives)
        return true
      end
    end,
    "fallback",
  }
end

return {
  {
    "saghen/blink.cmp",
    optional = true,
    opts = {
      keymap = {
        ["<Down>"] = block("down", "next", "ctrl + n"),
        ["<Up>"] = block("up", "previous", "ctrl + p"),
      },
    },
  },
}
