# Medieval Dragon · GeckoLib

> 一条用代码生成的暗黑中世纪巨龙：Blockbench 模型 + GeckoLib 动画 + Java 技能骨架，面向 Minecraft Java 版模组。

![预览](preview.png)

深炭黑主甲、深暗红翼膜、骨白角爪、熔岩橙眼睛。修长猎手型体型，
蝙蝠翼解剖（上臂向后弯、前臂向前折、腕部钩爪、三根翼指撑膜），
眼睛为多层结构（眼窝 / 虹膜放射纹 / 竖瞳 / 高光 / 可动眼睑）。
**2192 个 cube、40 根骨骼、11 条动画**，翼展约 15.5 格，头朝 -Z、脚踩 y=0。

## 仓库里有什么

模型成品文件（`.bbmodel` / `.geo.json` / `.animation.json` / 贴图 PNG）
体积较大，放在 Release / 本地资源包里；仓库放的是**生成器**，
跑一遍就能复现全部资源：

| 文件 | 说明 |
|---|---|
| `generate_dragon.py` | 生成器：改坐标调比例、改 `REGIONS` 换配色，重跑生成 bbmodel / geo / animation / 贴图 / 预览图并打包 zip |
| `ANIMATIONS.md` | 11 条动画表 + 技能对照（冷却 / 触发建议） |
| `docs/export-to-mod.md` | Blockbench + GeckoLib 导出并放进模组目录的步骤 |
| `java/` | 实体 / 技能 / 模型渲染器 Java 骨架（1.20.1 Forge + GeckoLib 4.x 假设，未编译验证） |
| `preview.png` / `head_closeup.png` | 全身 / 头部特写预览 |

## 快速开始

```bash
pip install Pillow
python3 generate_dragon.py
```

> 注意：生成器会重写同目录下的 `README.md` 并在上级目录打包
> `medieval_dragon.zip`，建议在副本目录里运行，或运行后用 git 恢复 README。

生成后把三个资源文件放进模组（`medievaldragon` 换成你的 modid）：

```
src/main/resources/assets/medievaldragon/
├─ geckolib/models/entity/medieval_dragon.geo.json
├─ geckolib/animations/entity/medieval_dragon.animation.json
└─ textures/entity/medieval_dragon.png
```

详细步骤见 [docs/export-to-mod.md](docs/export-to-mod.md)，
动画与技能见 [ANIMATIONS.md](ANIMATIONS.md)。

## 改模型

- **配色**：`generate_dragon.py` 里的 `REGIONS`（同色系明暗阶梯纯色分区，零噪点）
- **比例**：`build_model()` 里的坐标与曲线（躯干轮廓、翼展、尾长）
- **方块数**：顶部 `SCALE_DENSITY`（当前 0.85；调小可得轻量版，渲染压力更小）

也可以生成后用 Blockbench 打开 `.bbmodel` 手工微调，再按 docs 重新导出。

## 性能与限制

- 2192 cube 对 GeckoLib 渲染压力适中；同屏多条建议关阴影 / 降渲染距离。
- Java 代码是骨架：飞行移动与俯冲命中判定留有 TODO，换 MC 版本 / 加载器需适配 API。
- 动画名与 Java 代码字符串强绑定，改名要两边一起改。

## License

MIT © 2026 LiyanYG
