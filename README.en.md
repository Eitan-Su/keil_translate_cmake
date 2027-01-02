# <img src="assets/keil2cmake.svg" width="42" align="center" alt=""> Keil2CMake · Keil to CMake

[简体中文](./README.md) ｜ **English**

[![CI](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/ci.yml/badge.svg)](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/ci.yml)
[Download latest release](https://github.com/Eitan-Su/keil_translate_cmake/releases/latest) · [Desktop builds](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/desktop.yml) · [Verified projects](docs/verified_keil_projects.md) · [Contributing](CONTRIBUTING.md)

Keil2CMake converts Keil µVision `.uvprojx` and `.uvproj` projects to CMake. Select a target, build it locally with GNU Arm GCC or Keil MDK ArmClang, and generate VS Code tasks for building, flashing and debugging.

![Keil2CMake desktop showing project, target and build settings](docs/images/keil2cmake-desktop.png)

## Get started with the desktop app

1. Choose a package for the host platform and architecture from the download table on [Releases](https://github.com/Eitan-Su/keil_translate_cmake/releases) and check it against the accompanying `SHA256SUMS.txt`. Public releases are available without signing in to GitHub.
2. Drop a trusted Keil project into the window, choose a target and compiler, and click **开始转换** (Convert). To check the toolchain first, click **体验示例** (Try the sample). The bundled Pulse firmware is for build tests only. **Do not flash it.**
3. Review the conversion and build results. By default, the output goes into `CMake-<project-name>` next to the project. Converting again refreshes the generated files. Use separate output directories to keep several targets.

| Platform | Actions test artifact | Release formats |
| --- | --- | --- |
| Windows x64 | `Keil2CMake-Windows-X64` | Installer, ZIP |
| Linux x64 | `Keil2CMake-Linux-X64` | AppImage, tar.gz |
| macOS Apple Silicon | `Keil2CMake-macOS-ARM64` | DMG, ZIP |
| macOS Intel | `Keil2CMake-macOS-X64` | DMG, ZIP |

After a push to `main` passes CI, packaging and launch tests on all four platforms, GitHub Actions [publishes a release automatically](docs/desktop_release.md). To try a pull request or manual build, sign in to GitHub and download **Artifacts** from [Desktop packages](https://github.com/Eitan-Su/keil_translate_cmake/actions/workflows/desktop.yml). Test builds expire after 14 days.

Click the version in the sidebar or open **偏好设置 → 版本更新** (Preferences → Updates). By default the packaged app checks at launch at most once every 24 hours. Turn this off or check manually at any time. Stable installations offer stable releases only. Preview installations also include beta and RC builds. The check requests public release data from GitHub. Project files, logs and tool details stay on the device. Click **查看新版** (View release) to download in the browser while the app keeps running.

**Before first launch**, check the signing status for the platform on the release page. Unsigned Windows packages may trigger a [SmartScreen warning](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation). Gatekeeper may block ad hoc signed Mac apps that lack Apple notarization. Only if the source is trusted, follow [Apple’s instructions](https://support.apple.com/guide/mac-help/mh40616/mac) to select **Open Anyway** under **System Settings → Privacy & Security** for this app. SHA-256 checks file integrity but cannot establish the publisher’s identity.

The app includes the conversion engine. No separate Python or Qt installation is required. **Build validation runs locally** and requires CMake 3.20 or newer, Ninja or a build tool for the selected generator, and the selected compiler. When exporting for another host OS, generate the files first and build on that host. GitHub Actions builds the repository's test projects and desktop packages.

## Try the command line

Run this example from the repository root. On Linux, install Python 3.11 or newer, CMake, Ninja, `arm-none-eabi-gcc`, Binutils and newlib. C++ projects also need the matching embedded standard library, available as `libstdc++-arm-none-eabi-newlib` on Debian and Ubuntu.

```sh
python -B keil_to_cmake.py tests/samples/pulse/Pulse.uvprojx \
  --target-name Pulse --compiler gcc --host-os linux --generator Ninja \
  --destination .cache/pulse-demo --build-dir build-gcc \
  --validate-build --export-vsc-settings
```

Substitute the project file, target name and output directory for a real project. Omitting `--target-name` selects the first target. Run `python keil_to_cmake.py --help` for all options.

| Option | Purpose |
| --- | --- |
| `--compiler`, `--host-os` | Choose `gcc` or `armclang` and a host OS of `windows`, `linux` or `macos` |
| `--generator`, `--build-dir` | Select a CMake generator and build directory |
| `--destination` | Set an output directory separate from the original project |
| `--validate-build`, `--validation-timeout` | Configure and build after conversion, with an optional timeout in seconds per command |
| `--export-vsc-settings`, `--debug-probe`, `--debug-backend` | Generate editor tasks and select a probe and backend such as OpenOCD, J-Link, pyOCD or Keil |
| `--uv4-path` | Specify the Keil MDK installation directory |

## Inspect the output

Keil2CMake reads build settings, defines and include directories at the target, group and file levels. It respects `IncludeInBuild=0` exclusions. Generated projects generally reference the original sources. When a compiler needs different syntax, Keil2CMake creates a compatibility copy in the output directory.

| File | Contents |
| --- | --- |
| `CMakeLists.txt`, `cmake/` | Source lists, toolchain, startup code, linker scripts and compatibility files |
| `conversion-report.json` | Target, device preset, dependency sources, automatic changes, memory regions and items to review |
| `build-validation.json` | Commands, logs and diagnostic categories when build validation is enabled |
| `do_build.bat` or `do_build.sh` | Local build script |
| `.vscode/` | Optional tasks for configuration, building and flashing, plus Cortex-Debug settings |

GCC Debug builds default to `-Og -g2 -pipe`. Release builds use the optimization level mapped from the Keil settings. The default directories are `build-gcc` and `build-gcc-release`. On Windows, `do_build.bat` performs an incremental build and `do_build.bat release rebuild` rebuilds Release. Both `sccache` and `ccache` are supported.

### Devices and dependencies

The offline catalog lists **8,461 device and package names from 16 vendors**, covering Cortex-M families such as STM32, GD32, nRF and AT32. Keil2CMake can supply the primary Flash and RAM regions for 7,314 names. Another 29 STM32H7 names require an explicit core selection, and 1,118 names require a memory layout from the project. The verification records below describe actual build coverage.

![Memory regions for the STM32H743 in the device browser](docs/images/keil2cmake-devices.png)

The original target settings and matching versions of locally installed device packs take priority. Set `CMSIS_PACK_ROOT` to the pack root if needed. The desktop build bundles verified FreeRTOS GCC ports, selected CMSIS components and LPC175x and LPC176x device headers. From a source checkout, prepare the same resources online once for offline conversion.

```sh
python -B tools/prepare_freertos.py
python -B tools/prepare_cmsis.py
```

Keil2CMake cross-checks ports and headers, RTE selections, linker records for the same target and supported local component manifests. For matching SquareLine exports it checks LVGL settings and the fonts and images referenced by the UI. Consult the report for missing application sources, proprietary libraries or board settings. GCC migration checks cover Arm assembly, absolute addresses, C++ constructors, floating-point formatting and newlib heap boundaries.

### External SRAM, SDRAM and memory-mapped Flash

Keep the original `.sct` and `.scf` files and any available MAP, AXF and build logs. For supported static layouts, Keil2CMake preserves initialized data copies, zero initialization and `UNINIT` regions. Restoring an object at a fixed address requires matching source declarations, MAP and AXF data. Targets sharing an output also need a successful build log for the selected target.

Review `memory_regions` and `binary_images` in the report. With multiple Flash regions, the primary BIN covers only the primary load region. Each additional region gets a separate `<output>.<region>.bin`. The HEX file preserves all load addresses. Flash the full HEX or program each BIN at its own address. VS Code tasks that would flash only the primary BIN are omitted.

Board code and programming tools must handle peripheral initialization, bus timing, remapping and flash algorithms. Complex overlays, conflicting regions or custom reset flows need matching GNU linker scripts and startup code. See the [multi-region checks](docs/verified_keil_projects.md#2027-01-02-多区内存验证).

## If conversion or compilation fails

Start with the first error and the reported dependency sources. Click **请求 Agent 帮助** (Ask an agent) to review and edit a diagnostic prompt.

1. Select a detected local installation of Codex, Claude Code, Antigravity, Gemini CLI or OpenCode and confirm before sending.
2. Save the prompt as Markdown and reveal it in the system file manager, or copy the text.

A local agent may read project files, call an external model and incur charges. Review directories, logs and sensitive information before sending. The prompt asks the agent to request permission before editing files and to request separate permission before opening an issue or pull request in this repository. The desktop app never uploads a project or submits feedback automatically.

## Verification scope

As of 2027-01-02, the [cumulative records](docs/verified_keil_projects.md) cover **474 distinct Keil projects, with 470 passing and 4 failing**. Passing projects span 85 device designations. Each project file counts once per version. At least one target must convert, configure with CMake, compile and link with Arm GCC, and produce an ELF file to qualify.

| Sample | Coverage |
| --- | --- |
| Applications, middleware and companion firmware | 216 of 220 projects passed. 206 projects use devices outside the STM32 family |
| [Application checks](docs/application_targets.md) on each pull request | 215 public projects and 245 targets built through the CLI and the desktop core, with BIN and HEX comparisons |
| Initial 16-vendor batch | 98 original projects, 104 targets and 47 device designations |
| Synthetic firmware | 60 samples with independent expectations and 8,695 minimal builds generated by device and core, counted separately |

The groups overlap and include third-party applications, SDK examples, bootloaders and companion firmware. Pass rates apply only to the listed inputs and toolchains. Compilation, linking and ELF checks do not establish correct operation on hardware. See the [regression baseline](docs/regression_baseline.md) and [batch checks](docs/batch_validation.md).

## Development and reference

The desktop app uses Electron, React and TypeScript. The [Go core](cmd/keilforge) handles project inspection, task execution, validation and diagnostics. The [Python generator](keil_to_cmake.py) implements conversion rules and writes build files. Both use the [device catalog](devices). Recommended versions are Node.js 24, Go 1.25 and Python 3.12.

```sh
npm ci --prefix desktop
npm run dev --prefix desktop
```

For the legacy Qt interface, run `python -m pip install -r requirements.txt`, then `python main.py`.

[Desktop development](desktop/README.md) · [Device presets](docs/device_presets.md) · [Converter guide](keil_to_cmake_guide.html) · [License](LICENSE)

The conversion approach and some historical filenames draw on [uvprojx2cmake](https://gitee.com/quincyzh/uvprojx2cmake).
