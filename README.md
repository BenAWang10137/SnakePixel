# 像素贪吃蛇竞技场（Pixel Snake Arena）

一个支持双蛇对抗、10关地图、道具系统与本地鼠标/键盘双操作的像素风贪吃蛇小游戏。

## 主要特性

- 10 个关卡，关卡速度、目标分数与地图结构逐步提升
- 双玩家对战（玩家1 + 玩家2），玩家2可切换为电脑
- 道具系统：加速、护盾、加分、冻结、偷分
- 碰撞后 5 秒重生机制（非直接判负），更强调积分博弈
- 标题页/暂停页/帮助页/结算页支持鼠标点击按钮
- 关卡内左下/右下虚拟按键（Arrow / WASD），支持点击与高亮反馈
- 背景音乐与音效（Windows）

## 环境要求

- Windows
- Python 3.10+
- Tkinter（通常随 Python 自带）

## 运行方式

在项目目录执行：

```powershell
python snake_levels.py
```

如果你的系统里 `python` 指向 Microsoft Store 占位符，请使用真实解释器路径（示例）：

```powershell
C:\ProgramData\anaconda3\python.exe snake_levels.py
```

## 操作说明

### 标题页

- `Enter`：开始游戏
- `T` / `Tab`：切换玩家2模式（玩家/电脑）
- `1~9,0`：设置起始速度档位（0 表示 10 档）
- 也可直接点击标题页按钮完成以上操作

### 关卡内

- 玩家1：方向键
- 玩家2：`W/A/S/D`（玩家模式下）
- `P`：暂停
- `H`：帮助
- `Q`：返回标题页（带确认）
- `R`：重新开始（带确认）
- 鼠标：
  - 左下 Arrow 虚拟键控制玩家1
  - 右下 WASD 虚拟键控制玩家2
  - 右上“帮助/暂停”快捷按钮

## 打包 EXE

项目提供了 PyInstaller 打包脚本：

```powershell
.\build_release.ps1 -OneFile -Version 1.1.0
```

输出文件：

- `dist/PixelSnake.exe`

## 目录说明

- `snake_levels.py`：程序入口
- `game_logic.py`：核心玩法逻辑
- `pixel_renderer.py`：渲染与 UI 绘制
- `audio_engine.py`：音乐与音效
- `installer/PixelSnake.iss`：Inno Setup 安装脚本
- `build_release.ps1` / `build_release.bat`：构建脚本

## 版本

当前版本：**1.1.0**

## 作者

- Lele（陈童乐）
- Ben
