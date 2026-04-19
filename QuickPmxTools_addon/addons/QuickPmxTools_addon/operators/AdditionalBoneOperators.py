import bpy
import math
from mathutils import Vector


def get_or_create_bone_collection(armature, collection_name):
    """获取或创建骨骼集合"""
    if collection_name not in armature.data.collections:
        armature.data.collections.new(name=collection_name)
    return armature.data.collections[collection_name]


def add_bones_to_collection(armature, bone_names, collection_name):
    """将骨骼添加到指定集合"""
    collection = get_or_create_bone_collection(armature, collection_name)
    for bone_name in bone_names:
        if bone_name.startswith('_'):
            continue
        if bone_name in armature.data.bones:
            bone = armature.data.bones[bone_name]
            collection.assign(bone)


class OBJECT_OT_add_leg_d_bones(bpy.types.Operator):
    """添加MMD腿部D骨骼"""
    bl_idname = "object.add_leg_d_bones"
    bl_label = "添加足D骨"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        armature = context.active_object
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        if context.mode != 'EDIT_ARMATURE':
            bpy.ops.object.mode_set(mode='EDIT')

        edit_bones = armature.data.edit_bones

        existing_d_bones = []
        for bone in edit_bones:
            if bone.name.endswith('D') and ('足' in bone.name or 'ひざ' in bone.name or '足首' in bone.name):
                existing_d_bones.append(bone.name)

        if existing_d_bones:
            self.report({'INFO'}, f"已存在D骨骼: {', '.join(existing_d_bones)}，跳过操作")
            bpy.ops.object.mode_set(mode='OBJECT')
            return {'CANCELLED'}

        required_bones = ['右足', '右ひざ', '右足首', '左足', '左ひざ', '左足首']
        missing_bones = [b for b in required_bones if b not in edit_bones]
        if missing_bones:
            self.report({'ERROR'}, f"缺少必要骨骼: {', '.join(missing_bones)}")
            bpy.ops.object.mode_set(mode='OBJECT')
            return {'CANCELLED'}

        D_bone_properties = {
            "右足D": {
                "original_bone": "右足",
                "head_position": edit_bones["右足"].head,
                "tail_position": edit_bones["右足"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "下半身",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "右足",
                "transform_order": 1
            },
            "_dummy_右足D": {
                "original_bone": "右足",
                "head_position": edit_bones["右足"].head,
                "tail_position": edit_bones["右足"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "右足",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_右足D": {
                "original_bone": "右足",
                "head_position": edit_bones["右足"].head,
                "tail_position": edit_bones["右足"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "下半身",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            },
            "右ひざD": {
                "original_bone": "右ひざ",
                "head_position": edit_bones["右ひざ"].head,
                "tail_position": edit_bones["右ひざ"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "右足D",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "右ひざ",
                "transform_order": 1
            },
            "_dummy_右ひざD": {
                "original_bone": "右ひざ",
                "head_position": edit_bones["右ひざ"].head,
                "tail_position": edit_bones["右ひざ"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "右ひざ",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_右ひざD": {
                "original_bone": "右ひざ",
                "head_position": edit_bones["右ひざ"].head,
                "tail_position": edit_bones["右ひざ"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "右足",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            },
            "右足首D": {
                "original_bone": "右足首",
                "head_position": edit_bones["右足首"].head,
                "tail_position": edit_bones["右足首"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "右ひざD",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "右足首",
                "transform_order": 1
            },
            "_dummy_右足首D": {
                "original_bone": "右足首",
                "head_position": edit_bones["右足首"].head,
                "tail_position": edit_bones["右足首"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "右足首",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_右足首D": {
                "original_bone": "右足首",
                "head_position": edit_bones["右足首"].head,
                "tail_position": edit_bones["右足首"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "右ひざ",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            },
            "左足D": {
                "original_bone": "左足",
                "head_position": edit_bones["左足"].head,
                "tail_position": edit_bones["左足"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "下半身",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "左足",
                "transform_order": 1
            },
            "_dummy_左足D": {
                "original_bone": "左足",
                "head_position": edit_bones["左足"].head,
                "tail_position": edit_bones["左足"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "左足",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_左足D": {
                "original_bone": "左足",
                "head_position": edit_bones["左足"].head,
                "tail_position": edit_bones["左足"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "下半身",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            },
            "左ひざD": {
                "original_bone": "左ひざ",
                "head_position": edit_bones["左ひざ"].head,
                "tail_position": edit_bones["左ひざ"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "左足D",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "左ひざ",
                "transform_order": 1
            },
            "_dummy_左ひざD": {
                "original_bone": "左ひざ",
                "head_position": edit_bones["左ひざ"].head,
                "tail_position": edit_bones["左ひざ"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "左ひざ",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_左ひざD": {
                "original_bone": "左ひざ",
                "head_position": edit_bones["左ひざ"].head,
                "tail_position": edit_bones["左ひざ"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "左足",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            },
            "左足首D": {
                "original_bone": "左足首",
                "head_position": edit_bones["左足首"].head,
                "tail_position": edit_bones["左足首"].head + Vector((0, 0, 0.1)),
                "use_connect": False,
                "parent_name": "左ひざD",
                "use_deform": True,
                "has_additional_rotation": True,
                "additional_transform_bone": "左足首",
                "transform_order": 1
            },
            "_dummy_左足首D": {
                "original_bone": "左足首",
                "head_position": edit_bones["左足首"].head,
                "tail_position": edit_bones["左足首"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "左足首",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "DUMMY"
            },
            "_shadow_左足首D": {
                "original_bone": "左足首",
                "head_position": edit_bones["左足首"].head,
                "tail_position": edit_bones["左足首"].head + Vector((0, 0, 0.08)),
                "use_connect": False,
                "parent_name": "左ひざ",
                "use_deform": False,
                "is_shadow": True,
                "shadow_type": "SHADOW"
            }
        }

        bones_added = 0
        d_bones_with_at = []

        for bone_name, properties in D_bone_properties.items():
            new_bone = edit_bones.new(bone_name)
            new_bone.head = properties["head_position"]
            new_bone.tail = properties["tail_position"]
            new_bone.use_connect = properties.get("use_connect", False)
            new_bone.use_deform = properties.get("use_deform", True)

            parent_name = properties["parent_name"]
            if parent_name in edit_bones:
                new_bone.parent = edit_bones[parent_name]

            if properties.get("has_additional_rotation", False):
                d_bones_with_at.append(bone_name)

            if bone_name.startswith('_shadow_') or bone_name.startswith('_dummy_'):
                new_bone.hide = True

            bones_added += 1

        if "右つま先" in edit_bones:
            original_bone = edit_bones["右つま先"]
            original_parent = original_bone.parent
            original_head = original_bone.head.copy()
            original_tail = original_bone.tail.copy()
            original_roll = original_bone.roll
            original_use_connect = original_bone.use_connect
            original_use_deform = original_bone.use_deform

            original_bone.name = "右足先EX"
            if "右足首D" in edit_bones:
                original_bone.parent = edit_bones["右足首D"]

            new_bone = edit_bones.new("右つま先")
            new_bone.head = original_head
            new_bone.tail = original_tail
            new_bone.roll = original_roll
            new_bone.use_connect = original_use_connect
            new_bone.use_deform = original_use_deform
            new_bone.parent = original_parent
            bones_added += 1

        if "左つま先" in edit_bones:
            original_bone = edit_bones["左つま先"]
            original_parent = original_bone.parent
            original_head = original_bone.head.copy()
            original_tail = original_bone.tail.copy()
            original_roll = original_bone.roll
            original_use_connect = original_bone.use_connect
            original_use_deform = original_bone.use_deform

            original_bone.name = "左足先EX"
            if "左足首D" in edit_bones:
                original_bone.parent = edit_bones["左足首D"]

            new_bone = edit_bones.new("左つま先")
            new_bone.head = original_head
            new_bone.tail = original_tail
            new_bone.roll = original_roll
            new_bone.use_connect = original_use_connect
            new_bone.use_deform = original_use_deform
            new_bone.parent = original_parent
            bones_added += 1

        bpy.ops.object.mode_set(mode='OBJECT')

        for bone_name, properties in D_bone_properties.items():
            if bone_name.startswith('_'):
                if bone_name in armature.pose.bones:
                    pose_bone = armature.pose.bones[bone_name]
                    pose_bone.is_mmd_shadow_bone = True
                    pose_bone.mmd_shadow_bone_type = properties.get("shadow_type", "SHADOW")

        for d_bone_name in d_bones_with_at:
            if d_bone_name in armature.pose.bones:
                d_pose_bone = armature.pose.bones[d_bone_name]
                d_pose_bone.lock_location = (True, True, True)
                d_pose_bone.mmd_bone.name_j = d_bone_name
                d_pose_bone.mmd_bone.name_e = d_bone_name
                d_pose_bone.mmd_bone.has_additional_rotation = True
                d_pose_bone.mmd_bone.additional_transform_bone = D_bone_properties[d_bone_name]["additional_transform_bone"]
                d_pose_bone.mmd_bone.transform_order = D_bone_properties[d_bone_name].get("transform_order", 1)
                d_pose_bone.mmd_bone.is_tip = True

        for original_name in ['右足', '右ひざ', '右足首', '左足', '左ひざ', '左足首']:
            d_name = original_name + 'D'
            if d_name not in armature.pose.bones:
                continue

            d_pose_bone = armature.pose.bones[d_name]

            if "mmd_additional_rotation" not in [c.name for c in d_pose_bone.constraints]:
                transform_constraint = d_pose_bone.constraints.new('TRANSFORM')
                transform_constraint.name = "mmd_additional_rotation"
                transform_constraint.target = armature
                transform_constraint.subtarget = f"_shadow_{d_name}"
                transform_constraint.influence = 1.0
                transform_constraint.use_motion_extrapolate = True
                transform_constraint.owner_space = 'LOCAL'
                transform_constraint.target_space = 'LOCAL'
                transform_constraint.map_from = 'ROTATION'
                transform_constraint.map_to = 'ROTATION'
                transform_constraint.from_rotation_mode = 'XYZ'
                transform_constraint.to_euler_order = 'XYZ'
                transform_constraint.mix_mode_rot = 'AFTER'

                transform_constraint.from_min_x_rot = math.radians(-180.0)
                transform_constraint.from_min_y_rot = math.radians(-180.0)
                transform_constraint.from_min_z_rot = math.radians(-180.0)
                transform_constraint.from_max_x_rot = math.radians(180.0)
                transform_constraint.from_max_y_rot = math.radians(180.0)
                transform_constraint.from_max_z_rot = math.radians(180.0)
                transform_constraint.to_min_x_rot = math.radians(-180.0)
                transform_constraint.to_min_y_rot = math.radians(-180.0)
                transform_constraint.to_min_z_rot = math.radians(-180.0)
                transform_constraint.to_max_x_rot = math.radians(180.0)
                transform_constraint.to_max_y_rot = math.radians(180.0)
                transform_constraint.to_max_z_rot = math.radians(180.0)

            shadow_bone_name = f"_shadow_{d_name}"
            if shadow_bone_name in armature.pose.bones:
                shadow_bone = armature.pose.bones[shadow_bone_name]
                if "mmd_tools_at_dummy" not in [c.name for c in shadow_bone.constraints]:
                    shadow_constraint = shadow_bone.constraints.new('COPY_TRANSFORMS')
                    shadow_constraint.name = "mmd_tools_at_dummy"
                    shadow_constraint.target = armature
                    shadow_constraint.subtarget = f"_dummy_{d_name}"
                    shadow_constraint.influence = 1.0
                    shadow_constraint.owner_space = 'POSE'
                    shadow_constraint.target_space = 'POSE'

            for mesh in bpy.context.scene.objects:
                if mesh.type == 'MESH' and mesh.parent == armature:
                    if original_name in mesh.vertex_groups:
                        vg = mesh.vertex_groups[original_name]
                        vg.name = d_name

        for ex_bone_name in ["右足先EX", "左足先EX"]:
            if ex_bone_name in armature.pose.bones:
                ex_pose_bone = armature.pose.bones[ex_bone_name]
                ex_pose_bone.mmd_bone.name_j = ex_bone_name
                ex_pose_bone.mmd_bone.name_e = ex_bone_name
                ex_pose_bone.mmd_bone.transform_order = 1
                ex_pose_bone.mmd_bone.is_tip = True

        d_bones_to_add = [
            "右足D", "右ひざD", "右足首D", "右足先EX",
            "左足D", "左ひざD", "左足首D", "左足先EX"
        ]
        add_bones_to_collection(armature, d_bones_to_add, "D_Bone")

        self.report({'INFO'}, f"已添加 {bones_added} 个腿部D骨骼")
        return {'FINISHED'}


class OBJECT_OT_add_twist_bones(bpy.types.Operator):
    """添加腕捩骨骼"""
    bl_idname = "object.add_twist_bones"
    bl_label = "添加腕捩骨"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        bpy.ops.object.mode_set(mode='EDIT')
        edit_bones = obj.data.edit_bones

        existing_twist_bones = []
        for bone in edit_bones:
            if "腕捩" in bone.name:
                existing_twist_bones.append(bone.name)

        if existing_twist_bones:
            self.report({'INFO'}, f"已存在腕捩骨骼: {', '.join(existing_twist_bones)}，跳过操作")
            bpy.ops.object.mode_set(mode='OBJECT')
            return {'CANCELLED'}

        twist_bones_def = [
            ("左腕", ["左腕捩", "左腕捩1", "左腕捩2", "左腕捩3"]),
            ("右腕", ["右腕捩", "右腕捩1", "右腕捩2", "右腕捩3"])
        ]

        created_bones = {'左腕': [], '右腕': []}
        twist_bones_with_at = []

        for bone_name, twist_names in twist_bones_def:
            if bone_name not in edit_bones:
                continue

            base_bone = edit_bones[bone_name]
            children_bones = [child for child in edit_bones if child.parent == base_bone]
            bone_head = base_bone.head
            bone_tail = base_bone.tail
            bone_vector = bone_tail - bone_head

            twist_bones = []
            for i, twist_name in enumerate(twist_names):
                twist_bone = edit_bones.new(twist_name)

                if i == 0:
                    t = 0.6
                    twist_head = bone_head + bone_vector * t
                    twist_tail = bone_head + bone_vector * 1.0
                    twist_bone.head = twist_head
                    twist_bone.tail = twist_tail
                    twist_bone.roll = base_bone.roll
                else:
                    t = i * 0.2
                    twist_head = bone_head + bone_vector * t
                    twist_bone.head = twist_head
                    twist_bone.tail = twist_head + Vector((0, 0, 0.08))
                    twist_bone.roll = 0.0

                twist_bone.use_connect = False
                twist_bones.append(twist_bone)
                created_bones['左腕' if '左' in bone_name else '右腕'].append(twist_name)

                if i > 0:
                    twist_bones_with_at.append(twist_name)

            for i, twist_bone in enumerate(twist_bones):
                if i > 0:
                    if len(twist_bones) > 3:
                        twist2_head = twist_bones[2].head
                        twist3_head = twist_bones[3].head
                        shadow_head = (twist2_head + twist3_head) / 2
                    else:
                        shadow_head = twist_bones[2].head if len(twist_bones) > 2 else twist_bone.head

                    shadow_bone_name = f"_shadow_{twist_bone.name}"
                    shadow_bone = edit_bones.new(shadow_bone_name)
                    shadow_bone.head = shadow_head
                    shadow_bone.tail = shadow_head + Vector((0, 0, 0.08))
                    shadow_bone.parent = base_bone
                    shadow_bone.use_connect = False
                    shadow_bone.roll = 0.0
                    shadow_bone.hide = True

                    dummy_bone_name = f"_dummy_{twist_bone.name}"
                    dummy_bone = edit_bones.new(dummy_bone_name)
                    dummy_bone.head = shadow_bone.head
                    dummy_bone.tail = shadow_bone.tail
                    dummy_bone.roll = 0.0
                    dummy_bone.hide = True

                    main_twist_name = twist_bone.name.replace("1", "").replace("2", "").replace("3", "")
                    if main_twist_name in edit_bones:
                        dummy_bone.parent = edit_bones[main_twist_name]
                    else:
                        dummy_bone.parent = base_bone
                    dummy_bone.use_connect = False

            for twist_bone in twist_bones:
                twist_bone.parent = base_bone

            if twist_bones:
                for child in children_bones:
                    original_head = child.head.copy()
                    original_tail = child.tail.copy()
                    child.parent = twist_bones[0]
                    child.use_connect = False
                    child.head = original_head
                    child.tail = original_tail

        bpy.ops.object.mode_set(mode='OBJECT')

        for side in ['左', '右']:
            for i in range(1, 4):
                shadow_bone_name = f"_shadow_{side}腕捩{i}"
                dummy_bone_name = f"_dummy_{side}腕捩{i}"

                if shadow_bone_name in obj.pose.bones:
                    shadow_pose_bone = obj.pose.bones[shadow_bone_name]
                    shadow_pose_bone.is_mmd_shadow_bone = True
                    shadow_pose_bone.mmd_shadow_bone_type = "SHADOW"

                if dummy_bone_name in obj.pose.bones:
                    dummy_pose_bone = obj.pose.bones[dummy_bone_name]
                    dummy_pose_bone.is_mmd_shadow_bone = True
                    dummy_pose_bone.mmd_shadow_bone_type = "DUMMY"

        self.setup_wrist_twist_constraints(obj)

        for side in ['左腕', '右腕']:
            if created_bones[side]:
                add_bones_to_collection(obj, created_bones[side], side)

        self.report({'INFO'}, "已添加腕捩骨骼")
        return {'FINISHED'}

    def setup_wrist_twist_constraints(self, obj):
        pose_bones = obj.pose.bones

        for bone in pose_bones:
            if "腕捩" in bone.name:
                bone.lock_location = (True, True, True)
                bone.lock_rotation = (True, False, True)

        for side in ['左', '右']:
            for i in range(1, 4):
                twist_bone_name = f"{side}腕捩{i}"
                if twist_bone_name in pose_bones:
                    twist_bone = pose_bones[twist_bone_name]
                    twist_bone.mmd_bone.has_additional_rotation = True
                    twist_bone.mmd_bone.additional_transform_bone = f"_shadow_{side}腕捩{i}"

                    for constraint in list(twist_bone.constraints):
                        if constraint.name == "mmd_additional_rotation":
                            twist_bone.constraints.remove(constraint)

                    transform_constraint = twist_bone.constraints.new('TRANSFORM')
                    transform_constraint.name = "mmd_additional_rotation"
                    transform_constraint.target = obj
                    transform_constraint.subtarget = f"_shadow_{side}腕捩{i}"
                    transform_constraint.influence = 1.0
                    transform_constraint.use_motion_extrapolate = True
                    transform_constraint.owner_space = 'LOCAL'
                    transform_constraint.target_space = 'LOCAL'
                    transform_constraint.map_from = 'ROTATION'
                    transform_constraint.map_to = 'ROTATION'
                    transform_constraint.from_rotation_mode = 'XYZ'
                    transform_constraint.to_euler_order = 'XYZ'
                    transform_constraint.mix_mode_rot = 'AFTER'

                    transform_constraint.from_min_x_rot = math.radians(-180.0)
                    transform_constraint.from_min_y_rot = math.radians(-180.0)
                    transform_constraint.from_min_z_rot = math.radians(-180.0)
                    transform_constraint.from_max_x_rot = math.radians(180.0)
                    transform_constraint.from_max_y_rot = math.radians(180.0)
                    transform_constraint.from_max_z_rot = math.radians(180.0)

                    if i == 1:
                        limit = 45.0
                    elif i == 2:
                        limit = 90.0
                    else:
                        limit = 135.0

                    transform_constraint.to_min_x_rot = math.radians(-limit)
                    transform_constraint.to_min_y_rot = math.radians(-limit)
                    transform_constraint.to_min_z_rot = math.radians(-limit)
                    transform_constraint.to_max_x_rot = math.radians(limit)
                    transform_constraint.to_max_y_rot = math.radians(limit)
                    transform_constraint.to_max_z_rot = math.radians(limit)

        for side in ['左', '右']:
            for i in range(1, 4):
                shadow_bone_name = f"_shadow_{side}腕捩{i}"
                if shadow_bone_name in pose_bones:
                    shadow_bone = pose_bones[shadow_bone_name]
                    for constraint in list(shadow_bone.constraints):
                        if constraint.name == "mmd_tools_at_dummy":
                            shadow_bone.constraints.remove(constraint)
                    copy_constraint = shadow_bone.constraints.new('COPY_TRANSFORMS')
                    copy_constraint.name = "mmd_tools_at_dummy"
                    copy_constraint.target = obj
                    copy_constraint.subtarget = f"_dummy_{side}腕捩{i}"
                    copy_constraint.influence = 1.0
                    copy_constraint.owner_space = 'POSE'
                    copy_constraint.target_space = 'POSE'


class OBJECT_OT_add_hand_twist_bones(bpy.types.Operator):
    """添加手捩骨骼（专门针对肘部）"""
    bl_idname = "object.add_hand_twist_bones"
    bl_label = "添加手捩骨"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        bpy.ops.object.mode_set(mode='EDIT')
        edit_bones = obj.data.edit_bones

        existing_twist_bones = []
        for bone in edit_bones:
            if "手捩" in bone.name:
                existing_twist_bones.append(bone.name)

        if existing_twist_bones:
            self.report({'INFO'}, f"已存在手捩骨骼: {', '.join(existing_twist_bones)}，跳过操作")
            bpy.ops.object.mode_set(mode='OBJECT')
            return {'CANCELLED'}

        twist_bones_def = [
            ("左ひじ", ["左手捩", "左手捩1", "左手捩2", "左手捩3"]),
            ("右ひじ", ["右手捩", "右手捩1", "右手捩2", "右手捩3"])
        ]

        created_bones = {'左腕': [], '右腕': []}

        for bone_name, twist_names in twist_bones_def:
            if bone_name not in edit_bones:
                continue

            base_bone = edit_bones[bone_name]
            children_bones = [child for child in edit_bones if child.parent == base_bone]
            bone_head = base_bone.head
            bone_tail = base_bone.tail
            bone_vector = bone_tail - bone_head

            twist_bones = []
            for i, twist_name in enumerate(twist_names):
                twist_bone = edit_bones.new(twist_name)

                if i == 0:
                    t = 0.6
                    twist_head = bone_head + bone_vector * t
                    twist_tail = bone_head + bone_vector * 1.0
                    twist_bone.head = twist_head
                    twist_bone.tail = twist_tail
                    twist_bone.roll = base_bone.roll
                else:
                    t = i * 0.2
                    twist_head = bone_head + bone_vector * t
                    twist_bone.head = twist_head
                    twist_bone.tail = twist_head + Vector((0, 0, 0.08))
                    twist_bone.roll = 0.0

                twist_bone.use_connect = False
                twist_bones.append(twist_bone)
                created_bones['左腕' if '左' in bone_name else '右腕'].append(twist_name)

            for i, twist_bone in enumerate(twist_bones):
                if i > 0:
                    if len(twist_bones) > 3:
                        twist2_head = twist_bones[2].head
                        twist3_head = twist_bones[3].head
                        shadow_head = (twist2_head + twist3_head) / 2
                    else:
                        shadow_head = twist_bones[2].head if len(twist_bones) > 2 else twist_bone.head

                    shadow_bone_name = f"_shadow_{twist_bone.name}"
                    shadow_bone = edit_bones.new(shadow_bone_name)
                    shadow_bone.head = shadow_head
                    shadow_bone.tail = shadow_head + Vector((0, 0, 0.08))
                    shadow_bone.parent = base_bone
                    shadow_bone.use_connect = False
                    shadow_bone.roll = 0.0
                    shadow_bone.hide = True

                    dummy_bone_name = f"_dummy_{twist_bone.name}"
                    dummy_bone = edit_bones.new(dummy_bone_name)
                    dummy_bone.head = shadow_bone.head
                    dummy_bone.tail = shadow_bone.tail
                    dummy_bone.roll = 0.0
                    dummy_bone.hide = True

                    main_twist_name = twist_bone.name.replace("1", "").replace("2", "").replace("3", "")
                    if main_twist_name in edit_bones:
                        dummy_bone.parent = edit_bones[main_twist_name]
                    else:
                        dummy_bone.parent = base_bone
                    dummy_bone.use_connect = False

            for twist_bone in twist_bones:
                twist_bone.parent = base_bone

            if twist_bones:
                for child in children_bones:
                    original_head = child.head.copy()
                    original_tail = child.tail.copy()
                    child.parent = twist_bones[0]
                    child.use_connect = False
                    child.head = original_head
                    child.tail = original_tail

        bpy.ops.object.mode_set(mode='OBJECT')

        for side in ['左', '右']:
            for i in range(1, 4):
                shadow_bone_name = f"_shadow_{side}手捩{i}"
                dummy_bone_name = f"_dummy_{side}手捩{i}"

                if shadow_bone_name in obj.pose.bones:
                    shadow_pose_bone = obj.pose.bones[shadow_bone_name]
                    shadow_pose_bone.is_mmd_shadow_bone = True
                    shadow_pose_bone.mmd_shadow_bone_type = "SHADOW"

                if dummy_bone_name in obj.pose.bones:
                    dummy_pose_bone = obj.pose.bones[dummy_bone_name]
                    dummy_pose_bone.is_mmd_shadow_bone = True
                    dummy_pose_bone.mmd_shadow_bone_type = "DUMMY"

        self.setup_hand_twist_constraints(obj)

        for side in ['左腕', '右腕']:
            if created_bones[side]:
                add_bones_to_collection(obj, created_bones[side], side)

        self.report({'INFO'}, "已添加手捩骨骼")
        return {'FINISHED'}

    def setup_hand_twist_constraints(self, obj):
        pose_bones = obj.pose.bones

        for bone in pose_bones:
            if "手捩" in bone.name:
                bone.lock_location = (True, True, True)
                bone.lock_rotation = (True, False, True)

        for side in ['左', '右']:
            for i in range(1, 4):
                twist_bone_name = f"{side}手捩{i}"
                if twist_bone_name in pose_bones:
                    twist_bone = pose_bones[twist_bone_name]
                    twist_bone.mmd_bone.has_additional_rotation = True
                    twist_bone.mmd_bone.additional_transform_bone = f"_shadow_{side}手捩{i}"

                    for constraint in list(twist_bone.constraints):
                        if constraint.name == "mmd_additional_rotation":
                            twist_bone.constraints.remove(constraint)

                    transform_constraint = twist_bone.constraints.new('TRANSFORM')
                    transform_constraint.name = "mmd_additional_rotation"
                    transform_constraint.target = obj
                    transform_constraint.subtarget = f"_shadow_{side}手捩{i}"
                    transform_constraint.influence = 1.0
                    transform_constraint.use_motion_extrapolate = True
                    transform_constraint.owner_space = 'LOCAL'
                    transform_constraint.target_space = 'LOCAL'
                    transform_constraint.map_from = 'ROTATION'
                    transform_constraint.map_to = 'ROTATION'
                    transform_constraint.from_rotation_mode = 'XYZ'
                    transform_constraint.to_euler_order = 'XYZ'
                    transform_constraint.mix_mode_rot = 'AFTER'

                    transform_constraint.from_min_x_rot = math.radians(-180.0)
                    transform_constraint.from_min_y_rot = math.radians(-180.0)
                    transform_constraint.from_min_z_rot = math.radians(-180.0)
                    transform_constraint.from_max_x_rot = math.radians(180.0)
                    transform_constraint.from_max_y_rot = math.radians(180.0)
                    transform_constraint.from_max_z_rot = math.radians(180.0)

                    if i == 1:
                        limit = 45.0
                    elif i == 2:
                        limit = 90.0
                    else:
                        limit = 135.0

                    transform_constraint.to_min_x_rot = math.radians(-limit)
                    transform_constraint.to_min_y_rot = math.radians(-limit)
                    transform_constraint.to_min_z_rot = math.radians(-limit)
                    transform_constraint.to_max_x_rot = math.radians(limit)
                    transform_constraint.to_max_y_rot = math.radians(limit)
                    transform_constraint.to_max_z_rot = math.radians(limit)

        for side in ['左', '右']:
            for i in range(1, 4):
                shadow_bone_name = f"_shadow_{side}手捩{i}"
                if shadow_bone_name in pose_bones:
                    shadow_bone = pose_bones[shadow_bone_name]
                    for constraint in list(shadow_bone.constraints):
                        if constraint.name == "mmd_tools_at_dummy":
                            shadow_bone.constraints.remove(constraint)
                    copy_constraint = shadow_bone.constraints.new('COPY_TRANSFORMS')
                    copy_constraint.name = "mmd_tools_at_dummy"
                    copy_constraint.target = obj
                    copy_constraint.subtarget = f"_dummy_{side}手捩{i}"
                    copy_constraint.influence = 1.0
                    copy_constraint.owner_space = 'POSE'
                    copy_constraint.target_space = 'POSE'


class OBJECT_OT_add_shoulder_p_bones(bpy.types.Operator):
    """添加MMD肩P骨骼"""
    bl_idname = "object.add_shoulder_p_bones"
    bl_label = "添加肩P骨"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        armature = context.active_object
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        if context.mode != 'EDIT_ARMATURE':
            bpy.ops.object.mode_set(mode='EDIT')

        edit_bones = armature.data.edit_bones

        existing_shoulder_p_bones = []
        for bone in edit_bones:
            if '肩P' in bone.name:
                existing_shoulder_p_bones.append(bone.name)

        if existing_shoulder_p_bones:
            self.report({'INFO'}, f"已存在肩P骨骼: {', '.join(existing_shoulder_p_bones)}，跳过操作")
            bpy.ops.object.mode_set(mode='OBJECT')
            return {'CANCELLED'}

        shoulder_bones_config = [
            ("右肩", "右肩P", "右肩C", "上半身2", "右肩", "右肩P", "上半身2"),
            ("左肩", "左肩P", "左肩C", "上半身2", "左肩", "左肩P", "上半身2"),
        ]

        created_bones = []

        for original_name, p_name, c_name, p_parent_name, c_parent_name, dummy_parent_name, shadow_parent_name in shoulder_bones_config:
            if original_name not in edit_bones:
                continue

            original_bone = edit_bones[original_name]
            head_pos = original_bone.head.copy()
            tail_pos = original_bone.tail.copy()
            original_parent = original_bone.parent

            p_parent_bone = edit_bones.get(p_parent_name) if p_parent_name else original_parent

            p_bone = edit_bones.new(p_name)
            p_bone.head = head_pos
            up_vector = Vector((0, 0, 0.08))
            p_bone.tail = head_pos + up_vector
            created_bones.append(p_name)

            if p_parent_bone:
                p_bone.parent = p_parent_bone
            else:
                p_bone.parent = original_parent
            p_bone.use_connect = False

            c_bone = edit_bones.new(c_name)
            c_bone.head = tail_pos
            c_bone.tail = tail_pos + up_vector
            created_bones.append(c_name)

            c_parent_bone = edit_bones.get(c_parent_name) if c_parent_name else original_bone
            if c_parent_bone:
                c_bone.parent = c_parent_bone
            else:
                c_bone.parent = original_bone
            c_bone.use_connect = False

            dummy_bone_name = f"_dummy_{c_name}"
            dummy_bone = edit_bones.new(dummy_bone_name)
            dummy_bone.head = head_pos
            dummy_bone.tail = head_pos + up_vector
            dummy_bone.hide = True

            dummy_parent_bone = edit_bones.get(dummy_parent_name) if dummy_parent_name else p_bone
            if dummy_parent_bone:
                dummy_bone.parent = dummy_parent_bone
            else:
                dummy_bone.parent = p_bone
            dummy_bone.use_connect = False

            shadow_bone_name = f"_shadow_{c_name}"
            shadow_bone = edit_bones.new(shadow_bone_name)
            shadow_bone.head = head_pos
            shadow_bone.tail = head_pos + up_vector
            shadow_bone.hide = True

            shadow_parent_bone = edit_bones.get(shadow_parent_name) if shadow_parent_name else p_parent_bone
            if shadow_parent_bone:
                shadow_bone.parent = shadow_parent_bone
            else:
                shadow_bone.parent = p_parent_bone
            shadow_bone.use_connect = False

            original_bone.parent = p_bone
            original_bone.use_connect = False

            wrist_bone_name = "右腕" if original_name == "右肩" else "左腕"
            if wrist_bone_name in edit_bones:
                wrist_bone = edit_bones[wrist_bone_name]
                original_wrist_head = wrist_bone.head.copy()
                original_wrist_tail = wrist_bone.tail.copy()
                wrist_bone.parent = c_bone
                wrist_bone.use_connect = False
                wrist_bone.head = original_wrist_head
                wrist_bone.tail = original_wrist_tail

        bpy.ops.object.mode_set(mode='POSE')

        for c_name in ["右肩C", "左肩C"]:
            shadow_bone_name = f"_shadow_{c_name}"
            dummy_bone_name = f"_dummy_{c_name}"

            if shadow_bone_name in armature.pose.bones:
                shadow_pose_bone = armature.pose.bones[shadow_bone_name]
                shadow_pose_bone.is_mmd_shadow_bone = True
                shadow_pose_bone.mmd_shadow_bone_type = "SHADOW"

            if dummy_bone_name in armature.pose.bones:
                dummy_pose_bone = armature.pose.bones[dummy_bone_name]
                dummy_pose_bone.is_mmd_shadow_bone = True
                dummy_pose_bone.mmd_shadow_bone_type = "DUMMY"

            if c_name in armature.pose.bones:
                c_pose_bone = armature.pose.bones[c_name]
                c_pose_bone.lock_location = (True, True, True)
                c_pose_bone.mmd_bone.has_additional_rotation = True
                c_pose_bone.mmd_bone.additional_transform_bone = shadow_bone_name
                c_pose_bone.mmd_bone.additional_transform_influence = -1.0

                transform_constraint = c_pose_bone.constraints.new('TRANSFORM')
                transform_constraint.name = "mmd_additional_rotation"
                transform_constraint.target = armature
                transform_constraint.subtarget = shadow_bone_name
                transform_constraint.influence = 1.0
                transform_constraint.use_motion_extrapolate = True
                transform_constraint.owner_space = 'LOCAL'
                transform_constraint.target_space = 'LOCAL'
                transform_constraint.map_from = 'ROTATION'
                transform_constraint.map_to = 'ROTATION'
                transform_constraint.from_rotation_mode = 'ZYX'
                transform_constraint.to_euler_order = 'XYZ'
                transform_constraint.mix_mode_rot = 'AFTER'

                transform_constraint.from_min_x_rot = math.radians(-180.0)
                transform_constraint.from_min_y_rot = math.radians(-180.0)
                transform_constraint.from_min_z_rot = math.radians(-180.0)
                transform_constraint.from_max_x_rot = math.radians(180.0)
                transform_constraint.from_max_y_rot = math.radians(180.0)
                transform_constraint.from_max_z_rot = math.radians(180.0)
                transform_constraint.to_min_x_rot = math.radians(180.0)
                transform_constraint.to_min_y_rot = math.radians(180.0)
                transform_constraint.to_min_z_rot = math.radians(180.0)
                transform_constraint.to_max_x_rot = math.radians(-180.0)
                transform_constraint.to_max_y_rot = math.radians(-180.0)
                transform_constraint.to_max_z_rot = math.radians(-180.0)

                if shadow_bone_name in armature.pose.bones:
                    shadow_bone = armature.pose.bones[shadow_bone_name]
                    for constraint in list(shadow_bone.constraints):
                        if constraint.name == "mmd_tools_at_dummy":
                            shadow_bone.constraints.remove(constraint)
                    shadow_constraint = shadow_bone.constraints.new('COPY_TRANSFORMS')
                    shadow_constraint.name = "mmd_tools_at_dummy"
                    shadow_constraint.target = armature
                    shadow_constraint.subtarget = dummy_bone_name
                    shadow_constraint.influence = 1.0
                    shadow_constraint.owner_space = 'POSE'
                    shadow_constraint.target_space = 'POSE'

        bpy.ops.object.mode_set(mode='OBJECT')
        self.report({'INFO'}, f"已添加 {len(shoulder_bones_config)} 组肩P骨骼")
        return {'FINISHED'}