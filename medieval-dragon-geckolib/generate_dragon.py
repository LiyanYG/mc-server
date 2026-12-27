#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
暗黑巨龙 Blockbench / GeckoLib 资源生成器 v6（精细眼睛·结构化细节·零噪点）
运行: python3 generate_dragon.py
产物: medieval_dragon.bbmodel / .png(512) / .geo.json / .animation.json /
      preview.png / README.md，并重新打包 ../medieval_dragon.zip
坐标系: Blockbench 惯例, 头朝 -Z, 脚踩 y=0, 16 单位 = 1 格。

v3 用大面片+旋转斜切模拟曲面, 约 700-1500 cube。改比例: 改 build_model() 坐标。
改配色: 改 REGIONS 里的颜色。改比例: 改 build_model() 里的坐标/曲线。
"""
import base64, io, json, math, os, random, uuid, zipfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(20261227)

SCALE_DENSITY = 0.85         # 细节密度倍率，控制总方块数
TEX = 512

def dn(n):
    """按密度缩放的计数，至少 3。"""
    return max(3, int(round(n * SCALE_DENSITY)))

# ---------------------------------------------------------------- 贴图分区(512)
# v6: 10-12 色同色系明暗阶梯, 全部纯色块零噪点; 仅眼睛区精细绘制虹膜/瞳孔/高光。
C_MAIN_D=(34,34,43); C_MAIN=(50,50,61); C_MAIN_L=(69,69,82); C_PURPLE=(57,49,71)
C_SOCKET=(15,15,21); C_BELLY=(91,89,96); C_BELLY_L=(116,112,116)
C_WING=(88,22,30); C_WING_L=(112,34,42); C_WING_VEIN=(104,31,39)
C_BONE=(208,202,190); C_BONE_D=(158,150,138); C_EYE=(255,122,18)
C_MOUTH=(68,17,23); C_PUPIL=(5,5,8); C_HIGH=(255,252,244)
PALETTE=[C_MAIN_D,C_MAIN,C_MAIN_L,C_PURPLE,C_SOCKET,C_BELLY,C_BELLY_L,C_WING,C_WING_L,C_BONE,C_BONE_D,C_EYE]
REGIONS={
 "scales":(0,0,128,128,C_MAIN,"flat"), "scales2":(128,0,128,128,C_MAIN_L,"flat"),
 "dark":(256,0,96,128,C_MAIN_D,"flat"), "purple":(352,0,80,128,C_PURPLE,"flat"),
 "eye_detail":(432,0,80,128,C_EYE,"eye"), "eye":(432,0,80,128,C_EYE,"eye"),
 "belly":(0,128,128,128,C_BELLY,"flat"), "belly_edge":(128,128,96,128,C_BELLY_L,"flat"),
 "bone":(224,128,96,128,C_BONE,"flat"), "bone_dark":(320,128,80,128,C_BONE_D,"flat"),
 "teeth":(400,128,56,128,C_BONE,"flat"), "claw":(456,128,56,128,C_BONE_D,"flat"),
 "wing":(0,256,192,160,C_WING,"flat"), "wing2":(192,256,128,160,C_WING_L,"flat"),
 "wing_vein":(320,256,96,160,C_WING_VEIN,"flat"), "mouth":(416,256,96,160,C_MOUTH,"flat"),
 "tongue":(0,416,64,96,C_MOUTH,"flat"), "spine":(64,416,96,96,C_BONE_D,"flat"),
 "glow":(160,416,64,96,C_EYE,"flat"), "ember":(224,416,64,96,C_EYE,"flat"),
 "pupil":(288,416,48,96,C_PUPIL,"flat"), "highlight":(336,416,48,96,C_HIGH,"flat"),
 "lid":(384,416,64,96,C_MAIN_L,"flat"), "scale_edge":(448,416,64,96,C_MAIN_L,"flat"),
 "socket":(256,0,96,128,C_SOCKET,"flat"),
}
PREVIEW_COLORS={name:reg[4] for name,reg in REGIONS.items()}
PREVIEW_COLORS["eye_detail"]=C_EYE

def shade(c,f):
    return tuple(max(0,min(255,int(v*f))) for v in c)

def make_texture():
    """v6 贴图: 除眼睛区外每区单一纯色(方差=0); 眼睛区画虹膜放射纹/亮环/竖瞳/高光。"""
    img=Image.new("RGBA",(TEX,TEX),C_MAIN+(255,)); d=ImageDraw.Draw(img)
    for name,(x,y,w,h,base,style) in REGIONS.items():
        if name in ("eye","socket"): continue
        d.rectangle([x,y,x+w-1,y+h-1],fill=base+(255,))
    # 眼睛精细区 80x128: 深眼窝底 -> 熔岩虹膜 -> 放射纹 -> 亮环 -> 竖瞳 -> 高光
    x,y,w,h=REGIONS["eye_detail"][:4]; cx,cy=x+w/2,y+h/2
    d.rectangle([x,y,x+w-1,y+h-1],fill=C_SOCKET+(255,))
    d.ellipse([cx-34,cy-52,cx+34,cy+52],fill=(190,62,8,255))
    d.ellipse([cx-29,cy-47,cx+29,cy+47],fill=C_EYE+(255,))
    for i in range(36):
        a=2*math.pi*i/36; r1,r2=10,45
        col=(255,176,54,255) if i%2 else (214,78,10,255)
        d.line([cx+math.cos(a)*r1*.62,cy+math.sin(a)*r1,cx+math.cos(a)*r2*.62,cy+math.sin(a)*r2],fill=col,width=2)
    d.ellipse([cx-30,cy-48,cx+30,cy+48],outline=(255,205,92,255),width=4)
    d.ellipse([cx-21,cy-36,cx+21,cy+36],outline=(255,238,170,255),width=2)
    d.ellipse([cx-6,cy-34,cx+6,cy+34],fill=C_PUPIL+(255,))  # 竖直瞳孔
    d.ellipse([cx-17,cy-34,cx-7,cy-20],fill=C_HIGH+(255,))   # 主高光
    d.ellipse([cx+9,cy+18,cx+15,cy+27],fill=(255,220,170,255))
    return img

# ---------------------------------------------------------------- 模型数据
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "medieval-dragon-v6/" + key))

BONES, CUBES = [], []
_bone_names, _cube_names = set(), set()

def bone(name, parent, pivot):
    assert name not in _bone_names, name
    _bone_names.add(name)
    BONES.append({"name": name, "parent": parent, "pivot": list(pivot),
                  "uuid": uid("bone/" + name)})

def cube(bone_name, name, frm, to, region="scales", rotation=None, origin=None):
    assert bone_name in _bone_names, bone_name
    if name in _cube_names:                      # 自动去重命名，保证 uuid 唯一
        i = 2
        while f"{name}_{i}" in _cube_names:
            i += 1
        name = f"{name}_{i}"
    _cube_names.add(name)
    CUBES.append({"bone": bone_name, "name": name,
                  "frm": [round(v, 3) for v in frm], "to": [round(v, 3) for v in to],
                  "region": region,
                  "rotation": [round(v, 2) for v in rotation] if rotation else None,
                  "origin": [round(v, 3) for v in origin] if origin else None,
                  "uuid": uid("cube/" + name)})

def box_c(bone_name, name, center, size, region="scales", rotation=None):
    frm = [center[i] - size[i] / 2 for i in range(3)]
    to = [center[i] + size[i] / 2 for i in range(3)]
    cube(bone_name, name, frm, to, region, rotation=rotation,
         origin=list(center) if rotation else None)

def lerp(a, b, t):
    return a + (b - a) * t

def lerp3(a, b, t):
    return tuple(lerp(a[i], b[i], t) for i in range(3))

def bezier3(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t * t * p2[i]
                 for i in range(3))

def ring_tiles(bone_name, prefix, center, rx, ry, count, tile_w, tile_len,
               region_fn, axis="z", jitter=0.14):
    """绕一条轴密铺一圈鳞片小方块。
    axis='z': 环在 XY 平面（躯干/脖颈/尾巴）；axis='y': 环在 XZ 平面（腿/翼骨近竖直段）。
    region_fn(theta_deg) -> 贴图分区名。"""
    cx, cy, cz = center
    for i in range(count):
        th = 2 * math.pi * (i + (0.5 if (int(cz * 2) % 2) else 0.0)) / count
        deg = math.degrees(th)
        jr = 1.0 + random.uniform(-jitter, jitter) * 0.35
        if axis == "z":
            px, py = cx + rx * math.cos(th) * jr, cy + ry * math.sin(th) * jr
            rot = (random.uniform(-4, 4), random.uniform(-3, 3),
                   deg - 90 + random.uniform(-3, 3))
            box_c(bone_name, f"{prefix}_{i}", (px, py, cz),
                  (tile_w, 0.85, tile_len), region_fn(deg), rotation=rot)
        else:
            px, pz = cx + rx * math.cos(th) * jr, cz + ry * math.sin(th) * jr
            rot = (random.uniform(-3, 3), -deg + random.uniform(-3, 3),
                   random.uniform(-4, 4))
            box_c(bone_name, f"{prefix}_{i}", (px, cy, pz),
                  (tile_w, tile_len, 0.85), region_fn(deg), rotation=rot)

def tube(bone_name, prefix, p0, p1, p2, slices, ring, r0, r1, region_fn,
         axis="z", tile_len=2.1):
    """沿贝塞尔曲线铺鳞片管（脖颈/尾巴/翼骨/角）。返回每片中心点列表。"""
    centers = []
    for i in range(slices):
        t = i / max(slices - 1, 1)
        c = bezier3(p0, p1, p2, t)
        centers.append(c)
        r = lerp(r0, r1, t)
        cnt = max(5, int(round(ring * (0.45 + 0.55 * r / max(r0, 0.01)))))
        tw = max(1.1, 2 * math.pi * r / cnt * 1.12)
        ring_tiles(bone_name, f"{prefix}_s{i}", c, r, r * 0.92, cnt,
                   tw, tile_len, region_fn, axis=axis)
        # 内芯，避免鳞片缝隙透光
        box_c(bone_name, f"{prefix}_core_{i}", c,
              (r * 1.55, r * 1.45, tile_len * 1.05), "dark")
    return centers

def spike_stack(bone_name, prefix, base, height, width, region="spine",
                tilt=20, layers=5, yaw=0):
    """多层收缩堆叠的骨刺/利齿/爪尖。base 为底部中心，向上(+Y)生长再倾斜。"""
    for i in range(layers):
        t = i / layers
        w = width * (1 - 0.78 * t)
        h = height / layers * 1.25
        y = base[1] + height * (t + 0.5 / layers)
        z = base[2] + math.sin(math.radians(tilt)) * height * t * 0.8
        x = base[0] + math.sin(math.radians(yaw)) * height * t * 0.5
        box_c(bone_name, f"{prefix}_{i}", (x, y, z), (w, h, w * 1.5),
              region, rotation=(tilt, yaw, 0))

def scale_region(belly_deg=(-150, -30)):
    """按角度选分区：下方腹甲、顶部暗紫、两侧黑曜石/暗紫交错。"""
    def fn(deg):
        d = ((deg + 180) % 360) - 180
        if belly_deg[0] < d < belly_deg[1]:
            return "belly"
        if 55 < d < 125:
            return "purple" if int(deg // 18) % 2 else "scales"
        return "scales2" if int(deg // 24) % 2 else "scales"
    return fn

# ---------------------------------------------------------------- v3 平滑建模工具
# 思路: 大面片 + 旋转斜切 + 渐缩分段模拟曲面, 不再密铺小方块。
def _euler_from_basis(xa, ya, za):
    """由正交基求 XYZ 欧拉角(度), 与预览/导出旋转约定一致。"""
    # R = Rz * Ry * Rx 的逆解近似: 直接用矩阵元素
    # 构造旋转矩阵列向量为基
    m = [[xa[0], ya[0], za[0]],
         [xa[1], ya[1], za[1]],
         [xa[2], ya[2], za[2]]]
    ry = math.asin(max(-1.0, min(1.0, -m[2][0])))
    rx = math.atan2(m[2][1], m[2][2])
    rz = math.atan2(m[1][0], m[0][0])
    return (math.degrees(rx), math.degrees(ry), math.degrees(rz))

def _norm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / l for c in v)

def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])

def slab(bone_name, name, p0, p1, w0, w1, thick, region, up_hint=(0, 1, 0)):
    """两点之间的一块渐缩近似面片。"""
    mid = lerp3(p0, p1, .5)
    za = _norm(tuple(p1[k] - p0[k] for k in range(3)))
    xa = _norm(_cross(up_hint, za)) if abs(sum(up_hint[k] * za[k] for k in range(3))) < .92 \
        else _norm(_cross((1, 0, 0), za))
    ya = _cross(za, xa)
    length = math.dist(p0, p1) * 1.14
    box_c(bone_name, name, mid, ((w0 + w1) / 2, thick, length), region,
          rotation=_euler_from_basis(xa, ya, za))

def tapered(bone_name, name, pts, radii, region, sides=6, flat=1.0):
    """沿折线 pts 的渐缩多边形管: 每段 sides 块大面片围合, 模拟平滑曲面。
    radii: 每点 (rx, ry)。flat: 面片厚度系数。"""
    for si in range(len(pts) - 1):
        a, b = pts[si], pts[si + 1]
        ra, rb = radii[si], radii[si + 1]
        axis = _norm(tuple(b[k] - a[k] for k in range(3)))
        # 截面基: 尽量让 u 接近世界 X, v 接近世界 Y
        u = _norm(_cross((0, 1, 0), axis)) if abs(axis[1]) < .9 else (1, 0, 0)
        v = _cross(axis, u)
        seg_len = math.dist(a, b)
        for k in range(sides):
            th = 2 * math.pi * (k + .5) / sides
            # 面片中心方向与切向
            dirv = tuple(u[j] * math.cos(th) + v[j] * math.sin(th) for j in range(3))
            tang = tuple(-u[j] * math.sin(th) + v[j] * math.cos(th) for j in range(3))
            ca = tuple(a[j] + dirv[j] * (ra[0] if abs(math.cos(th)) > .01 else ra[1])
                       * (abs(math.cos(th)) * .92 + .08) for j in range(3))
            # 椭圆截面点
            ca = tuple(a[j] + u[j] * math.cos(th) * ra[0] + v[j] * math.sin(th) * ra[1]
                       for j in range(3))
            cb = tuple(b[j] + u[j] * math.cos(th) * rb[0] + v[j] * math.sin(th) * rb[1]
                       for j in range(3))
            mid = lerp3(ca, cb, .5)
            za = _norm(tuple(cb[j] - ca[j] for j in range(3)))
            xa = _norm(tang)
            ya = _cross(za, xa)
            # 面片宽度 = 截面周长/sides, 略重叠
            wdt = 2 * math.pi * ((ra[0] + ra[1]) / 2) / sides * 1.18
            # 腹部面片换腹甲色
            reg = region
            if isinstance(region, dict):
                reg = region.get("belly" if math.sin(th) < -.55 else
                                 "top" if math.sin(th) > .55 else "side", "scales")
            box_c(bone_name, f"{name}_{si}_{k}", mid,
                  (wdt, 1.15 * flat, seg_len * 1.14), reg,
                  rotation=_euler_from_basis(xa, ya, za))
        # 内芯防透光(暗色, 预览跳过 _core)
        mid = lerp3(a, b, .5)
        za = axis
        xa = u; ya = v
        box_c(bone_name, f"{name}_core_{si}", mid,
              (min(ra[0], rb[0]) * 1.62, min(ra[1], rb[1]) * 1.62, seg_len * 1.05),
              "dark", rotation=_euler_from_basis(xa, ya, za))

def spike(bone_name, name, base, tip, width, region="spine", flat_z=1.6):
    """一根棘刺/角/爪: 3 段渐缩, 带弯曲(中点外偏)。"""
    mid1 = lerp3(base, tip, .38)
    mid2 = lerp3(base, tip, .72)
    pts = [base, mid1, mid2, tip]
    for i in range(3):
        a, b = pts[i], pts[i + 1]
        w = width * (1 - .62 * i / 2)
        slab(bone_name, f"{name}_{i}", a, b, w, w * .55, w * .62, region)

def curve_pts(p0, p1, p2, n):
    return [bezier3(p0, p1, p2, i / (n - 1)) for i in range(n)]

BODY_REG = {"top": "scales", "side": "scales", "belly": "belly"}
DARK_REG = {"top": "scales2", "side": "scales", "belly": "dark"}

# ---------------------------------------------------------------- 建模 v3
# 比例(单位, 16=1格): 头尖 z=-62, 尾尖 z=+96, 体长≈158u≈9.9格
# 翼尖 x=±128, 翼展 256u=16格 ≈ 体长 1.62 倍; 腿长≈26u=1.6格 < 躯干深≈28u
def build_model():
    bone("root", None, (0, 0, 0))
    bone("body", "root", (0, 34, 0))
    bone("neck", "body", (0, 42, -20))
    bone("neck_upper", "neck", (0, 54, -36))
    bone("head", "neck_upper", (0, 62, -46))
    bone("jaw", "head", (0, 59.5, -48))
    for s, side in ((-1, "left"), (1, "right")):
        bone(f"frill_{side}", "head", (s * 4.6, 64, -45))
        bone(f"eyelid_{side}", "head", (s * 4.6, 63.8, -55.4))
        bone(f"wing_{side}", "body", (s * 8, 45, -8))
        bone(f"wing_{side}_arm", f"wing_{side}", (s * 8, 45, -8))
        bone(f"wing_{side}_forearm", f"wing_{side}_arm", (s * 42, 62, -30))
        for fi in (1, 2, 3):
            bone(f"wing_{side}_finger{fi}", f"wing_{side}_forearm",
                 (s * 78, 72, -18))
        bone(f"leg_front_{side}", "body", (s * 8, 30, -14))
        bone(f"leg_front_{side}_upper", f"leg_front_{side}", (s * 8, 30, -14))
        bone(f"leg_front_{side}_lower", f"leg_front_{side}_upper", (s * 9.5, 16, -11))
        bone(f"leg_back_{side}", "body", (s * 8.5, 30, 17))
        bone(f"leg_back_{side}_upper", f"leg_back_{side}", (s * 8.5, 30, 17))
        bone(f"leg_back_{side}_lower", f"leg_back_{side}_upper", (s * 10, 17, 11))
    for i, (py, pz) in enumerate(((33, 26), (31, 42), (28.5, 58),
                                  (25.5, 72), (22.5, 85), (20, 96)), 1):
        bone(f"tail_{i}", "body" if i == 1 else f"tail_{i - 1}", (0, py, pz))

    # ================= 躯干: 修长矫健, 胸收窄, 有腰线 =================
    # (z, 中心y, rx, ry): 胸 rx=10.5, 腰 rx=7.2, 髋 rx=8.6 —— 猎手型剪影
    torso = [(-25, 35, 6.8, 7.6), (-20, 34.5, 10.2, 10.4), (-13, 34, 10.6, 10.6),
             (-5, 33.5, 9.2, 9.6), (3, 33.5, 7.6, 8.6), (10, 33.5, 7.2, 8.2),
             (17, 33.5, 8.6, 9.2), (23, 33.5, 7.4, 8.2), (27, 33, 5.2, 6.4)]
    tapered("body", "torso",
            [(0, y, z) for z, y, rx, ry in torso],
            [(rx, ry) for z, y, rx, ry in torso], BODY_REG, sides=10)
    # 背脊棘: 修长后掠, 单列为主
    for i, z in enumerate(range(-20, 25, 5)):
        h = 9.5 - abs(z + 1) * .17
        spike("body", f"spine_spike_{i}", (0, 43.6 - abs(z) * .05, z),
              (0, 43.6 + h, z + h * .62), 2.7, "scales")

    # ================= 脖颈: 更长更细, S 形有力 =================
    neck_pts = curve_pts((0, 36.5, -20), (0, 44, -41), (0, 60.5, -45.5), 7)
    neck_r = [(7.6, 7.8), (6.9, 7.2), (6.2, 6.6), (5.6, 6.0),
              (5.1, 5.5), (4.7, 5.1), (4.4, 4.8)]
    tapered("neck", "neck_low", neck_pts[:4], neck_r[:4], BODY_REG, sides=10)
    tapered("neck_upper", "neck_up", neck_pts[3:], neck_r[3:], BODY_REG, sides=10)
    for i, p in enumerate(neck_pts):
        h = 7.6 - i * .65
        spike("neck" if i < 3 else "neck_upper", f"neck_spike_{i}",
              (0, p[1] + neck_r[i][1] - .6, p[2] + 1),
              (0, p[1] + neck_r[i][1] - .6 + h, p[2] + 1 + h * .62), 2.2, "scales")

    # ================= 头部: 楔形长头, 随身体收窄 =================
    skull = [(-43, 61.8, 5.2, 5.3), (-48, 62.4, 5.0, 5.0), (-54, 62.2, 4.2, 4.3),
             (-59, 61.4, 3.4, 3.6), (-63.5, 60.8, 2.5, 2.8), (-67, 60.4, 1.7, 2.0)]
    tapered("head", "skull", [(0, y, z) for z, y, rx, ry in skull],
            [(rx, ry) for z, y, rx, ry in skull],
            {"top": "scales", "side": "scales", "belly": "dark"}, sides=10)
    for s in (-1, 1):
        box_c("head", f"brow_{s}", (s * 3.4, 66.6, -52.5), (3.8, 1.5, 7.0),
              "scales", rotation=(-7, s * 10, s * -16))
        box_c("head", f"cheek_{s}", (s * 4.5, 60.6, -50.5), (1.8, 4.6, 7.2),
              "scales", rotation=(3, s * -7, s * 12))
        # 深色眼窝衬托 + 大号凸出发光眼球(v4 的 3 倍体积) + 竖瞳 + 高光点
        box_c("head", f"eye_{s}", (s * 4.6, 63.8, -55.4), (2.0, 2.4, 3.1),
              "eye_detail", rotation=(0, s * 16, 0))
        horn_pts = curve_pts((s * 3.9, 67.2, -46.5), (s * 6.4, 72.5, -37),
                             (s * 7.2, 75.5, -25), 5)
        tapered("head", f"horn_main_{s}", horn_pts,
                [(1.7, 1.7), (1.35, 1.35), (1.0, 1.0), (.62, .62), (.22, .22)],
                {"top": "bone", "side": "bone", "belly": "bone"}, sides=6)
        horn2 = curve_pts((s * 4.9, 64.3, -45.5), (s * 7.4, 66.6, -38.5),
                          (s * 8.6, 67.8, -30), 4)
        tapered("head", f"horn_sub_{s}", horn2,
                [(.95, .95), (.7, .7), (.45, .45), (.16, .16)],
                {"top": "bone", "side": "bone", "belly": "bone"}, sides=6)
    for i, (z, y, h) in enumerate(((-53, 66.9, 2.6), (-58, 65.2, 2.0),
                                   (-62.5, 63.8, 1.5))):
        spike("head", f"nose_spike_{i}", (0, y, z), (0, y + h, z + h * .5), 1.3, "bone")
    spike("head", "nose_horn", (0, 62.4, -65.5), (0, 65.4, -68.5), 1.4, "bone")
    for s in (-1, 1):
        for i in range(6):
            z = -65.5 + i * 2.9
            ln = 2.4 - i * .22
            spike("head", f"tooth_up_{s}_{i}", (s * (2.1 - i * .1), 58.6, z),
                  (s * (2.3 - i * .1), 58.6 - ln, z + .5), .95, "teeth")
        spike("head", f"fang_up_{s}", (s * 2.5, 58.8, -62.5),
              (s * 2.8, 54.2, -61.6), 1.35, "teeth")
        box_c("head", f"nostril_{s}", (s * 1.45, 61.8, -66.6), (.7, .7, .7), "dark")
    jaw_pts = [(0, 57.6, -47), (0, 56.9, -54), (0, 56.6, -60), (0, 56.8, -65.5)]
    tapered("jaw", "jaw", jaw_pts, [(3.9, 2.6), (3.3, 2.4), (2.6, 2.0), (1.7, 1.6)],
            {"top": "mouth", "side": "scales", "belly": "belly"}, sides=6)
    for s in (-1, 1):
        for i in range(5):
            z = -64.5 + i * 3.1
            ln = 2.3 - i * .28
            spike("jaw", f"tooth_low_{s}_{i}", (s * (1.8 - i * .09), 58.4, z),
                  (s * (1.9 - i * .09), 58.4 + ln, z - .3), .82, "teeth")
        spike("jaw", f"fang_low_{s}", (s * 2.1, 58.2, -58),
              (s * 2.4, 61.4, -58.8), 1.1, "teeth")
    spike("jaw", "chin_spike", (0, 55.2, -63), (0, 51.8, -60.5), 1.4, "bone")
    box_c("jaw", "tongue", (0, 57.9, -59), (2.8, .7, 10), "tongue",
          rotation=(4, 0, 0))
    box_c("jaw", "tongue_tip", (0, 57.6, -65.6), (1.9, .55, 3.2), "tongue",
          rotation=(10, 0, 0))

    # ================= 翅膀重做: 蝙蝠翼解剖 =================
    # 肩(8,45,-8) -> 肘(42,58,-30) 向后弯 -> 腕(78,66,-18) 向前折, 腕钩爪
    # 三根翼指从腕扇形展开: 指1到翼尖(124,60,8), 指2(112,46,38), 指3(90,36,56)
    # 翼膜后缘: 指尖间平滑内凹弧 -> 收回尾根(9,34,30)。翼展 248u=15.5格。
    for s, side in ((-1, "left"), (1, "right")):
        shoulder = (s * 8, 45, -8)
        elbow = (s * 42, 62, -30)
        wrist = (s * 78, 72, -18)
        finger_ends = [(s * 124, 64, 8), (s * 112, 50, 38), (s * 90, 40, 56)]
        # 上臂: 粗而有肌肉弧线; 前臂渐细
        tapered(f"wing_{side}_arm", f"wing_arm_{side}",
                curve_pts(shoulder, (s * 24, 58, -24), elbow, 4),
                [(5.0, 5.2), (4.2, 4.4), (3.5, 3.6), (2.9, 3.0)],
                DARK_REG, sides=6)
        tapered(f"wing_{side}_forearm", f"wing_fore_{side}",
                curve_pts(elbow, (s * 62, 70, -27), wrist, 4),
                [(2.9, 3.0), (2.4, 2.5), (2.0, 2.1), (1.7, 1.8)],
                DARK_REG, sides=6)
        box_c(f"wing_{side}_arm", f"wing_shoulder_{side}", (s * 10, 47, -10),
              (7.5, 8.5, 11), "scales", rotation=(6, s * -10, s * 20))
        # 肘刺向后、腕钩爪向前下弯(蝙蝠翼标志)
        spike(f"wing_{side}_arm", f"elbow_spike_{side}", elbow,
              (s * 47, 67, -37), 1.9, "bone")
        spike(f"wing_{side}_forearm", f"wrist_claw_{side}", wrist,
              (s * 83, 65.5, -24), 1.7, "claw")
        spike(f"wing_{side}_forearm", f"wrist_claw2_{side}",
              (s * 79, 70.5, -19), (s * 84.5, 64.5, -20.5), 1.25, "claw")
        # 三根翼指: 全部从腕出发, 细长渐细, 带自然弯曲
        for fi in range(3):
            end = finger_ends[fi]
            mid = lerp3(wrist, end, .48)
            mid = (mid[0], mid[1] + 3.4 - fi * .8, mid[2] - 1.5)
            tapered(f"wing_{side}_finger{fi + 1}", f"wing_finger_{side}_{fi}",
                    curve_pts(wrist, mid, end, 4),
                    [(1.85 - fi * .2, 1.75 - fi * .2),
                     (1.45 - fi * .18, 1.35 - fi * .18),
                     (1.05 - fi * .12, .95 - fi * .12), (.55, .5)],
                    DARK_REG, sides=5)
            spike(f"wing_{side}_finger{fi + 1}", f"finger_tip_{side}_{fi}",
                  end, (end[0] + s * 1.8, end[1] - .9, end[2] + 1.5), .8, "claw")
        # 翼膜: 连续大面片网格。前缘=肩-肘-腕-指1尖; 后缘锚点经指尖收回尾根。
        lead = (curve_pts(shoulder, (s * 24, 58, -24), elbow, 6)[:-1] +
                curve_pts(elbow, (s * 62, 70, -27), wrist, 6)[:-1] +
                curve_pts(wrist, (s * 104, 71, -6), finger_ends[0], 7))
        trail_anchors = [(s * 9, 34, 30), (s * 34, 30, 50), finger_ends[2],
                         (s * 104, 44, 50), finger_ends[1],
                         (s * 122, 56, 26), finger_ends[0]]
        NU, NV = len(lead), 5
        def trail_at(u):
            seg = u * (len(trail_anchors) - 1)
            i = min(int(seg), len(trail_anchors) - 2)
            f = seg - i
            p = lerp3(trail_anchors[i], trail_anchors[i + 1], f)
            # 指间平滑内凹(圆润扇贝边): 向前缘方向收
            sag = math.sin(f * math.pi) ** 1.4 * 3.4
            return (p[0] - s * sag * .30, p[1] + sag * .62, p[2] - sag * .95)
        for iu in range(NU - 1):
            u0, u1 = iu / (NU - 1), (iu + 1) / (NU - 1)
            for iv in range(NV):
                v0, v1 = iv / NV, (iv + 1) / NV
                corners = []
                for (u, v) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                    lp = lead[round(u * (NU - 1))]
                    tp = trail_at(u)
                    p = lerp3(lp, tp, v)
                    # 膜面垂坠: 中部下沉 + 轻微波浪(指间起伏)
                    droop = math.sin(v * math.pi) * 2.3
                    wave = math.sin(u * 19.0 + v * 2.2) * .32 * math.sin(v * math.pi)
                    p = (p[0], p[1] - droop + wave, p[2])
                    corners.append(p)
                mid = tuple(sum(c[k] for c in corners) / 4 for k in range(3))
                xa = _norm(tuple(corners[1][k] - corners[0][k] for k in range(3)))
                za = _norm(tuple(corners[3][k] - corners[0][k] for k in range(3)))
                ya = _norm(_cross(za, xa))
                za = _cross(xa, ya)
                wdt = math.dist(corners[0], corners[1]) * 1.22
                dep = math.dist(corners[0], corners[3]) * 1.22
                bn = (f"wing_{side}_arm" if u0 < .30 else
                      f"wing_{side}_forearm" if u0 < .58 else
                      f"wing_{side}_finger{1 + min(2, int((u0 - .58) * 7))}")
                # 膜色统一: 前部 wing, 后缘渐入 wing2(边缘略透光的暗红)
                box_c(bn, f"membrane_{side}_{iu}_{iv}", mid, (wdt, .5, dep),
                      "wing",
                      rotation=_euler_from_basis(xa, ya, za))

    # ================= 四肢: 修长有肌肉线条 =================
    for s, side in ((-1, "left"), (1, "right")):
        # 前肢: 肩(30) -> 肘(16) -> 腕(6), 长而有力
        tapered(f"leg_front_{side}_upper", f"fore_upper_{side}",
                [(s * 8.5, 29, -14), (s * 9.5, 22, -12), (s * 9.5, 16, -11)],
                [(5.2, 5.6), (4.3, 4.6), (3.6, 3.8)], DARK_REG, sides=8)
        tapered(f"leg_front_{side}_lower", f"fore_lower_{side}",
                [(s * 9.5, 17.5, -11), (s * 9.2, 10, -13), (s * 9.2, 4.2, -14.5)],
                [(3.5, 3.7), (2.9, 3.0), (3.1, 2.7)], DARK_REG, sides=8)
        box_c(f"leg_front_{side}_lower", f"fore_foot_{side}",
              (s * 9.2, 1.7, -16.5), (8.2, 3.4, 11.5), "dark", rotation=(3, 0, 0))
        for ti in range(4):
            tx = s * 9.2 + (ti - 1.5) * 2.4
            spike(f"leg_front_{side}_lower", f"fore_claw_{side}_{ti}",
                  (tx, 2.1, -21.5), (tx + (ti - 1.5) * .7, .6, -27), 1.6, "claw")
        # 后肢: 大腿肌肉 -> 膝前探 -> 小腿后折 -> 长脚掌
        tapered(f"leg_back_{side}_upper", f"hind_upper_{side}",
                [(s * 8.5, 29, 17), (s * 10, 23, 13.5), (s * 10, 17, 11)],
                [(6.0, 6.4), (5.0, 5.3), (3.9, 4.1)], DARK_REG, sides=8)
        tapered(f"leg_back_{side}_lower", f"hind_lower_{side}",
                [(s * 10, 18.5, 11.5), (s * 10.4, 10, 17), (s * 10.4, 4.2, 16)],
                [(3.8, 4.0), (3.0, 3.1), (3.2, 2.8)], DARK_REG, sides=8)
        box_c(f"leg_back_{side}_lower", f"hind_foot_{side}",
              (s * 10.4, 1.7, 12.5), (8.2, 3.4, 12.5), "dark", rotation=(3, 0, 0))
        for ti in range(4):
            tx = s * 10.4 + (ti - 1.5) * 2.4
            spike(f"leg_back_{side}_lower", f"hind_claw_{side}_{ti}",
                  (tx, 2.1, 7), (tx + (ti - 1.5) * .7, .6, 1.2), 1.6, "claw")
        spike(f"leg_back_{side}_lower", f"hind_spur_{side}",
              (s * 10.4, 4.2, 19.5), (s * 10.8, 2.0, 24.5), 1.4, "claw")

    # ================= 尾巴: 细长鞭状 =================
    tail_curve = curve_pts((0, 33, 25), (0, 27, 64), (0, 18, 106), 14)
    tail_r = [5.6, 5.3, 5.0, 4.6, 4.2, 3.9, 3.5, 3.2, 2.9, 2.6, 2.3, 2.0, 1.7, 1.4]
    seg_bone = [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6]
    for i in range(13):
        tapered(f"tail_{seg_bone[i]}", f"tail_seg_{i}",
                [tail_curve[i], tail_curve[i + 1]],
                [(tail_r[i], tail_r[i] * .94), (tail_r[i + 1], tail_r[i + 1] * .94)],
                BODY_REG, sides=8)
        p = tail_curve[i]
        h = 6.4 - i * .38
        spike(f"tail_{seg_bone[i]}", f"tail_spike_{i}",
              (0, p[1] + tail_r[i] * .88, p[2]),
              (0, p[1] + tail_r[i] * .88 + h, p[2] + h * .62),
              2.0 - i * .09, "scales")
    tip = tail_curve[-1]
    spike("tail_6", "tail_blade", tip, (0, tip[1] + 2.8, tip[2] + 12), 3.0, "bone")
    add_v6_details()



# ---------------------------------------------------------------- v6 结构化细节
def _interp_profile(profile, z):
    if z <= profile[0][0]: return profile[0][1:]
    for a,b in zip(profile, profile[1:]):
        if a[0] <= z <= b[0]:
            t=(z-a[0])/(b[0]-a[0]); return tuple(lerp(a[i],b[i],t) for i in range(1,len(a)))
    return profile[-1][1:]

def _scale_rows(bone_name, prefix, centers_radii, angles, tile_w=3.0, tile_len=3.1):
    """整齐屋瓦式鳞甲行: centers_radii=[(center,rx,ry)], angles 为截面角(度,90=顶部)。"""
    n=0
    for ri,(c,rx,ry) in enumerate(centers_radii):
        for ci,deg in enumerate(angles):
            th=math.radians(deg)
            px=c[0]+(rx+.05)*math.cos(th); py=c[1]+(ry+.05)*math.sin(th)
            reg=("scales2" if (ri+ci)%4==0 else "scales")
            box_c(bone_name,f"{prefix}_{ri}_{ci}",(px,py,c[2]),
                  (tile_w,.38,tile_len),reg,rotation=(0,0,deg-90)); n+=1
    return n

def add_v6_details():
    # ---- 眼睛多层结构: 眼窝/虹膜面/竖瞳/高光/眼睑/眉鳞 ----
    for s,side in ((-1,"left"),(1,"right")):
        box_c("head",f"eye_socket_{side}",(s*4.25,63.8,-55.4),(1.5,3.9,4.7),"socket",rotation=(0,s*16,0))
        box_c("head",f"eye_iris_{side}",(s*5.62,63.8,-55.4),(.62,2.55,3.25),"eye_detail",rotation=(0,s*16,0))
        box_c("head",f"eye_pupil_{side}",(s*6.02,63.8,-55.4),(.38,2.05,.68),"pupil",rotation=(0,s*16,0))
        box_c("head",f"eye_highlight_{side}",(s*6.12,64.75,-56.35),(.34,.58,.58),"highlight",rotation=(0,s*16,0))
        box_c("head",f"eye_highlight2_{side}",(s*6.10,62.95,-54.55),(.30,.34,.34),"highlight",rotation=(0,s*16,0))
        for k in range(10):  # 几何虹膜亮环+放射辐条(预览与游戏内都可见)
            a=2*math.pi*k/10
            box_c("head",f"eye_ring_{side}_{k}",(s*5.98,63.8+math.sin(a)*1.18,-55.4+math.cos(a)*1.48),
                  (.34,.42,.42),"glow",rotation=(math.degrees(a),s*16,0))
            box_c("head",f"eye_spoke_{side}_{k}",(s*5.96,63.8+math.sin(a)*.72,-55.4+math.cos(a)*.9),
                  (.3,.3,.3),"ember",rotation=(math.degrees(a),s*16,0))
        # 上下眼睑甲片(独立骨骼, 可眨眼/闭眼)
        box_c(f"eyelid_{side}",f"eyelid_upper_{side}",(s*5.05,65.35,-55.4),(1.7,.8,4.0),"lid",rotation=(0,s*14,s*-13))
        box_c(f"eyelid_{side}",f"eyelid_lower_{side}",(s*5.0,62.15,-55.4),(1.55,.65,3.7),"scales",rotation=(0,s*14,s*11))
        for i in range(5):  # 眉骨鳞片排
            box_c("head",f"brow_scale_{side}_{i}",(s*(4.15-i*.12),66.75-i*.14,-58.6+i*1.75),
                  (2.2,.55,1.9),"scales2" if i%2 else "scales",rotation=(-6,s*12,s*-18))
        # 颊部层叠鳞甲 4行x3列
        for r in range(4):
            for cidx in range(3):
                box_c("head",f"cheek_scale_{side}_{r}_{cidx}",
                      (s*(4.85-r*.22),59.6+r*1.55,-53.5+cidx*2.7),(0.6,1.45,2.7),
                      "scales2" if (r+cidx)%3==0 else "scales",rotation=(4,s*-8,s*10))
        # 角环纹: 沿主角曲线套整齐小环块
        horn_pts=curve_pts((s*3.9,67.2,-46.5),(s*6.4,72.5,-37),(s*7.2,75.5,-25),8)
        for i,pt in enumerate(horn_pts[1:-1],1):
            rr=lerp(1.85,.55,i/7)
            for k in range(4):
                a=2*math.pi*k/4+0.4
                box_c("head",f"horn_ring_{side}_{i}_{k}",
                      (pt[0]+math.cos(a)*rr,pt[1]+math.sin(a)*rr*.82,pt[2]),
                      (.5,.5,.9),"bone_dark" if i%2 else "bone",rotation=(18,0,math.degrees(a)))
        # 下颌鳞片 + 额外小齿(大小渐变)
        for i in range(6):
            box_c("jaw",f"jaw_scale_{side}_{i}",(s*(3.55-i*.28),56.5,-49-i*2.7),
                  (.55,1.5,2.6),"scales2" if i%2 else "scales",rotation=(0,s*-6,s*8))
            z=-64+i*2.9
            spike("head",f"tooth_small_up_{side}_{i}",(s*1.55,58.5,z),(s*1.65,56.9-i*.08,z+.35),.55,"teeth")
            spike("jaw",f"tooth_small_low_{side}_{i}",(s*1.35,58.3,z+.8),(s*1.45,59.7-i*.06,z+.5),.48,"teeth")
    # 鼻梁鳞片排(中线+两侧)
    for i,z in enumerate(range(-66,-47,3)):
        y=63.2+(z+66)*.16
        for j,xx in enumerate((-1.5,0,1.5)):
            box_c("head",f"nose_scale_{i}_{j}",(xx*(1-i*.07),y-abs(xx)*.28,z),
                  (1.55,.5,2.9),"scales2" if (i+j)%3==0 else "scales",rotation=(-8,0,xx*7))
    # 分叉舌尖
    for s in (-1,1):
        slab("jaw",f"tongue_fork_{s}",(s*.65,57.55,-66.8),(s*1.25,57.25,-70.2),1.0,.35,.42,"tongue")

    # ---- 躯干/脖颈/尾巴屋瓦鳞甲 + 腹甲分节 ----
    torso=[(-25,35,6.8,7.6),(-20,34.5,10.2,10.4),(-13,34,10.6,10.6),(-5,33.5,9.2,9.6),
           (3,33.5,7.6,8.6),(10,33.5,7.2,8.2),(17,33.5,8.6,9.2),(23,33.5,7.4,8.2),(27,33,5.2,6.4)]
    rows=[]
    for z in [x*.5 for x in range(-44,51,6)]:
        y,rx,ry=_interp_profile(torso,z); rows.append(((0,y,z),rx,ry))
    _scale_rows("body","torso_scale",rows,[18,38,58,78,90,102,122,142,162],3.15,3.25)
    for i,(c,rx,ry) in enumerate(rows):  # 腹甲分节+前缘高光边
        box_c("body",f"belly_plate_{i}",(0,c[1]-ry+.25,c[2]),(rx*1.28,.72,2.85),"belly",rotation=(3,0,0))
        box_c("body",f"belly_edge_{i}",(0,c[1]-ry-.05,c[2]-1.45),(rx*1.18,.55,.62),"belly_edge",rotation=(3,0,0))
    # 胸口肌肉线条 V 形面片 + 肩胛/髋大甲片
    for s in (-1,1):
        for i in range(4):
            slab("body",f"chest_muscle_{s}_{i}",(s*(2+i*1.7),39-i*2.2,-24.5),(s*(6.8-i*.5),31.5,-18+i*1.5),2.6,2.0,.65,"scales2")
            box_c("body",f"shoulder_plate_{s}_{i}",(s*(9.6-i*.7),40.5-i*2.4,-17+i*2.2),(1.0,4.6-i*.35,5.2),"scales2" if i%2 else "scales",rotation=(8,s*-12,s*18))
            box_c("body",f"hip_plate_{s}_{i}",(s*(8.7-i*.6),39.5-i*2.3,15+i*2.0),(1.0,4.4-i*.3,5.0),"scales" if i%2 else "scales2",rotation=(-6,s*-10,s*16))
    neck_curve=curve_pts((0,36.5,-20),(0,44,-41),(0,60.5,-45.5),16)
    neck_rows=[]
    for i,c in enumerate(neck_curve):
        r=lerp(7.7,4.45,i/15); neck_rows.append((c,r,r*.96))
        box_c("neck" if i<8 else "neck_upper",f"neck_belly_{i}",(0,c[1]-r*.94,c[2]+.8),(r*1.12,.62,2.5),"belly",rotation=(18,0,0))
    _scale_rows("neck","neck_scale_low",neck_rows[:8],[25,50,75,90,105,130,155],2.7,2.9)
    _scale_rows("neck_upper","neck_scale_up",neck_rows[8:],[25,50,75,90,105,130,155],2.45,2.7)
    tail_curve=curve_pts((0,33,25),(0,27,64),(0,18,106),25)
    tail_rows=[]
    for i,c in enumerate(tail_curve):
        r=lerp(5.65,1.35,i/24); tail_rows.append((c,r,r*.94))
        if i%2==0:
            box_c(f"tail_{min(6,1+i//4)}",f"tail_belly_{i}",(0,c[1]-r*.92,c[2]),(r*1.05,.55,2.7),"belly")
        if 1<i<23:  # 尾侧小棘整齐成对
            for s in (-1,1):
                box_c(f"tail_{min(6,1+i//4)}",f"tail_side_spike_{i}_{s}",(s*(r+.75),c[1]+r*.42,c[2]),
                      (1.7,.62,1.15),"spine",rotation=(12,0,s*-38))
    _scale_rows("tail_3","tail_scale_a",tail_rows[:9],[30,60,90,120,150],2.45,2.8)
    _scale_rows("tail_5","tail_scale_b",tail_rows[9:17],[30,60,90,120,150],2.15,2.6)
    _scale_rows("tail_6","tail_scale_c",tail_rows[17:],[35,70,90,110,145],1.85,2.4)
    tip=tail_curve[-1]
    for i in range(7):  # 尾尖骨刃扇
        a=math.radians(-42+i*14)
        slab("tail_6",f"tail_blade_fan_{i}",tip,(tip[0]+math.sin(a)*7.5,tip[1]+2.2+math.cos(a)*3.2,tip[2]+10.5),2.3,.5,.55,"bone")

    # ---- 翅膀: 指关节/膜血管几何线/后缘加厚/腕爪分节 ----
    for s,side in ((-1,"left"),(1,"right")):
        wrist=(s*78,72,-18); ends=[(s*124,64,8),(s*112,50,38),(s*90,40,56)]
        trail=[(s*9,34,30),(s*34,30,50),ends[2],(s*104,44,50),ends[1],(s*122,56,26),ends[0]]
        for fi,end in enumerate(ends):
            mid=lerp3(wrist,end,.48); mid=(mid[0],mid[1]+3.4-fi*.8,mid[2]-1.5)
            pts=curve_pts(wrist,mid,end,9)
            for i,pt in enumerate(pts[1:-1],1):
                box_c(f"wing_{side}_finger{fi+1}",f"finger_joint_{side}_{fi}_{i}",pt,
                      (2.15-i*.16,2.0-i*.15,2.15-i*.16),"bone_dark" if i%2 else "scales2",rotation=(0,s*18,0))
            # 膜面放射血管: 指骨中段向后缘的细线(几何, 低对比色)
            for j,t in enumerate((.35,.58,.82)):
                a=bezier3(wrist,mid,end,t)
                b=lerp3(a,(a[0]-s*5,a[1]-8-fi*1.5,a[2]+11+fi*2.2),.78)
                slab(f"wing_{side}_finger{fi+1}",f"wing_vein_{side}_{fi}_{j}",a,b,.55,.4,.4,"wing_vein")
        for i in range(len(trail)-1):  # 后缘加厚边分段
            for j in range(4):
                a=lerp3(trail[i],trail[i+1],j/4); b=lerp3(trail[i],trail[i+1],(j+1)/4)
                slab(f"wing_{side}_forearm",f"wing_edge_{side}_{i}_{j}",a,b,1.15,1.0,.72,"wing2")
        for i in range(4):  # 腕爪环纹分节
            box_c(f"wing_{side}_forearm",f"wrist_claw_ring_{side}_{i}",
                  (s*(80+i*1.15),68.8-i*1.05,-21.5-i*.7),(1.55-i*.22,1.45-i*.2,1.55-i*.22),
                  "bone_dark" if i%2 else "bone",rotation=(24,0,s*-18))

    # ---- 四肢: 肌肉面片/关节甲/脚趾分节/肘膝棘 ----
    leg_specs=[("leg_front",-14,-11,-16.5,-21.5),("leg_back",17,11,12.5,7)]
    for s,side in ((-1,"left"),(1,"right")):
        for leg,z0,z1,foot_z,claw_z in leg_specs:
            bx=s*(9.2 if leg=="leg_front" else 10.4)
            for i in range(6):
                y=27-i*3.7; z=lerp(z0,z1,i/5)
                box_c(f"{leg}_{side}_upper" if i<3 else f"{leg}_{side}_lower",
                      f"{leg}_muscle_{side}_{i}",(bx+s*(3.7-i*.28),y,z),(.72,3.6,4.4),
                      "scales2" if i%2 else "scales",rotation=(6,0,s*10))
            box_c(f"{leg}_{side}_lower",f"{leg}_joint_armor_{side}",(bx,16.5,z1),(6.8,3.2,6.8),"scales2",rotation=(8,0,0))
            spike(f"{leg}_{side}_lower",f"{leg}_joint_spike_{side}",(bx+s*3.2,17,z1+2),(bx+s*6.4,20.5,z1+6),1.25,"spine")
            for ti in range(4):
                tx=bx+(ti-1.5)*2.4; dirz=-1 if leg=="leg_front" else -1
                for seg in range(3):
                    box_c(f"{leg}_{side}_lower",f"{leg}_toe_{side}_{ti}_{seg}",
                          (tx+(ti-1.5)*seg*.28,2.15-seg*.48,claw_z+dirz*(seg*1.85)),
                          (1.75-seg*.32,1.45-seg*.28,2.15-seg*.3),"dark" if seg<2 else "claw",
                          rotation=(seg*13,0,(ti-1.5)*4))


# ---------------------------------------------------------------- 动画
# 旋转单位: 度。头朝 -Z: rotation.x 正=昂头, 负=低头。
# 左翼上抬 rotation.z 为负, 右翼为正。全部关键帧 catmullrom 插值。
# 做法: 用连续函数在细网格上采样 -> 关键帧加密 + 天然平滑;
#       预备/过冲用 pulse() 的缓入缓出包络; 次级运动用相位延迟。
def clamp01(v):
    return max(0.0, min(1.0, v))

def smooth(v):
    v = clamp01(v)
    return v * v * (3 - 2 * v)

def pulse(t, start, peak, end):
    """0->1->0 的平滑包络（预备-爆发-回收）。"""
    if t <= start or t >= end:
        return 0.0
    if t < peak:
        return smooth((t - start) / (peak - start))
    return 1 - smooth((t - peak) / (end - peak))

def hold(t, start, end, fade=0.25):
    """平台包络：fade 内升到 1，保持，再落回 0。"""
    return smooth((t - start) / fade) * (1 - smooth((t - end) / fade))

def track(tracks, bone_name, channel, length, fn, step=0.1, loop=False):
    pts, t = [], 0.0
    while t < length - 1e-6:
        pts.append((round(t, 3), tuple(round(v, 3) for v in fn(t))))
        t += step
    pts.append((length, tuple(round(v, 3) for v in (fn(0.0) if loop else fn(length)))))
    tracks.setdefault(bone_name, {})[channel] = pts

S, PI = math.sin, math.pi
TAIL = [f"tail_{i}" for i in range(1, 7)]
WINGS = [("left", -1), ("right", 1)]

def build_animations():
    A = {}

    # ---- idle 4s: 呼吸起伏 + 头颈巡视 + 翼/尾/鳍次级摆动 ----
    tr, L = {}, 4.0
    w = 2 * PI / L
    track(tr, "body", "position", L, lambda t: (0, 0.65 * S(w * t), 0), .125, True)
    track(tr, "body", "rotation", L, lambda t: (1.4 * S(w * t), 1.6 * S(w * t * .5), .8 * S(w * t)), .125, True)
    track(tr, "neck", "rotation", L, lambda t: (3 * S(w * t + .7), 4.5 * S(w * t * .5 + .4), 0), .125, True)
    track(tr, "neck_upper", "rotation", L, lambda t: (2.6 * S(w * t + 1.2), 5 * S(w * t * .5 + .9), 0), .125, True)
    track(tr, "head", "rotation", L, lambda t: (2.2 * S(w * t + 1.7), 6 * S(w * t * .5 + 1.4), 1.5 * S(w * t + 1)), .125, True)
    track(tr, "jaw", "rotation", L, lambda t: (-3 - 3.5 * max(0, S(w * t + 2.2)) ** 3, 0, 0), .125, True)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, s * 14, s * (4 + 3.6 * S(w * t + .3))), .125, True)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, -s * 26, -s * (34 + 5.5 * S(w * t + .9))), .125, True)
        for fi in (1, 2, 3):
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, fi=fi: (0, -s * (16 + fi * 7 + 3 * S(w * t + .9 + fi * .45)),
                                         -s * (10 + fi * 4 + 3.5 * S(w * t + .9 + fi * .45))), .125, True)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * (4 + 5 * S(w * t + 1.5)), s * 3 * S(w * t + 1.1)), .125, True)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (1.6 * S(w * t - i * .55), (4.5 + i * 1.7) * S(w * t - i * .62), 0), .125, True)
    A["idle"] = (L, True, tr)

    # ---- walk 1.6s: 对角步态 + 身体双频起伏/侧倾 + 头颈反相稳定 ----
    tr, L = {}, 1.6
    w = 2 * PI / L
    track(tr, "body", "position", L, lambda t: (0, .95 * abs(S(w * t)), 0), .08, True)
    track(tr, "body", "rotation", L, lambda t: (2.4 * S(2 * w * t), 3.4 * S(w * t), 4.2 * S(w * t)), .08, True)
    track(tr, "neck", "rotation", L, lambda t: (4 * S(2 * w * t + 1.0), -3 * S(w * t), 0), .08, True)
    track(tr, "neck_upper", "rotation", L, lambda t: (3.4 * S(2 * w * t + 1.5), -3.4 * S(w * t + .4), 0), .08, True)
    track(tr, "head", "rotation", L, lambda t: (-4.5 * S(2 * w * t + 1.5), 3 * S(w * t + .8), 0), .08, True)
    track(tr, "jaw", "rotation", L, lambda t: (-4 - 2.5 * abs(S(w * t + .6)), 0, 0), .08, True)
    for leg, phase in (("leg_front_left", 0), ("leg_back_right", .25),
                       ("leg_front_right", PI), ("leg_back_left", PI + .25)):
        track(tr, leg + "_upper", "rotation", L,
              lambda t, p=phase: (19 * S(w * t + p), 0, 0), .08, True)
        track(tr, leg + "_lower", "rotation", L,
              lambda t, p=phase: (-16 * max(0, S(w * t + p + 2.1)) ** 1.4
                                  + 5 * max(0, S(w * t + p - .6)), 0, 0), .08, True)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, s * 16, s * (2 + 4.5 * S(2 * w * t + .5))), .08, True)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, -s * 28, -s * (36 + 6 * S(2 * w * t + 1.1))), .08, True)
        for fi in (1, 2, 3):
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, fi=fi: (0, -s * (18 + fi * 7 + 3 * S(2 * w * t + 1.1 + fi * .5)),
                                         -s * (12 + fi * 4 + 4 * S(2 * w * t + 1.1 + fi * .5))), .08, True)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (2.2 * S(2 * w * t - i * .6), (6 + i * 2) * S(w * t - i * .7), 0), .08, True)
    A["walk"] = (L, True, tr)

    # ---- fly 1.8s: 翼下压-身体上抬耦合 + 指骨延迟 + 腿收起 + 尾波 ----
    tr, L = {}, 1.8
    w = 2 * PI / L
    track(tr, "body", "position", L, lambda t: (0, 2.3 * S(w * t - 1.05), 0), .09, True)
    track(tr, "body", "rotation", L, lambda t: (-8 + 3.6 * S(w * t - .5), 0, 1.6 * S(w * t * .5)), .09, True)
    track(tr, "neck", "rotation", L, lambda t: (-10 + 3 * S(w * t + .4), 0, 0), .09, True)
    track(tr, "neck_upper", "rotation", L, lambda t: (-6 + 2.6 * S(w * t + .9), 0, 0), .09, True)
    track(tr, "head", "rotation", L, lambda t: (9 + 2.4 * S(w * t + 1.3), 2.5 * S(w * t * .5), 0), .09, True)
    track(tr, "jaw", "rotation", L, lambda t: (-7 - 2 * max(0, S(w * t)), 0, 0), .09, True)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (4 * S(w * t - .6), 0, s * 40 * S(w * t)), .09, True)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (3 * S(w * t - 1.2), 0, -s * 24 * S(w * t - 1.15)), .09, True)
        for fi in (1, 2, 3):
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, fi=fi: (5 * S(w * t - 1.3 - fi * .42),
                                         s * (6 + fi * 3) * (0.6 + 0.4 * S(w * t - .8)),
                                         -s * (10 + fi * 4) * S(w * t - 1.15 - fi * .42)), .09, True)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * (10 + 4 * S(w * t + .8)), 0), .09, True)
    for leg, ang in (("leg_front_left", 30), ("leg_front_right", 30),
                     ("leg_back_left", 40), ("leg_back_right", 40)):
        track(tr, leg + "_upper", "rotation", L,
              lambda t, a=ang: (a + 3 * S(w * t - .8), 0, 0), .09, True)
        track(tr, leg + "_lower", "rotation", L,
              lambda t: (-34 + 4 * S(w * t - 1.3), 0, 0), .09, True)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: ((4.5 + i) * S(w * t - .9 - i * .55),
                              (3 + i * 1.2) * S(w * t - i * .65), 0), .09, True)
    A["fly"] = (L, True, tr)

    # ---- roar 2.4s: 蓄势下沉 -> 猛昂头张翼(过冲) -> 震颤保持 -> 回落 ----
    tr, L = {}, 2.4
    env = lambda t: hold(t, .45, 1.75, .38)
    track(tr, "body", "position", L,
          lambda t: (0, -1.3 * pulse(t, 0, .38, .8) + 2.1 * env(t), 1.2 * pulse(t, 0, .38, .8)), .08)
    track(tr, "body", "rotation", L, lambda t: (10 * env(t) - 3 * pulse(t, 0, .38, .8), 0, 0), .08)
    track(tr, "neck", "rotation", L, lambda t: (24 * env(t) + 1.6 * S(t * 26) * env(t), 0, 0), .05)
    track(tr, "neck_upper", "rotation", L, lambda t: (18 * env(t) + 1.8 * S(t * 26 + 1) * env(t), 3 * S(t * 7) * env(t), 0), .05)
    track(tr, "head", "rotation", L,
          lambda t: (30 * env(t) + 4 * pulse(t, .45, .72, 1.15) + 2.2 * S(t * 26 + 2) * env(t),
                     9 * S(t * 5.2) * env(t), 3 * S(t * 6.3) * env(t)), .05)
    track(tr, "jaw", "rotation", L, lambda t: (-44 * hold(t, .42, 1.8, .3), 0, 0), .05)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (50 * env(t) + 7 * pulse(t, .45, .75, 1.2))), .08)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * 22 * hold(t, .55, 1.8, .4)), .08)
        for fi in (1, 2, 3):
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, fi=fi: (0, 0, -s * (10 + fi * 4) * hold(t, .6 + fi * .08, 1.85, .4)), .08)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * 26 * env(t), s * 8 * env(t)), .08)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (3 * env(t), (9 + i * 3) * S(t * 4.4 - i * .8) * env(t), 0), .08)
    A["roar"] = (L, False, tr)

    # ---- breath_fire 3.2s: 吸气昂头 -> 低头喷吐(微颤+横扫) -> 收势 ----
    tr, L = {}, 3.2
    spray = lambda t: hold(t, .95, 2.55, .28)
    track(tr, "body", "rotation", L,
          lambda t: (6 * pulse(t, 0, .7, 1.1) - 7 * spray(t), 4 * S(t * 1.9) * spray(t), 0), .08)
    track(tr, "body", "position", L,
          lambda t: (0, 1.4 * pulse(t, 0, .7, 1.1) - .8 * spray(t), 2 * pulse(t, 0, .7, 1.1)), .08)
    track(tr, "neck", "rotation", L,
          lambda t: (20 * pulse(t, 0, .72, 1.15) - 19 * spray(t) + .9 * S(t * 34) * spray(t),
                     7 * S(t * 2.1) * spray(t), 0), .05)
    track(tr, "neck_upper", "rotation", L,
          lambda t: (16 * pulse(t, .05, .78, 1.2) - 15 * spray(t) + 1.1 * S(t * 34 + 1.2) * spray(t),
                     8 * S(t * 2.1 + .5) * spray(t), 0), .05)
    track(tr, "head", "rotation", L,
          lambda t: (22 * pulse(t, .1, .82, 1.25) - 17 * spray(t) + 1.4 * S(t * 38) * spray(t),
                     11 * S(t * 2.1 + 1.0) * spray(t), 2 * S(t * 17) * spray(t)), .05)
    track(tr, "jaw", "rotation", L,
          lambda t: (-10 * pulse(t, 0, .7, 1.0) - 38 * spray(t) + 2.5 * S(t * 30) * spray(t), 0, 0), .05)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (16 * pulse(t, 0, .7, 1.2) + 30 * spray(t)
                                         + 3 * S(t * 9) * spray(t))), .08)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * 16 * hold(t, .8, 2.6, .4)), .08)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * 18 * spray(t), 0), .08)
    for leg in ("leg_front_left", "leg_front_right"):
        track(tr, leg + "_upper", "rotation", L,
              lambda t: (-11 * spray(t), 0, 0), .1)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (2.5 * spray(t), (7 + i * 2.4) * S(t * 3.6 - i * .75) * spray(t), 0), .08)
    A["breath_fire"] = (L, False, tr)

    # ---- fireball 1.8s: 蓄力后仰(下颌聚能) -> 猛甩头喷出 -> 过冲回正 ----
    tr, L = {}, 1.8
    charge = lambda t: pulse(t, 0, .85, 1.02)
    snap = lambda t: pulse(t, .88, 1.06, 1.5)
    track(tr, "body", "rotation", L, lambda t: (8 * charge(t) - 11 * snap(t), 0, 0), .06)
    track(tr, "body", "position", L, lambda t: (0, 1.2 * charge(t) - .6 * snap(t), 2.2 * charge(t) - 2.6 * snap(t)), .06)
    track(tr, "neck", "rotation", L, lambda t: (26 * charge(t) - 28 * snap(t), 0, 0), .05)
    track(tr, "neck_upper", "rotation", L, lambda t: (20 * charge(t) - 23 * snap(t) + 2 * S(t * 40) * charge(t), 0, 0), .05)
    track(tr, "head", "rotation", L, lambda t: (27 * charge(t) - 25 * snap(t) + 2.4 * S(t * 44) * charge(t), 0, 0), .05)
    track(tr, "jaw", "rotation", L,
          lambda t: (-16 * charge(t) - 34 * pulse(t, .9, 1.02, 1.22) + 4 * pulse(t, 1.1, 1.24, 1.55), 0, 0), .05)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (38 * charge(t) - 20 * snap(t))), .06)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * (18 * charge(t) - 8 * snap(t))), .06)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (0, (6 + i * 2.5) * (charge(t) * S(2 - i * .6) - snap(t) * S(2.6 - i * .6)), 0), .08)
    A["fireball"] = (L, False, tr)

    # ---- bite 1.0s: 后缩预备 -> 闪电探头咬合 -> 甩头撕扯 -> 回位 ----
    tr, L = {}, 1.0
    back = lambda t: pulse(t, 0, .34, .52)
    lunge = lambda t: pulse(t, .36, .52, .78)
    track(tr, "body", "position", L, lambda t: (0, .8 * back(t) - .5 * lunge(t), 2.4 * back(t) - 4.2 * lunge(t)), .05)
    track(tr, "body", "rotation", L, lambda t: (5 * back(t) - 7 * lunge(t), 0, 0), .05)
    track(tr, "neck", "rotation", L, lambda t: (15 * back(t) - 21 * lunge(t), 6 * S(t * 22) * pulse(t, .52, .68, .95), 0), .05)
    track(tr, "neck_upper", "rotation", L, lambda t: (13 * back(t) - 17 * lunge(t), 8 * S(t * 22 + .8) * pulse(t, .52, .68, .95), 0), .05)
    track(tr, "head", "rotation", L, lambda t: (16 * back(t) - 13 * lunge(t), 10 * S(t * 22 + 1.6) * pulse(t, .52, .68, .95), 0), .05)
    track(tr, "head", "position", L, lambda t: (0, 1.8 * back(t) - 1.6 * lunge(t), 3.4 * back(t) - 8.5 * lunge(t)), .05)
    track(tr, "jaw", "rotation", L,
          lambda t: (-46 * pulse(t, .1, .44, .54) + 5 * pulse(t, .52, .6, .8), 0, 0), .04)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (20 * back(t) + 12 * lunge(t))), .06)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (0, (5 + i * 2) * S(t * 9 - i * .8) * lunge(t), 0), .06)
    A["bite"] = (L, False, tr)

    # ---- tail_sweep 1.6s: 反向蓄势 -> 鞭式横扫(逐节延迟) -> 过冲回摆 ----
    tr, L = {}, 1.6
    wind = lambda t: pulse(t, 0, .5, .78)
    sweep = lambda t: pulse(t, .55, .92, 1.35)
    track(tr, "body", "rotation", L, lambda t: (0, -22 * wind(t) + 27 * sweep(t), 4 * sweep(t)), .06)
    track(tr, "body", "position", L, lambda t: (0, -1.1 * wind(t) + .7 * sweep(t), 0), .06)
    track(tr, "neck", "rotation", L, lambda t: (4 * sweep(t), 16 * wind(t) - 19 * sweep(t), 0), .06)
    track(tr, "neck_upper", "rotation", L, lambda t: (3 * sweep(t), 13 * wind(t) - 16 * sweep(t), 0), .06)
    track(tr, "head", "rotation", L, lambda t: (2 * sweep(t), 11 * wind(t) - 14 * sweep(t), -5 * sweep(t)), .06)
    track(tr, "jaw", "rotation", L, lambda t: (-22 * sweep(t), 0, 0), .06)
    for i, bn in enumerate(TAIL):
        d = i * .055
        track(tr, bn, "rotation", L,
              lambda t, i=i, d=d: (3.5 * sweep(t),
                                   -(30 + i * 5) * pulse(t, d, .5 + d, .8 + d)
                                   + (38 + i * 6) * pulse(t, .55 + d, .94 + d, 1.38 + d), 0), .05)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (14 * wind(t) + 30 * sweep(t))), .06)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * 15 * sweep(t)), .06)
    A["tail_sweep"] = (L, False, tr)

    # ---- wing_gust 1.8s: 双翼两次猛扇 + 指骨延迟 + 身体被反推 ----
    tr, L = {}, 1.8
    beat = lambda t: pulse(t, .12, .48, .82) + pulse(t, .88, 1.22, 1.62)
    raise_ = lambda t: pulse(t, 0, .3, .55) + pulse(t, .78, 1.05, 1.32)
    track(tr, "body", "rotation", L, lambda t: (-11 * beat(t) + 4 * raise_(t), 0, 0), .06)
    track(tr, "body", "position", L, lambda t: (0, 2.6 * beat(t), 3.4 * beat(t)), .06)
    track(tr, "neck", "rotation", L, lambda t: (14 * beat(t), 0, 0), .06)
    track(tr, "neck_upper", "rotation", L, lambda t: (11 * beat(t), 0, 0), .06)
    track(tr, "head", "rotation", L, lambda t: (13 * beat(t), 0, 0), .06)
    track(tr, "jaw", "rotation", L, lambda t: (-26 * beat(t), 0, 0), .06)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (56 * raise_(t) - 42 * beat(t))), .05)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * (30 * pulse(t, .08, .42, .72) - 24 * pulse(t, .3, .62, .95)
                                         + 26 * pulse(t, .86, 1.16, 1.46) - 20 * pulse(t, 1.05, 1.36, 1.68))), .05)
        for fi in (1, 2, 3):
            d = fi * .07
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, d=d: (7 * pulse(t, .2 + d, .55 + d, .9 + d),
                                       s * 12 * pulse(t, .15 + d, .5 + d, .85 + d),
                                       -s * (24 * pulse(t, .1 + d, .46 + d, .8 + d)
                                                    - 18 * pulse(t, .34 + d, .68 + d, 1.0 + d)
                                                    + 20 * pulse(t, .9 + d, 1.24 + d, 1.58 + d))), .05)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: ((4 + i) * beat(t), (5 + i * 2) * S(t * 7 - i * .8) * beat(t), 0), .06)
    A["wing_gust"] = (L, False, tr)

    # ---- hurt 0.7s: 猛缩 + 衰减抖动 ----
    tr, L = {}, 0.7
    hit = lambda t: pulse(t, 0, .14, .7)
    shake = lambda t: math.exp(-t * 7) * S(t * 46)
    track(tr, "body", "rotation", L, lambda t: (5 * hit(t), 0, 6 * hit(t) + 2 * shake(t)), .04)
    track(tr, "body", "position", L, lambda t: (1.6 * hit(t), -.7 * hit(t), 1.8 * hit(t)), .04)
    track(tr, "neck", "rotation", L, lambda t: (12 * hit(t), 14 * hit(t) + 3 * shake(t), 0), .04)
    track(tr, "neck_upper", "rotation", L, lambda t: (10 * hit(t), 16 * hit(t) + 4 * shake(t), 4 * hit(t)), .04)
    track(tr, "head", "rotation", L, lambda t: (9 * hit(t), 19 * hit(t) + 5 * shake(t), 7 * hit(t)), .04)
    track(tr, "jaw", "rotation", L, lambda t: (-24 * hit(t) + 4 * shake(t), 0, 0), .04)
    for side, s in WINGS:
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (26 * hit(t) + 5 * shake(t))), .04)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * 20 * hit(t), 0), .04)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (0, (8 + i * 3) * hit(t) * S(1.5 - i * .5), 0), .05)
    A["hurt"] = (L, False, tr)

    # ---- death 3.0s: 踉跄 -> 侧倒撞地(小弹跳) -> 翼摊开/尾卷曲 -> 静止 ----
    tr, L = {}, 3.0
    fall = lambda t: smooth((t - .55) / 1.15)
    track(tr, "root", "rotation", L,
          lambda t: (4 * pulse(t, 0, .5, 1.0), 0,
                     86 * fall(t) + 3.5 * pulse(t, 1.62, 1.82, 2.25)), .06)
    track(tr, "root", "position", L,
          lambda t: (7.5 * fall(t), -17.5 * fall(t) + 1.6 * pulse(t, 1.66, 1.86, 2.3), 0), .06)
    track(tr, "body", "rotation", L, lambda t: (6 * pulse(t, 0, .6, 1.4), 8 * fall(t), 0), .08)
    track(tr, "neck", "rotation", L, lambda t: (-14 * fall(t) + 8 * pulse(t, 0, .5, 1.1), 22 * fall(t), 0), .08)
    track(tr, "neck_upper", "rotation", L, lambda t: (-12 * fall(t), 26 * fall(t), 10 * fall(t)), .08)
    track(tr, "head", "rotation", L, lambda t: (-10 * fall(t), 30 * fall(t), 18 * fall(t)), .08)
    track(tr, "jaw", "rotation", L, lambda t: (-34 * hold(t, .8, 9, .7), 0, 0), .08)
    for side, s in WINGS:
        spread = lambda t: hold(t, .7, 9, .8)
        track(tr, f"wing_{side}_arm", "rotation", L,
              lambda t, s=s: (0, 0, s * (34 * pulse(t, .2, .8, 1.5) - 30 * spread(t))), .08)
        track(tr, f"wing_{side}_forearm", "rotation", L,
              lambda t, s=s: (0, 0, -s * 26 * spread(t)), .08)
        for fi in (1, 2, 3):
            track(tr, f"wing_{side}_finger{fi}", "rotation", L,
                  lambda t, s=s, fi=fi: (0, 0, -s * (8 + fi * 5) * hold(t, .85 + fi * .1, 9, .8)), .08)
        track(tr, f"frill_{side}", "rotation", L,
              lambda t, s=s: (0, s * 16 * fall(t), 0), .1)
    for leg in ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right"):
        track(tr, leg + "_upper", "rotation", L, lambda t: (18 * fall(t), 0, 0), .1)
        track(tr, leg + "_lower", "rotation", L, lambda t: (-22 * fall(t), 0, 0), .1)
    for i, bn in enumerate(TAIL):
        track(tr, bn, "rotation", L,
              lambda t, i=i: (3 * fall(t), (10 + i * 4) * fall(t) * (1 if i % 2 == 0 else -0.7), 0), .08)
    A["death"] = (L, False, tr)
    # 眼睑: idle 眨眼 / roar 眯眼 / hurt 紧闭 / death 闭合
    for side in ("left","right"):
        bn=f"eyelid_{side}"
        A["idle"][2].setdefault(bn,{})["rotation"]=[(round(t,3),(30*(pulse(t,1.05,1.16,1.32)+pulse(t,3.15,3.26,3.42)),0,0)) for t in [i*.125 for i in range(33)]]
        A["roar"][2].setdefault(bn,{})["rotation"]=[(round(t,3),(-16*hold(t,.45,1.75,.38),0,0)) for t in [i*.08 for i in range(31)]]
        A["hurt"][2].setdefault(bn,{})["rotation"]=[(round(t,3),(34*pulse(t,0,.14,.7),0,0)) for t in [i*.04 for i in range(19)]]
        A["death"][2].setdefault(bn,{})["rotation"]=[(round(t,3),(36*hold(t,.8,9,.7),0,0)) for t in [i*.1 for i in range(31)]]
    return A

ANIM_PREFIX = "animation.medieval_dragon."

# ---------------------------------------------------------------- 导出
FACES = ("north", "south", "east", "west", "up", "down")

def face_uv(region):
    x, y, w, h = REGIONS[region][:4]
    return [x, y, x + w, y + h]

def export_bbmodel(tex_img, animations):
    buf = io.BytesIO()
    tex_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    elements = []
    for c in CUBES:
        el = {"name": c["name"], "box_uv": False, "rescale": False, "locked": False,
              "render_order": "default", "allow_mirror_modeling": True,
              "from": c["frm"], "to": c["to"], "autouv": 0, "color": 0,
              "origin": c["origin"] or [0, 0, 0], "faces": {}, "type": "cube",
              "uuid": c["uuid"]}
        if c["rotation"]:
            el["rotation"] = c["rotation"]
        for f in FACES:
            el["faces"][f] = {"uv": face_uv(c["region"]), "texture": 0}
        elements.append(el)
    groups = []
    for b in BONES:
        groups.append({"name": b["name"], "origin": b["pivot"],
                       "bedrock_binding": "", "color": 0, "uuid": b["uuid"],
                       "export": True, "mirror_uv": False, "isOpen": True,
                       "locked": False, "visibility": True, "autouv": 0,
                       "selected": False, "shade": True, "reset": False})
    nodes = {b["name"]: {"name": b["name"], "origin": b["pivot"],
                         "uuid": b["uuid"], "children": []} for b in BONES}
    for c in CUBES:
        nodes[c["bone"]]["children"].append(c["uuid"])
    roots = []
    for b in BONES:
        if b["parent"]:
            nodes[b["parent"]]["children"].append(nodes[b["name"]])
        else:
            roots.append(nodes[b["name"]])
    bone_uuid = {b["name"]: b["uuid"] for b in BONES}
    anims = []
    for name, (length, loop, tracks) in animations.items():
        animators = {}
        for bone_name, channels in tracks.items():
            kfs = []
            for channel, points in channels.items():
                for t, val in points:
                    kfs.append({"channel": channel,
                                "data_points": [{"x": str(val[0]), "y": str(val[1]),
                                                 "z": str(val[2])}],
                                "uuid": uid(f"kf/{name}/{bone_name}/{channel}/{t}"),
                                "time": t, "color": -1,
                                "interpolation": "catmullrom"})
            animators[bone_uuid[bone_name]] = {
                "name": bone_name, "type": "bone",
                "keyframes": sorted(kfs, key=lambda k: k["time"])}
        anims.append({"name": ANIM_PREFIX + name, "loop": "loop" if loop else "once",
                      "override": False, "length": length, "snapping": 20,
                      "selected": False, "anim_time_update": "", "blend_weight": "",
                      "start_delay": "", "loop_delay": "", "animators": animators})
    model = {
        "meta": {"format_version": "5.0", "model_format": "geckolib_model",
                 "box_uv": False},
        "name": "medieval_dragon", "model_identifier": "medieval_dragon",
        "parent": "", "ambientocclusion": True, "front_gui_light": False,
        "visible_box": [18, 9, 4], "variable_placeholders": "",
        "timeline_setups": [], "unhandled_root_fields": {},
        "resolution": {"width": TEX, "height": TEX},
        "elements": elements, "groups": groups, "outliner": roots,
        "textures": [{"path": "", "name": "medieval_dragon.png", "folder": "",
                      "namespace": "", "id": "0", "group": "", "width": TEX,
                      "height": TEX, "uv_width": TEX, "uv_height": TEX,
                      "particle": False, "render_mode": "default",
                      "render_sides": "auto", "frame_time": 1,
                      "frame_order_type": "loop", "frame_order": "",
                      "frame_interpolate": False, "visible": True,
                      "mode": "bitmap", "saved": True, "uuid": uid("texture"),
                      "relative_path": "medieval_dragon.png",
                      "source": "data:image/png;base64," + b64}],
        "animations": anims,
    }
    with open(os.path.join(OUT, "medieval_dragon.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, separators=(",", ":"))

def export_geo():
    by_bone = {}
    for c in CUBES:
        by_bone.setdefault(c["bone"], []).append(c)
    bones = []
    for b in BONES:
        entry = {"name": b["name"], "pivot": b["pivot"]}
        if b["parent"]:
            entry["parent"] = b["parent"]
        cubes = []
        for c in by_bone.get(b["name"], []):
            x, y, w, h = REGIONS[c["region"]][:4]
            gc = {"origin": c["frm"],
                  "size": [round(c["to"][i] - c["frm"][i], 3) for i in range(3)],
                  "uv": {f: {"uv": [x, y], "uv_size": [w, h]} for f in FACES}}
            if c["rotation"]:
                gc["rotation"] = c["rotation"]
                gc["pivot"] = c["origin"]
            cubes.append(gc)
        if cubes:
            entry["cubes"] = cubes
        bones.append(entry)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.medieval_dragon",
                        "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 22, "visible_bounds_height": 13,
                        "visible_bounds_offset": [0, 3, 0]},
        "bones": bones}]}
    with open(os.path.join(OUT, "medieval_dragon.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo, f, ensure_ascii=False, separators=(",", ":"))

def export_animations(animations):
    out = {"format_version": "1.8.0", "animations": {}}
    for name, (length, loop, tracks) in animations.items():
        bones = {}
        for bone_name, channels in tracks.items():
            entry = {}
            for channel, points in channels.items():
                entry[channel] = {
                    (f"{t:.3f}".rstrip("0").rstrip(".") or "0"):
                        {"post": [round(v, 3) for v in val],
                         "lerp_mode": "catmullrom"}
                    for t, val in points}
            bones[bone_name] = entry
        out["animations"][ANIM_PREFIX + name] = {
            "loop": bool(loop), "animation_length": length, "bones": bones}
    with open(os.path.join(OUT, "medieval_dragon.animation.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

# ---------------------------------------------------------------- 预览图 v3
def preview(cam=(80.0, 11.0, -182.0), target=(0.0, 38.0, 2.0), focal=1380.0,
            out="preview.png", title="Dark Dragon v6 - detailed eyes, structured detail"):
    """v5 预览: 3倍超采样抗锯齿 + 柔和光 + 柔和阴影 + 干净背景, 零纹理噪点。"""
    SS = 3
    W, H = 1800 * SS, 1250 * SS
    focal = focal * SS
    img = Image.new("RGB", (W, H), (10, 8, 14))
    d = ImageDraw.Draw(img)
    for i in range(H):  # 深色夜空渐变, 地平线泛暗红
        f = i / H
        d.line([(0, i), (W, i)],
               fill=(int(14 + 46 * f * f), int(10 + 12 * f), int(24 + 10 * f)))
    # 相机由参数传入
    fwd = _norm(tuple(target[k] - cam[k] for k in range(3)))
    right = _norm(_cross(fwd, (0, 1, 0)))
    up = _cross(right, fwd)
    def proj(p):
        rel = tuple(p[k] - cam[k] for k in range(3))
        zc = sum(rel[k] * fwd[k] for k in range(3))
        xc = sum(rel[k] * right[k] for k in range(3))
        yc = sum(rel[k] * up[k] for k in range(3))
        return (W / 2 + xc / max(zc, 1) * focal,
                H * .54 - yc / max(zc, 1) * focal, zc)
    light = _norm((-0.45, 0.85, -0.55))  # 左上前方光
    polys = []
    face_defs = [((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)),   # north -z
                 ((1, 0, 1), (0, 0, 1), (0, 1, 1), (1, 1, 1)),   # south +z
                 ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)),   # east +x
                 ((0, 0, 1), (0, 0, 0), (0, 1, 0), (0, 1, 1)),   # west -x
                 ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),   # up
                 ((0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0))]   # down
    for c in CUBES:
        if "_core" in c["name"]:
            continue
        (x0, y0, z0), (x1, y1, z1) = c["frm"], c["to"]
        corners = {(i, j, k): (x0 if i == 0 else x1, y0 if j == 0 else y1,
                               z0 if k == 0 else z1)
                   for i in (0, 1) for j in (0, 1) for k in (0, 1)}
        if c["rotation"] and c["origin"]:
            rx, ry, rz = [math.radians(a) for a in c["rotation"]]
            ox, oy, oz = c["origin"]
            def rot(p, rx=rx, ry=ry, rz=rz, o=(ox, oy, oz)):
                x, y, z = p[0] - o[0], p[1] - o[1], p[2] - o[2]
                y, z = (y * math.cos(rx) - z * math.sin(rx),
                        y * math.sin(rx) + z * math.cos(rx))
                x, z = (x * math.cos(ry) + z * math.sin(ry),
                        -x * math.sin(ry) + z * math.cos(ry))
                x, y = (x * math.cos(rz) - y * math.sin(rz),
                        x * math.sin(rz) + y * math.cos(rz))
                return (x + o[0], y + o[1], z + o[2])
            corners = {k: rot(v) for k, v in corners.items()}
        base = PREVIEW_COLORS[c["region"]]
        for idxs in face_defs:
            pts3 = [corners[i] for i in idxs]
            e1 = tuple(pts3[1][k] - pts3[0][k] for k in range(3))
            e2 = tuple(pts3[3][k] - pts3[0][k] for k in range(3))
            n = _cross(e1, e2)
            if sum(v * v for v in n) < 1e-9:
                continue
            n = _norm(n)
            view = _norm(tuple(cam[k] - pts3[0][k] for k in range(3)))
            facing = sum(n[k] * view[k] for k in range(3))
            if facing <= 0.02:
                continue
            diff = max(0.0, sum(n[k] * light[k] for k in range(3)))
            rim = (1 - facing) ** 3 * 0.38
            f = 0.70 + 0.42 * diff + rim * 0.35
            if c["region"] in ("eye", "eye_detail", "glow", "highlight"):
                f = 1.30
            if c["region"] in ("wing", "wing2"):
                f = 0.94
            sp = [proj(p) for p in pts3]
            depth = sum(p[2] for p in sp) / 4
            if c["name"].startswith("membrane"):
                depth += 9.0  # 膜面先绘制, 翼指/翼骨压在其上
            if c["region"] in ("eye", "eye_detail", "pupil", "highlight"):
                depth -= 7.0  # 发光眼最后绘制, 保证醒目可见
            polys.append((depth, [(p[0], p[1]) for p in sp], shade(base, f)))
    # 地面 + 投影
    gy = proj((0, 0, 10))[1]
    gy=max(0,min(H,gy)); d.rectangle([0, gy, W, H], fill=(18, 15, 22))
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).ellipse(
        [W * .12, gy + 30 * SS, W * .90, gy + 150 * SS], fill=190)
    shadow = shadow.filter(ImageFilter.GaussianBlur(38 * SS))
    img.paste(Image.new("RGB", (W, H), (4, 3, 7)), (0, 0), shadow)
    d = ImageDraw.Draw(img)
    for depth, pts, color in sorted(polys, key=lambda t: -t[0]):
        d.polygon(pts, fill=color)
    img = img.resize((W // SS, H // SS), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
    except Exception:
        font = font2 = ImageFont.load_default()
    d.text((52, 38), title, fill=(242, 236, 246), font=font)
    d.text((52, 88), f"{len(CUBES)} cubes / {len(BONES)} bones / 11 animations / "
                     "wingspan 15.5 blocks", fill=(188, 172, 202), font=font2)
    img.save(os.path.join(OUT, out))

# ---------------------------------------------------------------- README / 打包
def write_readme(animations):
    rows = "\n".join(
        f"| `{ANIM_PREFIX}{n}` | {l:.1f}s | {'循环' if loop else '一次性'} |"
        for n, (l, loop, _) in animations.items())
    text = f"""# 暗黑巨龙 · Blockbench / GeckoLib 资源包（v6 精细眼睛 · 结构化细节）

