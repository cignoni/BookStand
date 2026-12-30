from lloyd import *
def publish(tag='fine'):
    root=Path('results',tag)
    design=json.loads((root/'design.json').read_text())
    holes=[Polygon(p) for p in design['holes']]
    generate(holes,model.t)
    scad=Path('adaptive.scad')
    scad.write_text(scad.read_text().replace('by design.py','by publish.py').replace('#DB8857','#56B5A7'))
    with open('edges.csv','w') as stream:
        writer=csv.writer(stream)
        writer.writerow(['panel','site_a','site_b','start_s','start_z','end_s','end_z','target_mm','opening_gap_mm','driving_MPa'])
        for key,e in design['edges'].items():
            panel,i,j=map(int,key.split('-'))
            k=panels[0][2]*panel
            writer.writerow([['backrest','rear'][panel],i,j,*e['p'],*e['q'],e['width'],
                             holes[k+i].distance(holes[k+j]),e['stress']])
    print('min gap',min(a.distance(b) for i,a in enumerate(holes) for b in holes[:i]))
if __name__=='__main__': publish()
