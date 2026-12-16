"""Sessiz videolara telifi dolmuş eserlerden kendi düzenlememizi gömer. Her videoya ayrı eser.
Gerekli: fluidsynth, fluid-soundfont-gm, mido, ffmpeg. Kullanım: python muzik/klasik.py (depo kökünden).
queue.json'da "muzik" alanı olmayan ve sesi olmayan her videoya kullanılmamış bir eser atar."""
import mido, subprocess, json, os, sys, tempfile
TPB = 480
N = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'Ab':8,'A':9,'Bb':10,'B':11}
def note(s): return 12*(int(s[-1])+1)+N[s[:-1]]
def parse(t): return [(a, float(b)) for a, b in (x.split(':') for x in t.split())]
def chord(c):
    minor = c.endswith('m'); r = N[c[:-1] if minor else c]
    base = 48 + r if r < 7 else 36 + r
    return base-12, [base+12, base+12+(3 if minor else 4), base+19]
# ad: (tempo, ezgi enstrümanı, eşlik enstrümanı, eşlik tipi, ezgi, akorlar)
# GM: 0 piyano, 8 çelesta, 24 gitar, 40 keman, 42 çello, 45 pizzicato, 46 arp, 48 yaylılar, 68 obua, 71 klarnet, 73 flüt
P = {
'Mozart - Eine kleine Nachtmusik': (132,48,48,'oom',"G5:1 -:.5 D5:.5 G5:1 -:.5 D5:.5 G5:.5 D5:.5 G5:.5 B5:.5 D6:2 C6:1 -:.5 A5:.5 C6:1 -:.5 A5:.5 C6:.5 A5:.5 F#5:.5 A5:.5 D5:2","G:8 D:8"),
'Pachelbel - Kanon': (80,40,0,'arp',"F#5:2 E5:2 D5:2 C#5:2 B4:2 A4:2 B4:2 C#5:2","D:2 A:2 Bm:2 F#m:2 G:2 D:2 G:2 A:2"),
'Beethoven - Neseye Ovgu': (126,73,48,'oom',"E5:1 E5:1 F5:1 G5:1 G5:1 F5:1 E5:1 D5:1 C5:1 C5:1 D5:1 E5:1 E5:1.5 D5:.5 D5:2 E5:1 E5:1 F5:1 G5:1 G5:1 F5:1 E5:1 D5:1 C5:1 C5:1 D5:1 E5:1 D5:1.5 C5:.5 C5:2","C:4 G:4 C:4 G:4 C:4 G:4 C:4 G:2 C:2"),
'Grieg - Dag Krali': (126,70,45,'oom',"B3:.5 C#4:.5 D4:.5 E4:.5 F#4:.5 D4:.5 F#4:1 F4:.5 C#4:.5 F4:1 E4:.5 C4:.5 E4:1 B3:.5 C#4:.5 D4:.5 E4:.5 F#4:.5 D4:.5 F#4:.5 B4:.5 A4:.5 F#4:.5 D4:.5 F#4:.5 A4:2","Bm:8 Bm:8"),
'Beethoven - Fur Elise': (72,0,0,'bas',"E5:.25 D#5:.25 E5:.25 D#5:.25 E5:.25 B4:.25 D5:.25 C5:.25 A4:.75 C4:.25 E4:.25 A4:.25 B4:.75 E4:.25 G#4:.25 B4:.25 C5:.75 E4:.25","-:1.5 Am:1.5 E:1.5 Am:1"),
'Mozart - Turk Marsi': (116,0,0,'oom',"B4:.25 A4:.25 G#4:.25 A4:.25 C5:1 D5:.25 C5:.25 B4:.25 C5:.25 E5:1 F5:.25 E5:.25 D#5:.25 E5:.25 B5:.25 A5:.25 G#5:.25 A5:.25 B5:.25 A5:.25 G#5:.25 A5:.25 C6:2","Am:2 Am:2 Am:4 Am:2"),
'Vivaldi - Ilkbahar': (108,40,48,'oom',"E5:1 G#5:.5 G#5:.5 G#5:.5 F#5:.25 E5:.25 B5:1.5 B5:.25 A5:.25 G#5:.5 G#5:.5 G#5:.5 F#5:.25 E5:.25 B5:1.5 B5:.25 A5:.25","E:4 E:4"),
'Petzold - Sol Menuet': (112,0,42,'bas',"D5:1 G4:.5 A4:.5 B4:.5 C5:.5 D5:1 G4:1 G4:1 E5:1 C5:.5 D5:.5 E5:.5 F#5:.5 G5:1 G4:1 G4:1","G:6 C:3 G:3"),
'Satie - Gymnopedie 1': (76,73,0,'vals',"-:3 -:1 F#5:1 A5:1 G5:1 F#5:1 C#5:1 B4:1 C#5:1 D5:1 A4:3","G:3 D:3 G:3 D:3 G:3"),
'Grieg - Sabah': (96,73,46,'arp',"B5:.5 G#5:.5 F#5:.5 E5:.5 F#5:.5 G#5:.5 B5:.5 G#5:.5 F#5:.5 E5:.5 F#5:.25 G#5:.25 F#5:.25 G#5:.25","E:3 E:3"),
'Caykovski - Kugu Golu': (104,68,48,'arp',"F#5:2 B4:.5 C#5:.5 D5:.5 E5:.5 F#5:1.5 D5:.5 F#5:1.5 D5:.5 F#5:1.5 B4:.5 D5:.5 B4:.5 G4:.5 D5:.5 B4:2","Bm:8 Bm:4 G:2 Bm:2"),
'Caykovski - Seker Perisi': (84,8,45,'oom',"G5:.5 E5:.5 G5:1 F#5:1 D#5:.5 E5:.5 D5:.5 D5:.25 D5:.25 C#5:.5 C#5:.25 C#5:.25 C5:.5 C5:.25 C5:.25 B4:1","Em:4 D:2 Em:2"),
'Offenbach - Can Can': (138,73,48,'oom',"C5:2 D5:.5 F5:.5 E5:.5 D5:.5 G5:1 G5:1 G5:.5 A5:.5 E5:.5 F5:.5 D5:1 D5:1 D5:.5 F5:.5 E5:.5 D5:.5","C:4 G:4 G:4 G:4"),
'Strauss - Mavi Tuna': (168,48,46,'vals',"D4:1 D4:1 F#4:1 A4:1 A4:2 A5:1 A5:2 F#5:1 F#5:2 D4:1 D4:1 F#4:1 A4:1 A4:2 A5:1 A5:2 G5:1 G5:2","-:1 D:6 D:5 -:1 D:6 A:5"),
'Rossini - William Tell': (150,56,48,'oom',"G4:.25 G4:.25 G4:.5 G4:.25 G4:.25 G4:.5 G4:.25 G4:.25 C5:.5 D5:.5 E5:.5 G4:.25 G4:.25 G4:.5 G4:.25 G4:.25 C5:.5 E5:.25 E5:.25 D5:.5 B4:.5 G4:.5","C:4 C:2 G:2"),
'Bizet - Habanera': (66,71,45,'bas',"D5:.75 C#5:.25 C5:.33 C5:.33 C5:.34 B4:.5 Bb4:.5 A4:.33 A4:.33 A4:.34 G#4:.5 G4:.5 F4:.25 G4:.25 F4:.25 E4:.25 F4:.5 G4:.5 F4:1","Dm:4 Dm:4"),
'Brahms - Ninni': (80,8,46,'vals',"E4:.5 E4:.5 G4:2 E4:.5 E4:.5 G4:2 E4:.5 G4:.5 C5:1 B4:1 A4:1 A4:1 G4:1","-:1 C:6 C:3 F:2"),
'Beethoven - 5. Senfoni': (100,48,42,'bas',"-:.5 G4:.5 G4:.5 G4:.5 Eb4:2 -:.5 F4:.5 F4:.5 F4:.5 D4:2","Cm:4 G:4"),
'Mozart - 40. Senfoni': (112,40,42,'bas',"Eb5:.5 D5:.5 D5:1 Eb5:.5 D5:.5 D5:1 Eb5:.5 D5:.5 D5:1 Bb5:1.5 -:.5 Bb5:.5 A5:.5 G5:1 G5:.5 F5:.5 Eb5:1 Eb5:.5 D5:.5 C5:1 C5:1","Gm:8 Gm:4 Cm:4"),
'Dvorak - Yeni Dunya Largo': (66,68,48,'pad',"E4:.75 G4:.25 G4:1 E4:.75 D4:.25 C4:1 D4:.75 E4:.25 G4:.75 E4:.25 D4:2","C:4 F:2 C:2"),
'Verdi - La Donna e Mobile': (138,71,45,'vals',"F#5:1 F#5:1 F#5:1 A5:1.5 G5:.5 E5:1 E5:1 E5:1 E5:1 G5:1.5 F#5:.5 D5:1 D5:1","B:6 A:6"),
'Joplin - The Entertainer': (92,0,0,'oom',"D5:.25 D#5:.25 E5:.25 C6:.5 E5:.25 C6:.5 E5:.25 C6:1.25 C6:.25 D6:.25 D#6:.25 E6:.25 C6:.25 D6:.25 E6:.5 B5:.25 D6:.5 C6:1","-:.75 C:4 C:2 G:1 C:1"),
'Chopin - Noktun Op9 No2': (84,0,0,'vals',"Bb4:1 G5:2 F5:1 G5:1 F5:2 Eb5:3 Bb4:2 G5:1 C5:1 C6:2 G5:1 Bb5:3 Ab5:2 G5:1","-:1 Eb:6 Eb:3 Eb:3 Cm:3 Bb:3 Eb:2"),
'Saint Saens - Kugu': (72,42,46,'arp',"G5:2 F#5:1 B4:1 E5:1 D5:1 G4:2 A4:1 B4:1 C5:4","G:4 G:4 Am:2 D:2"),
'Bach - Badinerie': (108,73,45,'oom',"B5:.75 D6:.25 B5:.75 F#5:.25 B5:.75 F#5:.25 D5:.75 F#5:.25 D5:.75 B4:.25 F#4:1 -:.5 B4:.25 D5:.25 F#5:.25 E5:.25 D5:.25 C#5:.25 D5:.5 B4:.5","Bm:4 D:2 F#m:2"),
'Mozart - Do Major Sonat': (116,0,0,'arp',"C5:2 E5:1 G5:1 B4:1.5 C5:.25 D5:.25 C5:2 A5:2 G5:1 C6:1 G5:1 F5:.25 E5:.25 F5:.25 E5:2.25","C:4 G:2 C:2 F:2 C:2 G:2 C:2"),
'Bach - Do Major Prelud': (72,46,48,'pad',"C4:.25 E4:.25 G4:.25 C5:.25 E5:.25 G4:.25 C5:.25 E5:.25 C4:.25 E4:.25 G4:.25 C5:.25 E5:.25 G4:.25 C5:.25 E5:.25 C4:.25 D4:.25 A4:.25 D5:.25 F5:.25 A4:.25 D5:.25 F5:.25 C4:.25 D4:.25 A4:.25 D5:.25 F5:.25 A4:.25 D5:.25 F5:.25 B3:.25 D4:.25 G4:.25 D5:.25 F5:.25 G4:.25 D5:.25 F5:.25 B3:.25 D4:.25 G4:.25 D5:.25 F5:.25 G4:.25 D5:.25 F5:.25 C4:.25 E4:.25 G4:.25 C5:.25 E5:.25 G4:.25 C5:.25 E5:.25 C4:.25 E4:.25 G4:.25 C5:.25 E5:.25 G4:.25 C5:.25 E5:.25","C:4 Dm:4 G:4 C:4"),
'Bizet - Toreador': (108,56,45,'oom',"C5:1 D5:.75 C5:.25 A4:1 A4:1 A4:.75 G4:.25 A4:.75 Bb4:.25 A4:2 Bb4:1 G4:.75 C5:.25 A4:2 F4:.75 D4:.25 G4:2","F:8 C:2 F:2 Dm:2 C:2"),
'Schubert - Alabalik': (96,71,46,'arp',"A4:.5 D5:.5 D5:.5 F#5:.5 F#5:.5 D5:.5 A4:1 A4:.5 A4:.25 A4:.25 E5:.5 D5:.25 C#5:.25 B4:.25 A4:1.25 -:1","-:.5 D:4 A:2 D:3.5"),
'Handel - Hallelujah': (104,56,48,'oom',"D5:1.5 A4:.5 B4:.5 A4:.5 -:1 D5:1.5 A4:.5 B4:.5 A4:.5 -:1 D5:.5 D5:.25 D5:.25 B4:.5 A4:.5 -:.5 D5:.5 B4:.5 A4:.5","D:8 D:2 G:2"),
'Geleneksel - Greensleeves': (132,68,46,'vals',"A4:1 C5:2 D5:1 E5:1.5 F5:.5 E5:1 D5:2 B4:1 G4:1.5 A4:.5 B4:1 C5:2 A4:1 A4:1.5 G#4:.5 A4:1 B4:2 G#4:1 E4:2","-:1 Am:6 G:6 Am:6 E:5"),
'Geleneksel - Amazing Grace': (100,73,46,'vals',"D4:1 G4:2 B4:.5 G4:.5 B4:2 A4:1 G4:2 E4:1 D4:2","-:1 G:6 C:3 G:2"),
'Mozart - Parla Yildiz Varyasyonu': (112,8,45,'oom',"C5:1 C5:1 G5:1 G5:1 A5:1 A5:1 G5:2 F5:1 F5:1 E5:1 E5:1 D5:1 D5:1 C5:2","C:4 F:2 C:2 F:2 C:2 G:2 C:2"),
'Geleneksel - Scarborough Fair': (120,71,24,'vals',"D4:2 D4:1 A4:2 A4:1 E4:1.5 F4:.5 E4:1 D4:3 -:1 A4:1 C5:1 D5:2 C5:1 A4:1 B4:1 G4:1 A4:3","Dm:9 Dm:3 -:1 C:5 G:3 Am:2"),
'Pierpont - Jingle Bells': (128,8,45,'oom',"E5:1 E5:1 E5:2 E5:1 E5:1 E5:2 E5:1 G5:1 C5:1.5 D5:.5 E5:4","C:4 C:4 C:4 C:4"),
}
VALS = ('vals',)
def events(mid, ch, prog, vel, notes, total, tempo=None):
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    if tempo: tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(tempo)))
    tr.append(mido.Message('program_change', channel=ch, program=prog))
    t = wait = i = 0
    while t < total:
        ps, b = notes[i % len(notes)]; L = int(round(b*TPB)); i += 1; t += L
        if not ps: wait += L; continue
        for k, p in enumerate(ps): tr.append(mido.Message('note_on', channel=ch, note=p, velocity=vel, time=wait if k == 0 else 0))
        wait = 0
        for k, p in enumerate(ps): tr.append(mido.Message('note_off', channel=ch, note=p, velocity=0, time=L if k == 0 else 0))
