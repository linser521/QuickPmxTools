# Properties package init file

from . import rigid_body


def register():
    rigid_body.register()


def unregister():
    rigid_body.unregister()