深炭黑主甲、深暗红翼膜、骨白角爪、熔岩橙眼睛的暗黑巨龙，
面向 Minecraft Java 版模组（GeckoLib 路线）。
**{len(CUBES)} 个 cube、{len(BONES)} 根骨骼**，头朝 -Z、脚踩 y=0，
翼展约 15.5 格、体长（含尾）约 11 格。v6 按用户反馈升级：眼睛多层精细结构（眼窝/虹膜放射纹/亮环/竖瞳/高光/眼睑甲片，可眨眼闭眼），全身结构化几何细节（屋瓦鳞甲行、腹甲分节、翼指关节与膜血管线、脚趾分节、尾刃扇），色板扩展为同色系明暗阶梯且零噪点。v5 基础：
材质极致干净——全图仅 6 个纯色（深炭黑主甲/炭灰腹甲/深暗红翼膜/
骨白角爪/熔岩橙眼睛/暗红口腔），零噪点、零鳞纹、零血管、零渐变斑驳；
双眼为明显凸出的大号发光熔岩橙眼球，正面侧面都一眼可见；
剪影打磨——删去侧刺/层叠甲/耳鳍扇/胸口裂纹等杂乱装饰，
背脊只留一条主线棘刺，脖颈与头、躯干到尾巴渐缩曲线平滑，
翅膀按蝙蝠翼解剖（上臂向后弯、前臂向前折、腕部钩爪、
三根翼指从腕扇形展开、翼膜后缘平滑内凹弧）。
大面片+旋转斜切模拟平滑曲面。

