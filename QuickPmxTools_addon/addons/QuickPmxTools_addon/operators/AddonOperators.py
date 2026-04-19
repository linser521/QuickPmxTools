import bpy
import math
import mathutils

# Hardcode addon name to avoid config dependency
__addon_name__ = "QuickPmxTools_addon"


class EmptyShapeKeyItem(bpy.types.PropertyGroup):
    name: bpy.props.StringProperty(name="Shape Key Name")
    selected: bpy.props.BoolProperty(name="Selected", default=True)


class SplitMorphLeftRightOperator(bpy.types.Operator):
    '''Split selected morph target into left (x > 0) and right (x < 0) sides. 将选中的形态键按照X轴位置拆分为左右两个独立的形态键，左侧顶点移动到左键，右侧顶点移动到右键'''
    bl_idname = "object.split_morph_left_right"
    bl_label = "拆分左右表情"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        if len(obj.data.shape_keys.key_blocks) < 2:
            return False
        # 检查是否有选中的形态键
        shape_keys = obj.data.shape_keys
        if not shape_keys.use_relative:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        if not obj.data.shape_keys:
            self.report({'WARNING'}, "No shape keys found")
            return {'CANCELLED'}
        
        key_blocks = obj.data.shape_keys.key_blocks
        base_shape = key_blocks[0]  # Basis
        
        # 获取选中的形态键索引
        active_shape_key_index = obj.active_shape_key_index
        if active_shape_key_index <= 0:
            self.report({'WARNING'}, "Please select a shape key (not Basis)")
            return {'CANCELLED'}
        
        shape = key_blocks[active_shape_key_index]
        
        # 使用自定义后缀
        left_suffix = context.scene.quick_morph_left_suffix
        right_suffix = context.scene.quick_morph_right_suffix
        left_name = f"{shape.name}{left_suffix}"
        right_name = f"{shape.name}{right_suffix}"
        
        # 检查是否已存在
        if left_name in key_blocks or right_name in key_blocks:
            self.report({'WARNING'}, f"Left or right shape key already exists for {shape.name}")
            return {'CANCELLED'}
        
        # 创建左右形态键
        new_shape_left = obj.shape_key_add(name=left_name, from_mix=False)
        new_shape_right = obj.shape_key_add(name=right_name, from_mix=False)
        
        # 获取网格数据
        mesh = obj.data
        
        # 遍历所有顶点
        for vert_idx in range(len(mesh.vertices)):
            # 获取基础位置和形态键位置
            base_pos = base_shape.data[vert_idx].co
            shape_pos = shape.data[vert_idx].co
            
            # 计算顶点在形态键中的偏移
            offset = shape_pos - base_pos
            
            # 根据顶点在基础形态中的X位置决定左右
            # 如果顶点在X>0区域（右侧），则在右侧形态键中应用偏移
            # 如果顶点在X<0区域（左侧），则在左侧形态键中应用偏移
            if base_pos.x > 0.0001:  # 右侧顶点
                # 右侧形态键：应用原偏移
                new_shape_right.data[vert_idx].co = base_pos + offset
                # 左侧形态键：保持基础位置（无变化）
                new_shape_left.data[vert_idx].co = base_pos.copy()
            elif base_pos.x < -0.0001:  # 左侧顶点
                # 左侧形态键：应用原偏移
                new_shape_left.data[vert_idx].co = base_pos + offset
                # 右侧形态键：保持基础位置（无变化）
                new_shape_right.data[vert_idx].co = base_pos.copy()
            else:  # 中间顶点（X接近0）
                # 中间顶点在两侧都应用偏移（保持连续性）
                new_shape_left.data[vert_idx].co = base_pos + offset
                new_shape_right.data[vert_idx].co = base_pos + offset
        
        self.report({'INFO'}, f"Shape key '{shape.name}' split into '{left_name}' and '{right_name}'")
        return {'FINISHED'}


