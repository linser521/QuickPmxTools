import bpy

# Hardcode addon name to avoid config dependency
__addon_name__ = "QuickPmxTools_addon"
from ..operators.AddonOperators import (
    SplitMorphLeftRightOperator, 
    BoneScaleToShapeKeyOperator, 
    PoseToShapeKeyOperator, 
    ShrinkToBoneShapeKeyOperator, 
    DeleteEmptyShapeKeysOperator, 
    ResetSelectedVerticesOperator, 
    ResetAllVerticesOperator, 
    SelectDifferentVerticesOperator, 
    RememberVerticesOperator, 
    SelectVerticesOperator, 
    SplitBoneOperator, 
    AddMiddleBoneOperator, 
    DeleteEmptyVertexGroupsOperator
)
from ..operators.AdditionalBoneOperators import (
    OBJECT_OT_add_leg_d_bones,
    OBJECT_OT_add_twist_bones,
    OBJECT_OT_add_hand_twist_bones,
    OBJECT_OT_add_shoulder_p_bones
)
from ..operators.BoneOperators import (
    OBJECT_OT_select_physical_bones,
    OBJECT_OT_select_mirror_bones,
    OBJECT_OT_mirror_bone_positions,
    OBJECT_OT_select_child_bones
)
from ....common.i18n.i18n import i18n
from ....common.types.framework import reg_order
from .RigidBodyPanels import QuickPmxToolsRigidBodyPanel, QuickPmxToolsJointPanel


class BasePanel(object):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "QuickPmxTools"

    @classmethod
    def poll(cls, context: bpy.types.Context):
        return True


@reg_order(0)
class QuickPmxToolsObjectInfoPanel(BasePanel, bpy.types.Panel):
    bl_label = "当前对象信息"
    bl_idname = "SCENE_PT_quick_pmx_tools_object_info"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 0

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        
        obj = context.active_object
        
        # 获取活动形态键索引（如果存在）
        active_idx = -1
        key_blocks = None
        if obj and obj.type == 'MESH' and obj.data.shape_keys:
            key_blocks = obj.data.shape_keys.key_blocks
            active_idx = obj.active_shape_key_index
        
        if obj and obj.type == 'MESH':
            col = layout.column(align=True)
            row = col.row()
            row.label(text="Name:")
            row.label(text=obj.name, icon='OBJECT_DATA')
            
            row = col.row()
            row.label(text="Shape Keys:")
            if key_blocks:
                row.label(text=f"{len(key_blocks)}", icon='SHAPEKEY_DATA')
            else:
                row.label(text="0", icon='SHAPEKEY_DATA')
            
            row = col.row()
            row.label(text="Active:")
            if key_blocks and active_idx >= 0 and active_idx < len(key_blocks):
                active_shape = key_blocks[active_idx]
                row.label(text=active_shape.name, icon='CHECKMARK')
            else:
                row.label(text="None", icon='X')
        else:
            layout.label(text="Select a mesh object", icon='INFO')


@reg_order(1)
class QuickPmxToolsShapeKeyPanel(BasePanel, bpy.types.Panel):
    bl_label = "形态键工具"
    bl_idname = "SCENE_PT_quick_pmx_tools_shape_key"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 1

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        
        obj = context.active_object
        
        if not obj or obj.type != 'MESH':
            layout.label(text="Select a mesh object", icon='INFO')


