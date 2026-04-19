import bpy
import math

def find_root_object(obj):
    """查找模型的根对象"""
    while obj is not None and getattr(obj, 'mmd_type', None) != "ROOT":
        obj = obj.parent
    return obj


def find_armature_object(root_object):
    """查找模型的骨架对象"""
    if root_object is None:
        return None
    for o in root_object.children:
        if o.type == "ARMATURE":
            return o
    return None


def get_next_rigid_body_number(root_object):
    """获取下一个刚体编号"""
    max_num = 0
    
    def process_objects(parent_obj):
        nonlocal max_num
        for child in parent_obj.children:
            if hasattr(child, 'mmd_type') and child.mmd_type == 'RIGID_BODY':
                name = child.name
                if '_' in name:
                    try:
                        num = int(name.split('_')[0])
                        if num > max_num:
                            max_num = num
                    except ValueError:
                        pass
            process_objects(child)
    
    process_objects(root_object)
    return max_num + 1


def get_next_joint_number(root_object):
    """获取下一个关节编号"""
    max_num = 0
    
    def process_objects(parent_obj):
        nonlocal max_num
        for child in parent_obj.children:
            if hasattr(child, 'mmd_type') and child.mmd_type == 'JOINT':
                name = child.name
                if '_' in name:
                    try:
                        num = int(name.split('_')[0])
                        if num > max_num:
                            max_num = num
                    except ValueError:
                        pass
            process_objects(child)
    
    process_objects(root_object)
    return max_num + 1


def find_or_create_rigid_group(context, root_object):
    """查找或创建rigidbodies层级"""
    if root_object is None:
        return None
    for o in root_object.children:
        if o.type == "EMPTY" and getattr(o, 'mmd_type', None) == "RIGID_GRP_OBJ":
            return o
    rigid_group = bpy.data.objects.new(name="rigidbodies", object_data=None)
    rigid_group.empty_display_type = 'CUBE'
    rigid_group.empty_display_size = 0.01
    rigid_group.parent = root_object
    rigid_group.mmd_type = "RIGID_GRP_OBJ"
    context.scene.collection.objects.link(rigid_group)
    return rigid_group


def find_or_create_joint_group(context, root_object):
    """查找或创建joints层级"""
    if root_object is None:
        return None
    for o in root_object.children:
        if o.type == "EMPTY" and getattr(o, 'mmd_type', None) == "JOINT_GRP_OBJ":
            return o
    joint_group = bpy.data.objects.new(name="joints", object_data=None)
    joint_group.empty_display_type = 'CUBE'
    joint_group.empty_display_size = 0.01
    joint_group.parent = root_object
    joint_group.mmd_type = "JOINT_GRP_OBJ"
    context.scene.collection.objects.link(joint_group)
    return joint_group


def create_capsule_mesh(mesh, radius, height):
    """创建胶囊形状的网格（简化版，允许重叠）"""
    import bmesh

    bm = bmesh.new()
    segments = 8
    
    top_center = (0, 0, height)
    bottom_center = (0, 0, -height)
    
    def create_sphere(center, r, segments):
        verts = []
        for i in range(segments + 1):
            phi = math.pi * i / segments
            ring = []
            for j in range(segments):
                theta = 2 * math.pi * j / segments
                x = center[0] + r * math.sin(phi) * math.cos(theta)
                y = center[1] + r * math.sin(phi) * math.sin(theta)
                z = center[2] + r * math.cos(phi)
                v = bm.verts.new((x, y, z))
                ring.append(v)
            verts.append(ring)
        return verts
    
    top_sphere = create_sphere(top_center, radius, segments)
    bottom_sphere = create_sphere(bottom_center, radius, segments)
    
    for ring_idx in range(len(top_sphere) - 1):
        for i in range(segments):
            next_i = (i + 1) % segments
            v1 = top_sphere[ring_idx][i]
            v2 = top_sphere[ring_idx][next_i]
            v3 = top_sphere[ring_idx + 1][next_i]
            v4 = top_sphere[ring_idx + 1][i]
            bm.faces.new([v1, v2, v3, v4])
    
    for ring_idx in range(len(bottom_sphere) - 1):
        for i in range(segments):
            next_i = (i + 1) % segments
            v1 = bottom_sphere[ring_idx][i]
            v2 = bottom_sphere[ring_idx][next_i]
            v3 = bottom_sphere[ring_idx + 1][next_i]
            v4 = bottom_sphere[ring_idx + 1][i]
            bm.faces.new([v1, v2, v3, v4])

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


class AddBoneRigidBodyOperator(bpy.types.Operator):
    '''为选中的骨骼生成基础刚体（骨骼追踪）'''
    bl_idname = "object.add_bone_rigid_body"
    bl_label = "生成骨骼刚体"
    bl_options = {'REGISTER', 'UNDO'}

    collision_group_number: bpy.props.IntProperty(
        name="碰撞组",
        description="刚体碰撞组（0-15）",
        min=0,
        max=15,
        default=0
    )

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.mode not in ['EDIT', 'POSE']:
            return False
        if obj.type != 'ARMATURE':
            return False
        if obj.mode == 'EDIT':
            return len(context.selected_bones) > 0 or len(context.selected_editable_bones) > 0
        elif obj.mode == 'POSE':
            return len(context.selected_pose_bones) > 0
        return False

    def execute(self, context):
        obj = context.active_object
        if obj is None or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个ARMATURE对象")
            return {'CANCELLED'}

        root_object = find_root_object(obj)
        if root_object is None:
            self.report({'ERROR'}, "未找到模型的根对象")
            return {'CANCELLED'}

        rigid_group = find_or_create_rigid_group(context, root_object)
        if rigid_group is None:
            self.report({'ERROR'}, "无法创建rigidbodies层级")
            return {'CANCELLED'}

        selected_bones = []
        if obj.mode == 'EDIT':
            selected_bones = list(context.selected_editable_bones)
        elif obj.mode == 'POSE':
            selected_bones = list(context.selected_pose_bones)

        if len(selected_bones) == 0:
            self.report({'WARNING'}, "未选中任何骨骼")
            return {'CANCELLED'}

        created_rigids = []
        armature = obj.data

        next_rigid_num = get_next_rigid_body_number(root_object)

        for bone in selected_bones:
            bone_name = bone.name

            if obj.mode == 'EDIT':
                head = bone.head
                tail = bone.tail
                rotation = bone.matrix.to_euler('YXZ')
                rotation.rotate_axis('X', math.pi / 2)
                bone_length = bone.length
            else:
                pose_bone = obj.pose.bones[bone_name]
                head = pose_bone.head
                tail = pose_bone.tail
                rotation = pose_bone.matrix.to_euler('YXZ')
                rotation.rotate_axis('X', math.pi / 2)
                bone_length = pose_bone.length

            bone_direction = (tail - head).normalized()
            center = (head + tail) / 2 + bone_direction * (bone_length * 0.05)

            radius = bone_length * 0.3
            height = bone_length * 0.55

            mesh_name = f"{next_rigid_num}_Rigid_{bone_name}"
            mesh = bpy.data.meshes.new(name=mesh_name)
            create_capsule_mesh(mesh, radius, height)

            rigid_obj = bpy.data.objects.new(name=mesh_name, object_data=mesh)
            rigid_obj.location = center
            rigid_obj.rotation_euler = rotation
            rigid_obj.parent = rigid_group
            rigid_obj.mmd_type = "RIGID_BODY"
            rigid_obj.rotation_mode = "YXZ"

            rigid_obj.show_transparent = True
            rigid_obj.hide_render = True

            if rigid_group.users_collection:
                for coll in rigid_group.users_collection:
                    coll.objects.link(rigid_obj)

            with context.temp_override(object=rigid_obj):
                bpy.ops.rigidbody.object_add(type='ACTIVE')

            mmd_rigid = rigid_obj.mmd_rigid
            mmd_rigid.name_j = bone_name
            mmd_rigid.name_e = bone_name
            mmd_rigid.type = str(2)  # MODE_DYNAMIC_BONE = 2
            mmd_rigid.shape = "CAPSULE"
            mmd_rigid.collision_group_number = self.collision_group_number
            mmd_rigid.bone = bone_name
            mmd_rigid.size = (radius, height, 0)

            mmd_rigid.collision_group_mask = [False] * 16

            rb = rigid_obj.rigid_body
            rb.mass = 1.0
            rb.friction = 0.5
            rb.linear_damping = 0.5
            rb.angular_damping = 0.5
            rb.restitution = 0.0

            if "mmd_tools_rigid_parent" not in rigid_obj.constraints:
                bone_constraint = rigid_obj.constraints.new(type='CHILD_OF')
                bone_constraint.name = "mmd_tools_rigid_parent"
                bone_constraint.target = obj
                bone_constraint.subtarget = bone_name
                bone_constraint.mute = True

            created_rigids.append(rigid_obj)
            next_rigid_num += 1

        for rigid in created_rigids:
            rigid.select_set(True)
        if created_rigids:
            context.view_layer.objects.active = created_rigids[0]

        self.report({'INFO'}, f"已为 {len(created_rigids)} 个骨骼生成刚体")
        return {'FINISHED'}