class BoneScaleToShapeKeyOperator(bpy.types.Operator):
    '''Scale selected bones and convert to shape key. 将选中的骨骼按照指定倍数进行放缩，然后将放缩后的网格变形转换为形态键'''
    bl_idname = "object.bone_scale_to_shape_key"
    bl_label = "骨骼放缩转形态键"
    bl_options = {'REGISTER', 'UNDO'}

    scale_factor: bpy.props.FloatProperty(
        name="Scale Factor",
        description="Scale factor for bones",
        default=1.5,
        min=0.1,
        max=5.0
    )

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        # 检查是否有绑定的骨骼（Armature）
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE':
                return True
        return False

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        # 找到绑定的Armature
        armature = None
        armature_modifier = None
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE' and modifier.object:
                armature = modifier.object
                armature_modifier = modifier
                break
        
        if not armature:
            self.report({'WARNING'}, "No armature found in modifiers")
            return {'CANCELLED'}
        
        # 使用场景中的bone_name
        bone_name = context.scene.quick_morph_bone_name
        if not bone_name:
            self.report({'WARNING'}, "Please select a bone")
            return {'CANCELLED'}
        
        if bone_name not in armature.data.bones:
            self.report({'WARNING'}, f"Bone '{bone_name}' not found")
            return {'CANCELLED'}
        
        # 记录当前选中的对象
        original_active = context.view_layer.objects.active
        
        # 获取基础形态键（Basis）的顶点位置
        basis_shape = obj.data.shape_keys.key_blocks[0]
        basis_coords = [v.co.copy() for v in basis_shape.data]
        
        # 切换到骨骼对象
        context.view_layer.objects.active = armature
        
        # 切换到姿态模式
        bpy.ops.object.mode_set(mode='POSE')
        
        # 选中目标骨骼
        armature.data.bones.active = armature.data.bones[bone_name]
        bpy.ops.pose.select_all(action='DESELECT')
        armature.data.bones[bone_name].select = True
        
        # 记录初始缩放
        initial_scale = armature.pose.bones[bone_name].scale.copy()
        
        # 应用缩放（直接修改scale属性）
        armature.pose.bones[bone_name].scale = (
            initial_scale.x * self.scale_factor,
            initial_scale.y * self.scale_factor,
            initial_scale.z * self.scale_factor
        )
        
        # 强制更新场景
        bpy.context.view_layer.update()
        
        # 切换回物体模式
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # 切换回网格对象
        context.view_layer.objects.active = obj
        
        # 应用骨骼修改器以获取变形后的网格
        # 创建一个临时网格来存储变形后的状态
        depsgraph = context.evaluated_depsgraph_get()
        obj_eval = obj.evaluated_get(depsgraph)
        mesh_eval = obj_eval.to_mesh()
        
        # 创建新的形态键
        shape_key_name = f"Scale_{bone_name}_{self.scale_factor:.2f}"
        new_shape_key = obj.shape_key_add(name=shape_key_name, from_mix=False)
        
        # 复制变形后的网格状态到新形态键
        for vert_idx in range(len(mesh_eval.vertices)):
            new_shape_key.data[vert_idx].co = mesh_eval.vertices[vert_idx].co
        
        # 清理临时网格
        obj_eval.to_mesh_clear()
        
        # 恢复骨骼的初始状态
        context.view_layer.objects.active = armature
        bpy.ops.object.mode_set(mode='POSE')
        armature.pose.bones[bone_name].scale = initial_scale
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # 恢复原始选中的对象
        context.view_layer.objects.active = original_active
        
        self.report({'INFO'}, f"Shape key '{shape_key_name}' created")
        return {'FINISHED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)


class SelectMaterialOperator(bpy.types.Operator):
    '''Select Material'''
    bl_idname = "object.select_material"
    bl_label = "选择材质"
    bl_options = {'REGISTER', 'UNDO'}

    material_index: bpy.props.IntProperty(
        name="Material Index",
        description="材质索引",
        default=0
    )

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "请选择一个网格对象")
            return {'CANCELLED'}

        # 检查材质索引是否有效
        if self.material_index < 0 or self.material_index >= len(obj.data.materials):
            self.report({'ERROR'}, "无效的材质索引")
            return {'CANCELLED'}

        # 设置活动材质索引
        obj.active_material_index = self.material_index

        self.report({'INFO'}, f"已选择材质: {obj.data.materials[self.material_index].name}")
        return {'FINISHED'}


