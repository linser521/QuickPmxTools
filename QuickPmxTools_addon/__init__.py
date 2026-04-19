from .addons.QuickPmxTools_addon import register as addon_register, unregister as addon_unregister

bl_info = {
    "name": 'QuickPmxTools',
    "author": 'lin1',
    "blender": (4, 2, 0),
    "version": (1, 0, 41),
    "description": 'PMX model tools for Blender',
    "warning": '',
    "doc_url": '',
    "tracker_url": '',
    "support": 'COMMUNITY',
    "category": 'Mesh'
}

def register():
    addon_register()

def unregister():
    addon_unregister()

    