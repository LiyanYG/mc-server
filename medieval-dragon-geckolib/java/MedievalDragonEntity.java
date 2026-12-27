package com.example.medievaldragon.entity;

// ============================================================
// 中世纪巨龙实体类（参考骨架，未经编译验证）
// 目标环境假设: Minecraft 1.20.1 + Forge + GeckoLib 4.x
// 若你用 Fabric / NeoForge / 其他 MC 版本, 需调整:
//   - GeckoLib 版本与 import 路径 (4.x: software.bernie.geckolib.*)
//   - 属性注册方式 (Forge: EntityAttributeCreationEvent; Fabric: FabricDefaultAttributeRegistry)
//   - 实体注册方式 (DeferredRegister / Registry.register)
// 动画名必须与 medieval_dragon.animation.json 里的键完全一致。
// ============================================================

import com.example.medievaldragon.skill.DragonSkills;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.AnimationState;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

public class MedievalDragonEntity extends Monster implements GeoEntity {

    // ---- 动画常量: 与 animation.json 键一致 ----
    public static final String ANIM_IDLE        = "animation.medieval_dragon.idle";
    public static final String ANIM_WALK        = "animation.medieval_dragon.walk";
    public static final String ANIM_FLY         = "animation.medieval_dragon.fly";
    public static final String ANIM_ROAR        = "animation.medieval_dragon.roar";
    public static final String ANIM_BREATH_FIRE = "animation.medieval_dragon.breath_fire";
    public static final String ANIM_FIREBALL    = "animation.medieval_dragon.fireball";
    public static final String ANIM_BITE        = "animation.medieval_dragon.bite";
    public static final String ANIM_TAIL_SWEEP  = "animation.medieval_dragon.tail_sweep";
    public static final String ANIM_WING_GUST   = "animation.medieval_dragon.wing_gust";
    public static final String ANIM_HURT        = "animation.medieval_dragon.hurt";
    public static final String ANIM_DEATH       = "animation.medieval_dragon.death";