class AddPhysicsRigidBodyOperator(bpy.types.Operator):
    '''为选中的骨骼生成物理演算刚体和关节'''
    bl_idname = "object.add_physics_rigid_body"
    bl_label = "生成选中骨骼的基础刚体-物理演算"
    bl_options = {'REGISTER', 'UNDO'}

    collision_group_number: bpy.props.IntProperty(
        name="碰撞组",
        description="刚体碰撞组（0-15）",
        min=0,
        max=15,
        default=0
    )

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.mode not in ['EDIT', 'POSE']:
            return False
        if obj.type != 'ARMATURE':
            return False
        if obj.mode == 'EDIT':
            return len(context.selected_editable_bones) > 0
        elif obj.mode == 'POSE':
            return len(context.selected_pose_bones) > 0
        return False

    def execute(self, context):
        obj = context.active_object
        if obj is None or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个ARMATURE对象")
            return {'CANCELLED'}

        root_object = find_root_object(obj)
        if root_object is None:
            self.report({'ERROR'}, "未找到模型的根对象")
            return {'CANCELLED'}

        rigid_group = find_or_create_rigid_group(context, root_object)
        if rigid_group is None:
            self.report({'ERROR'}, "无法创建rigidbodies层级")
            return {'CANCELLED'}

        joint_group = find_or_create_joint_group(context, root_object)
        if joint_group is None:
            self.report({'ERROR'}, "无法创建joints层级")
            return {'CANCELLED'}

        selected_bones = []
        if obj.mode == 'EDIT':
            selected_bones = list(context.selected_editable_bones)
        elif obj.mode == 'POSE':
            selected_bones = list(context.selected_pose_bones)

        if len(selected_bones) == 0:
            self.report({'WARNING'}, "未选中任何骨骼")
            return {'CANCELLED'}

        created_rigids = {}
        created_joints = []

        next_rigid_num = get_next_rigid_body_number(root_object)
        next_joint_num = get_next_joint_number(root_object)

        for bone in selected_bones:
            bone_name = bone.name

            if obj.mode == 'EDIT':
                head = bone.head
                tail = bone.tail
                rotation = bone.matrix.to_euler('YXZ')
                rotation.rotate_axis('X', math.pi / 2)
                bone_length = bone.length
            else:
                pose_bone = obj.pose.bones[bone_name]
                head = pose_bone.head
                tail = pose_bone.tail
                rotation = pose_bone.matrix.to_euler('YXZ')
                rotation.rotate_axis('X', math.pi / 2)
                bone_length = pose_bone.length

            bone_direction = (tail - head).normalized()
            center = (head + tail) / 2 + bone_direction * (bone_length * 0.05)

            radius = bone_length * 0.3
            height = bone_length * 0.55

            mesh_name = f"{next_rigid_num}_Rigid_{bone_name}"
            mesh = bpy.data.meshes.new(name=mesh_name)
            create_capsule_mesh(mesh, radius, height)

            rigid_obj = bpy.data.objects.new(name=mesh_name, object_data=mesh)
            rigid_obj.location = center
            rigid_obj.rotation_euler = rotation
            rigid_obj.parent = rigid_group
            rigid_obj.mmd_type = "RIGID_BODY"
            rigid_obj.rotation_mode = "YXZ"

            rigid_obj.show_transparent = True
            rigid_obj.hide_render = True

            if rigid_group.users_collection:
                for coll in rigid_group.users_collection:
                    coll.objects.link(rigid_obj)

            with context.temp_override(object=rigid_obj):
                bpy.ops.rigidbody.object_add(type='ACTIVE')

            mmd_rigid = rigid_obj.mmd_rigid
            mmd_rigid.name_j = bone_name
            mmd_rigid.name_e = bone_name
            mmd_rigid.type = str(1)
            mmd_rigid.shape = "CAPSULE"
            mmd_rigid.collision_group_number = self.collision_group_number
            mmd_rigid.bone = bone_name
            mmd_rigid.size = (radius, height, 0)

            mmd_rigid.collision_group_mask = [False] * 16

            rb = rigid_obj.rigid_body
            rb.mass = 1.0
            rb.friction = 0.5
            rb.linear_damping = 0.9
            rb.angular_damping = 0.9
            rb.restitution = 0.0

            if "mmd_tools_rigid_parent" not in rigid_obj.constraints:
                constraint = rigid_obj.constraints.new(type='CHILD_OF')
                constraint.name = "mmd_tools_rigid_parent"
                constraint.target = obj
                constraint.subtarget = bone_name
                constraint.mute = True

            created_rigids[bone_name] = rigid_obj
            next_rigid_num += 1

        next_joint_num = get_next_joint_number(root_object)

        if created_rigids:
            first_rigid = list(created_rigids.values())[0]
            first_bone_name = first_rigid.mmd_rigid.bone if hasattr(first_rigid, 'mmd_rigid') and first_rigid.mmd_rigid.bone else first_rigid.name.replace("Rigid_", "")
            joint_name = f"{next_joint_num}_J_{first_bone_name}"
            
            joint_obj = bpy.data.objects.new(name=joint_name, object_data=None)
            joint_obj.location = first_rigid.location.copy()
            joint_obj.parent = joint_group
            joint_obj.mmd_type = "JOINT"
            joint_obj.rotation_mode = "YXZ"
            joint_obj.empty_display_type = 'ARROWS'
            joint_obj.empty_display_size = 0.05
            joint_obj.hide_render = True

            if joint_group.users_collection:
                for coll in joint_group.users_collection:
                    coll.objects.link(joint_obj)

            context.view_layer.objects.active = joint_obj
            with context.temp_override(object=joint_obj):
                bpy.ops.rigidbody.constraint_add(type="GENERIC_SPRING")

            rbc = joint_obj.rigid_body_constraint
            rbc.disable_collisions = False

            rbc.object1 = None
            rbc.object2 = first_rigid

            rbc.use_limit_lin_x = True
            rbc.use_limit_lin_y = True
            rbc.use_limit_lin_z = True
            rbc.limit_lin_x_lower = 0
            rbc.limit_lin_x_upper = 0
            rbc.limit_lin_y_lower = 0
            rbc.limit_lin_y_upper = 0
            rbc.limit_lin_z_lower = 0
            rbc.limit_lin_z_upper = 0

            rbc.use_limit_ang_x = True
            rbc.use_limit_ang_y = True
            rbc.use_limit_ang_z = True
            rbc.limit_ang_x_lower = 0
            rbc.limit_ang_x_upper = 0
            rbc.limit_ang_y_lower = 0
            rbc.limit_ang_y_upper = 0
            rbc.limit_ang_z_lower = 0
            rbc.limit_ang_z_upper = 0

            rbc.use_spring_x = True
            rbc.use_spring_y = True
            rbc.use_spring_z = True
            rbc.use_spring_ang_x = True
            rbc.use_spring_ang_y = True
            rbc.use_spring_ang_z = True

            rbc.spring_stiffness_x = 700
            rbc.spring_stiffness_y = 700
            rbc.spring_stiffness_z = 700
            rbc.spring_stiffness_ang_x = 700
            rbc.spring_stiffness_ang_y = 700
            rbc.spring_stiffness_ang_z = 700

            rbc.spring_damping_x = 10
            rbc.spring_damping_y = 10
            rbc.spring_damping_z = 10
            rbc.spring_damping_ang_x = 10
            rbc.spring_damping_ang_y = 10
            rbc.spring_damping_ang_z = 10

            joint_obj.mmd_joint.name_j = joint_name
            joint_obj.mmd_joint.name_e = joint_name
            joint_obj.mmd_joint.spring_linear = (0.0001, 0.0001, 0.0001)
            joint_obj.mmd_joint.spring_angular = (0.0001, 0.0001, 0.0001)

            created_joints.append(joint_obj)
            next_joint_num += 1

        for bone in selected_bones:
            bone_name = bone.name
            parent_bone = bone.parent

            if parent_bone and parent_bone.name in created_rigids:
                rigid_a = created_rigids[parent_bone.name]
                rigid_b = created_rigids[bone_name]

                joint_loc = (rigid_a.location + rigid_b.location) / 2

                bone_a_name = rigid_a.mmd_rigid.bone if hasattr(rigid_a, 'mmd_rigid') and rigid_a.mmd_rigid.bone else rigid_a.name.replace("Rigid_", "")
                bone_b_name = rigid_b.mmd_rigid.bone if hasattr(rigid_b, 'mmd_rigid') and rigid_b.mmd_rigid.bone else rigid_b.name.replace("Rigid_", "")
                joint_name = f"{next_joint_num}_J_{bone_a_name}_{bone_b_name}"

                joint_obj = bpy.data.objects.new(name=joint_name, object_data=None)
                joint_obj.location = joint_loc
                joint_obj.parent = joint_group
                joint_obj.mmd_type = "JOINT"
                joint_obj.rotation_mode = "YXZ"
                joint_obj.empty_display_type = 'ARROWS'
                joint_obj.empty_display_size = 0.05
                joint_obj.hide_render = True

                if joint_group.users_collection:
                    for coll in joint_group.users_collection:
                        coll.objects.link(joint_obj)

                context.view_layer.objects.active = joint_obj
                with context.temp_override(object=joint_obj):
                    bpy.ops.rigidbody.constraint_add(type="GENERIC_SPRING")

                rbc = joint_obj.rigid_body_constraint
                rbc.disable_collisions = False

                rbc.object1 = rigid_a
                rbc.object2 = rigid_b

                rbc.use_limit_lin_x = True
                rbc.use_limit_lin_y = True
                rbc.use_limit_lin_z = True
                rbc.limit_lin_x_lower = 0
                rbc.limit_lin_x_upper = 0
                rbc.limit_lin_y_lower = 0
                rbc.limit_lin_y_upper = 0
                rbc.limit_lin_z_lower = 0
                rbc.limit_lin_z_upper = 0

                rbc.use_limit_ang_x = True
                rbc.use_limit_ang_y = True
                rbc.use_limit_ang_z = True
                rbc.limit_ang_x_lower = 0
                rbc.limit_ang_x_upper = 0
                rbc.limit_ang_y_lower = 0
                rbc.limit_ang_y_upper = 0
                rbc.limit_ang_z_lower = 0
                rbc.limit_ang_z_upper = 0

                rbc.use_spring_x = True
                rbc.use_spring_y = True
                rbc.use_spring_z = True
                rbc.use_spring_ang_x = True
                rbc.use_spring_ang_y = True
                rbc.use_spring_ang_z = True

                rbc.spring_stiffness_x = 700
                rbc.spring_stiffness_y = 700
                rbc.spring_stiffness_z = 700
                rbc.spring_stiffness_ang_x = 700
                rbc.spring_stiffness_ang_y = 700
                rbc.spring_stiffness_ang_z = 700

                rbc.spring_damping_x = 10
                rbc.spring_damping_y = 10
                rbc.spring_damping_z = 10
                rbc.spring_damping_ang_x = 10
                rbc.spring_damping_ang_y = 10
                rbc.spring_damping_ang_z = 10

                joint_obj.mmd_joint.name_j = joint_name
                joint_obj.mmd_joint.name_e = joint_name
                joint_obj.mmd_joint.spring_linear = (0.0001, 0.0001, 0.0001)
                joint_obj.mmd_joint.spring_angular = (0.0001, 0.0001, 0.0001)

                created_joints.append(joint_obj)
                next_joint_num += 1

        for rigid in created_rigids.values():
            rigid.select_set(True)
        for joint in created_joints:
            joint.select_set(True)

        self.report({'INFO'}, f"已生成 {len(created_rigids)} 个刚体和 {len(created_joints)} 个关节")
        return {'FINISHED'}