def accompaniment(kind, chords):
    out = []
    for c, beats in parse(chords):
        if c == '-': out.append(([], beats)); continue
        bass, tri = chord(c)
        step = 3 if kind == 'vals' else 2
        while beats > 0:
            b = min(step, beats); beats -= b
            if kind == 'pad': out.append(([bass]+tri, b))
            elif kind == 'bas': out.append(([bass, tri[0]], b))
            elif kind == 'arp':
                h = b/4; out += [([tri[0]], h), ([tri[1]], h), ([tri[2]], h), ([tri[1]], h)]
            elif kind == 'vals':
                u = b/3; out += [([bass], u), (tri, u), (tri, u)]
            else: out += [([bass], b/2), (tri, b/2)]
    return out
def render(name, seconds, wav):
    bpm, mp, ap, kind, mel, chords = P[name]
    mid = mido.MidiFile(ticks_per_beat=TPB); total = int((seconds+1)*bpm/60*TPB)
    melody = [([] if a == '-' else [note(a)], b) for a, b in parse(mel)]
    events(mid, 0, mp, 92, melody, total, bpm)
    events(mid, 1, ap, 52, accompaniment(kind, chords), total)
    mid.save(wav+'.mid')
    subprocess.run(['fluidsynth','-ni','-q','-g','0.8','-F',wav,'-r','44100','/usr/share/sounds/sf2/FluidR3_GM.sf2',wav+'.mid'], check=True)