class ResetSelectedVerticesOperator(bpy.types.Operator):
    '''Reset selected vertices to basis shape position. 在编辑模式下，将选中的顶点恢复到基型（Basis）的位置，重置顶点的位移'''
    bl_idname = "mesh.reset_selected_vertices"
    bl_label = "重置选中顶点"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if obj.mode != 'EDIT':
            return False
        if not obj.data.shape_keys:
            return False
        if not obj.active_shape_key:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        active_shape_key = obj.active_shape_key
        if not active_shape_key:
            self.report({'WARNING'}, "No active shape key")
            return {'CANCELLED'}
        
        basis_shape = obj.data.shape_keys.key_blocks[0]
        if active_shape_key == basis_shape:
            self.report({'WARNING'}, "Cannot reset Basis shape key")
            return {'CANCELLED'}
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        selected_verts = [v for v in obj.data.vertices if v.select]
        
        if not selected_verts:
            self.report({'WARNING'}, "No vertices selected")
            bpy.ops.object.mode_set(mode='EDIT')
            return {'CANCELLED'}
        
        for vert in selected_verts:
            active_shape_key.data[vert.index].co = basis_shape.data[vert.index].co
        
        bpy.ops.object.mode_set(mode='EDIT')
        
        self.report({'INFO'}, f"Reset {len(selected_verts)} vertices to basis position")
        return {'FINISHED'}


class ResetAllVerticesOperator(bpy.types.Operator):
    '''Reset all vertices in current shape key to basis position. 将当前形态键的所有顶点恢复到基型（Basis）的位置'''
    bl_idname = "quickpmx.reset_all_vertices"
    bl_label = "重置顶点"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        if not obj.data.shape_keys.key_blocks:
            return False
        if not obj.active_shape_key:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        active_shape_key = obj.active_shape_key
        if not active_shape_key:
            self.report({'WARNING'}, "No active shape key")
            return {'CANCELLED'}
        
        basis_shape = obj.data.shape_keys.key_blocks[0]
        if active_shape_key == basis_shape:
            self.report({'WARNING'}, "Cannot reset Basis shape key")
            return {'CANCELLED'}
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        for vert in obj.data.vertices:
            active_shape_key.data[vert.index].co = basis_shape.data[vert.index].co
        
        if context.mode == 'EDIT_MESH':
            bpy.ops.object.mode_set(mode='EDIT')
        
        self.report({'INFO'}, f"Reset all {len(obj.data.vertices)} vertices to basis position")
        return {'FINISHED'}


class SelectDifferentVerticesOperator(bpy.types.Operator):
    '''Select vertices that differ from basis shape. 选择当前形态键中与基型（Basis）有差异的顶点'''
    bl_idname = "mesh.select_different_vertices"
    bl_label = "选择相异顶点"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if obj.mode != 'EDIT':
            return False
        if not obj.data.shape_keys:
            return False
        if not obj.active_shape_key:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        active_shape_key = obj.active_shape_key
        if not active_shape_key:
            self.report({'WARNING'}, "No active shape key")
            return {'CANCELLED'}
        
        basis_shape = obj.data.shape_keys.key_blocks[0]
        if active_shape_key == basis_shape:
            self.report({'WARNING'}, "Basis shape key has no differences")
            return {'CANCELLED'}
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        diff_count = 0
        for vert in obj.data.vertices:
            active_co = active_shape_key.data[vert.index].co
            basis_co = basis_shape.data[vert.index].co
            
            if (active_co - basis_co).length > 0.0001:
                vert.select = True
                diff_count += 1
            else:
                vert.select = False
        
        bpy.ops.object.mode_set(mode='EDIT')
        
        self.report({'INFO'}, f"Selected {diff_count} vertices that differ from basis")
        return {'FINISHED'}


class RememberVerticesOperator(bpy.types.Operator):
    '''Remember selected vertices'''
    bl_idname = "object.remember_vertices"
    bl_label = "记忆顶点"
    bl_options = {'REGISTER', 'UNDO'}
    
    group: bpy.props.IntProperty(
        name="Group",
        description="Vertex group number",
        default=1,
        min=1,
        max=5
    )
    
    def execute(self, context):
        obj = context.active_object
        if obj is None or obj.type != 'MESH':
            self.report({'WARNING'}, "Select a mesh object first")
            return {'CANCELLED'}
        
        original_mode = obj.mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        selected_vertices = [v.index for v in obj.data.vertices if v.select]
        
        if not selected_vertices:
            self.report({'WARNING'}, "No vertices selected")
            bpy.ops.object.mode_set(mode=original_mode)
            return {'CANCELLED'}
        
        if 'vertex_groups_memory' not in obj:
            obj['vertex_groups_memory'] = {}
        
        obj['vertex_groups_memory'][f'group_{self.group}'] = selected_vertices
        
        bpy.ops.object.mode_set(mode=original_mode)
        
        self.report({'INFO'}, f"Remembered {len(selected_vertices)} vertices in group {self.group}")
        return {'FINISHED'}


