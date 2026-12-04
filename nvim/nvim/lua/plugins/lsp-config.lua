return {
  {
    'williamboman/mason.nvim',
    lazy = false,
    config = function()
      require('mason').setup()

      -- Formatters used by conform that mason-lspconfig does not install.
      -- (verible comes with the verible LSP package, incl. verible-verilog-format)
      local registry = require('mason-registry')
      registry.refresh(function()
        for _, name in ipairs({ 'prettier', 'vsg', 'clang-format', 'goimports', 'gofumpt', 'golangci-lint' }) do
          local ok, pkg = pcall(registry.get_package, name)
          if ok and not pkg:is_installed() then
            pkg:install()
          end
        end
      end)
    end,
  },
  {
    'neovim/nvim-lspconfig',
    lazy = false,
  },
  {
    'williamboman/mason-lspconfig.nvim',
    lazy = false,
    dependencies = {
      'williamboman/mason.nvim',
      'neovim/nvim-lspconfig',
      'hrsh7th/cmp-nvim-lsp',
    },
    opts = {
      -- mason-lspconfig v2: installs + auto-enables servers via vim.lsp.enable()
      ensure_installed = {
          'tailwindcss',
          'pyright',
          'ruff',
          'sqls',
          'gopls',
          'ast_grep',
          'clangd',
          'rust_analyzer',
          'bashls',
          'yamlls',
          'html',
          'htmx',
          'lua_ls',
          'ts_ls',
          'eslint',
          'vhdl_ls',
          'verible',
      },
    },
    config = function(_, opts)
      -- applied to every server (the old `handlers` option is gone in v2)
      vim.lsp.config('*', {
        capabilities = require('cmp_nvim_lsp').default_capabilities(),
      })
      vim.lsp.config('rust_analyzer', {
        settings = {
          ['rust-analyzer'] = {
            cargo = { allFeatures = true, buildScripts = { enable = true } },
            procMacro = { enable = true },
            check = { command = 'clippy' },
            inlayHints = {
              closingBraceHints = { minLines = 20 },
              parameterHints = { enable = false },
              typeHints = { hideClosureInitialization = true },
            },
          },
        },
      })

      vim.lsp.config('gopls', {
        settings = {
          gopls = {
            gofumpt = true,
            staticcheck = true,
            usePlaceholders = true,
            completeUnimported = true,
            semanticTokens = true,
            analyses = {
              unusedparams = true,
              unusedwrite = true,
              shadow = true,
              nilness = true,
              useany = true,
            },
            codelenses = {
              gc_details = false,
              generate = true,
              test = true,
              tidy = true,
              upgrade_dependency = true,
            },
            hints = {
              assignVariableTypes = true,
              compositeLiteralFields = true,
              compositeLiteralTypes = true,
              constantValues = true,
              functionTypeParameters = true,
              parameterNames = true,
              rangeVariableTypes = true,
            },
          },
        },
      })

      vim.lsp.config('clangd', {
        cmd = {
          'clangd',
          '--background-index',
          '--clang-tidy',
          '--header-insert=never',
          '--completion-style=detailed',
          '--function-arg-placeholders=true',
          '--fallback-style=llvm',
          '--enable-config',
          '-j=4',
        },
        init_options = {
          usePlaceholders = true,
          completeUnimported = true,
          clangdFileStatus = true,
        },
      })

      vim.lsp.config('pyright', {
        settings = {
          pyright = {
            disableOrganizeImports = true,
          },
          python = {
            analysis = {
              ignore = { '*' },
            },
          },
        },
      })

      require('mason-lspconfig').setup(opts)
      vim.api.nvim_create_autocmd('LspAttach', {
        callback = function(args)
          local bufnr = args.buf
          vim.keymap.set('n', 'K', vim.lsp.buf.hover, { buffer = bufnr })
          vim.keymap.set('n', 'gd', vim.lsp.buf.definition, { buffer = bufnr })
          vim.keymap.set('n', '<leader>gd', vim.lsp.buf.definition, { buffer = bufnr })
          vim.keymap.set('n', '<leader>gr', vim.lsp.buf.references, { buffer = bufnr })
          vim.keymap.set('n', '<leader>ca', vim.lsp.buf.code_action, { buffer = bufnr })
          vim.keymap.set('n', '<space>rn', vim.lsp.buf.rename, { buffer = bufnr })
          vim.keymap.set('n', 'gi', vim.lsp.buf.implementation, { buffer = bufnr })
          vim.keymap.set('n', 'gD', vim.lsp.buf.type_definition, { buffer = bufnr })

          local client = vim.lsp.get_client_by_id(args.data.client_id)
          if not client then
            return
          end

          -- Inlay hints (Go/Rust/C++): on by default, toggle with <leader>th
          if client:supports_method('textDocument/inlayHint') then
            vim.lsp.inlay_hint.enable(true, { bufnr = bufnr })
            vim.keymap.set('n', '<leader>th', function()
              vim.lsp.inlay_hint.enable(not vim.lsp.inlay_hint.is_enabled({ bufnr = bufnr }), { bufnr = bufnr })
            end, { buffer = bufnr, desc = 'Toggle inlay hints' })
          end

          -- Code lenses (gopls: run test / tidy; rust-analyzer: run / debug)
          if client:supports_method('textDocument/codeLens') then
            vim.lsp.codelens.enable(true, { bufnr = bufnr })
          end

          -- C/C++: header <-> source
          if client.name == 'clangd' then
            vim.keymap.set('n', '<leader>ch', function()
              client:request('textDocument/switchSourceHeader', vim.lsp.util.make_text_document_params(bufnr), function(err, result)
                if err or not result then
                  vim.notify('No corresponding header/source found', vim.log.levels.WARN)
                  return
                end
                vim.cmd.edit(vim.uri_to_fname(result))
              end, bufnr)
            end, { buffer = bufnr, desc = 'Switch header/source' })
          end
        end,
      })
    end,
  },

}