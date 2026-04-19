import bpy
from ....common.types.framework import reg_order


class BasePanel(object):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "QuickPmxTools"

    @classmethod
    def poll(cls, context: bpy.types.Context):
        return True


@reg_order(6)
class QuickPmxToolsJointPanel(BasePanel, bpy.types.Panel):
    bl_label = "关节"
    bl_idname = "SCENE_PT_quick_pmx_tools_joint_new"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 6

    def draw(self, context: bpy.types.Context):
        layout = self.layout

        obj = context.active_object

        # 关节属性面板 - 始终显示（如果有关节或选中对象）
        box = layout.box()
        box.label(text="关节属性", icon='CONSTRAINT')

        col = box.column(align=True)

        # 检查是否有关节
        has_joint = obj and hasattr(obj, 'rigid_body_constraint') and obj.rigid_body_constraint

        if has_joint and hasattr(obj, 'mmd_joint'):
            rbc = obj.rigid_body_constraint

            # 基本属性
            row = col.row(align=True)
            row.prop(obj.mmd_joint, "name_j", text="名称")
            row.prop(obj.mmd_joint, "name_e", text="英")

            col.separator(factor=0.5)

            # 关联刚体
            col.prop(rbc, "object1", text="刚体A")
            col.prop(rbc, "object2", text="刚体B")

            col.separator(factor=0.5)

            # 位置限制
            box2 = col.box()
            box2.label(text="位置限制", icon='EMPTY_ARROWS')
            row = box2.row(align=True)
            col_inner = row.column(align=True)
            col_inner.label(text="X:")
            col_inner.label(text="Y:")
            col_inner.label(text="Z:")
            col_inner = row.column(align=True)
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_lin_x_lower", text="")
            row2.prop(rbc, "limit_lin_x_upper", text="")
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_lin_y_lower", text="")
            row2.prop(rbc, "limit_lin_y_upper", text="")
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_lin_z_lower", text="")
            row2.prop(rbc, "limit_lin_z_upper", text="")

            # 旋转限制
            box2 = col.box()
            box2.label(text="旋转限制", icon='EMPTY_ARROWS')
            row = box2.row(align=True)
            col_inner = row.column(align=True)
            col_inner.label(text="X:")
            col_inner.label(text="Y:")
            col_inner.label(text="Z:")
            col_inner = row.column(align=True)
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_ang_x_lower", text="")
            row2.prop(rbc, "limit_ang_x_upper", text="")
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_ang_y_lower", text="")
            row2.prop(rbc, "limit_ang_y_upper", text="")
            row2 = col_inner.row(align=True)
            row2.prop(rbc, "limit_ang_z_lower", text="")
            row2.prop(rbc, "limit_ang_z_upper", text="")

            # 弹簧设置
            col.separator(factor=0.5)
            row = col.row(align=True)
            row.prop(obj.mmd_joint, "spring_linear", text="线性弹簧")
            row = col.row(align=True)
            row.prop(obj.mmd_joint, "spring_angular", text="角弹簧")
        else:
            # 没有选中关节时显示占位信息
            col.label(text="选择带有关节的对象", icon='INFO')

        col.separator(factor=0.5)

        # 关节操作
        box = layout.box()
        box.label(text="关节操作", icon='CONSTRAINT')
        col = box.column(align=True)

        # 检查是否选中两个刚体
        selected_rigids = [o for o in context.selected_objects if o.mmd_type == "RIGID_BODY"]
        if len(selected_rigids) == 2:
            col.label(text=f"已选中 2 个刚体", icon='INFO')
            col.operator("object.add_joint_between_rigids", text="追加两刚体之间的关节", icon='CONSTRAINT')
        else:
            col.label(text="选中两个刚体以生成关节", icon='INFO')
        
        col.separator()
        row = col.row(align=True)
        row.operator("object.batch_edit_joint", text="批量编辑关节", icon='SETTINGS')
        row.operator("object.edit_joint_chain", text="编辑关节链", icon='LINKED')


