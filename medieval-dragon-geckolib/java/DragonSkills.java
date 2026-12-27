package com.example.medievaldragon.skill;

// ============================================================
// 巨龙技能逻辑示例（参考骨架，未经编译验证）
// 假设环境: Minecraft 1.20.1 Forge。粒子/投射物 API 随版本变化,
// 移植时重点核对: ServerLevel.sendParticles、DragonFireball 构造器、
// MobEffectInstance 的注册表引用方式 (1.20.5+ 改为 Holder)。
// 每个技能标注: 对应动画 / 冷却建议 / 触发条件建议 (调度在实体类 tick 里)
// ============================================================

import com.example.medievaldragon.entity.MedievalDragonEntity;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.DragonFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.List;

public final class DragonSkills {
    private DragonSkills() {}

    /** 目标是否在龙身后扇形内 (尾扫触发判断) */
    public static boolean isBehind(MedievalDragonEntity dragon, LivingEntity target, double range) {
        Vec3 toTarget = target.position().subtract(dragon.position());
        if (toTarget.length() > range) return false;
        Vec3 look = dragon.getLookAngle();
        return look.dot(toTarget.normalize()) < -0.35; // 夹角 > 约 110 度
    }

    private static List<LivingEntity> nearby(MedievalDragonEntity dragon, double range) {
        AABB box = dragon.getBoundingBox().inflate(range);
        return dragon.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> e != dragon && e.isAlive() && !dragon.isAlliedTo(e));
    }

    // --------------------------------------------------------
    // 喷火 breath_fire (动画 3.0s, 冷却 12s, 触发: 距离 6~20 格)
    // 每 tick 调用: 前方锥形火焰粒子 + 点燃 + 持续伤害
    // --------------------------------------------------------
    public static void breathFireTick(MedievalDragonEntity dragon) {
        Level level = dragon.level();
        if (!(level instanceof ServerLevel server)) return;
        Vec3 mouth = dragon.getMouthPos();
        Vec3 look = dragon.getLookAngle();
        // 火焰粒子锥
        for (int i = 0; i < 26; i++) {
            double dist = 1.5 + dragon.getRandom().nextDouble() * 13.0;
            double spread = dist * 0.16;
            Vec3 pos = mouth.add(look.scale(dist)).add(
                    (dragon.getRandom().nextDouble() - 0.5) * spread * 2,
                    (dragon.getRandom().nextDouble() - 0.5) * spread,
                    (dragon.getRandom().nextDouble() - 0.5) * spread * 2);
            server.sendParticles(ParticleTypes.FLAME, pos.x, pos.y, pos.z,
                    1, 0, 0, 0, 0.01);
            if (i % 3 == 0) {
                server.sendParticles(ParticleTypes.LARGE_SMOKE, pos.x, pos.y, pos.z,
                        1, 0.05, 0.05, 0.05, 0.01);
            }
        }
        // 锥形伤害: 前方 15 格、夹角约 35 度内
        for (LivingEntity e : nearby(dragon, 16.0)) {
            Vec3 to = e.position().add(0, e.getBbHeight() / 2, 0).subtract(mouth);
            if (to.length() < 15.0 && look.dot(to.normalize()) > 0.82) {
                e.setSecondsOnFire(4);
                e.hurt(dragon.damageSources().mobAttack(dragon), 3.0F); // 每 tick 结算, 数值按需调
            }
        }
        if (dragon.tickCount % 6 == 0) {
            level.playSound(null, dragon.blockPosition(),
                    SoundEvents.BLAZE_SHOOT, SoundSource.HOSTILE, 1.6F, 0.6F);
        }
    }

    // --------------------------------------------------------
    // 火球 fireball (动画 1.6s, 冷却 8s, 触发: 距离 >= 20 格)
    // 甩头瞬间 (延迟 19 tick) 发射原版龙息火球, 落地生成龙息云
    // --------------------------------------------------------
    public static void launchFireball(MedievalDragonEntity dragon) {
        LivingEntity target = dragon.getTarget();
        Vec3 mouth = dragon.getMouthPos();
        Vec3 dir;
        if (target != null) {
            dir = target.position().add(0, target.getBbHeight() / 2, 0)
                    .subtract(mouth).normalize();
        } else {
            dir = dragon.getLookAngle();
        }
        // 注意: 1.20.1 DragonFireball 构造器 (Level, LivingEntity, double, double, double)
        // 其他版本签名可能不同, 编译报错时先查该类。
        DragonFireball fireball = new DragonFireball(dragon.level(), dragon,
                dir.x, dir.y, dir.z);
        fireball.setPos(mouth.x, mouth.y, mouth.z);
        dragon.level().addFreshEntity(fireball);
        dragon.playSound(SoundEvents.ENDER_DRAGON_SHOOT, 2.4F, 0.9F);
    }

    // --------------------------------------------------------
    // 咆哮 roar (动画 2.2s, 冷却 20s, 触发: 血量过半/被围攻)
    // 半径 16 格击退 + 虚弱 II 5 秒 + 缓慢
    // --------------------------------------------------------
    public static void roar(MedievalDragonEntity dragon) {
        for (LivingEntity e : nearby(dragon, 16.0)) {
            Vec3 push = e.position().subtract(dragon.position()).normalize().scale(1.6);
            e.push(push.x, 0.55, push.z);
            e.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 100, 1));
            e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1));
            e.hurt(dragon.damageSources().mobAttack(dragon), 4.0F);
        }
        if (dragon.level() instanceof ServerLevel server) {
            server.sendParticles(ParticleTypes.EXPLOSION,
                    dragon.getX(), dragon.getY() + 3, dragon.getZ(),
                    24, 3, 1.5, 3, 0.05);
        }
    }

    // --------------------------------------------------------
    // 咬击 bite (动画 0.9s, 触发: 距离 < 6 格)
    // --------------------------------------------------------
    public static void bite(MedievalDragonEntity dragon, LivingEntity target) {
        if (dragon.distanceTo(target) < 7.0) {
            target.hurt(dragon.damageSources().mobAttack(dragon), 22.0F);
            Vec3 push = target.position().subtract(dragon.position()).normalize().scale(0.9);
            target.push(push.x, 0.35, push.z);
            dragon.playSound(SoundEvents.ENDER_DRAGON_FLAP, 1.2F, 1.6F);
        }
    }

    // --------------------------------------------------------
    // 尾扫 tail_sweep (动画 1.4s, 冷却 5s, 触发: 敌人位于身后)
    // 身后 9 格扇形伤害 + 大击退
    // --------------------------------------------------------
    public static void tailSweep(MedievalDragonEntity dragon) {
        Vec3 look = dragon.getLookAngle();
        for (LivingEntity e : nearby(dragon, 10.0)) {
            Vec3 to = e.position().subtract(dragon.position());
            if (to.length() < 9.5 && look.dot(to.normalize()) < -0.1) {
                e.hurt(dragon.damageSources().mobAttack(dragon), 16.0F);
                Vec3 push = to.normalize().scale(1.9);
                e.push(push.x, 0.6, push.z);
            }
        }
        dragon.playSound(SoundEvents.ENDER_DRAGON_FLAP, 2.0F, 0.7F);
    }

    // --------------------------------------------------------
    // 翼风 wing_gust (动画 1.5s, 冷却 9s, 触发: 敌人贴脸)
    // 前方 12 格强击退 (无直接伤害, 拉开距离接喷火)
    // --------------------------------------------------------
    public static void wingGust(MedievalDragonEntity dragon) {
        Vec3 look = dragon.getLookAngle();
        for (LivingEntity e : nearby(dragon, 13.0)) {
            Vec3 to = e.position().subtract(dragon.position());
            if (look.dot(to.normalize()) > 0.2) {
                Vec3 push = look.scale(2.4);
                e.push(push.x, 0.8, push.z);
            }
        }
        if (dragon.level() instanceof ServerLevel server) {
            Vec3 front = dragon.position().add(look.scale(6)).add(0, 2, 0);
            server.sendParticles(ParticleTypes.CLOUD, front.x, front.y, front.z,
                    60, 3.5, 1.2, 3.5, 0.12);
        }
        dragon.playSound(SoundEvents.ENDER_DRAGON_FLAP, 2.6F, 0.85F);
    }

    // --------------------------------------------------------
    // 俯冲 dive (动画 fly, 冷却 10s, 触发: 飞行中距离 14~40 格)
    // 朝目标冲刺位移, 命中判定建议在实体碰撞/每 tick 距离检测里补
    // --------------------------------------------------------
    public static void dive(MedievalDragonEntity dragon, LivingEntity target) {
        Vec3 dir = target.position().add(0, 1, 0).subtract(dragon.position()).normalize();
        dragon.setDeltaMovement(dir.scale(1.9));
        dragon.hasImpulse = true;
        dragon.playSound(SoundEvents.ENDER_DRAGON_FLAP, 2.2F, 1.1F);
        // TODO: 冲刺期间每 tick 检测与目标距离 < 4 时造成 26 点伤害并击退,
        //       可在实体 tick 里加 diveTicksLeft 计数实现。
    }
}