class SelectVerticesOperator(bpy.types.Operator):
    '''Select remembered vertices'''
    bl_idname = "object.select_vertices"
    bl_label = "选择顶点"
    bl_options = {'REGISTER', 'UNDO'}
    
    group: bpy.props.IntProperty(
        name="Group",
        description="Vertex group number",
        default=1,
        min=1,
        max=5
    )
    
    def execute(self, context):
        obj = context.active_object
        if obj is None or obj.type != 'MESH':
            self.report({'WARNING'}, "Select a mesh object first")
            return {'CANCELLED'}
        
        if 'vertex_groups_memory' not in obj or f'group_{self.group}' not in obj['vertex_groups_memory']:
            self.report({'WARNING'}, f"No vertices remembered in group {self.group}")
            return {'CANCELLED'}
        
        remembered_vertices = obj['vertex_groups_memory'][f'group_{self.group}']
        
        original_mode = obj.mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        bpy.ops.object.select_all(action='DESELECT')
        
        for vert_idx in remembered_vertices:
            obj.data.vertices[vert_idx].select = True
        
        if original_mode == 'EDIT':
            bpy.ops.object.mode_set(mode='EDIT')
        
        self.report({'INFO'}, f"Selected {len(remembered_vertices)} vertices from group {self.group}")
        return {'FINISHED'}


