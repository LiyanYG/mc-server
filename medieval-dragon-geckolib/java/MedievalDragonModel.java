package com.example.medievaldragon.client;

// ============================================================
// GeckoLib 模型与渲染器（参考骨架，未经编译验证）
// 资源路径对应文件放置:
//   assets/medievaldragon/geckolib/models/entity/medieval_dragon.geo.json
//   assets/medievaldragon/geckolib/animations/entity/medieval_dragon.animation.json
//   assets/medievaldragon/textures/entity/medieval_dragon.png
// 把 medievaldragon 换成你的 modid。GeckoLib 4.4+ 路径规则如有变化,
// 以你所用版本的文档为准 (旧版为 assets/<modid>/geo 与 animations)。
// ============================================================

import com.example.medievaldragon.entity.MedievalDragonEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public class MedievalDragonModel extends GeoModel<MedievalDragonEntity> {
    private static final String MODID = "medievaldragon";

    @Override
    public ResourceLocation getModelResource(MedievalDragonEntity entity) {
        return new ResourceLocation(MODID, "geckolib/models/entity/medieval_dragon.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(MedievalDragonEntity entity) {
        return new ResourceLocation(MODID, "textures/entity/medieval_dragon.png");
    }

    @Override
    public ResourceLocation getAnimationResource(MedievalDragonEntity entity) {
        return new ResourceLocation(MODID, "geckolib/animations/entity/medieval_dragon.animation.json");
    }
}

class MedievalDragonRenderer extends GeoEntityRenderer<MedievalDragonEntity> {
    public MedievalDragonRenderer(EntityRendererProvider.Context context) {
        super(context, new MedievalDragonModel());
        this.shadowRadius = 3.2F; // 巨龙影子放大
    }
}

// 注册示例 (Forge 1.20.1, 写在客户端事件里):
//   EntityRenderersEvent.RegisterRenderers:
//     event.registerEntityRenderer(ModEntities.MEDIEVAL_DRAGON.get(),
//             MedievalDragonRenderer::new);
// 实体类型注册示例 (DeferredRegister<EntityType<?>>):
//   EntityType.Builder.of(MedievalDragonEntity::new, MobCategory.MONSTER)
//       .sized(4.2F, 3.6F)          // 碰撞箱: 宽 4.2 格, 高 3.6 格 (按模型比例)
//       .clientTrackingRange(12)
//       .build("medieval_dragon");
// 属性注册 (EntityAttributeCreationEvent):
//   event.put(ModEntities.MEDIEVAL_DRAGON.get(),
//             MedievalDragonEntity.createAttributes().build());