class AddJointBetweenRigidsOperator(bpy.types.Operator):
    '''在两个选中刚体之间生成关节'''
    bl_idname = "object.add_joint_between_rigids"
    bl_label = "追加两刚体之间的关节"
    bl_options = {'REGISTER', 'UNDO'}

    location_type: bpy.props.EnumProperty(
        name="关节位置",
        description="关节位置选择",
        items=[
            ("FIRST", "首选刚体中心", ""),
            ("SECOND", "末选刚体中心", ""),
            ("CENTER", "两刚体中心", ""),
        ],
        default='CENTER',
    )

    @classmethod
    def poll(cls, context):
        selected_rigids = [obj for obj in context.selected_objects if obj.mmd_type == "RIGID_BODY"]
        return len(selected_rigids) == 2

    def execute(self, context):
        selected_rigids = [obj for obj in context.selected_objects if obj.mmd_type == "RIGID_BODY"]

        if len(selected_rigids) != 2:
            self.report({'ERROR'}, "请选中两个刚体")
            return {'CANCELLED'}

        rigid_a = selected_rigids[0]
        rigid_b = selected_rigids[1]

        if self.location_type == 'FIRST':
            joint_loc = rigid_a.location.copy()
        elif self.location_type == 'SECOND':
            joint_loc = rigid_b.location.copy()
        else:
            joint_loc = (rigid_a.location + rigid_b.location) / 2

        root_object = find_root_object(rigid_a)
        if root_object is None:
            self.report({'ERROR'}, "未找到根对象")
            return {'CANCELLED'}

        joint_group = find_or_create_joint_group(context, root_object)
        if joint_group is None:
            self.report({'ERROR'}, "无法创建关节层级")
            return {'CANCELLED'}

        next_joint_num = get_next_joint_number(root_object)

        bone_a_name = rigid_a.mmd_rigid.bone if hasattr(rigid_a, 'mmd_rigid') and rigid_a.mmd_rigid.bone else rigid_a.name.replace("Rigid_", "")
        bone_b_name = rigid_b.mmd_rigid.bone if hasattr(rigid_b, 'mmd_rigid') and rigid_b.mmd_rigid.bone else rigid_b.name.replace("Rigid_", "")
        joint_name = f"{next_joint_num}_J_{bone_a_name}_{bone_b_name}"

        joint_obj = bpy.data.objects.new(name=joint_name, object_data=None)
        joint_obj.location = joint_loc
        joint_obj.parent = joint_group
        joint_obj.mmd_type = "JOINT"
        joint_obj.rotation_mode = "YXZ"
        joint_obj.empty_display_type = 'ARROWS'
        joint_obj.empty_display_size = 0.05
        joint_obj.hide_render = True

        if joint_group.users_collection:
            for coll in joint_group.users_collection:
                coll.objects.link(joint_obj)

        context.view_layer.objects.active = joint_obj
        with context.temp_override(object=joint_obj):
            bpy.ops.rigidbody.constraint_add(type="GENERIC_SPRING")

        rbc = joint_obj.rigid_body_constraint
        rbc.disable_collisions = False

        rbc.object1 = rigid_a
        rbc.object2 = rigid_b

        rbc.use_limit_lin_x = True
        rbc.use_limit_lin_y = True
        rbc.use_limit_lin_z = True
        rbc.limit_lin_x_lower = 0
        rbc.limit_lin_x_upper = 0
        rbc.limit_lin_y_lower = 0
        rbc.limit_lin_y_upper = 0
        rbc.limit_lin_z_lower = 0
        rbc.limit_lin_z_upper = 0

        joint_obj.mmd_joint.name_j = joint_name
        joint_obj.mmd_joint.name_e = joint_name
        joint_obj.mmd_joint.spring_linear = (9.999999e-05, 9.999999e-05, 9.999999e-05)
        joint_obj.mmd_joint.spring_angular = (9.999999e-05, 9.999999e-05, 9.999999e-05)

        self.report({'INFO'}, f"已生成关节: {joint_name}")
        return {'FINISHED'}


