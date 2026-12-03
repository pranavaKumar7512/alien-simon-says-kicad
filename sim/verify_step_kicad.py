#!/usr/bin/env python3
"""Compare committed step Wokwi connectivity with KiCad board pad nets, offline.

Reads step PCBs and the assembled root PCB, plus the KiCad build wiring tables
for the documented external lead-to-hole and direct module wires. It never imports
project generators. --root supports checking an isolated temporary project copy.
"""
from __future__ import annotations
import argparse, csv, json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent
# Wokwi component pin -> KiCad footprint reference/pad. Uno connector pad numbers
# are the KiCad MOD_A1 footprint's published pad numbers.
FIXED = {
    'uno': {'5V':('A1','5'),'GND.1':('A1','6'),'GND.2':('A1','7'),
        '2':('A1','17'),'3':('A1','18'),'4':('A1','19'),'5':('A1','20'),
        '6':('A1','21'),'7':('A1','22'),'8':('A1','23'),'9':('A1','24'),
        '10':('A1','25'),'11':('A1','26'),'12':('A1','27'),
        'A0':('A1','9'),'A1':('A1','10'),'A2':('A1','11'),'A3':('A1','12'),
        'A4':('A1','13'),'A5':('A1','14')},    'barrel-jack-breakout': {'5V':('PS1','1'),'GND':('PS1','2')},
    'dfplayer-mock': {'VCC':('U1','1'),'RX':('U1','2'),'TX':('U1','3'),'GND':('U1','7'),'SPK1':('U1','6'),'SPK2':('U1','8')},
    'visual-speaker': {'SPK1':('LS1','1'),'SPK2':('LS1','2')},
    'button-red': {'1.l':('SW1','1'),'2.l':('SW1','2')},
    'button-green': {'1.l':('SW2','1'),'2.l':('SW2','2')},
    'button-blue': {'1.l':('SW3','1'),'2.l':('SW3','2')},
    'button-yellow': {'1.l':('SW4','1'),'2.l':('SW4','2')},
    'button-start': {'1.l':('SW5','1'),'2.r':('SW5','2'),'3':('SW5','3')},
    'led-start': {'A':('SW5','3'),'C':('SW5','2')},
    'lcd': {'VCC':('DS1','3'),'GND':('DS1','4'),'SDA':('DS1','2'),'SCL':('DS1','1')},
    'neopixel-red': {'VDD':('STR1','1'),'DIN':('STR1','2'),'VSS':('STR1','3')},
    'neopixel-green': {'VDD':('STR2','1'),'DIN':('STR2','2'),'VSS':('STR2','3')},
    'neopixel-blue': {'VDD':('STR3','1'),'DIN':('STR3','2'),'VSS':('STR3','3')},
    'neopixel-yellow': {'VDD':('STR4','1'),'DIN':('STR4','2'),'VSS':('STR4','3')},
    'servo-visual-only': {'V+':('M1','2'),'GND':('M1','3'),'PWM':('M1','1')},
    'motor-driver-mdd3a': {'VB_PLUS':('U2','4'),'VB_MINUS':('U2','5'),'GND':('U2','1'),'M1A':('U2','2'),'M1B':('U2','3'),'M1_OUT_A':('U2','6'),'M1_OUT_B':('U2','7')},
    'motor-fit0458': {'MOTOR_PLUS':('M2','1'),'MOTOR_MINUS':('M2','2')},
}
UNO_PIN = {'D6':'D6','D7':'D7','D8':'D8','A0':'A0','A1':'A1','A3':'A3','A4':'A4','A5':'A5','D2':'D2','D3':'D3','D4':'D4','D5':'D5','D9':'D9','D10':'D10','D11':'D11','D12':'D12','5V':'5V','GND.1':'GND.1','GND.2':'GND.2'}