@reg_order(1)
class QuickPmxToolsShapeKeyAddPanel(BasePanel, bpy.types.Panel):
    bl_label = "表情追加"
    bl_idname = "SCENE_PT_quick_pmx_tools_shape_key_add"
    bl_parent_id = "SCENE_PT_quick_pmx_tools_shape_key"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 1

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        obj = context.active_object
        
        if not obj or obj.type != 'MESH':
            return
        
        # 获取活动形态键索引（如果存在）
        active_idx = -1
        key_blocks = None
        if obj.data.shape_keys:
            key_blocks = obj.data.shape_keys.key_blocks
            active_idx = obj.active_shape_key_index
        
        # 功能1: 拆分左右表情
        box = layout.box()
        box.label(text="拆分左右表情", icon='MODIFIER')
        
        col = box.column(align=True)
        row = col.row()
        row.label(text="后缀:")
        row.prop(context.scene, "quick_morph_left_suffix", text="左:")
        row.prop(context.scene, "quick_morph_right_suffix", text="右:")
        
        col.separator()
        
        if key_blocks and active_idx > 0 and active_idx < len(key_blocks):
            active_shape = key_blocks[active_idx]
            col.label(text=f"Target: {active_shape.name}", icon='SHAPEKEY_DATA')
            col.separator()
            col.operator(SplitMorphLeftRightOperator.bl_idname, icon='ARROW_LEFTRIGHT')
        else:
            col.label(text="Select a shape key (not Basis)", icon='ERROR')
        
        layout.separator()
        
        # 功能2: 骨骼放缩转形态键
        box = layout.box()
        box.label(text="骨骼放缩转形态键", icon='BONE_DATA')
        
        col = box.column(align=True)
        
        armature = None
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE' and modifier.object:
                armature = modifier.object
                break
        
        if not armature:
            col.label(text="No armature modifier found", icon='ERROR')
        else:
            bone_names = [bone.name for bone in armature.data.bones]
            if bone_names:
                row = col.row()
                row.label(text="Bone:")
                row.prop_search(context.scene, "quick_morph_bone_name", armature.data, "bones", text="")
                
                row = col.row()
                row.label(text="Scale:")
                row.prop(context.scene, "quick_morph_scale_factor", text="")
                
                col.separator()
                row = col.row(align=True)
                row.operator(BoneScaleToShapeKeyOperator.bl_idname, icon='ADD')
                op = row.operator(ShrinkToBoneShapeKeyOperator.bl_idname, icon='FULLSCREEN_EXIT')
                op.scale_factor = 0.01
            else:
                col.label(text="No bones found in armature", icon='ERROR')
        
        layout.separator()
        
        # 删除空键和姿态转形态键
        box = layout.box()
        box.label(text="其他操作", icon='SETTINGS')
        
        col = box.column(align=True)
        row = col.row(align=True)
        row.operator(DeleteEmptyShapeKeysOperator.bl_idname, text="删除空键", icon='TRASH')
        row.operator(PoseToShapeKeyOperator.bl_idname, text="姿态转形态键", icon='POSE_HLT')


@reg_order(2)
class QuickPmxToolsShapeKeyModifyPanel(BasePanel, bpy.types.Panel):
    bl_label = "修改"
    bl_idname = "SCENE_PT_quick_pmx_tools_shape_key_modify"
    bl_parent_id = "SCENE_PT_quick_pmx_tools_shape_key"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 2

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        obj = context.active_object
        
        if not obj or obj.type != 'MESH':
            return
        
        # 重置顶点
        box = layout.box()
        box.label(text="重置顶点", icon='RECOVER_LAST')
        
        col = box.column(align=True)
        
        if obj.active_shape_key:
            active_shape = obj.active_shape_key
            col.label(text=f"Active Shape Key: {active_shape.name}")
            
            if obj.data.shape_keys.key_blocks and active_shape == obj.data.shape_keys.key_blocks[0]:
                col.label(text="Cannot reset Basis shape key", icon='ERROR')
            else:
                row = col.row(align=True)
                row.operator(ResetSelectedVerticesOperator.bl_idname, text="重置选中顶点", icon='RECOVER_LAST')
                row.operator(ResetAllVerticesOperator.bl_idname, text="重置全部顶点", icon='SHAPEKEY_DATA')
        else:
            col.label(text="No active shape key", icon='ERROR')
        
        layout.separator()
        
        # 选择相异顶点
        box = layout.box()
        box.label(text="选择相异顶点", icon='VERTEXSEL')
        
        col = box.column(align=True)
        
        if obj.mode == 'EDIT':
            if obj.active_shape_key:
                active_shape = obj.active_shape_key
                col.label(text=f"Active Shape Key: {active_shape.name}")
                
                if obj.data.shape_keys.key_blocks and active_shape == obj.data.shape_keys.key_blocks[0]:
                    col.label(text="Basis has no differences", icon='ERROR')
                else:
                    col.operator(SelectDifferentVerticesOperator.bl_idname, icon='VERTEXSEL')
            else:
                col.label(text="No active shape key", icon='ERROR')
        else:
            col.label(text="Enter Edit Mode first", icon='ERROR')
            col.operator("object.mode_set", text="Switch to Edit Mode").mode = 'EDIT'


