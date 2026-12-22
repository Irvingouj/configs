-- I develop the plugin from this checkout on Windows; machines without it clone from GitHub.
local checkout = "D:/Dev/prflow.nvim"

return {
  {
    "Irvingouj/prflow.nvim",
    dir = vim.uv.fs_stat(checkout) and checkout or nil,
    -- Must load at startup: review mode starts by itself in git repos.
    event = "VeryLazy",
    opts = {
      keys = {
        -- gitsigns maps ]h/[h buffer-locally in LazyVim, which would shadow these.
        next = "]r",
        prev = "[r",
      },
    },
  },
}
