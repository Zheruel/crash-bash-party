"""Build Bijan Bowen's playable rigs and portraits from the studio photo and character artwork.

Run with uv run --with numpy --with scipy tools/build_bijan.py and ImageMagick 7.
"""
from copy import deepcopy
import subprocess

from pathlib import Path
from tempfile import TemporaryDirectory

from bijan_body import build_body, paint_outfit
from bijan_head import character_texture, face_mesh
from build_top_g import ASSETS, Model
from custom_character_assets import add_group_clips
from custom_rider_variants import DONORS, body_vertices, build
from top_g_ground import ground_clips, podium_shrug, quaternion


BASE = 9201
PODIUM = 9212
REST = (0, 0, 0)


def character():
    with TemporaryDirectory() as folder:
        texture = Path(folder) / 'head.ppm'
        character_texture(texture)
        atlas = Path(folder) / 'character.ppm'
        paint_outfit(texture, atlas)
        model = Model(atlas, 'Bijan Bowen', 'tools/build_bijan.py', texture_size=1024)
    # Move sockets with the wider body. The shared hand and crate tracks still
    # solve from these sockets, keeping the grip centered between the palms.
    for side,label in [(-1,'R'),(1,'L')]:
        model.doc['nodes'][model.nodes['Shoulder'+label]]['translation'][0] = side*.290
        model.doc['nodes'][model.nodes['Hip'+label]]['translation'][0] = side*.165
        model.doc['nodes'][model.nodes['Shoulder'+label]]['rotation'] = quaternion(-6,0,side*16)
        model.doc['nodes'][model.nodes['Elbow'+label]]['rotation'] = quaternion(-12,0,0)
    model.doc['nodes'][model.nodes['Head']]['translation'] = [0,.548,.012]
    model.mesh('Head', *face_mesh())
    build_body(model)
    podium = deepcopy(model)

    # Look between the camera and a demo, then present the result with an open-arm gesture.
    idle = {'Head':[(0,-7,0),(1,-1,0),(2,7,-2),(0,-7,0)],
            'Jacket':[(0,-1,0),(-2,1,0),(0,2,-1),(0,-1,0)],
            'ShoulderR':[(-8,0,-14)]*4, 'ShoulderL':[(-8,0,14)]*4,
            'ElbowR':[(-19,0,0)]*4, 'ElbowL':[(-19,0,0)]*4}
    presentation = {'Head':[REST,(-6,-10,-3),(2,4,1),REST],
                    'Jacket':[REST,(-4,-6,-1),(-2,2,0),REST],
                    'ShoulderL':[REST,(-20,6,55),(-26,10,64),REST],
                    'ShoulderR':[REST,(-20,-4,-43),(-18,-4,-36),REST],
                    'ElbowL':[REST,(-86,0,0),(-57,0,0),REST],
                    'ElbowR':[REST,(-74,0,0),(-58,0,0),REST]}
    shrug={'Head':[REST,(2,-5,-2),(2,-5,-2),REST],
           'Jacket':[REST,(-2,0,0),(-2,0,0),REST],
           'ShoulderR':[(-8,0,-14),(-10,8,-32),(-10,8,-32),(-8,0,-14)],
           'ShoulderL':[(-8,0,14),(-10,-8,34),(-10,-8,34),(-8,0,14)],
           'ElbowR':[(-19,0,0),(-62,-15,0),(-62,-15,0),(-19,0,0)],
           'ElbowL':[(-19,0,0),(-61,15,0),(-61,15,0),(-19,0,0)]}
    model.doc['animations'] = ground_clips(model, model.clip('idle',[0,10,22,31],idle),
        model.clip('win',[0,10,35,47],presentation), model.clip('taunt',[0,9,28,39],shrug))
    add_group_clips(model.doc, model.data, model.accessor)
    model.write(BASE)

    # Podium geometry lives in the base buffer. Only its three clips need new bytes.
    podium.doc['buffers'] = list(model.doc['buffers'])
    podium.data.clear()
    podium.doc['nodes'][podium.nodes['Jacket']]['children'].remove(podium.nodes['CrateGrip'])
    podium.doc['nodes'].pop()
    # Hold eye contact before one shoulder rises. The other palm follows a beat
    # later, then both lower while the head gives a small acknowledgment.
    podium_win = {
        'Head': [(0,5,0),(0,5,0),(2,-5,-2),(2,-6,-3),(5,-2,-1),(-1,3,0),(0,5,0)],
        'Jacket': [REST,REST,(-2,1,-2),(-2,1,-2),(-1,0,-1),REST,REST],
        'ShoulderR': [(-8,0,-14),(-8,0,-14),(-15,5,-39),(-16,7,-40),(-16,6,-35),(-9,0,-20),(-8,0,-14)],
        'ShoulderL': [(-8,0,14),(-8,0,14),(-9,-2,21),(-12,-6,34),(-11,-4,32),(-8,0,20),(-8,0,14)],
        'ElbowR': [(-19,0,0),(-19,0,0),(-68,-16,0),(-70,-19,0),(-58,-11,0),(-22,0,0),(-19,0,0)],
        'ElbowL': [(-19,0,0),(-19,0,0),(-25,4,0),(-59,19,0),(-54,12,0),(-21,0,0),(-19,0,0)],
    }
    podium.doc['animations'] = [podium.clip('Deadpan shrug',[0,5,11,16,23,29,31],podium_win),
                                 podium_shrug(podium),podium.clip('Podium idle',[0,10,22,31],idle)]
    podium.write(PODIUM)



def build_portraits():
    art = ASSETS.parent / 'designs/bijan-bowen/icon.png'
    # The picker zooms the upper centre of custom portraits to 145%.
    # HUD textures are twice as wide in storage as they appear on screen.
    def sprite(options, output):
        subprocess.run(['magick', str(art), *options, '-strip', '-define',
                        'png:exclude-chunk=time,date', str(ASSETS / output)], check=True)

    sprite(['-resize', '176x176', '-background', 'none', '-gravity', 'north',
            '-extent', '256x256'], 'portraits/bijan-bowen.png')
    sprite(['-resize', '54x27!', '-background', 'none', '-gravity', 'north',
            '-extent', '64x32', '+dither', '-colors', '248'], 'hud/bijan-bowen-ps1.png')


if __name__ == '__main__':
    build_portraits()
    character()
    body = body_vertices()
    for donor, number in zip([*DONORS, 922], [*range(BASE + 1, PODIUM), PODIUM + 1]):
        build(donor, number, body, base_model=BASE, rig_name='BijanBowenRig',
              shoulder_x=87, hip_offset=11, head_height=1.19)