def sexpr_children(text, start):
    """Yield immediate list forms from one balanced S-expression."""
    depth=0; quoted=False; escaped=False; begins=None
    for i in range(start,len(text)):
        c=text[i]
        if quoted:
            if escaped: escaped=False
            elif c=='\\': escaped=True
            elif c=='"': quoted=False
            continue
        if c=='"': quoted=True; continue
        if c=='(':
            depth+=1
            if depth==2: begins=i
        elif c==')':
            if depth==2 and begins is not None: yield text[begins:i+1]
            depth-=1
            if depth==0: return


def quoted_value(expr, key):
    m=re.search(r'\('+re.escape(key)+r'\s+"((?:\\.|[^"\\])*)"',expr)
    return bytes(m.group(1),'utf-8').decode('unicode_escape') if m else None


def balanced_form(text, start):
    depth=0; quoted=False; escaped=False
    for i in range(start,len(text)):
        c=text[i]
        if quoted:
            if escaped: escaped=False
            elif c=='\\': escaped=True
            elif c=='"': quoted=False
            continue
        if c=='"': quoted=True
        elif c=='(': depth+=1
        elif c==')':
            depth-=1
            if depth==0: return text[start:i+1]
    return ''
def board_pads(path):
    text=path.read_text(encoding='utf-8',errors='replace')
    out={}
    for m in re.finditer(r'\(footprint\s+(?:"(?:\\.|[^"\\])*"|[^\s()]+)',text):
        form=balanced_form(text,m.start())
        ref=quoted_value(form,'property "Reference"')
        if not ref: continue
        for pm in re.finditer(r'\(pad\s+"((?:\\.|[^"\\])*)"',form):
            pad=bytes(pm.group(1),'utf-8').decode('unicode_escape')
            pexpr=balanced_form(form,pm.start())
            net=quoted_value(pexpr,'net')
            if net: out[(ref,pad)]=net
    return out
def groups(diagram, mapped=None, parts=None):
    parent={}
    if mapped:
        for endpoint in mapped:
            if parts is None or endpoint.split(":",1)[0] in parts:
                parent.setdefault(endpoint,endpoint)
    def find(x):
        parent.setdefault(x,x)
        if parent[x]!=x: parent[x]=find(parent[x])
        return parent[x]
    for edge in diagram.get('connections',[]):
        if len(edge)>=2:
            a,b=edge[0],edge[1]; parent[find(a)]=find(b)
    result=defaultdict(set)
    for p in list(parent): result[find(p)].add(p)
    return list(result.values())


def canonical_net(net):
    # The Arduino Uno internally ties its two GND pins; the separate KiCad labels
    # represent load and logic returns up to those off-board connector pins.
    return 'GND' if net in ('GND_LOAD','GND_LOGIC','GND') else net


def build_pin_map(root, pads):
    wires=list(csv.DictReader((root/'docs'/'wires.csv').open(encoding='utf-8-sig',newline='')))
    direct=list(csv.DictReader((root/'docs'/'direct_wires.csv').open(encoding='utf-8-sig',newline='')))
    row_by_pin={(r['from_ref'],r['from_pin']):r for r in wires}
    direct_net={}
    for r in direct:
        direct_net[(r['from_ref'],r['from_pin'])]=r['net']
        direct_net[(r['to_ref'],r['to_pin'])]=r['net']
    mapping={}
    for part,pins in FIXED.items():
        for pin,rp in pins.items():
            row=row_by_pin.get(rp)
            if row:
                m=re.fullmatch(r'([A-Z]+)([0-9]+)',row['to_hole'])
                hole_net=pads.get(('SF_HOLES_'+m.group(1),row['to_hole'])) if m else None
                if hole_net: mapping[f'{part}:{pin}']=canonical_net(hole_net)
            elif rp in direct_net:
                # Off-board cable endpoints are represented by KiCad's connected
                # board/module net; require the declared net to occur on a real pad.
                net=direct_net[rp]
                if any(n==net for n in pads.values()): mapping[f'{part}:{pin}']=canonical_net(net)
    return mapping, wires, direct