![预览](preview.png)

> 性能：{len(CUBES)} 个 cube，GeckoLib 渲染压力适中；
> 同屏放数条仍建议关阴影/降渲染距离。

## 文件清单

| 文件 | 用途 |
|---|---|
| `medieval_dragon.bbmodel` | Blockbench 工程（骨骼+动画+内嵌 512 贴图），拖进 Blockbench 打开编辑 |
| `medieval_dragon.png` | 512×512 贴图（同色系明暗阶梯纯色分区，零噪点；眼睛区精细绘制虹膜/竖瞳/高光） |
| `medieval_dragon.geo.json` | GeckoLib 模型（Bedrock geometry 1.12.0） |
| `medieval_dragon.animation.json` | GeckoLib 动画（catmullrom 插值，与 bbmodel 内一致） |
| `preview.png` / `preview_side.png` / `head_closeup.png` | 正面低角度 / 侧面 / 头部特写预览图 |
| `generate_dragon.py` | 生成脚本：改 `build_model()` 坐标调比例，`REGIONS` 改配色，重跑重新生成全部资源并打包 |
| `java/MedievalDragonEntity.java` | 实体类骨架：动画控制器 + 技能调度 |
| `java/DragonSkills.java` | 技能逻辑：喷火/火球/咆哮/咬击/尾扫/翼风/俯冲 |
| `java/MedievalDragonModel.java` | GeckoLib 模型/渲染器 + 注册示例注释 |

