import bpy


class AddRigidBodyOperator(bpy.types.Operator):
    '''Add rigid body to selected object'''
    bl_idname = "object.add_rigid_body"
    bl_label = "添加刚体"
    bl_options = {'REGISTER', 'UNDO'}

    rigid_type: bpy.props.EnumProperty(
        name="刚体类型",
        description="选择刚体类型",
        items=[
            ('ACTIVE', "动态", "受物理影响的刚体"),
            ('PASSIVE', "静态", "不受物理影响的刚体"),
        ],
        default='ACTIVE'
    )

    shape: bpy.props.EnumProperty(
        name="碰撞形状",
        description="选择碰撞形状",
        items=[
            ('BOX', "盒子", "盒子形状"),
            ('SPHERE', "球体", "球体形状"),
            ('CAPSULE', "胶囊体", "胶囊体形状"),
            ('MESH', "网格", "使用物体的网格作为碰撞形状"),
        ],
        default='BOX'
    )

    mass: bpy.props.FloatProperty(
        name="质量",
        description="刚体的质量",
        min=0.001,
        default=1.0
    )

    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'ERROR'}, "请选择一个对象")
            return {'CANCELLED'}

        # 确保物理世界存在
        if not context.scene.rigidbody_world:
            bpy.ops.rigidbody.world_add()

        # 添加刚体
        bpy.ops.rigidbody.object_add(type=self.rigid_type)

        # 设置刚体属性
        obj.rigid_body.collision_shape = self.shape
        obj.rigid_body.mass = self.mass

        # 初始化MMD刚体属性
        if not hasattr(obj, 'mmd_rigid'):
            # 注册属性
            from ..mmdtools.properties import rigid_body as mmd_rigid_body
            mmd_rigid_body.MMDRigidBody.register()
        
        # 设置MMD刚体属性
        obj.mmd_rigid.type = '1' if self.rigid_type == 'ACTIVE' else '0'
        obj.mmd_rigid.shape = self.shape

        self.report({'INFO'}, f"已为{obj.name}添加刚体")
        return {'FINISHED'}


class SelectRigidBodyOperator(bpy.types.Operator):
    '''Select rigid body objects'''
    bl_idname = "object.select_rigid_body"
    bl_label = "选择刚体"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # 选择所有刚体对象
        for obj in context.scene.objects:
            if hasattr(obj, 'rigid_body') and obj.rigid_body:
                obj.select_set(True)
            else:
                obj.select_set(False)

        self.report({'INFO'}, "已选择所有刚体对象")
        return {'FINISHED'}


class RemoveRigidBodyOperator(bpy.types.Operator):
    '''Remove rigid body from selected object'''
    bl_idname = "object.remove_rigid_body"
    bl_label = "移除刚体"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'ERROR'}, "请选择一个对象")
            return {'CANCELLED'}

        if not hasattr(obj, 'rigid_body') or not obj.rigid_body:
            self.report({'ERROR'}, "选中的对象没有刚体属性")
            return {'CANCELLED'}

        # 移除刚体
        bpy.ops.rigidbody.object_remove()

        self.report({'INFO'}, f"已从{obj.name}移除刚体")
        return {'FINISHED'}


class AddJointOperator(bpy.types.Operator):
    '''Add joint between selected rigid bodies'''
    bl_idname = "object.add_joint"
    bl_label = "添加关节"
    bl_options = {'REGISTER', 'UNDO'}

    joint_type: bpy.props.EnumProperty(
        name="关节类型",
        description="选择关节类型",
        items=[
            ('GENERIC', "通用", "通用关节"),
            ('GENERIC_SPRING', "弹簧", "带弹簧的通用关节"),
            ('HINGE', "铰链", "铰链关节"),
            ('SLIDER', "滑块", "滑块关节"),
            ('POINT', "点", "点关节"),
        ],
        default='GENERIC_SPRING'
    )

    def execute(self, context):
        # 检查是否选择了两个对象
        selected_objects = [obj for obj in context.selected_objects if hasattr(obj, 'rigid_body') and obj.rigid_body]
        if len(selected_objects) != 2:
            self.report({'ERROR'}, "请选择两个带有刚体属性的对象")
            return {'CANCELLED'}

        # 确保物理世界存在
        if not context.scene.rigidbody_world:
            bpy.ops.rigidbody.world_add()

        # 创建空对象作为关节
        bpy.ops.object.empty_add(type='ARROWS', location=(0, 0, 0))
        joint_obj = context.active_object
        joint_obj.name = "Joint"

        # 添加刚体约束
        bpy.ops.rigidbody.constraint_add(type=self.joint_type)

        # 设置约束对象
        joint_obj.rigid_body_constraint.object1 = selected_objects[0]
        joint_obj.rigid_body_constraint.object2 = selected_objects[1]

        # 设置关节位置为两个对象的中点
        joint_obj.location = (selected_objects[0].location + selected_objects[1].location) / 2

        # 初始化MMD关节属性
        if not hasattr(joint_obj, 'mmd_joint'):
            # 注册属性
            from ..mmdtools.properties import rigid_body as mmd_rigid_body
            mmd_rigid_body.MMDJoint.register()

        self.report({'INFO'}, "已添加关节")
        return {'FINISHED'}


class RemoveJointOperator(bpy.types.Operator):
    '''Remove joint from selected object'''
    bl_idname = "object.remove_joint"
    bl_label = "移除关节"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'ERROR'}, "请选择一个对象")
            return {'CANCELLED'}

        if not hasattr(obj, 'rigid_body_constraint') or not obj.rigid_body_constraint:
            self.report({'ERROR'}, "选中的对象没有关节属性")
            return {'CANCELLED'}

        # 移除关节
        bpy.ops.rigidbody.constraint_remove()

        self.report({'INFO'}, f"已从{obj.name}移除关节")
        return {'FINISHED'}