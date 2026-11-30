#!/usr/bin/env python3
"""Footprints of ZX-IO24 that the KiCad library does not have.

- WAGO 250-210 / 250-204: push-in PCB terminal blocks, pitch 3.5 mm, the
  solder pins staggered in two rows 2.3 mm apart (odd poles in the front row,
  5 mm behind the wire-entry face; body 12 mm deep; L = n x 3.5 + 1.5 mm;
  drill 1.1 +0.1 mm). Data sheet 250-210, version 23.01.2026.
- ZX bus socket 2x28 / 2.54 mm, key at 5, straddle mounted on the front
  edge of the board (the board lies in the plane of the computer's board):
  upper contacts on F.Cu pads, lower contacts on B.Cu pads.

Pin 1 of the bus is at the right end looking into the rear of the computer,
i.e. at +x when the board lies behind the computer, components up, with the
computer at the top (-y) of the PCB drawing. Position n is at x = -(n-1)*2.54.
"""
import os

from kisch import S, uid
from sexpr import dump

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'lib', 'zx-io24.pretty')


def text(kind, val, x, y, layer, hide=False):
    p = [S('property'), kind, val, [S('at'), x, y, 0], [S('layer'), layer]]
    if hide:
        p.append([S('hide'), S('yes')])
    p += [[S('uuid'), uid('fpt', val, kind)],
          [S('effects'), [S('font'), [S('size'), 1, 1], [S('thickness'), 0.15]]]]
    return p


def line(a, b, layer, w, key):
    return [S('fp_line'), [S('start'), a[0], a[1]], [S('end'), b[0], b[1]],
            [S('stroke'), [S('width'), w], [S('type'), S('solid')]],
            [S('layer'), layer], [S('uuid'), uid('fpl', key, a, b, layer)]]


def rect(x1, y1, x2, y2, layer, w, key):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    return [line(pts[i], pts[(i + 1) % 4], layer, w, key) for i in range(4)]


def fp_text(s, x, y, layer, key, size=1):
    return [S('fp_text'), S('user'), s, [S('at'), x, y, 0], [S('layer'), layer],
            [S('uuid'), uid('fptx', key, s, x, y)],
            [S('effects'), [S('font'), [S('size'), size, size],
                            [S('thickness'), 0.15]]]]


def footprint(name, descr, attr, ref_at, val_at, items):
    return [S('footprint'), name, [S('version'), S('20260206')],
            [S('generator'), 'zx-io24-gen'], [S('generator_version'), '10.0'],
            [S('layer'), 'F.Cu'], [S('descr'), descr], [S('tags'), 'ZX-IO24'],
            text('Reference', 'REF**', ref_at[0], ref_at[1], 'F.SilkS'),
            text('Value', name, val_at[0], val_at[1], 'F.Fab'),
            text('Datasheet', '', 0, 0, 'F.Fab', hide=True),
            text('Description', '', 0, 0, 'F.Fab', hide=True),
            [S('attr'), S(attr)]] + items


def save(fp):
    path = os.path.join(OUT, fp[1] + '.kicad_mod')
    open(path, 'w').write(dump(fp) + '\n')


def wago(n, item):
    """250-2xx: pole k (1..n) at x = (k-1)*3.5; odd poles front row y = 0,
    even poles back row y = -2.3. Wire entry / front face at y = +5."""
    name = 'WAGO_%s_1x%02d_P3.5mm' % (item, n)
    items = []
    for k in range(1, n + 1):
        x = (k - 1) * 3.5
        y = 0 if k % 2 else -2.3
        items.append([S('pad'), str(k), S('thru_hole'),
                      S('roundrect') if k == 1 else S('circle'),
                      [S('at'), x, y], [S('size'), 2.0, 2.0], [S('drill'), 1.2],
                      [S('layers'), '*.Cu', '*.Mask']] +
                     ([[S('roundrect_rratio'), 0.25]] if k == 1 else []) +
                     [[S('uuid'), uid('pad', name, k)]])
    x1, x2 = -2.5, (n - 1) * 3.5 + 2.5
    items += rect(x1, -7, x2, 5, 'F.Fab', 0.1, name)
    items += rect(x1 - 0.11, -7.11, x2 + 0.11, 5.11, 'F.SilkS', 0.12, name + 's')
    items += rect(x1 - 0.5, -7.5, x2 + 0.5, 5.5, 'F.CrtYd', 0.05, name + 'c')
    items.append(line((x1 - 0.6, 3.5), (x1 - 0.6, 5.11), 'F.SilkS', 0.12, name + 'p1'))
    items.append(fp_text('wire entry', (x1 + x2) / 2, 3.8, 'F.Fab', name))
    return footprint(name, 'WAGO %s PCB terminal block, push-in, %d poles, pitch '
                     '3.5 mm, staggered pins (https://www.wago.com/%s)'
                     % (item, n, item), 'through_hole', (x1, -8.5), (x1 + 8, 6.5),
                     items)


ZX_PITCH = 2.54
ZX_POS = [n for n in range(1, 29) if n != 5]


def zx_x(n):
    return round(-(n - 1) * ZX_PITCH, 4)


def zx_socket():
    """Straddle-mount card-edge socket: its two rows of solder tails clamp the
    front edge of the board. Board edge at y = 0, the board lies at y > 0,
    the socket body (and the computer) at y < 0. U = upper contacts, F.Cu."""
    name = 'ZX_Edge_Socket_Straddle_2x28_P2.54mm'
    items = []
    for n in ZX_POS:
        for side, layer in (('U', 'F'), ('L', 'B')):
            items.append([S('pad'), '%s%d' % (side, n), S('smd'), S('rect'),
                          [S('at'), zx_x(n), 3.25], [S('size'), 1.6, 5.5],
                          [S('layers'), '%s.Cu' % layer, '%s.Mask' % layer,
                           '%s.Paste' % layer],
                          [S('uuid'), uid('pad', name, side, n)]])
    x1, x2 = zx_x(28) - 5.5, zx_x(1) + 5.5      # body incl. the end flanges
    items += rect(x1, -11, x2, 0, 'F.Fab', 0.1, name)
    items += rect(x1 - 0.5, -11.5, x2 + 0.5, 6.5, 'F.CrtYd', 0.05, name + 'c')
    xs = zx_x(5)
    items.append(fp_text('KEY', xs, -5, 'F.Fab', name, size=0.8))
    items.append(fp_text('1', zx_x(1), 7.5, 'F.SilkS', name))
    items.append(fp_text('28', zx_x(28), 7.5, 'F.SilkS', name))
    items.append(fp_text('board edge - the socket straddles it', (x1 + x2) / 2,
                         -12.5, 'F.Fab', name))
    return footprint(name, 'ZX Spectrum expansion bus socket, 0.1" card-edge '
                     'receptacle 2x28 with key at 5, solder tails straddling a '
                     '1.6 mm board (upper row on F.Cu, lower row on B.Cu). '
                     'Check the tail length / pitch of the chosen part.', 'smd',
                     (x2 + 2, 3), ((x1 + x2) / 2, -14), items)


def main():
    os.makedirs(OUT, exist_ok=True)
    save(wago(10, '250-210'))
    save(wago(4, '250-204'))
    save(zx_socket())
    print('footprints:', sorted(os.listdir(OUT)))


if __name__ == '__main__':
    main()