## 用 Blockbench 打开

1. 打开 Blockbench → File → Open Model（或把 `.bbmodel` 拖进窗口）。
2. 工程格式已设为 `geckolib_model`。若提示格式未知，先装插件
   （File → Plugins → 搜 "GeckoLib Animation Utils" 安装），
   或用 File → Convert Project 转成插件提供的 GeckoLib 格式，骨骼与动画不会丢。
3. 左侧 Outliner 是骨骼层级，顶部 Animation 标签页可逐条预览动画。
   Blockbench 里转动视角应流畅。

## 放进模组工程

把三个资源文件放进你的模组资源目录（`medievaldragon` 换成你的 modid）：

```
src/main/resources/assets/medievaldragon/
├─ geckolib/models/entity/medieval_dragon.geo.json
├─ geckolib/animations/entity/medieval_dragon.animation.json
└─ textures/entity/medieval_dragon.png
```

> 注意：GeckoLib 4.4 之前旧版路径是 `assets/<modid>/geo/` 与
> `assets/<modid>/animations/`，以你所用 GeckoLib 版本文档为准，
> 同时改 `MedievalDragonModel.java` 里对应的 ResourceLocation。

在 Blockbench 里改完模型后重新导出：装好 GeckoLib 插件后，
File → Export → Export GeckoLib Model / Animation（菜单名随插件版本略有差异），
覆盖上面的 geo / animation 文件即可。

