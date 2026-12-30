# V2X 静态场景测试平台

本项目用于在 RSU / OBU 实物保持静止时，通过 MQTT 模拟 OBU 逻辑位置、航向、速度，并向 RSU 下发 MAP / RSI / RSM / SPAT 数据，验证设备消息处理和 OBU `event2hmi` 触发情况。

## 目录与场景

- `01_hlw/`：道路湿滑 RTE，当前样例 `eventType=408`。
- `02_ivs/`：施工 RTS，按厂商提供的 GB 5768.2-2009 索引表使用 `signType=38`。
- `03_jam/`：前方拥堵 RTE。现有样例 `eventType=43` 不属于当前提供的 eventType 枚举，暂时保留原值并由校验工具报错；不要擅自改成 707，需先确认厂商对“普通拥堵”的映射。
- `04_avw/`、`05_ebw/`、`06_fcw/`、`07_vrucw/`：RSM 动态交通参与者场景。
- `08_slw/`：MAP 车道限速 / SLW 探索性测试。
- `common.py`：MQTT、坐标、轨迹和公共测试逻辑。
- `event_codes.py`：厂商提供的 eventType / signType 编码表。
- `validate_codes.py`：检查 RTE / RTS JSON 中的编码是否合法。

## 环境配置

首次使用时复制配置模板：

```bash
cp config.ini.example config.ini
```

编辑 `config.ini`，填写现场 OBU / RSU Broker 地址和认证信息。真实配置文件已加入 Git 忽略规则，不要提交账号密码。

也可以通过环境变量覆盖配置：

- `V2X_OBU_HOST`、`V2X_OBU_PORT`、`V2X_OBU_USER`、`V2X_OBU_PASSWORD`
- `V2X_RSU_HOST`、`V2X_RSU_PORT`、`V2X_RSU_VENDOR`、`V2X_RSU_DEVICE`
- `V2X_SEND_HZ`

OBU 发布主题为 `com2obu`，监听主题为 `local`、`event2hmi`。RSU 请求主题由 vendor、device 和消息类型拼接。

## 编码校验

在 `com2obu_test` 目录执行：

```bash
python3 validate_codes.py
```

校验依据为用户从厂商取得的编码表：

- `eventType`：GB/T 29100-2012 分类代码与顺序码组合。
- `signType > 0`：GB 5768.2-2009 交通标志中文名称索引表序号；0 表示未知或仅文本描述。

注意：当前编码表按厂商文档录入 eventType 58 项、signType 71 项。旧地图中出现的非标准 eventType 可能由 RSU 配置程序按历史兼容编码保留；新测试应优先使用正式枚举。

## 运行场景

在 `com2obu_test` 目录执行：

```bash
python3 01_hlw/com2obu_hlw.py
python3 02_ivs/com2obu_ivs.py
python3 03_jam/com2obu_jam.py
python3 04_avw/com2obu_avw.py
python3 05_ebw/com2obu_ebw.py
python3 06_fcw/com2obu_fcw.py
python3 07_vrucw/com2obu_vrucw.py
python3 08_slw/com2obu_slw.py --map /path/to/map.json
```

RTE / RTS 场景应先确认对应 RSU 消息下发成功，再运行 OBU 轨迹模拟。RSM 场景依赖 OBU 固件内部算法阈值，不能通过脚本直接保证触发。


## 从单套 OBU 开始：逐项 RSI 测试

本轮先只做两个已有、坐标路径明确的基线场景，不一次性批量发送：

- `hlw`：RTE eventType=408，道路湿滑。
- `ivs`：RTS signType=38，施工标牌。

先配置：

```bash
cp config.ini.example config.ini
# 编辑 config.ini，填入实际 OBU / RSU MQTT Broker 参数
```

列出场景并做不发送的检查：

```bash
python3 run_rsi_test.py --list
python3 run_rsi_test.py --case hlw --dry-run
```

开始第一项实测：

```bash
python3 run_rsi_test.py --case hlw --speed 20 --loops 1
```

湿滑场景记录完成后，再测施工标牌：

```bash
python3 run_rsi_test.py --case ivs --speed 20 --loops 1
```

运行时需要在终端输入 `YES` 才会真正发送。程序会同时监听 OBU 的 `local` 和 `event2hmi`，原始记录保存在 `logs/`。日志不提交到 Git。

**测试前检查：**
1. 先确认 `config.ini` 中 OBU、RSU Broker 地址和端口正确。
2. 同一时刻只运行一个 OBU 位置模拟脚本，避免其他程序覆盖本车位置。
3. 确认 RSU 当前加载的地图/设备 ID 与 JSON 样例一致；如果现场坐标或设备 ID 不同，先不要直接实测，应先调整样例。
4. 本工具会向 RSU 发布 RTE/RTS，并模拟 OBU 沿 JSON 的 activePath 行驶；请在允许测试的环境中执行。
5. 测试结果分别记录：RSU 是否接收/应答、OBU 是否收到消息、`event2hmi` 是否产生预警。三者不能混为一项。

本轮先验证链路和基线场景。后续再逐个增加 eventType / signType 场景，避免一次广播多个事件导致结果无法归因。

## 测试注意事项

1. 同一时刻只运行一个会发布 `com2obu` 的主车模拟脚本，避免多个脚本互相覆盖 OBU 位置。
2. RSM 场景运行前应停止其他 RSM 发布者。
3. 每次测试记录 RSU 应答、OBU `local`、`event2hmi` 和原始 JSON；RSU 返回成功不等于 OBU 已显示预警。
4. 不把厂商示例中的 `description` 文本当作编码定义。
5. 不将 RSI 事件触发与 OBU 基于 RSM 的碰撞算法混为一谈。
