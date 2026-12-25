"""A depth of 1.0 means the key is fully pressed on this animation frame."""
TYPING=('lazy','work','tail','rush','bonk')
RESTING=('box','hat','loaf','stare','sleep')
DEPTHS=(0,.42,.83,1,1,.42,0)
BONK=(0,.08,.21,.45,.8,1,1,1,.75,.23,-.12,-.14,-.1,-.05)


def depths(mode):
    return BONK if mode=='bonk' else DEPTHS