class BatchEditRigidBodyOperator(bpy.types.Operator):
    '''批量编辑多个刚体的属性'''
    bl_idname = "object.batch_edit_rigid_body"
    bl_label = "批量编辑刚体"
    bl_options = {'REGISTER', 'UNDO'}

    shape: bpy.props.EnumProperty(
        name="形状",
        description="刚体形状",
        items=[
            ("SPHERE", "球形", ""),
            ("BOX", "方形", ""),
            ("CAPSULE", "胶囊", ""),
        ],
    )

    mass: bpy.props.FloatProperty(
        name="质量",
        description="刚体质量",
        min=0.001,
        default=1.0,
    )

    friction: bpy.props.FloatProperty(
        name="摩擦系数",
        description="摩擦系数",
        min=0,
        max=1,
        default=0.5,
    )

    linear_damping: bpy.props.FloatProperty(
        name="线性阻尼",
        description="线性阻尼",
        min=0,
        max=1,
        default=0.04,
    )

    angular_damping: bpy.props.FloatProperty(
        name="角度阻尼",
        description="角度阻尼",
        min=0,
        max=1,
        default=0.04,
    )

    size_radius: bpy.props.FloatProperty(
        name="半径",
        description="刚体半径（胶囊/球形）",
        min=0.001,
        default=0.05,
    )

    size_height: bpy.props.FloatProperty(
        name="高度",
        description="刚体高度（胶囊）",
        min=0.001,
        default=0.2,
    )

    size_depth: bpy.props.FloatProperty(
        name="深度",
        description="刚体深度（方形）",
        min=0.001,
        default=0.05,
    )

    collision_group_number: bpy.props.IntProperty(
        name="刚体组",
        description="刚体碰撞组（0-15）",
        min=0,
        max=15,
        default=0,
    )

    collision_group_mask: bpy.props.BoolVectorProperty(
        name="不冲突群组",
        description="不冲突群组掩码",
        size=16,
        default=tuple([False] * 16),
    )

    apply_shape: bpy.props.BoolProperty(
        name="应用形状",
        description="",
        default=False,
    )

    apply_mass: bpy.props.BoolProperty(
        name="应用质量",
        description="",
        default=False,
    )

    apply_friction: bpy.props.BoolProperty(
        name="应用摩擦系数",
        description="",
        default=False,
    )

    apply_linear_damping: bpy.props.BoolProperty(
        name="应用线性阻尼",
        description="",
        default=False,
    )

    apply_angular_damping: bpy.props.BoolProperty(
        name="应用角度阻尼",
        description="",
        default=False,
    )

    apply_size: bpy.props.BoolProperty(
        name="应用尺寸",
        description="",
        default=False,
    )

    apply_collision_group_number: bpy.props.BoolProperty(
        name="应用刚体组",
        description="",
        default=False,
    )

    apply_collision_group_mask: bpy.props.BoolProperty(
        name="应用不冲突群组",
        description="",
        default=False,
    )

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=400)

    def draw(self, context):
        layout = self.layout
        layout.label(text="批量编辑刚体属性", icon='SETTINGS')
        layout.separator()

        col = layout.column(align=True)
        col.prop(self, 'shape')
        col.prop(self, 'mass')
        col.prop(self, 'friction')
        col.prop(self, 'linear_damping')
        col.prop(self, 'angular_damping')

        layout.separator()
        layout.label(text="尺寸参数", icon='OBJECT_DATA')
        col = layout.column(align=True)
        col.prop(self, 'size_radius')
        col.prop(self, 'size_height')
        col.prop(self, 'size_depth')

        layout.separator()
        layout.label(text="刚体组设置", icon='GROUP')
        col = layout.column(align=True)
        col.prop(self, 'collision_group_number')

        layout.separator()
        layout.label(text="不冲突群组掩码", icon='GROUP')
        col = layout.column(align=True)
        for i in range(0, 16, 4):
            row = col.row(align=True)
            for j in range(4):
                idx = i + j
                if idx < 16:
                    row.prop(self, 'collision_group_mask', index=idx, text=str(idx), toggle=1)

        layout.separator()
        layout.label(text="应用选项", icon='CHECKMARK')
        col = layout.column(align=True)

        row = col.row(align=True)
        row.prop(self, 'apply_shape')
        row.prop(self, 'apply_mass')
        row.prop(self, 'apply_friction')

        row = col.row(align=True)
        row.prop(self, 'apply_linear_damping')
        row.prop(self, 'apply_angular_damping')
        row.prop(self, 'apply_size')

        row = col.row(align=True)
        row.prop(self, 'apply_collision_group_number')
        row.prop(self, 'apply_collision_group_mask')

    def execute(self, context):
        selected_rigids = [obj for obj in context.selected_objects if obj.mmd_type == "RIGID_BODY"]

        if len(selected_rigids) == 0:
            self.report({'ERROR'}, "请先选中刚体")
            return {'CANCELLED'}

        for obj in selected_rigids:
            if not hasattr(obj, 'rigid_body') or obj.rigid_body is None:
                continue

            rb = obj.rigid_body

            if self.apply_shape:
                obj.mmd_rigid.shape = self.shape
            if self.apply_mass:
                rb.mass = self.mass
            if self.apply_friction:
                rb.friction = self.friction
            if self.apply_linear_damping:
                rb.linear_damping = self.linear_damping
            if self.apply_angular_damping:
                rb.angular_damping = self.angular_damping

            if self.apply_size:
                if self.shape == "SPHERE":
                    obj.mmd_rigid.size = (self.size_radius, self.size_radius, self.size_radius)
                elif self.shape == "CAPSULE":
                    obj.mmd_rigid.size = (self.size_radius, self.size_height, 0)
                elif self.shape == "BOX":
                    obj.mmd_rigid.size = (self.size_radius, self.size_height, self.size_depth)

            if self.apply_collision_group_number:
                obj.mmd_rigid.collision_group_number = self.collision_group_number

            if self.apply_collision_group_mask and hasattr(obj, 'mmd_rigid'):
                obj.mmd_rigid.collision_group_mask = self.collision_group_mask

        self.report({'INFO'}, f"已批量编辑 {len(selected_rigids)} 个刚体")
        return {'FINISHED'}


