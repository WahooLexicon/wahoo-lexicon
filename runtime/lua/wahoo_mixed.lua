-- Wahoo Lexicon：仅拦截独立混合词翻译器生成的组句候选。
-- Copyright (c) 2026 Wahoo Lexicon contributors.
-- 采用 GNU LGPL 第3版；全文见仓库 LICENSE，发行包 licenses/wahoo-runtime/LICENSE。
-- 运行需要支持自动加载模块的 librime-lua。
local M = {}

function M.init(env)
  env.inner = Component.ScriptTranslator(env.engine, "mixed_words", "script_translator")
  assert(env.inner, "Wahoo mixed script translator unavailable")
end

function M.fini(env)
  env.inner = nil
end

function M.func(input, seg, env)
  local translation = env.inner:query(input, seg)
  if not translation then return end
  for candidate in translation:iter() do
    -- 不改写原候选，保留词频、拼写、匹配范围及部分匹配行为。
    if candidate:get_genuine().type ~= "sentence" then
      yield(candidate)
    end
  end
end

return M
