# 参与 Keil2CMake 开发

## 开发环境

先阅读 [工程规范](AGENTS.md)、[验证清单](docs/verified_keil_projects.md) 和 [GCC 兼容性规划](docs/keil_to_gcc_universal_plan.md)。建议使用 Go 1.25、Node.js 24、Python 3.12 和独立虚拟环境。桌面版启动和打包步骤见 [桌面开发说明](desktop/README.md)。

## 本机检查

在仓库根目录执行以下命令。旧界面测试使用 PySide6 Essentials。桌面生成器的运行环境独立于旧界面。

```sh
python -m pip install PySide6-Essentials==6.12.1
python -B -m unittest discover -s tests
gofmt -l cmd devices
go vet ./...
go test -race ./...
npm ci --prefix desktop
npm run build --prefix desktop
npm test --prefix desktop
```

Linux 的完整桌面测试需要 Xvfb、CMake、Ninja、GNU Arm Embedded GCC 和 newlib。测试会创建临时示例、编译固件，并使用模拟命令行程序检查 Agent 交互。Windows 或 macOS 打包完成后可运行 `node desktop/tests/packaged.cjs`。

Linux x64 打包完成后，在仓库根目录执行 `bash desktop/tests/linux-package.sh desktop/release/keil2cmake-*-linux-x64.tar.gz`，可用 Docker 验证归档中的生成器能否在 Debian 12 上完成示例转换。首次运行会下载固定版本的 Debian 镜像。运行容器时只读挂载指定的归档，测试在临时目录完成。

```sh
xvfb-run -a -s "-screen 0 1440x1000x24" npm run test:e2e --prefix desktop
python tools/run_regression.py run --catalog tests/samples/catalog.json --out .cache/pulse
python -B tools/check_device_presets.py
```

GD32、AT32 和 CH32 的 55 个官方工程共 59 个目标。回归需要 7-Zip。工具从[固定版本目录](tools/sdk_catalog.json)获取 SDK 并校验 SHA-256。第二条命令使用桌面核心从同一批原始输入重新生成和编译。

```sh
python tools/run_regression.py run --jobs 2 --sdk gd32f30x --sdk gd32e23x --sdk ch32f20x \
  --sdk at32f415-gpio --sdk at32f402-405 --sdk at32f423 --sdk at32l021 --sdk at32wb415
node desktop/tests/sdk.cjs
```

第三方应用使用 `python -B tools/check_applications.py`。厂商 SDK 按 `--suite middleware`、`--suite artery` 和 `--suite boards` 分组。
各组清单、运行命令和工具依赖见[批量验证说明](docs/batch_validation.md#第三方应用工程)。
在对应清单中登记固定提交、归档 SHA-256、原始工程、目标、已启用源码数、预期分区及固件必须保留的函数。
每个目标独立登记，RTE 组件、链接记录和清单补充的源码分开计数。执行 `python -B tools/application_index.py`
更新[公开目标索引](docs/application_targets.md)。请将首次失败及复测情况记入[验证清单](docs/verified_keil_projects.md)，
同步维护[回归基线](docs/regression_baseline.md)、[中文版](README.md)和[英文版](README.en.md)的范围及统计。
仅提交工程来源、文档、测试和通用规则。

## 器件资料变更

日常构建使用仓库内的离线目录。更新资料时请在 `tools/device_sources.json` 中核对发布方、版本和每份输入的 SHA-256。首次重建使用 `python -B tools/build_device_catalog.py --download`，后续用 `python -B tools/build_device_catalog.py --check` 核对缓存和生成结果。请审阅差异，提交生成的 `devices/catalog.json`，将下载缓存保留在本机。

用独立核对的内核、主区地址、容量及宏补充 `tests/samples/presets.csv`。运行 `python -B tools/check_device_presets.py` 检查固件。另有 45 个本地原始目标可通过[扩展样本清单](tools/device_projects.json)和[器件说明](docs/device_presets.md)复测。

使用 `python -B tools/check_device_matrix.py` 检查目录中每个名称的全部内核。可用 `--device STM32H745ZITx` 指定单个目录名称，或者用 `--shards 8 --index 0` 运行第一组。多次运行可用 `--out` 指定独立的报告目录。专用分区仅用于测试，具体边界见[验证基线](docs/regression_baseline.md)。

## 工程兼容性变更

1. 提供最小可公开的输入，标出器件、工具链、目标与首条有效错误。优先采用可重复下载的官方工程或自有合成样例。
2. 将规则放到通用生成器或器件适配模块，并为正例和边界情况补充测试。请保留原始工程和业务源码。
3. 从原始输入重新生成，记录配置、编译、链接及固件检查结果。只完成生成的工程单独说明。新增通过工程按仓库规范更新清单并去重。
4. 分开报告编译验证和开发板验证。提交通用修改前移除 SDK、构建输出、凭据和个人目录。使用 Agent 时，先审阅拟公开的内容并逐次确认。

## GitHub Actions

| 任务 | 内容 |
| --- | --- |
| CI | Go 格式、静态检查和竞态测试，React 类型检查，Actionlint，Windows 和 Linux 兼容测试，16 家厂商的 60 个最小工程编译与 ELF 检查、Electron 交互 |
| CI · applications | PR、主分支推送及手动触发，构建 215 个公开工程，核对 245 个目标的源码、固件结构以及命令行与打包桌面引擎生成的烧录镜像 |
| Device catalog | 相关 PR 和手动触发，分 8 组编译每个目录型号的全部内核并检查 ELF，保存逐项报告 |
| Desktop packages | 主分支通过 CI 后自动调用，也可由相关 PR、版本标签或手动操作触发。在 Windows、Linux、macOS Apple Silicon 和 Intel Mac 上分别原生打包、启动并验证，生成 SHA-256 清单。Linux 还会通过归档中的桌面窗口编译 H743 应用并比较固件 |
| SDK regression | 相关 PR、每周一及手动触发，分别通过批量工具和桌面核心验证 59 个 GD32、AT32、CH32 目标，保留摘要 |

推送到 `main` 后，CI 会在检查通过时自动构建并发布桌面版。日常提交无需修改版本号或创建标签。PR 和手动测试只生成保留 14 天的测试包。Windows 和 macOS 可分别配置签名，配置缺项、签名、公证或校验失败会阻止发布。GitHub Actions 固定各个 Action 的提交，原生构建任务只有读取权限。仅发布任务可以写入仓库。详见[发行配置](docs/desktop_release.md)。