class SplitBoneOperator(bpy.types.Operator):
    '''Split bone with weight transfer'''
    bl_idname = "armature.split_bone"
    bl_label = "分割骨骼"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'ARMATURE':
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个ARMATURE对象")
            return {'CANCELLED'}

        original_mode = obj.mode
        
        if original_mode != 'EDIT':
            bpy.ops.object.mode_set(mode='EDIT')

        selected_bones = context.selected_bones
        if not selected_bones:
            self.report({'ERROR'}, "请选中要分割的骨骼")
            if original_mode != 'EDIT':
                bpy.ops.object.mode_set(mode=original_mode)
            return {'CANCELLED'}

        split_count = getattr(context.scene, "quick_morph_split_bone_count", 2)
        
        armature_obj = obj
        edit_bones = armature_obj.data.edit_bones
        new_bone_names = []
        
        for bone in list(selected_bones):
            bone_name = bone.name
            
            orig_edit_bone = edit_bones.get(bone_name)
            if orig_edit_bone is None:
                continue
            
            corrected_points = [orig_edit_bone.head.lerp(orig_edit_bone.tail, i / split_count) for i in range(split_count + 1)]
            
            new_bones = []
            names = []
            for i in range(1, split_count + 1):
                new_name = f"{bone_name}_{i}"
                new_bone = edit_bones.new(new_name)
                new_bone.head = corrected_points[i - 1].copy()
                new_bone.tail = corrected_points[i].copy()
                new_bone.roll = orig_edit_bone.roll
                if i > 1:
                    new_bone.parent = new_bones[i - 2]
                    new_bone.use_connect = True
                new_bones.append(new_bone)
                names.append(new_name)
            
            orig_parent = orig_edit_bone.parent
            if orig_parent:
                new_bones[0].parent = orig_parent
            for child in list(orig_edit_bone.children):
                child.parent = new_bones[-1]
            
            edit_bones.remove(orig_edit_bone)
            new_bone_names.extend(names)
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        armature_obj.data.update_tag()
        
        for mesh_obj in context.scene.objects:
            if mesh_obj.type != 'MESH':
                continue
            
            modifier = None
            for mod in mesh_obj.modifiers:
                if mod.type == 'ARMATURE' and mod.object == armature_obj:
                    modifier = mod
                    break
            
            if not modifier:
                continue
            
            for bone_name in new_bone_names:
                if bone_name.endswith('_1'):
                    original_name = bone_name[:-2]
                    orig_vg = mesh_obj.vertex_groups.get(original_name)
                    if orig_vg:
                        tmp_vg = mesh_obj.vertex_groups.new(name="TMP_" + original_name)
                        for v in mesh_obj.data.vertices:
                            try:
                                w = orig_vg.weight(v.index)
                                tmp_vg.add([v.index], w, 'REPLACE')
                            except RuntimeError:
                                continue
                        mesh_obj.vertex_groups.remove(orig_vg)
                        
                        self._split_vertex_group(mesh_obj, new_bone_names, original_name, split_count, armature_obj, tmp_vg)
        
        if original_mode != 'OBJECT':
            bpy.ops.object.mode_set(mode=original_mode)

        self.report({'INFO'}, f"已分割 {len(selected_bones)} 个骨骼")
        return {'FINISHED'}
    
    def _split_vertex_group(self, mesh_obj, new_bone_names, bone_name, split_count, armature_obj, tmp_vg):
        import math
        
        new_vgs = []
        for new_name in new_bone_names:
            if new_name.startswith(bone_name):
                vg = mesh_obj.vertex_groups.new(name=new_name)
                new_vgs.append(vg)
        
        if not new_vgs:
            mesh_obj.vertex_groups.remove(tmp_vg)
            return
        
        mesh_inv = mesh_obj.matrix_world.inverted()
        arm_data = armature_obj.data
        bone_first = arm_data.bones.get(new_bone_names[0])
        bone_last = arm_data.bones.get(new_bone_names[-1])
        
        if not bone_first or not bone_last:
            mesh_obj.vertex_groups.remove(tmp_vg)
            return
        
        chain_start_world = armature_obj.matrix_world @ bone_first.head_local
        chain_end_world = armature_obj.matrix_world @ bone_last.tail_local
        chain_start_local = mesh_inv @ chain_start_world
        chain_end_local = mesh_inv @ chain_end_world
        chain_vec = chain_end_local - chain_start_local
        chain_len_sq = chain_vec.length_squared
        
        if chain_vec.length == 0:
            mesh_obj.vertex_groups.remove(tmp_vg)
            return
        
        for v in mesh_obj.data.vertices:
            try:
                orig_w = tmp_vg.weight(v.index)
            except RuntimeError:
                orig_w = 0.0
            
            if orig_w == 0.0:
                continue
            
            diff = v.co - chain_start_local
            f = max(0.0, min(1.0, diff.dot(chain_vec) / chain_len_sq))
            pos = f * split_count - 0.5
            pos = max(0, min(split_count - 1, pos))
            i_seg = int(math.floor(pos))
            local_factor = pos - i_seg
            
            if i_seg == split_count - 1:
                new_vgs[i_seg].add([v.index], orig_w, 'REPLACE')
            else:
                blend = 0.5 * (1 - math.cos(math.pi * local_factor))
                left_val = 1.0 - blend
                right_val = blend
                
                new_vgs[i_seg].add([v.index], orig_w * left_val, 'REPLACE')
                new_vgs[i_seg+1].add([v.index], orig_w * right_val, 'REPLACE')
        
        mesh_obj.vertex_groups.remove(tmp_vg)


class AddMiddleBoneOperator(bpy.types.Operator):
    '''Add bone in the middle of selected bones (same as subdivide)'''
    bl_idname = "armature.add_middle_bone"
    bl_label = "添加中间骨骼"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'ARMATURE':
            return False
        if obj.mode != 'EDIT':
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'ARMATURE':
            self.report({'ERROR'}, "请选择一个ARMATURE对象")
            return {'CANCELLED'}

        if obj.mode != 'EDIT':
            self.report({'ERROR'}, "请切换到编辑模式")
            return {'CANCELLED'}

        selected_bones = context.selected_bones
        if not selected_bones:
            self.report({'ERROR'}, "请选中要添加中间骨骼的骨骼")
            return {'CANCELLED'}

        bone_count = getattr(context.scene, "quick_morph_middle_bone_count", 1)
        
        for i in range(bone_count):
            bpy.ops.armature.subdivide()

        self.report({'INFO'}, f"已细分 {len(selected_bones)} 个骨骼，添加了 {len(selected_bones) * bone_count} 个中间骨骼")
        return {'FINISHED'}