def file_steps(root):
    return sorted((p for p in (root/'step-tests').iterdir() if p.is_dir() and re.match(r'^\d\d-',p.name)),key=lambda p:p.name)


def check_diagram(diag_path, pcb_map, pinmap, step, mode):
    d=json.loads(diag_path.read_text(encoding='utf-8'))
    ids={p['id'] for p in d.get('parts',[])}
    problems=[]
    for group in groups(d,pinmap,ids):
        named=[]; expected=defaultdict(list)
        for end in sorted(group):
            part,sep,pin=end.partition(':')
            if not sep or part not in ids: continue
            key=end
            net=pinmap.get(end)
            if net:
                expected[net].append(end)

        nonempty={n:sorted(es) for n,es in expected.items()}
        if len(nonempty)>1:
            bits=['='.join(es)+f' [{net}]' for net,es in sorted(nonempty.items())]
            problems.append('connected pins have different KiCad nets: '+' | '.join(bits))
    # Compare expected board groups in KiCad against the Wokwi diagram: each
    # group is checked using mapped endpoints and surfaces missing joins above.
    endpoint_net=pinmap
    bynet=defaultdict(set)
    for end,net in endpoint_net.items(): bynet[net].add(end)
    dgroups=groups(d,pinmap,ids); owner={e:g for g in dgroups for e in g}
    for net,ends in bynet.items():
        present=ends & {x for g in dgroups for x in g}
        if len(present)<2: continue
        # Only endpoints represented in this diagram's part inventory apply.
        present={e for e in present if e.split(':',1)[0] in ids}
        if len(present)<2: continue
        roots={id(owner.get(e)) for e in present}
        if len(roots)>1:
            problems.append(f'KiCad net {net}: expected joined pins are split: '+', '.join(sorted(present)))
    # Expected step 08 standalone diagram may contain newly-added D6 test button.
    if step==8 and mode=='alone' and any(e.startswith('button-d6:') for g in dgroups for e in g):
        pass
    return problems


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=DEFAULT_ROOT,help='project root (for isolated temporary-copy verification)')
    ap.add_argument('--step',help='check only a step number or folder name')
    a=ap.parse_args(); root=a.root.resolve(); failed=False
    try:
        rootpads=board_pads(root/'alien-simon-says.kicad_pcb')
        schem=root/'alien-simon-says.kicad_sch'
        if not schem.exists(): raise FileNotFoundError(schem)
        folders=file_steps(root)
        if a.step:
            folders=[p for p in folders if p.name.startswith(a.step.zfill(2)+'-') or p.name==a.step]
        if not folders: raise RuntimeError('no matching step folders')
        # Root board is read as a second independent KiCad snapshot; its pin map
        # is consulted when a step board omits a not-yet-mounted device.
        for folder in folders:
            step=int(folder.name[:2]); pcbfiles=sorted((root/'build-steps'/folder.name).glob('*.kicad_pcb'))
            if not pcbfiles: print(f'{folder.name}: FAIL (missing step KiCad PCB)'); failed=True; continue
            step_pads=board_pads(pcbfiles[0]); merged=dict(rootpads); merged.update(step_pads)
            pinmap,_,_=build_pin_map(root,merged)
            for mode,name in [('upto','diagram.json'),('alone','diagram-alone.json')]:
                p=folder/name
                probs=check_diagram(p,merged,pinmap,step,mode)
                status='FAIL' if probs else 'PASS'
                print(f'{folder.name} {mode}: {status}')
                for problem in probs: print('  '+problem)
                failed |= bool(probs)
    except Exception as e:
        print(f'FAIL: {e}',file=sys.stderr); return 2
    print('Limits: this compares mapped endpoints only where a KiCad pad net is assigned; unassigned holes are skipped. The root schematic is presence-checked but its drawn wires and pin instances are not parsed as a netlist. Copper continuity from geometry/cuts, soldering, live off-board routing, electrical ratings, and dynamic behavior cannot be established.')
    return 1 if failed else 0

if __name__=='__main__': raise SystemExit(main())