## 骨骼层级

```
root
└─ body
   ├─ neck ─ neck_upper ─ head ─ jaw（下颌独立，张嘴靠它）
   │                          ├─ frill_left / frill_right（头侧鳍膜）
   ├─ wing_left ─ wing_left_arm ─ wing_left_forearm ─ wing_left_finger1/2/3
   ├─ wing_right ─ wing_right_arm ─ wing_right_forearm ─ wing_right_finger1/2/3
   ├─ leg_front_left(_upper/_lower)、leg_front_right(...)
   ├─ leg_back_left(_upper/_lower)、leg_back_right(...)
   └─ tail_1 ─ tail_2 ─ tail_3 ─ tail_4 ─ tail_5 ─ tail_6（尾尖骨刃扇）
```

## 动画表（名字与 Java 代码一致，勿改名）

| 动画 | 时长 | 类型 |
|---|---|---|
{rows}

动画优化：idle/walk 翼半收拢（翼指 yaw 收拢）、fly 翼指展开张紧、
wing_gust 膜面波浪；关键帧加密采样 + catmullrom 平滑插值；技能带预备动作与过冲；
尾巴/脖颈/翼指/下颌带相位延迟的次级运动；walk 为对角步态；
fly 翼下压与身体上抬耦合；breath_fire 喷吐段头部微颤+横扫；
death 侧倒撞地带小弹跳，翅膀摊开、尾巴卷曲后静止。
循环动画首尾姿态一致，无跳变。

