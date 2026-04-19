import bpy


def find_pmx_root_with_child(child):
    """根据child寻找pmx对应空物体"""
    if not child:
        return None

    parent = child
    while parent:
        if hasattr(parent, 'mmd_type') and parent.mmd_type == 'ROOT':
            return parent
        parent = parent.parent

    return None


def find_pmx_armature(pmx_root):
    """从PMX根对象查找骨架"""
    return next((child for child in pmx_root.children if child.type == 'ARMATURE'), None)


def find_rigid_body_parent(root):
    """寻找刚体对象"""
    return next((o for o in root.children if o.type == 'EMPTY' and hasattr(o, 'mmd_type') and o.mmd_type == 'RIGID_GRP_OBJ'), None)


def get_physical_bone(root):
    """获取受物理影响的骨骼"""
    rigidbody_parent = find_rigid_body_parent(root)
    if rigidbody_parent is None:
        return []

    rigid_bodies = rigidbody_parent.children
    bl_names = []

    for rigidbody in rigid_bodies:
        if not hasattr(rigidbody, 'mmd_rigid'):
            continue
        if rigidbody.mmd_rigid.bone == '':
            continue
        if rigidbody.mmd_rigid.type not in ('1', '2'):
            continue
        bl_names.append(rigidbody.mmd_rigid.bone)

    return bl_names


def deselect_all_objects():
    """取消选择所有对象"""
    for obj in bpy.context.scene.objects:
        obj.select_set(False)


def show_object(obj):
    """显示对象"""
    obj.hide_set(False)
    obj.hide_viewport = False
    obj.hide_render = False


def select_and_activate(obj):
    """选择并激活对象"""
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def select_pose_bone(pb, select=True):
    """选择姿态模式下的骨骼"""
    pb.bone.select = select
    pb.bone.select_head = select
    pb.bone.select_tail = select


class OBJECT_OT_select_physical_bones(bpy.types.Operator):
    """选择受物理影响的MMD骨骼"""
    bl_idname = "object.select_physical_bones"
    bl_label = "物理骨骼"
    bl_description = "选择受物理影响的MMD骨骼"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'ERROR'}, "请选择一个对象")
            return {'CANCELLED'}

        original_mode = obj.mode

        root = find_pmx_root_with_child(obj)
        if not root:
            self.report({'ERROR'}, "未找到PMX根对象")
            return {'CANCELLED'}

        armature = find_pmx_armature(root)
        if not armature:
            self.report({'ERROR'}, "未找到骨架")
            return {'CANCELLED'}

        bl_names = get_physical_bone(root)

        deselect_all_objects()
        show_object(armature)
        select_and_activate(armature)
        bpy.ops.object.mode_set(mode='POSE')

        for bone in armature.pose.bones:
            if bone.name in bl_names:
                select_pose_bone(bone, True)
            else:
                select_pose_bone(bone, False)

        if original_mode == "EDIT":
            bpy.ops.object.mode_set(mode='EDIT')

        self.report({'INFO'}, f"已选择 {len(bl_names)} 个物理骨骼")
        return {'FINISHED'}


def get_mirror_bone_name(bone_name, pose_bones):
    """获取镜像骨骼名称，支持Blender风格(.L/.R)和MMD风格(左/右)"""
    import re
    
    # Blender风格镜像：.L <-> .R, .l <-> .r
    if bone_name.endswith('.L'):
        mirror_name = bone_name[:-2] + '.R'
        if mirror_name in pose_bones:
            return mirror_name
    elif bone_name.endswith('.R'):
        mirror_name = bone_name[:-2] + '.L'
        if mirror_name in pose_bones:
            return mirror_name
    elif bone_name.endswith('.l'):
        mirror_name = bone_name[:-2] + '.r'
        if mirror_name in pose_bones:
            return mirror_name
    elif bone_name.endswith('.r'):
        mirror_name = bone_name[:-2] + '.l'
        if mirror_name in pose_bones:
            return mirror_name
    
    # MMD风格镜像：左 -> 右, 右 -> 左
    if bone_name.startswith('左'):
        mirror_name = '右' + bone_name[1:]
        if mirror_name in pose_bones:
            return mirror_name
    elif bone_name.startswith('右'):
        mirror_name = '左' + bone_name[1:]
        if mirror_name in pose_bones:
            return mirror_name
    
    return None


class OBJECT_OT_select_mirror_bones(bpy.types.Operator):
    """选择镜像骨骼"""
    bl_idname = "object.select_mirror_bones"
    bl_label = "选择镜像骨"
    bl_description = "加选当前选中骨骼的镜像骨骼（支持.L/.R和左/右两种镜像方式）"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        if context.mode != 'POSE':
            bpy.ops.object.mode_set(mode='POSE')

        armature = obj
        pose_bones = {pb.name: pb for pb in armature.pose.bones}
        selected_bones = [pb for pb in armature.pose.bones if pb.bone.select]
        
        if not selected_bones:
            self.report({'ERROR'}, "请先选择骨骼")
            return {'CANCELLED'}

        mirror_bones_added = 0
        
        for bone in selected_bones:
            mirror_name = get_mirror_bone_name(bone.name, pose_bones)
            if mirror_name and mirror_name in pose_bones:
                mirror_bone = pose_bones[mirror_name]
                if not mirror_bone.bone.select:
                    select_pose_bone(mirror_bone, True)
                    mirror_bones_added += 1

        self.report({'INFO'}, f"已加选 {mirror_bones_added} 个镜像骨骼")
        return {'FINISHED'}