@reg_order(2)
class QuickPmxToolsVertexPanel(BasePanel, bpy.types.Panel):
    bl_label = "顶点工具"
    bl_idname = "SCENE_PT_quick_pmx_tools_vertex"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 2

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        
        obj = context.active_object
        
        # 检查是否有网格体
        if not obj or obj.type != 'MESH':
            layout.label(text="Select a mesh object", icon='INFO')
        else:
            # 记忆顶点功能
            box = layout.box()
            box.label(text="记忆顶点", icon='VERTEXSEL')
            
            col = box.column(align=True)
            
            # 记忆按钮行
            row = col.row(align=True)
            row.label(text="记忆:")
            for i in range(1, 6):
                row.operator(RememberVerticesOperator.bl_idname, text=str(i))
            
            # 选择按钮行
            row = col.row(align=True)
            row.label(text="选择:")
            for i in range(1, 6):
                row.operator(SelectVerticesOperator.bl_idname, text=str(i))
            
            col.separator()
            
            # 功能2: 删除空顶点组
            box = layout.box()
            box.label(text="删除空顶点组", icon='TRASH')
            
            col = box.column(align=True)
            col.operator(DeleteEmptyVertexGroupsOperator.bl_idname, icon='TRASH')


@reg_order(3)
class QuickPmxToolsBonePanel(BasePanel, bpy.types.Panel):
    bl_label = "骨骼工具"
    bl_idname = "SCENE_PT_quick_pmx_tools_bone"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 3

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        # 子面板通过 bl_parent_id 自动关联，不需要手动调用 layout.panel()


@reg_order(4)
class QuickPmxToolsAddBonePanel(BasePanel, bpy.types.Panel):
    bl_label = "追加骨骼操作"
    bl_idname = "SCENE_PT_quick_pmx_tools_add_bone"
    bl_parent_id = "SCENE_PT_quick_pmx_tools_bone"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 1

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        
        # 分割骨骼和追加中间骨并排放置
        box = layout.box()
        box.label(text="骨骼细分", icon='BONE_DATA')
        
        split = box.split(factor=0.5)
        
        # 分割骨骼
        col1 = split.column(align=True)
        col1.label(text="分割骨骼")
        row1 = col1.row()
        row1.label(text="数量:")
        if hasattr(context.scene, "quick_morph_split_bone_count"):
            row1.prop(context.scene, "quick_morph_split_bone_count", text="")
        else:
            row1.label(text="未注册")
        col1.operator(SplitBoneOperator.bl_idname, icon='BONE_DATA', text="分割")
        
        # 追加中间骨
        col2 = split.column(align=True)
        col2.label(text="追加中间骨")
        row2 = col2.row()
        row2.label(text="数量:")
        if hasattr(context.scene, "quick_morph_middle_bone_count"):
            row2.prop(context.scene, "quick_morph_middle_bone_count", text="")
        else:
            row2.label(text="未注册")
        col2.operator(AddMiddleBoneOperator.bl_idname, icon='BONE_DATA', text="追加")
        
        layout.separator()
        
        # 次标准骨追加功能（暂时隐藏）
        # box = layout.box()
        # box.label(text="次标准骨追加", icon='BONE_DATA')
        # 
        # col = box.column(align=True)
        # 
        # row = col.row(align=True)
        # row.operator(OBJECT_OT_add_leg_d_bones.bl_idname, text="足D骨", icon='BONE_DATA')
        # row.operator(OBJECT_OT_add_twist_bones.bl_idname, text="腕捩骨", icon='BONE_DATA')
        # 
        # row = col.row(align=True)
        # row.operator(OBJECT_OT_add_hand_twist_bones.bl_idname, text="手捩骨", icon='BONE_DATA')
        # row.operator(OBJECT_OT_add_shoulder_p_bones.bl_idname, text="肩P骨", icon='BONE_DATA')
        # 
        # col.separator()
        # col.label(text="在姿态模式下选择骨架后使用", icon='INFO')


@reg_order(5)
class QuickPmxToolsSelectBonePanel(BasePanel, bpy.types.Panel):
    bl_label = "选择骨骼操作"
    bl_idname = "SCENE_PT_quick_pmx_tools_select_bone"
    bl_parent_id = "SCENE_PT_quick_pmx_tools_bone"
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 2

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        
        col = layout.column(align=True)
        col.operator(OBJECT_OT_select_physical_bones.bl_idname, text="选中物理骨骼", icon='BONE_DATA')
        col.operator(OBJECT_OT_select_mirror_bones.bl_idname, text="选择镜像骨", icon='ARROW_LEFTRIGHT')
        col.operator(OBJECT_OT_select_child_bones.bl_idname, text="选择子系列", icon='LINKED')
        col.operator(OBJECT_OT_mirror_bone_positions.bl_idname, text="对称左右骨骼", icon='MOD_MIRROR')