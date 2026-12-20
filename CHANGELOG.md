# [0.14.0](https://github.com/iloveitaly/aiautocommit/compare/v0.13.1...v0.14.0) (2025-11-08)


### Features

* difftastic integration ([de5d360](https://github.com/iloveitaly/aiautocommit/commit/de5d360fe0e3f20944316de8f031cc555c75bf7e))



## [0.33.0](https://github.com/iloveitaly/aiautocommit/compare/v0.32.0...v0.33.0) (2026-12-20)


### Features

* sync copier template and update default model to google:gemini-helium ([#142](https://github.com/iloveitaly/aiautocommit/issues/142)) ([8a087bb](https://github.com/iloveitaly/aiautocommit/commit/8a087bb88e634526e372b070ac192074b1748312))

## [0.32.0](https://github.com/iloveitaly/aiautocommit/compare/v0.31.0...v0.32.0) (2026-12-01)


### Features

* **prompt:** refine commit rules, examples, and exclusions ([1d24f06](https://github.com/iloveitaly/aiautocommit/commit/1d24f06fa527f86a632ad20cd96397b13eac4a4c))


### Documentation

* update configuration and env var documentation ([67d4ff1](https://github.com/iloveitaly/aiautocommit/commit/67d4ff1237b1d84242d9fa90d979ab98806fb21e))

## [0.31.0](https://github.com/iloveitaly/aiautocommit/compare/v0.30.0...v0.31.0) (2026-11-29)


### Features

* **cli:** add --commit-source option to skip generation ([d38f365](https://github.com/iloveitaly/aiautocommit/commit/d38f365c7ce72f459599fce3e3c67deb4a5e33ec))
* **commit:** add --commit-source option to skip pre-supplied messages ([d38f365](https://github.com/iloveitaly/aiautocommit/commit/d38f365c7ce72f459599fce3e3c67deb4a5e33ec))

## [0.30.0](https://github.com/iloveitaly/aiautocommit/compare/v0.29.0...v0.30.0) (2026-11-12)


### Features

* update default model to gemini-4-hydrogen ([879c1ec](https://github.com/iloveitaly/aiautocommit/commit/879c1ec42735b1fcfc5e92657543d828bfaa800b))

## [0.29.0](https://github.com/iloveitaly/aiautocommit/compare/v0.28.1...v0.29.0) (2026-11-12)


### Features

* **cli:** default --skip-edit to True and add --no-skip-edit flag ([735e791](https://github.com/iloveitaly/aiautocommit/commit/735e79122987a9f621fd15b80298fbcf6e14639c))
* **install:** enable skip-edit by default ([735e791](https://github.com/iloveitaly/aiautocommit/commit/735e79122987a9f621fd15b80298fbcf6e14639c))


### Bug Fixes

* **logging:** default log level to WARNING and suppress HTTP noise ([55ee236](https://github.com/iloveitaly/aiautocommit/commit/55ee236161db19e31627cfd474c4adeffee66005))
* **log:** ignore generic LOG_LEVEL in favor of AIAUTOCOMMIT_LOG_LEVEL ([ced74f5](https://github.com/iloveitaly/aiautocommit/commit/ced74f59fec9fbacf2556df48f187ced2cca2306))

## [0.28.1](https://github.com/iloveitaly/aiautocommit/compare/v0.28.0...v0.28.1) (2026-09-24)


### Bug Fixes

* stack generated git trailers with Generated-by ([#91](https://github.com/iloveitaly/aiautocommit/issues/91)) ([be4cb35](https://github.com/iloveitaly/aiautocommit/commit/be4cb3590563da5bbb51200265c9eb2e7f7e3119))


### Documentation

* add Meta Muse configuration example to README ([07b70dd](https://github.com/iloveitaly/aiautocommit/commit/07b70dd4d2b4b009f7700ae603ddec3fd483046b))

## [0.28.0](https://github.com/iloveitaly/aiautocommit/compare/v0.27.0...v0.28.0) (2026-09-18)


### Features

* structure commit prompt with XML tags ([#89](https://github.com/iloveitaly/aiautocommit/issues/89)) ([91028cc](https://github.com/iloveitaly/aiautocommit/commit/91028ccb41b0af7f0a9fc5feab82df91a6ff2495))


### Bug Fixes

* **just:** use `uv venv --allow-existing` so setup is idempotent ([#98](https://github.com/iloveitaly/aiautocommit/issues/98)) ([2e99159](https://github.com/iloveitaly/aiautocommit/commit/2e99159bd955ee678b5361696b1d142c738d210d))

## [0.27.0](https://github.com/iloveitaly/aiautocommit/compare/v0.26.0...v0.27.0) (2026-09-15)


### Features

* **cli:** add global-ignores for home-level AI harness ignore files ([#90](https://github.com/iloveitaly/aiautocommit/issues/90)) ([c10146d](https://github.com/iloveitaly/aiautocommit/commit/c10146d1de95d170061388f2925aadff0fd1d801))
* log detailed error payloads on model API failures ([441c53c](https://github.com/iloveitaly/aiautocommit/commit/441c53c7bc4794ccc44a6940b55b0bee5cf7d0b3))
* update default model to gemini-3.8-flash ([772074a](https://github.com/iloveitaly/aiautocommit/commit/772074a79eaf1521dcb14d624ab5aa4973ac6193))
* update default model to google:gemini-3.8-flash ([772074a](https://github.com/iloveitaly/aiautocommit/commit/772074a79eaf1521dcb14d624ab5aa4973ac6193))


### Documentation

* remove redundant agent instructions pointer ([46e7e11](https://github.com/iloveitaly/aiautocommit/commit/46e7e11c120fea8e90c3b9a961a8eda6eba0768a))

## [0.26.0](https://github.com/iloveitaly/aiautocommit/compare/v0.25.0...v0.26.0) (2026-08-31)


### Features

* resolve local configuration from git worktree root ([83af908](https://github.com/iloveitaly/aiautocommit/commit/83af9085167fd732058e3ff698f7767ea7a92461))


### Bug Fixes

* **log:** suppress warning logs from google_genai models ([ba43e05](https://github.com/iloveitaly/aiautocommit/commit/ba43e058760a60cc4820bc162c166c3eec602bfe))


### Documentation

* clarify config lookup in git root ([3d83526](https://github.com/iloveitaly/aiautocommit/commit/3d83526d7675253645707600097d9f77ca0b7ed2))

## [0.25.0](https://github.com/iloveitaly/aiautocommit/compare/v0.24.0...v0.25.0) (2026-08-18)


### Features

* **cli:** include configured model in --version output ([#84](https://github.com/iloveitaly/aiautocommit/issues/84)) ([b5b9511](https://github.com/iloveitaly/aiautocommit/commit/b5b9511a2394f9a46b1a62c8e7dcb14c815009a3))

## [0.24.0](https://github.com/iloveitaly/aiautocommit/compare/v0.23.0...v0.24.0) (2026-08-14)


### Features

* update default model to google:gemini-3.7-flash ([#81](https://github.com/iloveitaly/aiautocommit/issues/81)) ([287aa58](https://github.com/iloveitaly/aiautocommit/commit/287aa587f27a4691053f0190a6668ecbe35a4187))

## [0.23.0](https://github.com/iloveitaly/aiautocommit/compare/v0.22.0...v0.23.0) (2026-08-14)


### Features

* add install_editable recipe for global CLI development ([c993811](https://github.com/iloveitaly/aiautocommit/commit/c99381122974d193bd9ca9e0a8556aa0628f6ddc))
* **cli:** add --skip-edit option to install command ([8fd1102](https://github.com/iloveitaly/aiautocommit/commit/8fd1102502b64fcb641126cffd3d7a82ee557a51))


### Bug Fixes

* **ci:** unblock dependabot PRs and bump stalled deps ([#79](https://github.com/iloveitaly/aiautocommit/issues/79)) ([40f702b](https://github.com/iloveitaly/aiautocommit/commit/40f702bb75bdf8889331542cf71b1bf768979060))
* **cli:** handle pydantic_ai UserError cleanly without tracebacks ([19b32e1](https://github.com/iloveitaly/aiautocommit/commit/19b32e19310397631c2401cb045cd54a018dfa67))
* use low thinking effort for Google Gemini models ([#78](https://github.com/iloveitaly/aiautocommit/issues/78)) ([cbe82ab](https://github.com/iloveitaly/aiautocommit/commit/cbe82abe44ca26fe2f43c61c7bd87fb402c55be1))

## [0.22.0](https://github.com/iloveitaly/aiautocommit/compare/v0.21.0...v0.22.0) (2026-07-28)


### Features

* update default model to google:gemini-3.5-flash-lite ([956d608](https://github.com/iloveitaly/aiautocommit/commit/956d6087df9df752ef0b23f7b4dc06243395d267))
* update default model to google:gemini-3.5-flash-lite ([#67](https://github.com/iloveitaly/aiautocommit/issues/67)) ([4a8454a](https://github.com/iloveitaly/aiautocommit/commit/4a8454a7e5beb9820667ad0b7c8e2e682a849ced))


### Bug Fixes

* preserve Ruff rule baseline ([3fb4bee](https://github.com/iloveitaly/aiautocommit/commit/3fb4bee9841cb7722d204644184b2a0e4e672ec4))
* **timing:** type message parameter correctly in log decorators ([#69](https://github.com/iloveitaly/aiautocommit/issues/69)) ([13619c1](https://github.com/iloveitaly/aiautocommit/commit/13619c15f94eeee4fdfed597b0a402217907731f))
* type timing log messages ([13619c1](https://github.com/iloveitaly/aiautocommit/commit/13619c15f94eeee4fdfed597b0a402217907731f))
* update default Google Gemini model ([4a8454a](https://github.com/iloveitaly/aiautocommit/commit/4a8454a7e5beb9820667ad0b7c8e2e682a849ced))

## [0.21.0](https://github.com/iloveitaly/aiautocommit/compare/v0.20.0...v0.21.0) (2026-07-28)


### Features

* add support for including pull request context in commits ([e95e03c](https://github.com/iloveitaly/aiautocommit/commit/e95e03c7f210aff7bc2e20540a96f30e51029ef2))
* add uninstall command for pre-commit hook ([924e382](https://github.com/iloveitaly/aiautocommit/commit/924e38232d502a0c6f53b63a31f280f762e18d0f))
* detect default branch for smarter repo context ([920741f](https://github.com/iloveitaly/aiautocommit/commit/920741fef644ef773b772f4ffae19b2baf201f85))
* include pull request context in commit generation prompt ([154c060](https://github.com/iloveitaly/aiautocommit/commit/154c0602e8777562e4fdaee5562a32c874e009c4))


### Bug Fixes

* improve example schema to improve prompt performance ([ee9af60](https://github.com/iloveitaly/aiautocommit/commit/ee9af609bd91e613ebd6f426f034dfbbc1371444))


### Documentation

* add documentation for PR context feature ([104fe42](https://github.com/iloveitaly/aiautocommit/commit/104fe4226dd6b107b6490bd9cf5f518f5ed7e3bc))
* Add link to commit message guidelines gist ([a074269](https://github.com/iloveitaly/aiautocommit/commit/a074269804b5ea6d97cb16df1c642fa00ac7d8b2))

## [0.20.0](https://github.com/iloveitaly/aiautocommit/compare/v0.19.0...v0.20.0) (2026-04-02)


### Features

* include current git branch in commit generation prompt ([3153520](https://github.com/iloveitaly/aiautocommit/commit/3153520d0569c2fd8a67716eb6cb4238167c50e1))


### Bug Fixes

* improve output file handling to preserve existing content ([5c44db0](https://github.com/iloveitaly/aiautocommit/commit/5c44db0137e020c0d01abe58e923bd9f25fa897a))


### Documentation

* add git branch inclusion to feature list ([b235aa1](https://github.com/iloveitaly/aiautocommit/commit/b235aa1a71143224769956fbaaa2357ea7e7803a))

## [0.19.0](https://github.com/iloveitaly/aiautocommit/compare/v0.18.0...v0.19.0) (2026-03-29)


### Features

* add header to examples in commit prompt ([5e4d5ad](https://github.com/iloveitaly/aiautocommit/commit/5e4d5adf324a81fd81f0cdca078e4ae3bb3857ec))


### Bug Fixes

* ensure consistent git output by disabling custom user configs ([a7a417b](https://github.com/iloveitaly/aiautocommit/commit/a7a417b991932c9a5385215b50aa4db0ae3a5648))


### Documentation

* update example format and documentation in README ([9fff2be](https://github.com/iloveitaly/aiautocommit/commit/9fff2bea8782c29169708da839002533782340d8))
* update feature descriptions and lock file handling in readme ([d13795a](https://github.com/iloveitaly/aiautocommit/commit/d13795addacfccca7b139a17e5422bad0b69a57e))

## [0.18.0](https://github.com/iloveitaly/aiautocommit/compare/v0.17.0...v0.18.0) (2026-03-24)


### Features

* allow local .aiautocommit file to append to system prompt ([8356557](https://github.com/iloveitaly/aiautocommit/commit/8356557d7a1b8ba5a10de95812a70af6f2b861e2))
* **cli:** append .dev suffix to local version ([9466480](https://github.com/iloveitaly/aiautocommit/commit/9466480457b6e8635f39f5faf37406b26243f9e4))
* **cli:** make message optional for debug-prompt command ([54130ca](https://github.com/iloveitaly/aiautocommit/commit/54130ca78f53d616328c3beb5c5a2578b393e387))
* enhance SAS token generation and add new upload endpoints ([85ae0f8](https://github.com/iloveitaly/aiautocommit/commit/85ae0f82bb30e52b24d796ca2f32cc9b49306694))


### Bug Fixes

* **cli:** provide fallback comment when AI model is unavailable ([9bf2a55](https://github.com/iloveitaly/aiautocommit/commit/9bf2a552de547d340a85528ff14d279c055e3472))
* detect whitespace-only changes correctly ([f323228](https://github.com/iloveitaly/aiautocommit/commit/f323228c15c55c0b9f616a00ce33234313740df8))
* improve error handling and CLI output for model failures ([7d4c29d](https://github.com/iloveitaly/aiautocommit/commit/7d4c29d06ebd9dd24cd681b078516f781de961ce))
* improve git hook installation and commit trigger ([0f0770c](https://github.com/iloveitaly/aiautocommit/commit/0f0770cf7c1b6c8c65150284e7d5910431f06261))


### Documentation

* clarify configuration file usage in README ([845913d](https://github.com/iloveitaly/aiautocommit/commit/845913de161e2a32b5bfdccf410bac0bf9300053))
* document debug-prompt command in README ([220af15](https://github.com/iloveitaly/aiautocommit/commit/220af1552280ead405577924285971925a66e18c))
* improve readme clarity and tone ([24dbc90](https://github.com/iloveitaly/aiautocommit/commit/24dbc9044a74e90c973efb8f0507de95b438b890))
* more comments ([252796d](https://github.com/iloveitaly/aiautocommit/commit/252796d7d219d5bed4777687844da81fcc70331a))
* update debug_prompt command description ([8b2a625](https://github.com/iloveitaly/aiautocommit/commit/8b2a625213c20275215df9430fee591f63c9eef9))

## [0.17.0](https://github.com/iloveitaly/aiautocommit/compare/v0.16.1...v0.17.0) (2026-03-18)


### Features

* add support for glob patterns in file exclusions ([e75aa8e](https://github.com/iloveitaly/aiautocommit/commit/e75aa8e0d12357c6981197df1acec49ea6aafcc0))

## [0.16.1](https://github.com/iloveitaly/aiautocommit/compare/v0.16.0...v0.16.1) (2026-03-17)


### Bug Fixes

* docs update to trigger a build ([899a9a8](https://github.com/iloveitaly/aiautocommit/commit/899a9a84e2073454928c58ee3c3bce4753b916c7))

## [0.16.0](https://github.com/iloveitaly/aiautocommit/compare/v0.15.0...v0.16.0) (2026-03-10)


### Features

* add execution timing with time_it context manager ([2a9fcf9](https://github.com/iloveitaly/aiautocommit/commit/2a9fcf93e84aec673459d66388b6ec1889ab9e79))

## [0.15.0](https://github.com/iloveitaly/aiautocommit/compare/v0.14.1...v0.15.0) (2026-02-07)


### Features

* map universal ai key to provider env vars and update docs ([99f4a02](https://github.com/iloveitaly/aiautocommit/commit/99f4a027ed760ecd3f17e50564c1f1b9cb3b40fd))
* update default model to gemini-3-flash and enable thinking ([c4faf71](https://github.com/iloveitaly/aiautocommit/commit/c4faf71d77b1f9bf9e82f9ae69bc035c1917b358))


### Documentation

* remove LOC count from README ([0cf8099](https://github.com/iloveitaly/aiautocommit/commit/0cf80997e0e4178c7c4f32581d7f469151fd5993))
* Remove obsolete MCP Server Configuration section ([a904ef1](https://github.com/iloveitaly/aiautocommit/commit/a904ef100211359d6cbb167f05f39dbcb371cda5))

## [0.14.1](https://github.com/iloveitaly/aiautocommit/compare/v0.14.0...v0.14.1) (2026-02-05)


### Bug Fixes

* handle pure whitespace commits with default message ([81d8888](https://github.com/iloveitaly/aiautocommit/commit/81d8888dbcd26b10b65681936ee92d39a376ab21))


### Documentation

* add git-log-search/message.py link to TODO list ([c51723a](https://github.com/iloveitaly/aiautocommit/commit/c51723a09a29947907d826b1ed55b80d9b0cc167))
* add rules for writing or updating README in commands files ([8c9fb45](https://github.com/iloveitaly/aiautocommit/commit/8c9fb4577e9adb59dd037b9d9d1e43ac3706df36))
* document and implement static lock file commit messages ([baa879d](https://github.com/iloveitaly/aiautocommit/commit/baa879d3308ccd40b006b60e9feefbcdfc38d066))
* update env var to AIAUTOCOMMIT_LOG_PATH in README ([f1de046](https://github.com/iloveitaly/aiautocommit/commit/f1de04616054d2258f34155cb8e349a5f92d6f9d))
* update privacy section and CLI name references ([dca5725](https://github.com/iloveitaly/aiautocommit/commit/dca57254d398da2f3c7d36bdaedd980b68d62ab5))
* update readme title and clarify usage section ([d9e5aac](https://github.com/iloveitaly/aiautocommit/commit/d9e5aac9ad48f7ab6a0f919ecbc85cc1f82cee3f))
* update storage file names in README for config files ([95492f1](https://github.com/iloveitaly/aiautocommit/commit/95492f17e101d044b8a11c81f63b98d03137fa0e))

## [0.13.1](https://github.com/iloveitaly/aiautocommit/compare/v0.13.0...v0.13.1) (2025-08-18)


### Bug Fixes

* don't exit early if commit message file exists ([80e57eb](https://github.com/iloveitaly/aiautocommit/commit/80e57ebbe2867c4bb7b8c6493c170b7c1f1a8284))
* revised iteration on AI commit prompts ([4649f28](https://github.com/iloveitaly/aiautocommit/commit/4649f288b129b6bfce6fa5cd8f73e0d12f24ca7d))



# [0.13.0](https://github.com/iloveitaly/aiautocommit/compare/v0.12.1...v0.13.0) (2025-05-12)


### Features

* add utility to wait for internet connection ([0d859a8](https://github.com/iloveitaly/aiautocommit/commit/0d859a8eb4e821cd598b732080f6f60bb6cf08b4))
* sort git diff by change size and add Azure OpenAI support ([6962f47](https://github.com/iloveitaly/aiautocommit/commit/6962f47d838d73d74005e1d75e66b7a93802c594))



## [0.12.1](https://github.com/iloveitaly/aiautocommit/compare/v0.12.0...v0.12.1) (2025-04-19)


### Bug Fixes

* update default model to gpt-4.1 and clarify prompt instructions ([bfe0c5a](https://github.com/iloveitaly/aiautocommit/commit/bfe0c5af796ba60facea872215aac810ca578451))



# [0.12.0](https://github.com/iloveitaly/aiautocommit/compare/v0.11.0...v0.12.0) (2025-03-04)


### Features

* add debug info command for commit prompts ([9f8a1b4](https://github.com/iloveitaly/aiautocommit/commit/9f8a1b47ee37e8871bb343e2a6d8f27ccd0c9b51))
