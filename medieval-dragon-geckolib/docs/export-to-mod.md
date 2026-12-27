# 从 Blockbench 导出到 Minecraft Java 模组（GeckoLib）

Java 版带骨骼动画的实体模组，标准路线是 Blockbench + GeckoLib：
Blockbench 负责模型与动画，导出 `.geo.json` + `.animation.json` + 贴图，
Java 代码用 GeckoLib 播放动画并触发技能。

## 1. 准备

- Blockbench（桌面版）
- 插件：Blockbench 里 File → Plugins，搜 **GeckoLib Animation Utils** 安装
- 你的模组工程已引入 GeckoLib 依赖（版本与 MC 版本对应）

## 2. 打开模型

先跑生成器得到成品文件（或从 Release 下载资源包）：

```bash
pip install Pillow
python3 generate_dragon.py
```

用 Blockbench 打开生成的 `medieval_dragon.bbmodel`
（File → Open Model，或直接拖进窗口）。工程格式已设为 `geckolib_model`；
若提示格式未知，确认插件已装，或用 File → Convert Project
转成插件提供的 GeckoLib 格式，骨骼与动画不会丢。

左侧 Outliner 是骨骼层级，顶部 Animation 标签页可逐条预览 11 条动画。

## 3. 导出三个资源文件

在 Blockbench 里改完模型后重新导出（菜单名随插件版本略有差异）：

- File → Export → Export GeckoLib Model → `medieval_dragon.geo.json`
- Animation 标签页导出动画 → `medieval_dragon.animation.json`
- 贴图就是同目录的 `medieval_dragon.png`（512×512）

不改模型的话，生成器产出的三个文件可直接用，跳过本步。

## 4. 放进模组目录

`medievaldragon` 换成你的 modid，文件名与 Java 代码里的
ResourceLocation 保持一致：

```
src/main/resources/assets/medievaldragon/
├─ geckolib/models/entity/medieval_dragon.geo.json
├─ geckolib/animations/entity/medieval_dragon.animation.json
└─ textures/entity/medieval_dragon.png
```

> GeckoLib 4.4 之前旧版路径是 `assets/<modid>/geo/` 与
> `assets/<modid>/animations/`，以你所用 GeckoLib 版本文档为准，
> 同时改 `java/MedievalDragonModel.java` 里对应的 ResourceLocation。

## 5. Java 代码

`java/` 下三份骨架（按 1.20.1 Forge + GeckoLib 4.x 假设编写，未编译验证）：

| 文件 | 作用 |
|---|---|
| `MedievalDragonEntity.java` | 实体类：GeoEntity、主/技能/死亡三控制器、按距离调度技能 |
| `DragonSkills.java` | 技能逻辑：喷火 / 火球 / 咆哮 / 咬击 / 尾扫 / 翼风 / 俯冲 |
| `MedievalDragonModel.java` | GeckoLib 模型 / 渲染器 + 注册示例注释 |

把包名改成你的，注册实体与渲染器，动画名见 [../ANIMATIONS.md](../ANIMATIONS.md)。
飞行移动（FlyingPathNavigation + 飞行 Goal）与俯冲命中判定留有 TODO，
需要按你的版本补齐。

## 常见坑

- **模型不动 / 动画不播**：动画名与 Java 字符串不一致，或 geo/animation
  文件名、目录与 ResourceLocation 对不上。
- **贴图紫黑格**：贴图路径或文件名不对；确认 PNG 在 `textures/entity/` 下。
- **模型朝向反了**：本模型头朝 -Z（Blockbench 惯例），渲染器里按需旋转。
- **帧率掉**：2192 cube，同屏多条时关阴影 / 降渲染距离，
  或调小生成器 `SCALE_DENSITY` 重跑得轻量版。