    /** 是否飞行状态 (同步到客户端决定播 fly 还是 idle/walk) */
    private static final EntityDataAccessor<Boolean> DATA_FLYING =
            SynchedEntityData.defineId(MedievalDragonEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    // ---- 技能冷却 (tick) ----
    private int breathCooldown, fireballCooldown, roarCooldown,
                tailCooldown, gustCooldown, diveCooldown;
    /** 喷火持续剩余 tick (>0 时每 tick 结算火焰锥) */
    private int breathTicksLeft;
    /** 火球发射延迟: 动画 0.95s 甩头瞬间发射, 约 19 tick 后 */
    private int fireballDelay = -1;

    public MedievalDragonEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.noCulling = true; // 巨型模型防视锥剔除闪烁
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 300.0)
                .add(Attributes.ATTACK_DAMAGE, 18.0)
                .add(Attributes.MOVEMENT_SPEED, 0.28)
                .add(Attributes.FLYING_SPEED, 0.9)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.9)
                .add(Attributes.FOLLOW_RANGE, 64.0)
                .add(Attributes.ARMOR, 12.0);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_FLYING, false);
    }

    public boolean isFlying() { return this.entityData.get(DATA_FLYING); }
    public void setFlying(boolean flying) { this.entityData.set(DATA_FLYING, flying); }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(1, new FloatGoal(this));
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.0, true));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.7));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 24.0F));
        this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
        // TODO: 飞行移动需换 FlyingPathNavigation + 自定义飞行 Goal,
        //       参考原版 Phantom / EnderDragon 的移动控制实现。
    }

    // ========================================================
    // GeckoLib 动画控制器
    // ========================================================
    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        // 主控制器: 按状态循环 idle / walk / fly
        controllers.add(new AnimationController<>(this, "main_controller", 6, this::mainPredicate));
        // 技能控制器: triggerAnim 触发一次性动画 (roar/breath_fire/fireball/
        //              bite/tail_sweep/wing_gust/hurt)
        controllers.add(new AnimationController<>(this, "skill_controller", 2,
                state -> PlayState.STOP)
                .triggerableAnim("roar", RawAnimation.begin().thenPlay(ANIM_ROAR))
                .triggerableAnim("breath_fire", RawAnimation.begin().thenPlay(ANIM_BREATH_FIRE))
                .triggerableAnim("fireball", RawAnimation.begin().thenPlay(ANIM_FIREBALL))
                .triggerableAnim("bite", RawAnimation.begin().thenPlay(ANIM_BITE))
                .triggerableAnim("tail_sweep", RawAnimation.begin().thenPlay(ANIM_TAIL_SWEEP))
                .triggerableAnim("wing_gust", RawAnimation.begin().thenPlay(ANIM_WING_GUST))
                .triggerableAnim("hurt", RawAnimation.begin().thenPlay(ANIM_HURT)));
        // 死亡控制器
        controllers.add(new AnimationController<>(this, "death_controller", 0, state -> {
            if (this.isDeadOrDying()) {
                return state.setAndContinue(RawAnimation.begin().thenPlayAndHold(ANIM_DEATH));
            }
            return PlayState.STOP;
        }));
    }

    private PlayState mainPredicate(AnimationState<MedievalDragonEntity> state) {
        if (this.isFlying()) {
            return state.setAndContinue(RawAnimation.begin().thenLoop(ANIM_FLY));
        }
        if (state.isMoving()) {
            return state.setAndContinue(RawAnimation.begin().thenLoop(ANIM_WALK));
        }
        return state.setAndContinue(RawAnimation.begin().thenLoop(ANIM_IDLE));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return this.cache; }

    // ========================================================
    // 技能调度 (服务端)
    // 触发条件建议: 与目标距离分段 + 冷却 + 随机权重, 见 DragonSkills 注释
    // ========================================================
    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide) return;
        if (breathCooldown > 0) breathCooldown--;
        if (fireballCooldown > 0) fireballCooldown--;
        if (roarCooldown > 0) roarCooldown--;
        if (tailCooldown > 0) tailCooldown--;
        if (gustCooldown > 0) gustCooldown--;
        if (diveCooldown > 0) diveCooldown--;

        // 喷火持续结算: 动画 0.9s 后开始喷, 持续到 2.4s
        if (breathTicksLeft > 0) {
            breathTicksLeft--;
            if (breathTicksLeft < 30) { // 后 30 tick 为喷吐段
                DragonSkills.breathFireTick(this);
            }
        }
        // 火球延迟发射
        if (fireballDelay > 0 && --fireballDelay == 0) {
            DragonSkills.launchFireball(this);
        }

        LivingEntity target = this.getTarget();
        if (target == null || !target.isAlive()) return;
        double dist = this.distanceTo(target);
        this.getLookControl().setLookAt(target, 30.0F, 30.0F);

        // 身后有敌人 -> 尾扫 (动画 tail_sweep, 冷却 5s)
        if (tailCooldown == 0 && DragonSkills.isBehind(this, target, 7.0)) {
            triggerSkill("tail_sweep");
            DragonSkills.tailSweep(this);
            tailCooldown = 100;
        }
        // 近身 -> 咬击 (动画 bite, 无独立冷却, 由近战间隔控制; 此处示例 2s)
        else if (dist < 6.0 && this.tickCount % 40 == 0) {
            triggerSkill("bite");
            DragonSkills.bite(this, target);
        }
        // 中距离 -> 喷火 (动画 breath_fire 3s, 冷却 12s)
        else if (dist >= 6.0 && dist < 20.0 && breathCooldown == 0) {
            triggerSkill("breath_fire");
            breathTicksLeft = 48; // 含 18 tick 蓄力
            breathCooldown = 240;
            this.playSound(SoundEvents.ENDER_DRAGON_GROWL, 2.0F, 0.8F);
        }
        // 远距离 -> 火球 (动画 fireball 1.6s, 冷却 8s)
        else if (dist >= 20.0 && fireballCooldown == 0) {
            triggerSkill("fireball");
            fireballDelay = 19;
            fireballCooldown = 160;
        }
        // 被围攻/血量过半首次 -> 咆哮 (动画 roar 2.2s, 冷却 20s)
        else if (roarCooldown == 0 && this.getHealth() < this.getMaxHealth() * 0.5F) {
            triggerSkill("roar");
            DragonSkills.roar(this);
            roarCooldown = 400;
            this.playSound(SoundEvents.ENDER_DRAGON_GROWL, 3.0F, 0.6F);
        }
        // 飞行中目标在下方 -> 俯冲 (动画 fly + 冲刺位移, 冷却 10s)
        else if (isFlying() && diveCooldown == 0 && dist > 14.0 && dist < 40.0) {
            DragonSkills.dive(this, target);
            diveCooldown = 200;
        }
        // 敌人贴脸且不在喷火 -> 翼风击退 (动画 wing_gust 1.5s, 冷却 9s)
        else if (dist < 8.0 && gustCooldown == 0 && breathTicksLeft == 0
                && this.random.nextInt(120) == 0) {
            triggerSkill("wing_gust");
            DragonSkills.wingGust(this);
            gustCooldown = 180;
        }
    }

    private void triggerSkill(String name) {
        // GeckoLib 4: 服务端触发, 自动同步到客户端播放
        this.triggerAnim("skill_controller", name);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean result = super.hurt(source, amount);
        if (result && !this.level().isClientSide && !this.isDeadOrDying()) {
            triggerSkill("hurt");
        }
        return result;
    }

    /** 嘴部世界坐标 (喷火/火球发射点), 按模型比例: 头高约 3 格, 前伸约 3.5 格 */
    public Vec3 getMouthPos() {
        Vec3 look = this.getLookAngle();
        return this.position().add(0, 3.0, 0).add(look.scale(3.2));
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Flying", isFlying());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        setFlying(tag.getBoolean("Flying"));
    }

    /** 死亡动画 2.6s, 延长尸体保留时间让动画播完 */
    @Override
    protected void tickDeath() {
        ++this.deathTime;
        if (this.deathTime >= 60 && !this.level().isClientSide) {
            this.level().broadcastEntityEvent(this, (byte) 60);
            this.remove(RemovalReason.KILLED);
        }
        if (this.level() instanceof ServerLevel server && this.deathTime % 4 == 0) {
            server.sendParticles(ParticleTypes.SMOKE,
                    this.getX(), this.getY() + 2, this.getZ(), 12, 2, 1, 2, 0.02);
        }
    }
}