class OBJECT_OT_mirror_bone_positions(bpy.types.Operator):
    """对称左右骨骼位置"""
    bl_idname = "object.mirror_bone_positions"
    bl_label = "对称左右骨骼"
    bl_description = "将选中骨骼的位置镜像到另一侧骨骼（支持编辑模式和姿态模式）"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        mirrored_count = 0
        
        if context.mode == 'EDIT_ARMATURE':
            edit_bones = obj.data.edit_bones
            selected_bones = [bone for bone in edit_bones if bone.select]
            
            if not selected_bones:
                self.report({'ERROR'}, "请先选择骨骼")
                return {'CANCELLED'}
            
            for bone in selected_bones:
                bone_names = {b.name for b in edit_bones}
                mirror_name = get_mirror_bone_name(bone.name, bone_names)
                
                if mirror_name and mirror_name in bone_names:
                    mirror_bone = edit_bones[mirror_name]
                    
                    mirror_bone.head.x = -bone.head.x
                    mirror_bone.head.y = bone.head.y
                    mirror_bone.head.z = bone.head.z
                    
                    mirror_bone.tail.x = -bone.tail.x
                    mirror_bone.tail.y = bone.tail.y
                    mirror_bone.tail.z = bone.tail.z
                    
                    mirrored_count += 1
        
        elif context.mode == 'POSE':
            pose_bones = obj.pose.bones
            selected_bones = [pb for pb in pose_bones if pb.bone.select]
            
            if not selected_bones:
                self.report({'ERROR'}, "请先选择骨骼")
                return {'CANCELLED'}
            
            for bone in selected_bones:
                bone_names = {pb.name for pb in pose_bones}
                mirror_name = get_mirror_bone_name(bone.name, bone_names)
                
                if mirror_name and mirror_name in bone_names:
                    mirror_bone = pose_bones[mirror_name]
                    
                    mirror_bone.location.x = -bone.location.x
                    mirror_bone.location.y = bone.location.y
                    mirror_bone.location.z = bone.location.z
                    
                    source_rotation = bone.rotation_euler.copy()
                    
                    mirror_bone.rotation_mode = bone.rotation_mode
                    if bone.rotation_mode == 'QUATERNION':
                        mirror_bone.rotation_quaternion = bone.rotation_quaternion.copy()
                        mirror_bone.rotation_quaternion.x = -mirror_bone.rotation_quaternion.x
                        mirror_bone.rotation_quaternion.z = -mirror_bone.rotation_quaternion.z
                    else:
                        mirror_bone.rotation_euler.x = -source_rotation.x
                        mirror_bone.rotation_euler.y = source_rotation.y
                        mirror_bone.rotation_euler.z = -source_rotation.z
                    
                    mirrored_count += 1
        
        else:
            self.report({'ERROR'}, "请在骨骼编辑模式或姿态模式下使用")
            return {'CANCELLED'}

        self.report({'INFO'}, f"已对称 {mirrored_count} 对骨骼")
        return {'FINISHED'}


class OBJECT_OT_select_child_bones(bpy.types.Operator):
    """选择子级骨骼"""
    bl_idname = "object.select_child_bones"
    bl_label = "选择子级骨骼"
    bl_description = "加选当前选中骨骼的所有子级骨骼"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个骨架")
            return {'CANCELLED'}

        armature = obj
        
        if context.mode == 'POSE':
            pose_bones = armature.pose.bones
            selected_bones = [pb for pb in pose_bones if pb.bone.select]
            
            def get_all_children(bone):
                children = []
                for child in pose_bones:
                    if child.parent == bone:
                        children.append(child)
                        children.extend(get_all_children(child))
                return children
            
            added_count = 0
            for bone in selected_bones:
                children = get_all_children(bone)
                for child in children:
                    if not child.bone.select:
                        select_pose_bone(child, True)
                        added_count += 1
            
        elif context.mode == 'EDIT_ARMATURE':
            edit_bones = armature.data.edit_bones
            selected_bones = [bone for bone in edit_bones if bone.select]
            
            def get_all_children_edit(bone):
                children = []
                for child in edit_bones:
                    if child.parent == bone:
                        children.append(child)
                        children.extend(get_all_children_edit(child))
                return children
            
            added_count = 0
            for bone in selected_bones:
                children = get_all_children_edit(bone)
                for child in children:
                    if not child.select:
                        child.select = True
                        added_count += 1
        
        else:
            self.report({'ERROR'}, "请在姿态模式或编辑模式下使用")
            return {'CANCELLED'}

        self.report({'INFO'}, f"已加选 {added_count} 个子级骨骼")
        return {'FINISHED'}