# ExpoMSFusionAgent

 `MSFusion` 设备代理程序，运行在 Windows 主机上，完成两件事：

1. 通过ThingsBoard官方 `tb-mqtt-client` SDK 以MQTT客户端连接 ThingsBoard 设备 ；
2. 通过 `MSFusion` WebSocket 接口执行开屏、关屏和场景切换。

## 参数

默认 ThingsBoard 连接参数：

- 服务器：`192.168.4.244`
- 端口：`1883`
- 设备访问令牌：`C7eg6gbs9RdigLwtw67q`

## MSFusion Websocket 部分协议

[MSFusion 前端跟踪的 WebSocket 消息](docs/msfusion-ws-trace.md)

## 功能

- 接收服务端 RPC：
  - `powerOn` / `screenOn` / `on` / `开机`
  - `powerOff` / `screenOff` / `off` / `关机`
  - `switchScene` / `切换场景`
  - `listScenes`
- 定时发送遥测：
  - `cpu_percent`
  - `memory_percent`
  - `network`
- 随程序启动本地 HTTP 管理页面：
  - 开屏、关屏
  - 获取并切换场景
  - 手机浏览器自适应显示

`network` 的上报结构示例：

```json
{
  "以太网": {
    "isup": true,
    "speed": 1000,
    "addresses": ["00-F1-F5-3A-0D-C6", "192.168.31.61"]
  }
}
```

## 环境变量

复制 [`.env.example`](.env.example) 为 `.env` 后按需调整：

```env
TB_HOST=192.168.4.244
TB_PORT=1883
TB_ACCESS_TOKEN=C7eg6gbs9RdigLwtw67q
TELEMETRY_INTERVAL_SECONDS=30
MSFUSION_WS_URL=ws://192.168.31.70:6973/
MSFUSION_USER=admin
MSFUSION_PWD=admin
SCENE_ORDER_NAMES=
SCENE_ORDER_IDS=
AUTO_SWITCH_TO_FIRST=false
LOG_LEVEL=INFO
ADMIN_HTTP_ENABLED=true
ADMIN_HTTP_HOST=0.0.0.0
ADMIN_HTTP_PORT=18059
```

管理页面默认地址为 `http://<运行主机IP>:18059/`。如果只允许本机访问，可将 `ADMIN_HTTP_HOST` 改为 `127.0.0.1`。

## 运行

```powershell
uv sync
uv run agent.py
```

也可以直接执行：

```powershell
uv run python -m agent.py
```

## 生成.exe应用

```cmd
uv run pyinstaller --onefile --name ExpoMSFusionAgent --icon favicon.ico agent.py
```

## ThingsBoard 操作屏幕的 RPC 示例

开机：

```json
{
  "method": "powerOn",
  "params": {}
}
```

关机：

```json
{
  "method": "powerOff",
  "params": {}
}
```

按场景名切换：

```json
{
  "method": "switchScene",
  "params": {
    "scene_name": "欢迎页"
  }
}
```

按场景索引切换：

```json
{
  "method": "switchScene",
  "params": {
    "index": 2
  }
}
```

获取场景列表：

```json
{
  "method": "listScenes",
  "params": {}
}
```
