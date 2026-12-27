# 动画与技能对照

动画名与 Java 代码（`java/`）里的字符串一致，改名要两边一起改。
全部动画带预备动作 / 过冲与次级运动（尾巴、脖颈、翼指、下颌相位延迟），
关键帧 catmullrom 平滑插值，循环动画首尾姿态一致。

## 11 条动画

| 动画 | 时长 | 类型 | 说明 |
|---|---|---|---|
| `animation.medieval_dragon.idle` | 4.0s | 循环 | 低伏呼吸、翼半收拢、尾巴轻摆、眨眼 |
| `animation.medieval_dragon.walk` | 1.6s | 循环 | 四足对角步态，身体双频起伏 + 侧倾 |
| `animation.medieval_dragon.fly` | 1.8s | 循环 | 大翼慢扇，翼下压与身体上抬耦合，翼指展开张紧 |
| `animation.medieval_dragon.roar` | 2.4s | 一次性 | 蓄势下沉 → 猛昂头张嘴、双翼张开、眯眼 |
| `animation.medieval_dragon.breath_fire` | 3.2s | 一次性 | 低头前探持续喷吐，0.95~2.55s 为喷吐段，头部微颤横扫 |
| `animation.medieval_dragon.fireball` | 1.8s | 一次性 | 后仰蓄力 → 猛甩头，约 1.05s 为发射点 |
| `animation.medieval_dragon.bite` | 1.0s | 一次性 | 后缩 → 快速探头咬合 → 甩头撕扯 |
| `animation.medieval_dragon.tail_sweep` | 1.6s | 一次性 | 反向蓄势 → 身体扭转，尾巴逐节延迟鞭扫 |
| `animation.medieval_dragon.wing_gust` | 1.8s | 一次性 | 双翼猛扇，膜面波浪 |
| `animation.medieval_dragon.hurt` | 0.7s | 一次性 | 受击后仰、紧闭眼 |
| `animation.medieval_dragon.death` | 3.0s | 一次性 | 侧倒撞地小弹跳、翼摊开、尾卷曲、闭眼静止 |

## 技能对照（java/DragonSkills.java）

冷却与触发为设计建议值，按你的模组平衡调整；技能调度逻辑在
`java/MedievalDragonEntity.java`（按与目标距离选技能）。

| 技能 | 动画 | 效果 | 建议冷却 | 触发建议 |
|---|---|---|---|---|
| 喷火 | `breath_fire` | 前方锥形火焰粒子 + 点燃 / 持续伤害，喷吐段 0.95~2.55s | 8~12s | 目标在前方 6~14 格且大致同高 |
| 龙息火球 | `fireball` | 发射龙息火球投射物，约 1.05s 出手 | 6~10s | 目标距离 > 14 格或飞行中 |
| 咆哮 | `roar` | 范围击退 + 虚弱，带音效 | 15~20s | 被围攻 / 血量首次跌破阈值 |
| 撕咬 | `bite` | 近身探头咬合，单体高伤 | 1.5~2.5s | 目标在前方 4 格内 |
| 尾扫 | `tail_sweep` | 身后扇形伤害 + 击退 | 5~8s | 目标在身后扇形范围内 |
| 翼风 | `wing_gust` | 双翼猛扇，前方大范围击退（低伤） | 8~12s | 近身目标 ≥2 或被贴脸 |
| 俯冲 | `fly` | 飞行冲刺撞击（命中判定留 TODO） | 10~15s | 飞行状态且目标在下方前方 |

## 控制器划分（Java 骨架）

- 主控制器：`idle` / `walk` / `fly` 按移动状态切换
- 技能控制器：一次性技能动画，播完回主控制器
- 死亡控制器：`death` 播完保持末帧
- `hurt` 叠加在技能控制器上短暂播放