@reg_order(5)
class QuickPmxToolsRigidBodyPanel(BasePanel, bpy.types.Panel):
    bl_label = "刚体"
    bl_idname = "SCENE_PT_quick_pmx_tools_rigid_body_new"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 5

    def draw(self, context: bpy.types.Context):
        layout = self.layout

        obj = context.active_object

        # 物理开关-显示区域
        box_physics = layout.box()
        box_physics.label(text="物理开关-显示", icon='PHYSICS')
        
        col_physics = box_physics.column(align=True)
        
        # 物理装配按钮
        row = col_physics.row(align=True)
        row.operator("mmd_tools.build_rig", text="物理装配", icon='PLAY')
        row.operator("mmd_tools.clean_rig", text="清除物理", icon='X')

        # 显示控制
        col_physics.separator()
        
        # 查找MMD根对象
        mmd_root = None
        if obj:
            temp_obj = obj
            while temp_obj:
                if hasattr(temp_obj, 'mmd_type') and temp_obj.mmd_type == 'ROOT':
                    mmd_root = temp_obj
                    break
                temp_obj = temp_obj.parent
        
        if mmd_root:
            row = col_physics.row(align=True)
            col1 = row.column(align=True)
            col1.prop(mmd_root.mmd_root, "show_rigid_bodies", toggle=True, text="刚体", icon='RIGID_BODY')
            col1.prop(mmd_root.mmd_root, "show_names_of_rigid_bodies", toggle=True, text="名称", icon='SHORTDISPLAY')
            col2 = row.column(align=True)
            col2.prop(mmd_root.mmd_root, "show_joints", toggle=True, text="关节", icon='CONSTRAINT')
            col2.prop(mmd_root.mmd_root, "show_names_of_joints", toggle=True, text="名称", icon='SHORTDISPLAY')

        # 选中骨骼/刚体关联显示
        col_physics.separator()
        row = col_physics.row(align=True)
        row.operator("object.show_rigid_bodies_by_selected_bones", icon='RESTRICT_SELECT_OFF')
        row.operator("object.show_joints_by_selected_rigids", icon='RESTRICT_SELECT_OFF')

        # 刚体属性面板 - 始终显示（如果有刚体或选中对象）
        box2 = layout.box()
        box2.label(text="刚体属性", icon='OBJECT_DATA')

        col2 = box2.column(align=True)

        # 检查是否有刚体
        has_rigid = obj and hasattr(obj, 'rigid_body') and obj.rigid_body

        if has_rigid and hasattr(obj, 'mmd_rigid'):
            # 单选模式：正常显示属性
            # 关联骨骼 - 使用prop_search允许选择骨骼
            armatures = [o for o in context.scene.objects if o.type == 'ARMATURE']
            if armatures:
                armature = armatures[0]
                col2.prop_search(obj.mmd_rigid, "bone", armature.data, "bones", text="关联骨骼")
            else:
                col2.prop(obj.mmd_rigid, "bone", text="关联骨骼")

            col2.separator(factor=0.5)

            # 基本属性 - 紧凑布局
            row = col2.row(align=True)
            row.prop(obj.mmd_rigid, "name_j", text="名称")
            row.prop(obj.mmd_rigid, "name_e", text="英")

            row = col2.row(align=True)
            row.prop(obj.mmd_rigid, "type", text="类型")
            row.prop(obj.mmd_rigid, "shape", text="形状")

            # 刚体大小（根据形状不同显示不同参数）
            shape = obj.mmd_rigid.shape
            if shape == 'CAPSULE':
                row = col2.row(align=True)
                row.prop(obj.mmd_rigid, "size", text="半径", index=0)
                row.prop(obj.mmd_rigid, "size", text="高度", index=1)
            elif shape == 'SPHERE':
                row = col2.row(align=True)
                row.prop(obj.mmd_rigid, "size", text="半径", index=0)
            elif shape == 'BOX':
                row = col2.row(align=True)
                row.prop(obj.mmd_rigid, "size", text="X", index=0)
                row.prop(obj.mmd_rigid, "size", text="Y", index=1)
                row.prop(obj.mmd_rigid, "size", text="Z", index=2)

            col2.separator(factor=0.5)

            # 物理参数 - 紧凑布局
            row = col2.row(align=True)
            row.prop(obj.rigid_body, "mass", text="质量")
            row.prop(obj.rigid_body, "friction", text="摩擦系数")

            row = col2.row(align=True)
            row.prop(obj.rigid_body, "restitution", text="弹性")
            row.prop(obj.rigid_body, "linear_damping", text="线性阻尼")

            row = col2.row(align=True)
            row.prop(obj.mmd_rigid, "collision_group_number", text="刚体组")
            row.prop(obj.rigid_body, "angular_damping", text="角度阻尼")

            col2.separator(factor=0.5)

            # 不冲突群组 - 使用标准BoolVectorProperty显示
            col2.prop(obj.mmd_rigid, "collision_group_mask", text="不冲突群组")
        else:
            # 没有选中刚体时显示占位信息
            col2.label(text="选择带有刚体的对象", icon='INFO')

        # 操作按钮区域
        box = layout.box()
        box.label(text="刚体操作-选中骨骼生成刚体", icon='OBJECT_DATA')

        col = box.column(align=True)

        # 检查是否在编辑模式或姿态模式
        is_armature_mode = False
        if obj and obj.type == 'ARMATURE' and obj.mode in ['EDIT', 'POSE']:
            is_armature_mode = True
            if obj.mode == 'EDIT':
                has_selected_bones = len(context.selected_editable_bones) > 0
            else:
                has_selected_bones = len(context.selected_pose_bones) > 0
        else:
            has_selected_bones = False

        if is_armature_mode and has_selected_bones:
            # 生成骨骼刚体按钮
            col.operator("object.add_bone_rigid_body", text="生成选中骨骼的基础刚体-骨骼追踪", icon='CONSTRAINT')
            col.operator("object.add_physics_rigid_body", text="生成选中骨骼的基础刚体-物理演算", icon='PHYSICS')
        else:
            row = col.row(align=True)
            row.label(text="在骨架编辑/姿态模式选中骨骼", icon='INFO')

        col.separator()

        # 批量编辑按钮
        box3 = layout.box()
        box3.label(text="批量编辑", icon='TOOL_SETTINGS')
        col3 = box3.column(align=True)
        row = col3.row(align=True)
        row.operator("object.batch_edit_rigid_body", text="批量编辑刚体", icon='SETTINGS')
        row.operator("object.edit_rigid_body_chain", text="编辑刚体链", icon='LINKED')