## 技能对照（java/DragonSkills.java）

| 技能 | 动画 | 说明 |
|---|---|---|
| 喷火 | breath_fire | 前方锥形火焰，0.95~2.55s 为喷吐段 |
| 龙息火球 | fireball | 蓄力后甩头，约 1.05s 发射 |
| 咆哮 | roar | 范围击退 + 虚弱 |
| 撕咬 | bite | 近身探头咬合 |
| 尾扫 | tail_sweep | 身后扇形伤害 |
| 翼风 | wing_gust | 双翼猛扇，前方击退 |
| 俯冲 | fly | 飞行冲刺（命中判定留 TODO） |

Java 代码按 1.20.1 Forge + GeckoLib 4.x 假设编写、未经编译验证，
换版本/加载器需适配 API；飞行移动（FlyingPathNavigation + 飞行 Goal）留有 TODO。

## 改配色 / 比例 / 方块数

- 方块数：`generate_dragon.py` 顶部 `SCALE_DENSITY`（0.85 为当前版）。
- 配色：`REGIONS` 改基础色；预览色在 `PREVIEW_COLORS`。
- 比例：`build_model()` 里各曲线/坐标（躯干轮廓、翼展、尾长等）。
- 改完运行 `python3 generate_dragon.py`，全部资源与 zip 自动更新。
"""
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write(text)

def package_zip():
    zip_path = os.path.join(os.path.dirname(OUT), "medieval_dragon.zip")
    names = ["medieval_dragon.bbmodel", "medieval_dragon.png",
             "medieval_dragon.geo.json", "medieval_dragon.animation.json",
             "preview.png", "preview_side.png", "head_closeup.png", "generate_dragon.py", "README.md"]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(OUT, n), f"medieval_dragon/{n}")
        java_dir = os.path.join(OUT, "java")
        if os.path.isdir(java_dir):
            for n in sorted(os.listdir(java_dir)):
                z.write(os.path.join(java_dir, n), f"medieval_dragon/java/{n}")
    return zip_path

def main():
    build_model()
    animations = build_animations()
    tex = make_texture()
    tex.save(os.path.join(OUT, "medieval_dragon.png"))
    export_bbmodel(tex, animations)
    export_geo()
    export_animations(animations)
    preview()
    preview(cam=(228.0, 30.0, -44.0), target=(0.0, 36.0, 14.0), focal=1340.0,
            out="preview_side.png",
            title="Dark Dragon v6 - side view")
    preview(cam=(46.0, 70.0, -112.0), target=(0.0, 61.5, -54.0), focal=2550.0,
            out="head_closeup.png", title="Dark Dragon v6 - head closeup")
    write_readme(animations)
    zip_path = package_zip()
    kf = sum(len(p) for _, _, tr in animations.values()
             for ch in tr.values() for p in ch.values())
    print(f"cubes={len(CUBES)} bones={len(BONES)} animations={len(animations)} "
          f"keyframes={kf}")
    print("animations:", ", ".join(animations))
    for n in ("medieval_dragon.bbmodel", "medieval_dragon.geo.json",
              "medieval_dragon.animation.json", "medieval_dragon.png",
              "preview.png"):
        print(n, os.path.getsize(os.path.join(OUT, n)))
    print("zip", zip_path, os.path.getsize(zip_path))

if __name__ == "__main__":
    main()