class BatchEditJointOperator(bpy.types.Operator):
    '''批量编辑多个关节的属性'''
    bl_idname = "object.batch_edit_joint"
    bl_label = "批量编辑关节"
    bl_options = {'REGISTER', 'UNDO'}

    limit_lin_x_lower: bpy.props.FloatProperty(
        name="X位置下限",
        description="X位置限制下限",
        default=0.0,
    )
    limit_lin_x_upper: bpy.props.FloatProperty(
        name="X位置上限",
        description="X位置限制上限",
        default=0.0,
    )
    limit_lin_y_lower: bpy.props.FloatProperty(
        name="Y位置下限",
        description="Y位置限制下限",
        default=0.0,
    )
    limit_lin_y_upper: bpy.props.FloatProperty(
        name="Y位置上限",
        description="Y位置限制上限",
        default=0.0,
    )
    limit_lin_z_lower: bpy.props.FloatProperty(
        name="Z位置下限",
        description="Z位置限制下限",
        default=0.0,
    )
    limit_lin_z_upper: bpy.props.FloatProperty(
        name="Z位置上限",
        description="Z位置限制上限",
        default=0.0,
    )

    limit_ang_x_lower: bpy.props.FloatProperty(
        name="X旋转下限",
        description="X旋转限制下限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )
    limit_ang_x_upper: bpy.props.FloatProperty(
        name="X旋转上限",
        description="X旋转限制上限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )
    limit_ang_y_lower: bpy.props.FloatProperty(
        name="Y旋转下限",
        description="Y旋转限制下限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )
    limit_ang_y_upper: bpy.props.FloatProperty(
        name="Y旋转上限",
        description="Y旋转限制上限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )
    limit_ang_z_lower: bpy.props.FloatProperty(
        name="Z旋转下限",
        description="Z旋转限制下限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )
    limit_ang_z_upper: bpy.props.FloatProperty(
        name="Z旋转上限",
        description="Z旋转限制上限（角度）",
        default=0.0,
        min=-180.0,
        max=180.0,
        subtype='ANGLE',
    )

    spring_stiffness_x: bpy.props.FloatProperty(
        name="X线性刚度",
        description="X方向线性弹簧刚度",
        min=0.0,
        default=700.0,
    )
    spring_stiffness_y: bpy.props.FloatProperty(
        name="Y线性刚度",
        description="Y方向线性弹簧刚度",
        min=0.0,
        default=700.0,
    )
    spring_stiffness_z: bpy.props.FloatProperty(
        name="Z线性刚度",
        description="Z方向线性弹簧刚度",
        min=0.0,
        default=700.0,
    )

    spring_stiffness_ang_x: bpy.props.FloatProperty(
        name="X角刚度",
        description="X方向角弹簧刚度",
        min=0.0,
        default=700.0,
    )
    spring_stiffness_ang_y: bpy.props.FloatProperty(
        name="Y角刚度",
        description="Y方向角弹簧刚度",
        min=0.0,
        default=700.0,
    )
    spring_stiffness_ang_z: bpy.props.FloatProperty(
        name="Z角刚度",
        description="Z方向角弹簧刚度",
        min=0.0,
        default=700.0,
    )

    spring_damping_x: bpy.props.FloatProperty(
        name="X线性阻尼",
        description="X方向线性弹簧阻尼",
        min=0.0,
        default=10.0,
    )
    spring_damping_y: bpy.props.FloatProperty(
        name="Y线性阻尼",
        description="Y方向线性弹簧阻尼",
        min=0.0,
        default=10.0,
    )
    spring_damping_z: bpy.props.FloatProperty(
        name="Z线性阻尼",
        description="Z方向线性弹簧阻尼",
        min=0.0,
        default=10.0,
    )

    spring_damping_ang_x: bpy.props.FloatProperty(
        name="X角阻尼",
        description="X方向角弹簧阻尼",
        min=0.0,
        default=10.0,
    )
    spring_damping_ang_y: bpy.props.FloatProperty(
        name="Y角阻尼",
        description="Y方向角弹簧阻尼",
        min=0.0,
        default=10.0,
    )
    spring_damping_ang_z: bpy.props.FloatProperty(
        name="Z角阻尼",
        description="Z方向角弹簧阻尼",
        min=0.0,
        default=10.0,
    )

    apply_limit_lin: bpy.props.BoolProperty(
        name="应用位置限制",
        description="",
        default=False,
    )

    apply_limit_ang: bpy.props.BoolProperty(
        name="应用旋转限制",
        description="",
        default=False,
    )

    apply_spring_stiffness_lin: bpy.props.BoolProperty(
        name="应用线性弹簧刚度",
        description="",
        default=False,
    )

    apply_spring_stiffness_ang: bpy.props.BoolProperty(
        name="应用角弹簧刚度",
        description="",
        default=False,
    )

    apply_spring_damping_lin: bpy.props.BoolProperty(
        name="应用线性弹簧阻尼",
        description="",
        default=False,
    )

    apply_spring_damping_ang: bpy.props.BoolProperty(
        name="应用角弹簧阻尼",
        description="",
        default=False,
    )

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=450)

    def draw(self, context):
        layout = self.layout
        layout.label(text="批量编辑关节属性", icon='CONSTRAINT')
        layout.separator()

        layout.label(text="位置限制", icon='EMPTY_ARROWS')
        col = layout.column(align=True)
        
        row = col.row(align=True)
        row.prop(self, 'limit_lin_x_lower', text="X下限")
        row.prop(self, 'limit_lin_x_upper', text="X上限")
        
        row = col.row(align=True)
        row.prop(self, 'limit_lin_y_lower', text="Y下限")
        row.prop(self, 'limit_lin_y_upper', text="Y上限")
        
        row = col.row(align=True)
        row.prop(self, 'limit_lin_z_lower', text="Z下限")
        row.prop(self, 'limit_lin_z_upper', text="Z上限")

        layout.separator()
        layout.label(text="旋转限制（角度）", icon='EMPTY_ARROWS')
        col = layout.column(align=True)
        
        row = col.row(align=True)
        row.prop(self, 'limit_ang_x_lower', text="X下限")
        row.prop(self, 'limit_ang_x_upper', text="X上限")
        
        row = col.row(align=True)
        row.prop(self, 'limit_ang_y_lower', text="Y下限")
        row.prop(self, 'limit_ang_y_upper', text="Y上限")
        
        row = col.row(align=True)
        row.prop(self, 'limit_ang_z_lower', text="Z下限")
        row.prop(self, 'limit_ang_z_upper', text="Z上限")

        layout.separator()
        layout.label(text="线性弹簧刚度", icon='CONSTRAINT')
        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(self, 'spring_stiffness_x', text="X")
        row.prop(self, 'spring_stiffness_y', text="Y")
        row.prop(self, 'spring_stiffness_z', text="Z")

        layout.separator()
        layout.label(text="角弹簧刚度", icon='CONSTRAINT')
        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(self, 'spring_stiffness_ang_x', text="X")
        row.prop(self, 'spring_stiffness_ang_y', text="Y")
        row.prop(self, 'spring_stiffness_ang_z', text="Z")

        layout.separator()
        layout.label(text="线性弹簧阻尼", icon='MODIFIER')
        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(self, 'spring_damping_x', text="X")
        row.prop(self, 'spring_damping_y', text="Y")
        row.prop(self, 'spring_damping_z', text="Z")

        layout.separator()
        layout.label(text="角弹簧阻尼", icon='MODIFIER')
        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(self, 'spring_damping_ang_x', text="X")
        row.prop(self, 'spring_damping_ang_y', text="Y")
        row.prop(self, 'spring_damping_ang_z', text="Z")

        layout.separator()
        layout.label(text="应用选项", icon='CHECKMARK')
        col = layout.column(align=True)
        
        row = col.row(align=True)
        row.prop(self, 'apply_limit_lin')
        row.prop(self, 'apply_limit_ang')
        
        row = col.row(align=True)
        row.prop(self, 'apply_spring_stiffness_lin')
        row.prop(self, 'apply_spring_stiffness_ang')
        
        row = col.row(align=True)
        row.prop(self, 'apply_spring_damping_lin')
        row.prop(self, 'apply_spring_damping_ang')

    def execute(self, context):
        selected_joints = [obj for obj in context.selected_objects if obj.mmd_type == "JOINT"]

        if len(selected_joints) == 0:
            self.report({'ERROR'}, "请先选中关节")
            return {'CANCELLED'}

        for obj in selected_joints:
            if not hasattr(obj, 'rigid_body_constraint') or obj.rigid_body_constraint is None:
                continue

            rbc = obj.rigid_body_constraint

            if self.apply_limit_lin:
                rbc.use_limit_lin_x = True
                rbc.limit_lin_x_lower = self.limit_lin_x_lower
                rbc.limit_lin_x_upper = self.limit_lin_x_upper
                
                rbc.use_limit_lin_y = True
                rbc.limit_lin_y_lower = self.limit_lin_y_lower
                rbc.limit_lin_y_upper = self.limit_lin_y_upper
                
                rbc.use_limit_lin_z = True
                rbc.limit_lin_z_lower = self.limit_lin_z_lower
                rbc.limit_lin_z_upper = self.limit_lin_z_upper

            if self.apply_limit_ang:
                rbc.use_limit_ang_x = True
                rbc.limit_ang_x_lower = self.limit_ang_x_lower
                rbc.limit_ang_x_upper = self.limit_ang_x_upper
                
                rbc.use_limit_ang_y = True
                rbc.limit_ang_y_lower = self.limit_ang_y_lower
                rbc.limit_ang_y_upper = self.limit_ang_y_upper
                
                rbc.use_limit_ang_z = True
                rbc.limit_ang_z_lower = self.limit_ang_z_lower
                rbc.limit_ang_z_upper = self.limit_ang_z_upper

            if self.apply_spring_stiffness_lin:
                rbc.use_spring_x = True
                rbc.spring_stiffness_x = self.spring_stiffness_x
                
                rbc.use_spring_y = True
                rbc.spring_stiffness_y = self.spring_stiffness_y
                
                rbc.use_spring_z = True
                rbc.spring_stiffness_z = self.spring_stiffness_z

            if self.apply_spring_stiffness_ang:
                rbc.use_spring_ang_x = True
                rbc.spring_stiffness_ang_x = self.spring_stiffness_ang_x
                
                rbc.use_spring_ang_y = True
                rbc.spring_stiffness_ang_y = self.spring_stiffness_ang_y
                
                rbc.use_spring_ang_z = True
                rbc.spring_stiffness_ang_z = self.spring_stiffness_ang_z

            if self.apply_spring_damping_lin:
                rbc.spring_damping_x = self.spring_damping_x
                rbc.spring_damping_y = self.spring_damping_y
                rbc.spring_damping_z = self.spring_damping_z

            if self.apply_spring_damping_ang:
                rbc.spring_damping_ang_x = self.spring_damping_ang_x
                rbc.spring_damping_ang_y = self.spring_damping_ang_y
                rbc.spring_damping_ang_z = self.spring_damping_ang_z

        self.report({'INFO'}, f"已批量编辑 {len(selected_joints)} 个关节")
        return {'FINISHED'}


class ShowRigidBodiesBySelectedBonesOperator(bpy.types.Operator):
    '''仅显示选中骨骼相关联的刚体，隐藏其他刚体'''
    bl_idname = "object.show_rigid_bodies_by_selected_bones"
    bl_label = "关联刚体"
    bl_description = "显示选中骨骼或刚体关联的刚体"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'ARMATURE':
            return False
        root_obj = find_root_object(obj)
        if root_obj is None:
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        root_obj = find_root_object(obj)
        
        if root_obj is None:
            self.report({'ERROR'}, "找不到MMD模型根对象")
            return {'CANCELLED'}

        selected_bone_names = set()
        if obj.mode == 'EDIT':
            for bone in context.selected_editable_bones:
                selected_bone_names.add(bone.name)
        else:
            for bone in context.selected_pose_bones:
                selected_bone_names.add(bone.name)

        if not selected_bone_names:
            self.report({'ERROR'}, "请先选中骨骼")
            return {'CANCELLED'}

        # 遍历所有子对象，找到刚体并根据关联骨骼显示/隐藏
        hidden_count = 0
        shown_count = 0
        
        def process_objects(parent_obj):
            nonlocal hidden_count, shown_count
            for child in parent_obj.children:
                if hasattr(child, 'mmd_type') and child.mmd_type == 'RIGID_BODY':
                    if hasattr(child, 'mmd_rigid') and child.mmd_rigid.bone in selected_bone_names:
                        child.hide_set(False)
                        shown_count += 1
                    else:
                        child.hide_set(True)
                        hidden_count += 1
                process_objects(child)
        
        process_objects(root_obj)

        self.report({'INFO'}, f"显示 {shown_count} 个刚体，隐藏 {hidden_count} 个刚体")
        return {'FINISHED'}


class ShowJointsBySelectedRigidsOperator(bpy.types.Operator):
    '''显示选中骨骼或刚体相关联的关节，隐藏其他关节'''
    bl_idname = "object.show_joints_by_selected_rigids"
    bl_label = "关联关节"
    bl_description = "显示选中骨骼或刚体关联的关节"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type == 'ARMATURE':
            return True
        selected_rigids = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'RIGID_BODY']
        return len(selected_rigids) > 0

    def execute(self, context):
        obj = context.active_object
        root_obj = None
        
        selected_rigid_names = set()
        
        if obj.type == 'ARMATURE':
            selected_bone_names = set()
            if obj.mode == 'EDIT':
                for bone in context.selected_editable_bones:
                    selected_bone_names.add(bone.name)
            else:
                for bone in context.selected_pose_bones:
                    selected_bone_names.add(bone.name)
            
            if not selected_bone_names:
                self.report({'ERROR'}, "请先选中骨骼或刚体")
                return {'CANCELLED'}
            
            root_obj = find_root_object(obj)
            if root_obj is None:
                self.report({'ERROR'}, "找不到MMD模型根对象")
                return {'CANCELLED'}
            
            def process_objects_for_bones(parent_obj):
                for child in parent_obj.children:
                    if hasattr(child, 'mmd_type') and child.mmd_type == 'RIGID_BODY':
                        if hasattr(child, 'mmd_rigid') and child.mmd_rigid.bone in selected_bone_names:
                            selected_rigid_names.add(child.name)
                    process_objects_for_bones(child)
            
            process_objects_for_bones(root_obj)
        else:
            selected_rigids = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'RIGID_BODY']
            if not selected_rigids:
                self.report({'ERROR'}, "请先选中骨骼或刚体")
                return {'CANCELLED'}
            
            selected_rigid_names = {obj.name for obj in selected_rigids}
            
            for rigid in selected_rigids:
                root_obj = find_root_object(rigid)
                if root_obj:
                    break

        if not selected_rigid_names:
            self.report({'ERROR'}, "未找到关联的刚体")
            return {'CANCELLED'}

        hidden_count = 0
        shown_count = 0
        
        def process_objects(parent_obj):
            nonlocal hidden_count, shown_count
            for child in parent_obj.children:
                if hasattr(child, 'mmd_type') and child.mmd_type == 'JOINT':
                    if hasattr(child, 'rigid_body_constraint'):
                        rbc = child.rigid_body_constraint
                        obj1_name = rbc.object1.name if rbc.object1 else ""
                        obj2_name = rbc.object2.name if rbc.object2 else ""
                        if obj1_name in selected_rigid_names or obj2_name in selected_rigid_names:
                            child.hide_set(False)
                            shown_count += 1
                        else:
                            child.hide_set(True)
                            hidden_count += 1
                process_objects(child)
        
        process_objects(root_obj)

        self.report({'INFO'}, f"显示 {shown_count} 个关节，隐藏 {hidden_count} 个关节")
        return {'FINISHED'}


class EditRigidBodyChainOperator(bpy.types.Operator):
    '''按编号顺序批量编辑刚体链'''
    bl_idname = "object.edit_rigid_body_chain"
    bl_label = "编辑刚体链"
    bl_description = "按编号顺序批量编辑选中的刚体链"
    bl_options = {'REGISTER', 'UNDO'}

    target_property: bpy.props.EnumProperty(
        name="处理对象",
        description="选择要处理的刚体属性",
        items=[
            ("MASS", "质量", ""),
            ("SIZE", "大小", ""),
            ("LINEAR_DAMPING", "线性阻尼", ""),
            ("ANGULAR_DAMPING", "角度阻尼", ""),
        ],
        default="MASS"
    )

    order_type: bpy.props.EnumProperty(
        name="处理顺序",
        description="选择处理顺序",
        items=[
            ("ASC", "正序", "从小到大"),
            ("DESC", "倒序", "从大到小"),
        ],
        default="DESC"
    )

    initial_value: bpy.props.FloatProperty(
        name="初始值",
        description="起始数值",
        default=0.1,
        min=0.001,
        max=100.0
    )

    multiply_value: bpy.props.FloatProperty(
        name="乘算值",
        description="每次乘以的数值",
        default=1.4,
        min=0.001,
        max=10.0
    )

    add_value: bpy.props.FloatProperty(
        name="加算值",
        description="每次加上的数值",
        default=0.0,
        min=-10.0,
        max=10.0
    )

    @classmethod
    def poll(cls, context):
        selected_rigids = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'RIGID_BODY']
        return len(selected_rigids) >= 2

    def draw(self, context):
        layout = self.layout
        
        layout.prop(self, 'target_property')
        layout.prop(self, 'order_type')
        
        layout.separator()
        layout.label(text="数值设置")
        layout.prop(self, 'initial_value')
        layout.prop(self, 'multiply_value')
        layout.prop(self, 'add_value')

    def execute(self, context):
        selected_rigids = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'RIGID_BODY']
        
        if len(selected_rigids) < 2:
            self.report({'ERROR'}, "请至少选中2个刚体")
            return {'CANCELLED'}

        def get_rigid_number(obj):
            name = obj.name
            if '_' in name:
                try:
                    return int(name.split('_')[0])
                except ValueError:
                    return 0
            return 0

        sorted_rigids = sorted(selected_rigids, key=get_rigid_number)
        
        if self.order_type == 'DESC':
            sorted_rigids = sorted_rigids[::-1]

        for i, rigid_obj in enumerate(sorted_rigids):
            current_value = self.initial_value * (self.multiply_value ** i) + self.add_value * i
            
            if self.target_property == 'MASS':
                if hasattr(rigid_obj, 'rigid_body') and rigid_obj.rigid_body:
                    rigid_obj.rigid_body.mass = max(0.001, current_value)
            
            elif self.target_property == 'LINEAR_DAMPING':
                if hasattr(rigid_obj, 'rigid_body') and rigid_obj.rigid_body:
                    rigid_obj.rigid_body.linear_damping = max(0.0, min(1.0, current_value))
            
            elif self.target_property == 'ANGULAR_DAMPING':
                if hasattr(rigid_obj, 'rigid_body') and rigid_obj.rigid_body:
                    rigid_obj.rigid_body.angular_damping = max(0.0, min(1.0, current_value))
            
            elif self.target_property == 'SIZE':
                if hasattr(rigid_obj, 'mmd_rigid'):
                    shape = rigid_obj.mmd_rigid.shape
                    size = list(rigid_obj.mmd_rigid.size)
                    
                    if shape == 'SPHERE':
                        size[0] = max(0.001, current_value)
                        size[1] = max(0.001, current_value)
                    elif shape == 'CAPSULE':
                        size[0] = max(0.001, current_value)
                    elif shape == 'BOX':
                        rigid_obj.mmd_rigid.shape = 'SPHERE'
                        size[0] = max(0.001, current_value)
                        size[1] = max(0.001, current_value)
                    
                    rigid_obj.mmd_rigid.size = tuple(size)
                    
                    if hasattr(rigid_obj, 'rigid_body') and rigid_obj.rigid_body:
                        rigid_obj.rigid_body.collision_shape = rigid_obj.mmd_rigid.shape.lower()

        self.report({'INFO'}, f"已批量编辑 {len(sorted_rigids)} 个刚体链")
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)


