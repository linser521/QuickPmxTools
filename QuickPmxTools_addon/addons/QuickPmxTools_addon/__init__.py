import bpy

# Hardcode addon name to avoid config dependency
__addon_name__ = "QuickPmxTools_addon"
from .i18n.dictionary import dictionary
from ...common.class_loader import auto_load
from ...common.class_loader.auto_load import add_properties, remove_properties
from ...common.i18n.dictionary import common_dictionary
from ...common.i18n.i18n import load_dictionary

# Add-on info
bl_info = {
    "name": "QuickPmxTools",
    "author": "lin1",
    "blender": (4, 2, 0),
    "version": (1, 0, 41),
    "description": "PMX model tools for Blender",
    "warning": "",
    "doc_url": "",
    "tracker_url": "",
    "support": "COMMUNITY",
    "category": "Mesh"
}

_addon_properties = {}


# You may declare properties like following, framework will automatically add and remove them.
# Do not define your own property group class in the __init__.py file. Define it in a separate file and import it here.
# 注意不要在__init__.py文件中自定义PropertyGroup类。请在单独的文件中定义它们并在此处导入。
_addon_properties = {
    bpy.types.Scene: {
        "quick_morph_bone_name": bpy.props.StringProperty(
            name="Bone Name",
            description="Name of the bone to scale"
        ),
        "quick_morph_scale_factor": bpy.props.FloatProperty(
            name="Scale Factor",
            description="Scale factor for bones",
            default=1.5,
            min=0.1,
            max=5.0
        ),
        "quick_morph_left_suffix": bpy.props.StringProperty(
            name="Left Suffix",
            description="Suffix for left side shape keys",
            default=".L"
        ),
        "quick_morph_right_suffix": bpy.props.StringProperty(
            name="Right Suffix",
            description="Suffix for right side shape keys",
            default=".R"
        ),
        "quick_morph_split_bone_count": bpy.props.IntProperty(
            name="Split Count",
            description="Number of segments to split the bone into",
            default=2,
            min=2,
            max=10
        ),
        "quick_morph_middle_bone_count": bpy.props.IntProperty(
            name="Middle Count",
            description="Number of middle bones to add",
            default=1,
            min=1,
            max=10
        ),
    },
}

def register():
    # Add properties first before registering classes
    add_properties(_addon_properties)
    
    # Register classes
    auto_load.init()
    auto_load.register()

    # Internationalization
    load_dictionary(dictionary)
    bpy.app.translations.register(__addon_name__, common_dictionary)

    print("{} addon is installed.".format(__addon_name__))


def unregister():
    # Internationalization
    bpy.app.translations.unregister(__addon_name__)
    
    # unRegister classes
    auto_load.unregister()
    
    # Remove properties after unregistering classes
    remove_properties(_addon_properties)
    
    print("{} addon is uninstalled.".format(__addon_name__))