def probe(f, *a): return subprocess.run(['ffprobe','-v','error',*a,'-of','csv=p=0',f], capture_output=True, text=True, check=True).stdout.strip()
def main():
    q = json.load(open('queue.json', encoding='utf-8'))
    fixed = {'gezgin-tipi':'Mozart - Eine kleine Nachtmusik','schengen-ret':'Pachelbel - Kanon','valiz-sirt':'Beethoven - Neseye Ovgu','bagaj-tuzak':'Grieg - Dag Krali'}
    used = {i['muzik'] for i in q if i.get('muzik')} | set(fixed.values())
    free = [n for n in P if n not in used]
    tmp = tempfile.mkdtemp()
    for item in q:
        f = 'videos/'+item['dosya']
        if item.get('muzik') or probe(f, '-select_streams','a','-show_entries','stream=codec_name'): continue
        name = next((v for k, v in fixed.items() if k in item['dosya']), None)
        if not name:
            if not free: sys.exit('Kullanılmamış eser kalmadı, P listesine yeni eser ekle')
            name = free.pop(0)
        d = float(probe(f, '-show_entries','format=duration'))
        render(name, d, tmp+'/a.wav')
        subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-i',tmp+'/a.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k',
            '-af',f'loudnorm=I=-16:TP=-1.5,afade=t=out:st={d-0.8}:d=0.8','-ar','44100','-t',str(d),'-movflags','+faststart',tmp+'/o.mp4'], check=True)
        os.replace(tmp+'/o.mp4', f); item['muzik'] = name
        print(item['dosya'], '->', name)
    json.dump(q, open('queue.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    print(len(P), 'eser'); main()