class EditJointChainOperator(bpy.types.Operator):
    '''按编号顺序对关节链进行线性补间编辑'''
    bl_idname = "object.edit_joint_chain"
    bl_label = "编辑关节链"
    bl_description = "按编号顺序对关节链进行线性补间编辑"
    bl_options = {'REGISTER', 'UNDO'}

    target_property: bpy.props.EnumProperty(
        name="处理对象",
        description="选择要处理的关节属性",
        items=[
            ("LIMIT_LIN", "位置限制", ""),
            ("LIMIT_ANG", "旋转限制", ""),
            ("SPRING_LIN", "线性弹簧", ""),
            ("SPRING_ANG", "角弹簧", ""),
        ],
        default="LIMIT_LIN"
    )

    # 位置限制参数
    limit_lin_x_start: bpy.props.FloatProperty(name="X", default=0.0)
    limit_lin_x_end: bpy.props.FloatProperty(name="X", default=0.0)
    limit_lin_y_start: bpy.props.FloatProperty(name="Y", default=0.0)
    limit_lin_y_end: bpy.props.FloatProperty(name="Y", default=0.0)
    limit_lin_z_start: bpy.props.FloatProperty(name="Z", default=0.0)
    limit_lin_z_end: bpy.props.FloatProperty(name="Z", default=0.0)

    # 旋转限制参数（角度）
    limit_ang_x_start: bpy.props.FloatProperty(name="X", default=10.0)
    limit_ang_x_end: bpy.props.FloatProperty(name="X", default=10.0)
    limit_ang_y_start: bpy.props.FloatProperty(name="Y", default=10.0)
    limit_ang_y_end: bpy.props.FloatProperty(name="Y", default=10.0)
    limit_ang_z_start: bpy.props.FloatProperty(name="Z", default=10.0)
    limit_ang_z_end: bpy.props.FloatProperty(name="Z", default=10.0)

    # 线性弹簧参数
    spring_lin_x_start: bpy.props.FloatProperty(name="X", default=0.0)
    spring_lin_x_end: bpy.props.FloatProperty(name="X", default=0.0)
    spring_lin_y_start: bpy.props.FloatProperty(name="Y", default=0.0)
    spring_lin_y_end: bpy.props.FloatProperty(name="Y", default=0.0)
    spring_lin_z_start: bpy.props.FloatProperty(name="Z", default=0.0)
    spring_lin_z_end: bpy.props.FloatProperty(name="Z", default=0.0)

    # 角弹簧参数
    spring_ang_x_start: bpy.props.FloatProperty(name="X", default=0.0)
    spring_ang_x_end: bpy.props.FloatProperty(name="X", default=0.0)
    spring_ang_y_start: bpy.props.FloatProperty(name="Y", default=0.0)
    spring_ang_y_end: bpy.props.FloatProperty(name="Y", default=0.0)
    spring_ang_z_start: bpy.props.FloatProperty(name="Z", default=0.0)
    spring_ang_z_end: bpy.props.FloatProperty(name="Z", default=0.0)

    @classmethod
    def poll(cls, context):
        selected_joints = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'JOINT']
        return len(selected_joints) >= 2

    def draw(self, context):
        layout = self.layout
        
        layout.prop(self, 'target_property')
        layout.separator()
        
        if self.target_property == 'LIMIT_LIN':
            layout.label(text="位置限制（对称范围）")
            row = layout.row(align=True)
            row.label(text="起始")
            row.prop(self, 'limit_lin_x_start')
            row.prop(self, 'limit_lin_y_start')
            row.prop(self, 'limit_lin_z_start')
            row = layout.row(align=True)
            row.label(text="末尾")
            row.prop(self, 'limit_lin_x_end')
            row.prop(self, 'limit_lin_y_end')
            row.prop(self, 'limit_lin_z_end')
            
        elif self.target_property == 'LIMIT_ANG':
            layout.label(text="旋转限制（角度，对称范围）")
            row = layout.row(align=True)
            row.label(text="起始")
            row.prop(self, 'limit_ang_x_start')
            row.prop(self, 'limit_ang_y_start')
            row.prop(self, 'limit_ang_z_start')
            row = layout.row(align=True)
            row.label(text="末尾")
            row.prop(self, 'limit_ang_x_end')
            row.prop(self, 'limit_ang_y_end')
            row.prop(self, 'limit_ang_z_end')
            
        elif self.target_property == 'SPRING_LIN':
            layout.label(text="线性弹簧刚度")
            row = layout.row(align=True)
            row.label(text="起始")
            row.prop(self, 'spring_lin_x_start')
            row.prop(self, 'spring_lin_y_start')
            row.prop(self, 'spring_lin_z_start')
            row = layout.row(align=True)
            row.label(text="末尾")
            row.prop(self, 'spring_lin_x_end')
            row.prop(self, 'spring_lin_y_end')
            row.prop(self, 'spring_lin_z_end')
            
        elif self.target_property == 'SPRING_ANG':
            layout.label(text="角弹簧刚度")
            row = layout.row(align=True)
            row.label(text="起始")
            row.prop(self, 'spring_ang_x_start')
            row.prop(self, 'spring_ang_y_start')
            row.prop(self, 'spring_ang_z_start')
            row = layout.row(align=True)
            row.label(text="末尾")
            row.prop(self, 'spring_ang_x_end')
            row.prop(self, 'spring_ang_y_end')
            row.prop(self, 'spring_ang_z_end')

    def execute(self, context):
        selected_joints = [obj for obj in context.selected_objects if hasattr(obj, 'mmd_type') and obj.mmd_type == 'JOINT']
        
        if len(selected_joints) < 2:
            self.report({'ERROR'}, "请至少选中2个关节")
            return {'CANCELLED'}

        def get_joint_number(obj):
            name = obj.name
            if '_' in name:
                try:
                    return int(name.split('_')[0])
                except ValueError:
                    return 0
            return 0

        sorted_joints = sorted(selected_joints, key=get_joint_number)
        count = len(sorted_joints)

        for i, joint_obj in enumerate(sorted_joints):
            t = i / (count - 1) if count > 1 else 0.0

            if hasattr(joint_obj, 'rigid_body_constraint'):
                rbc = joint_obj.rigid_body_constraint
                
                if self.target_property == 'LIMIT_LIN':
                    x_val = self.limit_lin_x_start * (1 - t) + self.limit_lin_x_end * t
                    y_val = self.limit_lin_y_start * (1 - t) + self.limit_lin_y_end * t
                    z_val = self.limit_lin_z_start * (1 - t) + self.limit_lin_z_end * t
                    
                    rbc.limit_lin_x_lower = -x_val
                    rbc.limit_lin_x_upper = x_val
                    rbc.limit_lin_y_lower = -y_val
                    rbc.limit_lin_y_upper = y_val
                    rbc.limit_lin_z_lower = -z_val
                    rbc.limit_lin_z_upper = z_val
                    rbc.use_limit_lin_x = True
                    rbc.use_limit_lin_y = True
                    rbc.use_limit_lin_z = True
                
                elif self.target_property == 'LIMIT_ANG':
                    x_val = self.limit_ang_x_start * (1 - t) + self.limit_ang_x_end * t
                    y_val = self.limit_ang_y_start * (1 - t) + self.limit_ang_y_end * t
                    z_val = self.limit_ang_z_start * (1 - t) + self.limit_ang_z_end * t
                    
                    rbc.limit_ang_x_lower = -x_val
                    rbc.limit_ang_x_upper = x_val
                    rbc.limit_ang_y_lower = -y_val
                    rbc.limit_ang_y_upper = y_val
                    rbc.limit_ang_z_lower = -z_val
                    rbc.limit_ang_z_upper = z_val
                    rbc.use_limit_ang_x = True
                    rbc.use_limit_ang_y = True
                    rbc.use_limit_ang_z = True
                
                elif self.target_property == 'SPRING_LIN':
                    x_val = self.spring_lin_x_start * (1 - t) + self.spring_lin_x_end * t
                    y_val = self.spring_lin_y_start * (1 - t) + self.spring_lin_y_end * t
                    z_val = self.spring_lin_z_start * (1 - t) + self.spring_lin_z_end * t
                    
                    rbc.spring_stiffness_x = x_val
                    rbc.spring_stiffness_y = y_val
                    rbc.spring_stiffness_z = z_val
                    rbc.use_spring_x = True
                    rbc.use_spring_y = True
                    rbc.use_spring_z = True
                
                elif self.target_property == 'SPRING_ANG':
                    x_val = self.spring_ang_x_start * (1 - t) + self.spring_ang_x_end * t
                    y_val = self.spring_ang_y_start * (1 - t) + self.spring_ang_y_end * t
                    z_val = self.spring_ang_z_start * (1 - t) + self.spring_ang_z_end * t
                    
                    rbc.spring_stiffness_ang_x = x_val
                    rbc.spring_stiffness_ang_y = y_val
                    rbc.spring_stiffness_ang_z = z_val
                    rbc.use_spring_ang_x = True
                    rbc.use_spring_ang_y = True
                    rbc.use_spring_ang_z = True

        self.report({'INFO'}, f"已批量编辑 {len(sorted_joints)} 个关节链")
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=350)