class DeleteEmptyVertexGroupsOperator(bpy.types.Operator):
    '''Delete empty vertex groups'''
    bl_idname = "object.delete_empty_vertex_groups"
    bl_label = "删除空顶点组"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "请选择一个网格对象")
            return {'CANCELLED'}

        if not obj.vertex_groups:
            self.report({'INFO'}, "没有顶点组")
            return {'FINISHED'}

        deleted_count = 0
        for vg in obj.vertex_groups[:]:
            is_empty = True
            for v in obj.data.vertices:
                for g in v.groups:
                    if g.group == vg.index:
                        is_empty = False
                        break
                if not is_empty:
                    break

            if is_empty:
                obj.vertex_groups.remove(vg)
                deleted_count += 1

        self.report({'INFO'}, f"已删除 {deleted_count} 个空顶点组")
        return {'FINISHED'}


class SelectMaterialOperator(bpy.types.Operator):
    '''Select Material'''
    bl_idname = "object.select_material"
    bl_label = "选择材质"
    bl_options = {'REGISTER', 'UNDO'}

    material_index: bpy.props.IntProperty(
        name="Material Index",
        description="材质索引",
        default=0
    )

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "请选择一个网格对象")
            return {'CANCELLED'}

        if self.material_index < 0 or self.material_index >= len(obj.data.materials):
            self.report({'ERROR'}, "无效的材质索引")
            return {'CANCELLED'}

        obj.active_material_index = self.material_index

        self.report({'INFO'}, f"已选择材质: {obj.data.materials[self.material_index].name}")
        return {'FINISHED'}


class DeleteEmptyShapeKeysOperator(bpy.types.Operator):
    '''Delete empty shape keys (no vertex movement). 删除没有顶点移动的空形态键'''
    bl_idname = "object.delete_empty_shape_keys"
    bl_label = "删除空键"
    bl_options = {'REGISTER', 'UNDO'}

    empty_shape_keys: bpy.props.CollectionProperty(
        type=EmptyShapeKeyItem
    )

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        if not obj.data.shape_keys:
            self.report({'WARNING'}, "No shape keys found")
            return {'CANCELLED'}
        
        if len(self.empty_shape_keys) > 0:
            key_blocks = obj.data.shape_keys.key_blocks
            deleted_count = 0
            deleted_names = []
            
            for item in self.empty_shape_keys:
                if item.selected:
                    shape_key_name = item.name
                    if shape_key_name in key_blocks:
                        obj.shape_key_remove(key_blocks[shape_key_name])
                        deleted_count += 1
                        deleted_names.append(shape_key_name)
            
            if deleted_count > 0:
                self.report({'INFO'}, f"Deleted {deleted_count} empty shape keys: {', '.join(deleted_names)}")
            else:
                self.report({'WARNING'}, "No shape keys were deleted")
            
            return {'FINISHED'}
        
        key_blocks = obj.data.shape_keys.key_blocks
        basis_shape = key_blocks[0]
        
        empty_shape_keys = []
        
        for i, shape_key in enumerate(key_blocks):
            if i == 0:
                continue
            
            has_movement = False
            for vert_idx in range(len(obj.data.vertices)):
                base_pos = basis_shape.data[vert_idx].co
                shape_pos = shape_key.data[vert_idx].co
                
                if (shape_pos - base_pos).length > 0.0001:
                    has_movement = True
                    break
            
            if not has_movement:
                empty_shape_keys.append(shape_key.name)
        
        if not empty_shape_keys:
            self.report({'INFO'}, "No empty shape keys found")
            return {'FINISHED'}
        
        self.empty_shape_keys.clear()
        for shape_key_name in empty_shape_keys:
            item = self.empty_shape_keys.add()
            item.name = shape_key_name
        
        return context.window_manager.invoke_props_dialog(self)
    
    def draw(self, context):
        layout = self.layout
        layout.label(text="Select empty shape keys to delete:")
        layout.separator()
        
        for item in self.empty_shape_keys:
            row = layout.row()
            row.prop(item, "selected", text="")
            row.label(text=item.name)
    
    def invoke(self, context, event):
        return self.execute(context)


class ShrinkToBoneShapeKeyOperator(bpy.types.Operator):
    '''Shrink mesh to bone position and create shape key. 将选中物体以所选骨骼的位置为中心，按照指定倍数缩小，然后创建形态键'''
    bl_idname = "object.shrink_to_bone_shape_key"
    bl_label = "缩小到骨骼位置"
    bl_options = {'REGISTER', 'UNDO'}

    scale_factor: bpy.props.FloatProperty(
        name="Scale Factor",
        description="Scale factor for shrinking",
        default=0.01,
        min=0.001,
        max=1.0
    )

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE':
                return True
        return False

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        armature = None
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE' and modifier.object:
                armature = modifier.object
                break
        
        if not armature:
            self.report({'WARNING'}, "No armature found in modifiers")
            return {'CANCELLED'}
        
        bone_name = context.scene.quick_morph_bone_name
        if not bone_name:
            self.report({'WARNING'}, "Please select a bone")
            return {'CANCELLED'}
        
        if bone_name not in armature.data.bones:
            self.report({'WARNING'}, f"Bone '{bone_name}' not found")
            return {'CANCELLED'}
        
        pose_bone = armature.pose.bones[bone_name]
        bone_matrix = armature.matrix_world @ pose_bone.matrix
        bone_location = bone_matrix.translation
        
        shape_key_name = f"ShrinkTo_{bone_name}_{self.scale_factor:.3f}"
        new_shape_key = obj.shape_key_add(name=shape_key_name, from_mix=False)
        
        basis_shape = obj.data.shape_keys.key_blocks[0]
        
        for vert_idx in range(len(obj.data.vertices)):
            base_pos = basis_shape.data[vert_idx].co
            world_base_pos = obj.matrix_world @ base_pos
            vector = world_base_pos - bone_location
            scaled_vector = vector * self.scale_factor
            world_new_pos = bone_location + scaled_vector
            new_pos = obj.matrix_world.inverted() @ world_new_pos
            new_shape_key.data[vert_idx].co = new_pos
        
        self.report({'INFO'}, f"Shape key '{shape_key_name}' created")
        return {'FINISHED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)


class PoseToShapeKeyOperator(bpy.types.Operator):
    '''Convert current bone pose to shape key. 将当前姿态模式下骨骼的姿态转换为形态键，保存当前的网格变形状态'''
    bl_idname = "object.pose_to_shape_key"
    bl_label = "姿态转形态键"
    bl_options = {'REGISTER', 'UNDO'}

    shape_key_name: bpy.props.StringProperty(
        name="Shape Key Name",
        description="Name for the new shape key",
        default="Pose"
    )

    @classmethod
    def poll(cls, context: bpy.types.Context):
        obj = context.active_object
        if obj is None:
            return False
        if obj.type != 'MESH':
            return False
        if not obj.data.shape_keys:
            return False
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE':
                return True
        return False

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        
        armature = None
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE' and modifier.object:
                armature = modifier.object
                break
        
        if not armature:
            self.report({'WARNING'}, "No armature found in modifiers")
            return {'CANCELLED'}
        
        depsgraph = context.evaluated_depsgraph_get()
        obj_eval = obj.evaluated_get(depsgraph)
        mesh_eval = obj_eval.to_mesh()
        
        new_shape_key = obj.shape_key_add(name=self.shape_key_name, from_mix=False)
        
        for vert_idx in range(len(mesh_eval.vertices)):
            new_shape_key.data[vert_idx].co = mesh_eval.vertices[vert_idx].co
        
        obj_eval.to_mesh_clear()
        
        self.report({'INFO'}, f"Shape key '{self.shape_key_name}' created from current pose")
        return {'FINISHED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)


class SelectMaterialOperator(bpy.types.Operator):
    '''Select Material'''
    bl_idname = "object.select_material"
    bl_label = "选择材质"
    bl_options = {'REGISTER', 'UNDO'}

    material_index: bpy.props.IntProperty(
        name="Material Index",
        description="材质索引",
        default=0
    )

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "请选择一个网格对象")
            return {'CANCELLED'}

        if self.material_index < 0 or self.material_index >= len(obj.data.materials):
            self.report({'ERROR'}, "无效的材质索引")
            return {'CANCELLED'}

        obj.active_material_index = self.material_index

        self.report({'INFO'}, f"已选择材质: {obj.data.materials[self.material_index].name}")
        return {'FINISHED'}