
# Blut und Asche - Kivy Etappe 1: Welt, Burg, Spieler, Joystick
# Werte aus dem pygame-Original: Welt 3400x2400, Burgzentrum (1700,410),
# Onkel Tempo 272, Magdalena 294, Joko 326, Farben aus THEMES[0] Leniland.
# Assets optional: Ordner BlutundAsche/ neben main.py (baum.png, burg.png,
# onkel.png, magdalena.png, joko.png). Ohne Assets wird gezeichnet.
import math, os, random, wave, struct, json
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Ellipse, Rectangle, Line, Triangle
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.core.audio import SoundLoader

WORLD_W, WORLD_H = 3400, 2400
CASTLE_X, CASTLE_Y = WORLD_W*0.50, 410.0
def C(r,g,b,a=1): return (r/255,g/255,b/255,a)
GRASS_A,GRASS_B,GRASS_C = C(40,66,30),C(58,86,40),C(26,46,20)
DIRT,STONE = C(86,68,46),C(86,84,78)
WATER = C(26,66,88); GOLD=C(214,174,72); BLOOD=C(176,26,32)
random.seed(7)
TREES=[(random.uniform(120,WORLD_W-120),random.uniform(700,WORLD_H-120),random.uniform(46,78)) for _ in range(90)]
ROCKS=[(random.uniform(80,WORLD_W-80),random.uniform(650,WORLD_H-80),random.uniform(14,34)) for _ in range(45)]

SOUND_VOL={"swing":.72,"swing_heavy":.86,"hit":.90,"crit":.98,"hurt":.86,"roll":.56,"enemy_die":.68,"pickup":.62,"seal":.82,"heal":.66,"level":.84,"skill":.9,"boss_spawn":.88,"click":.44}
class SoundBank:
    def __init__(s):
        s.sounds={}
        try:
            os.makedirs("sounds",exist_ok=True)
            specs={"swing":(900,300,.14,"noise"),"swing_heavy":(650,180,.2,"noise"),"hit":(180,70,.12,"tone"),
             "crit":(1400,500,.18,"tone"),"hurt":(220,90,.18,"tone"),"roll":(400,150,.16,"noise"),
             "enemy_die":(320,45,.4,"tone"),"pickup":(880,1320,.16,"tone"),"seal":(523,1046,.55,"tone"),
             "heal":(660,990,.35,"tone"),"level":(523,1046,.6,"tone"),"skill":(300,900,.35,"tone"),
             "boss_spawn":(98,49,.9,"tone"),"click":(1000,800,.05,"tone")}
            for name,(f0,f1,dur,kind) in specs.items():
                path=f"sounds/{name}.wav"
                if not os.path.exists(path):
                    sr=22050; frames=[]
                    for i in range(int(sr*dur)):
                        t=i/sr; f=f0+(f1-f0)*(i/(sr*dur)); env=1-i/(sr*dur)
                        v=(random.uniform(-1,1) if kind=="noise" else math.sin(2*math.pi*f*t))*env*.8
                        frames.append(struct.pack("<h",int(max(-1,min(1,v))*32767)))
                    with wave.open(path,"wb") as wf:
                        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(b"".join(frames))
                snd=SoundLoader.load(path)
                if snd: snd.volume=SOUND_VOL.get(name,.7); s.sounds[name]=snd
        except Exception: pass
    def play(s,name):
        snd=s.sounds.get(name)
        if snd:
            try: snd.stop(); snd.play()
            except Exception: pass
THEMES=[ # alle 7 Welten, Farben + Gegner-Staerke exakt aus dem Original
 ("Leniland - Onkels Burg",(40,66,30),(58,86,40),(26,46,20),(86,68,46),(86,84,78),(26,66,88),1.00),
 ("Düsterer Mondwald",(26,54,44),(38,70,56),(18,36,30),(64,60,52),(72,76,84),(24,58,86),1.18),
 ("Blutsumpf von Morvath",(44,52,26),(60,62,34),(30,36,18),(72,56,40),(76,70,62),(40,54,38),1.35),
 ("Aschenfelder",(56,46,36),(74,60,46),(38,32,24),(84,62,44),(94,104,116),(54,52,52),1.54),
 ("Eisige Zitadelle",(104,124,140),(136,156,174),(74,92,108),(94,104,116),(116,126,136),(46,98,136),1.72),
 ("Verfluchte Krypta",(38,40,50),(52,52,64),(24,26,34),(62,58,66),(72,76,84),(30,62,66),1.92),
 ("Schattenthron",(38,24,30),(52,34,42),(24,16,20),(58,40,42),(62,52,58),(70,26,34),2.18)]
ANIMALS={"hirsch":(150,105,70,54),"reh":(175,130,90,42),"wolf":(110,115,125,44),"fuchs":(205,110,45,36),
 "hase":(190,185,175,26),"schwein":(190,140,145,40),"schaf":(235,232,220,38),"schwan":(245,245,245,40),
 "ente":(90,150,90,30),"rabe":(30,28,40,30)}
class Animal:
    def __init__(s,kind,x,y):
        s.kind,s.x,s.y=kind,x,y; s.is_bird=kind=="rabe"; s.is_water=kind in ("ente","schwan")
        s.alt=random.uniform(130,175) if s.is_bird else 0
        spd=104 if s.is_bird else (22 if s.is_water else random.uniform(32,52))
        a=random.uniform(0,math.tau); s.vx,s.vy=math.cos(a)*spd,math.sin(a)*spd
        s.phase=random.uniform(0,math.tau); s.turn_t=random.uniform(2,4.8); s.tex=tex(kind+".png")
    def update(s,dt,player):
        s.turn_t-=dt; s.phase+=dt*(5.4 if s.is_bird else 3)
        if s.turn_t<=0:
            s.turn_t=random.uniform(2.4,5.2); spd=max(22,math.hypot(s.vx,s.vy))
            a=math.atan2(s.vy,s.vx)+random.uniform(-.55,.55); s.vx,s.vy=math.cos(a)*spd,math.sin(a)*spd
        if not s.is_bird and not s.is_water: # scheu: flieht vor Spieler
            dx,dy=s.x-player.x,s.y-player.y; d=math.hypot(dx,dy)
            if 1<d<180: s.vx+=dx/d*260*dt; s.vy+=dy/d*260*dt
            sp=math.hypot(s.vx,s.vy)
            if sp>150: s.vx,s.vy=s.vx/sp*150,s.vy/sp*150
        s.x+=s.vx*dt; s.y+=s.vy*dt
        if s.x<120 or s.x>WORLD_W-120: s.vx*=-1; s.x=max(120,min(WORLD_W-120,s.x))
        y0,y1=(320,WORLD_H-260) if s.is_bird else ((1650,1850) if s.is_water else (CASTLE_Y+200,WORLD_H-180))
        if s.y<y0 or s.y>y1: s.vy*=-1; s.y=max(y0,min(y1,s.y))
def tex(name):
    for p in (os.path.join("BlutundAsche",name),name):
        if os.path.exists(p):
            try: return CoreImage(p).texture
            except Exception: pass
    return None

class Hero:
    def __init__(s,name,speed,x,y,col,texname,hp=172,dmg=24,crit=18):
        s.name,s.speed,s.x,s.y,s.col=name,speed,x,y,col; s.tex=tex(texname); s.face=1; s.walk=0
        s.max_hp=s.hp=float(hp); s.base_hp=float(hp); s.dmg=s.base_dmg=dmg; s.crit=s.base_crit=crit; s.armor=0; s.skill_cd=0; s.skill_max={"Magdalena":6.5,"Onkel":5.5,"Joko":4.8}[name]
ENEMY_STATS={ # exakt aus dem Original: HP, Schaden, Tempo, Farbe
 "skelett":(58,11,132,C(225,220,200)),"vampir":(92,15,168,C(150,30,60)),
 "ritter":(124,18,122,C(120,125,140)),"ghul":(74,13,154,C(90,180,150)),
 "boss":(460,28,150,C(255,120,40))}
ENEMY_LABEL={"skelett":"Skelett","vampir":"Vampir","ritter":"Untoter Ritter","ghul":"Sumpfgeist","boss":"Aschenkönig"}
class Enemy:
    def __init__(s,kind,x,y):
        hp,dmg,sp,col=ENEMY_STATS[kind]; s.kind,s.label,s.x,s.y=kind,ENEMY_LABEL[kind],x,y
        s.max_hp=s.hp=float(hp); s.dmg=dmg; s.speed=sp; s.col=col
        s.atk_cd=random.uniform(.4,1.2); s.flash=0; s.kx=s.ky=0; s.walk=random.uniform(0,6.28); s.slow_t=0; s.bleed_t=0; s.bleed_tick=0
class Game(Widget):
    def __init__(s,**kw):
        super().__init__(**kw)
        s.player=Hero("Onkel",272,CASTLE_X,900,GOLD,"onkel.png",172,24,18)
        s.heroes=[Hero("Magdalena",294,CASTLE_X-90,960,C(172,92,238),"magdalena.png",118,18,22),s.player,
                  Hero("Joko",326,CASTLE_X+90,960,C(232,56,58),"joko.png",142,22,26)]
        s.hero_i=1; s.followers=[h for h in s.heroes if h is not s.player]
        s.cam=[s.player.x,s.player.y]; s.joy=None; s.vec=(0.0,0.0); s.t=0
        s.enemies=[]; s.floats=[]; s.kills=0; s.xp=0; s.xp_next=100; s.level=1; s.potions=4; s.banner=""
        s.sound=SoundBank(); s.inventory=[]; s.equipped={}; s.inv_open=False
        s.seals=[[520,1250,False],[2880,1250,False],[1700,2050,False]]; s.seals_found=0; s.portal_open=False
        s.world_idx=0; s.animals=[]; s.spawn_animals(); s.save_t=10; s.placed=[]; s.editor=False; s.tool="bewegen"; s.ed_drag=None; s.char_open=False; s.ed_hero_i=1; s.load_game()
        s.atk_t=0; s.atk_dur=.3; s.heavy=False; s.combo=0; s.combo_t=0; s.buffered=None
        s.roll_t=0; s.roll_cd=0; s.roll_dir=(1,0); s.lunge=[0,0]; s.shake=0; s.spawn_t=3
        for _ in range(6): s.spawn_enemy()
        s.castle_tex=tex("burg.png"); s.tree_tex=tex("baum.png"); s.boss_tex=tex("boss.png"); s.enemy_tex={k:tex(k+".png") for k in ("skelett","ghul","vampir","boss")}; s.enemy_tex["ritter"]=s.enemy_tex.get("skelett"); s.turm_tex=tex("turm.png"); s.haus_tex=tex("haus.png"); s.mauer_tex=tex("mauer.png"); s.fluss_tex=tex("fluss.png"); s.pflaster_tex=tex("pflaster.png"); s.feuer_tex=tex("feuer.png"); s.wiese_tex=tex("wiese.png"); s.titel_tex=tex("titel_quadrat.png"); s.logo_tex=tex("logo.png"); s.menu=True
        Clock.schedule_interval(s.update,1/60)
    # Joystick: nur linke Haelfte, wie im Original (Daumen-Zone)
    def on_touch_down(s,t):
        if s.menu: s.menu=False; s.sound.play("seal"); return True
        if s.char_open:
            for action,lbl,x,y,w,h in s.char_buttons():
                if x<=t.x<=x+w and y<=t.y<=y+h: s.char_apply(action); return True
            return True
        if s.editor:
            for k,lbl,x,y,w,h in s.tool_buttons():
                if x<=t.x<=x+w and y<=t.y<=y+h: s.tool=k; s.sound.play("click"); return True
            # Editor-Knopf zum Schliessen
            if math.hypot(t.x-238,t.y-(Window.height-118))<=36: s.toggle_editor(); return True
            if s.tool=="bewegen": s.ed_drag=(t.uid,t.x,t.y)
            else: s.editor_apply(t.x,t.y)
            return True
        if s.inv_open:
            rows=s.inv_rows()
            for i,(x,y,w,h) in enumerate(rows):
                if x<=t.x<=x+w and y<=t.y<=y+h: s.equip(i); return True
            s.inv_open=False; return True
        for name,_,bx,by,r in s.buttons():
            if math.hypot(t.x-bx,t.y-by)<=r:
                {"attack":lambda:s.attack(False),"heavy":lambda:s.attack(True),"roll":s.roll,"heal":s.heal,"skill":s.skill,"switch":s.switch_hero,"inv":lambda:setattr(s,"inv_open",not s.inv_open),"save":s.save_game,"editor":s.toggle_editor,"char":lambda:setattr(s,"char_open",not s.char_open)}[name](); return True
        if t.x<Window.width*0.45 and s.joy is None: s.joy=(t.uid,t.x,t.y)
        return True
    def on_touch_move(s,t):
        if s.editor and s.ed_drag and t.uid==s.ed_drag[0]:
            sc=min(Window.width/1280,Window.height/720)*1.15
            s.cam[0]=max(0,min(WORLD_W,s.cam[0]-(t.x-s.ed_drag[1])/sc))
            s.cam[1]=max(0,min(WORLD_H,s.cam[1]+(t.y-s.ed_drag[2])/sc))
            s.ed_drag=(t.uid,t.x,t.y); return True
        if s.joy and t.uid==s.joy[0]:
            dx,dy=t.x-s.joy[1],t.y-s.joy[2]; d=math.hypot(dx,dy)
            if d<12: s.vec=(0,0)
            else:
                m=min(1.0,d/75); s.vec=(dx/d*m,dy/d*m)
        return True
    def on_touch_up(s,t):
        if s.ed_drag and t.uid==s.ed_drag[0]: s.ed_drag=None
        if s.joy and t.uid==s.joy[0]: s.joy=None; s.vec=(0,0)
        return True
    def buttons(s):
        w,h=Window.width,Window.height
        return [("attack","⚔",w-95,95,52),("heavy","✦",w-185,70,42),("roll","↷",w-80,205,42),("heal","✚",w-185,165,38),("skill","★",w-95,315,42),("switch","⇄",w-185,265,38),("inv","🎒",62,h-118,36),("save","💾",150,h-118,36),("editor","🛠",238,h-118,36),("char","👤",326,h-118,36)]
    def spawn_enemy(s,boss=False):
        if boss: e=Enemy("boss",CASTLE_X,CASTLE_Y+195); m=THEMES[s.world_idx][7]; e.max_hp=e.hp=int(e.max_hp*m); e.dmg=int(e.dmg*m); s.enemies.append(e); s.banner="Der Aschenkönig ist erwacht!"; s.sound.play("boss_spawn"); return
        for _ in range(25):
            a,d=random.uniform(0,math.tau),random.uniform(430,680)
            x=max(140,min(WORLD_W-140,s.player.x+math.cos(a)*d)); y=max(CASTLE_Y+165,min(WORLD_H-140,s.player.y+math.sin(a)*d))
            if math.hypot(x-s.player.x,y-s.player.y)>=330:
                e=Enemy(random.choice(["skelett","skelett","vampir","ritter","ghul"]),x,y); m=THEMES[s.world_idx][7]; e.max_hp=e.hp=int(e.max_hp*m); e.dmg=int(e.dmg*m); s.enemies.append(e); return
    def float_text(s,txt,x,y,col=(1,1,1,1)): s.floats.append([txt,x,y,1.0,col])
    def attack(s,heavy=False):
        if s.roll_t>0: return
        if s.atk_t>0.09: s.buffered=heavy; return  # Angriffs-Puffer wie Original
        s.heavy=heavy
        if heavy: s.combo=0; s.atk_dur=.44
        else: s.combo=s.combo%3+1; s.combo_t=1.15; s.atk_dur=.30 if s.combo<3 else .38
        s.atk_t=s.atk_dur; s.sound.play("swing_heavy" if heavy else "swing")
        dx,dy=(s.vec[0],-s.vec[1]) if s.vec!=(0,0) else (s.player.face,0)
        d=max(.01,math.hypot(dx,dy)); dx,dy=dx/d,dy/d
        if abs(dx)>.08: s.player.face=1 if dx>0 else -1
        power=260 if heavy else (195 if s.combo==3 else 135); s.lunge=[dx*power,dy*power]
        reach=148 if heavy else 120
        for e in list(s.enemies):
            ex,ey=e.x-s.player.x,e.y-s.player.y; dist=math.hypot(ex,ey)
            if dist<=reach:
                crit=random.randint(1,100)<=s.player.crit
                mult=(1.62 if heavy else (1.35 if s.combo==3 else 1.0))*(1.75 if crit else 1.0)
                dmg=int(s.player.dmg*mult); e.hp-=dmg; e.flash=.15
                if dist>1: e.kx,e.ky=ex/dist*(220 if heavy else 110),ey/dist*(220 if heavy else 110)
                s.float_text(f"{dmg}!" if crit or heavy else str(dmg),e.x,e.y-70,GOLD if crit else (1,1,1,1))
                s.sound.play("crit" if crit else "hit")
                if e.hp<=0: s.damage_enemy(e,0)
    def roll(s):
        if s.roll_cd>0 or s.roll_t>0: return
        s.roll_t=.28; s.roll_cd=.85; s.sound.play("roll")
        dx,dy=(s.vec[0],-s.vec[1]) if s.vec!=(0,0) else (s.player.face,0); d=max(.01,math.hypot(dx,dy))
        s.roll_dir=(dx/d,dy/d)
    def heal(s):
        if s.potions>0 and s.player.hp<s.player.max_hp:
            s.potions-=1; amt=int(s.player.max_hp*.45); s.player.hp=min(s.player.max_hp,s.player.hp+amt)
            s.float_text(f"+{amt}",s.player.x,s.player.y-80,C(90,230,130)); s.sound.play("heal")
        else: s.banner="Keine Phiolen oder voll geheilt!"
    def spawn_animals(s):
        rng=random.Random(500+s.world_idx*17); s.animals=[]
        land=["hirsch","reh","wolf","fuchs","hase","schwein","schaf"]
        for i in range(14):
            for _ in range(50):
                x,y=rng.uniform(220,WORLD_W-220),rng.uniform(CASTLE_Y+200,WORLD_H-180)
                if abs(y-1750)>140 and all(math.hypot(x-a.x,y-a.y)>190 for a in s.animals):
                    s.animals.append(Animal(land[i%7],x,y)); break
        s.animals.append(Animal("schwan",CASTLE_X-260,1735)); s.animals.append(Animal("ente",CASTLE_X+280,1770))
        for _ in range(5): s.animals.append(Animal("rabe",rng.uniform(320,WORLD_W-320),rng.uniform(320,WORLD_H-260)))
    def apply_theme(s):
        global GRASS_A,GRASS_B,GRASS_C,DIRT,STONE,WATER
        _,a,b,c,d,st,w,_=THEMES[s.world_idx]
        GRASS_A,GRASS_B,GRASS_C,DIRT,STONE,WATER=C(*a),C(*b),C(*c),C(*d),C(*st),C(*w)
    def next_world(s):
        s.world_idx=(s.world_idx+1)%len(THEMES); s.apply_theme(); s.spawn_animals()
        s.seals=[[520,1250,False],[2880,1250,False],[1700,2050,False]]; s.seals_found=0; s.portal_open=False
        s.enemies=[]; s.player.x,s.player.y=CASTLE_X,900
        for i,h in enumerate(s.followers): h.x,h.y=CASTLE_X+(-90 if i==0 else 90),960
        s.banner=f"Welt: {THEMES[s.world_idx][0]}"; s.sound.play("seal"); s.save_game()
    def save_path(s):
        try: base=App.get_running_app().user_data_dir
        except Exception: base="."
        return os.path.join(base,"blut_und_asche_save.json")
    def save_game(s):
        try:
            data={"world_idx":s.world_idx,"hero_i":s.hero_i,"kills":s.kills,"potions":s.potions,"xp":s.xp,
             "xp_next":s.xp_next,"level":s.level,"seals_found":s.seals_found,"portal_open":s.portal_open,
             "seals":[x[2] for x in s.seals],"heroes":[{"hp":h.hp,"base_hp":h.base_hp,"base_dmg":h.base_dmg,"base_crit":h.base_crit} for h in s.heroes],
             "inventory":s.inventory,"placed":s.placed,"equipped":{k:v["name"] for k,v in s.equipped.items()}}
            with open(s.save_path(),"w",encoding="utf-8") as f: json.dump(data,f,indent=2)
            s.banner="Spielstand gespeichert!"
        except Exception: s.banner="Speichern fehlgeschlagen"
    def load_game(s):
        try:
            with open(s.save_path(),encoding="utf-8") as f: d=json.load(f)
            s.world_idx=d.get("world_idx",0)%len(THEMES); s.apply_theme(); s.spawn_animals()
            s.kills,s.potions,s.xp,s.xp_next=d.get("kills",0),d.get("potions",4),d.get("xp",0),d.get("xp_next",100)
            s.level,s.seals_found,s.portal_open=d.get("level",1),d.get("seals_found",0),d.get("portal_open",False)
            for seal,found in zip(s.seals,d.get("seals",[])): seal[2]=bool(found)
            for h,hd in zip(s.heroes,d.get("heroes",[])):
                h.base_hp=hd.get("base_hp",h.base_hp); h.base_dmg=hd.get("base_dmg",h.base_dmg); h.base_crit=hd.get("base_crit",h.base_crit)
            s.recalc_heroes()
            for h,hd in zip(s.heroes,d.get("heroes",[])): h.hp=min(h.max_hp,hd.get("hp",h.hp))
            s.inventory=d.get("inventory",[]); s.placed=d.get("placed",[])
            for slot,name in d.get("equipped",{}).items():
                for i,it in enumerate(s.inventory):
                    if it["name"]==name and it["slot"]==slot: s.equip(i)
            s.hero_i=d.get("hero_i",1)%3; s.player=s.heroes[s.hero_i]
            s.followers=[h for h in s.heroes if h is not s.player]
            s.banner=f"Spielstand geladen: {THEMES[s.world_idx][0]}"
        except Exception: pass
    def toggle_editor(s):
        s.editor=not s.editor; s.joy=None; s.vec=(0,0); s.sound.play("click")
        s.banner="EDITOR: Werkzeug wählen, dann in Welt tippen" if s.editor else "Editor geschlossen"
        if not s.editor: s.save_game()
    def tool_buttons(s):
        tools=[("bewegen","✥ Bewegen"),("haus","+Haus"),("turm","+Turm"),("mauer","+Mauer"),("baum","+Baum"),("feuer","+Feuer"),("gegner","+Gegner"),("loeschen","✕ Löschen")]
        w=Window.width; bw=min(138,(w-20)/len(tools))
        return [(k,lbl,10+i*bw,Window.height-64,bw-6,48) for i,(k,lbl) in enumerate(tools)]
    def screen_to_world(s,x,y):
        sc=min(Window.width/1280,Window.height/720)*1.15
        return (s.cam[0]+(x-Window.width/2)/sc, s.cam[1]-(y-Window.height/2)/sc)
    def editor_apply(s,x,y):
        wx,wy=s.screen_to_world(x,y)
        if not(60<wx<WORLD_W-60 and 80<wy<WORLD_H-60): return
        sizes={"baum":(52,40),"haus":(200,108),"turm":(118,92),"mauer":(180,48),"feuer":(60,40)}
        if s.tool=="loeschen":
            before=len(s.placed); s.placed=[o for o in s.placed if math.hypot(o[1]-wx,o[2]-wy)>88]
            s.banner="Gelöscht" if len(s.placed)<before else "Nichts in der Nähe"
        elif s.tool=="gegner":
            e=Enemy(random.choice(["skelett","vampir","ritter","ghul"]),wx,wy); m=THEMES[s.world_idx][7]
            e.max_hp=e.hp=int(e.max_hp*m); e.dmg=int(e.dmg*m); s.enemies.append(e); s.banner=f"{e.label} platziert"
        elif s.tool in sizes:
            if s.tool=="baum" and sum(1 for o in s.placed if o[0]=="baum")>=60:
                s.banner="Limit: max. 60 Bäume!"; return
            w,h=sizes[s.tool]; s.placed.append([s.tool,wx,wy,w,h]); s.banner=f"{s.tool.capitalize()} platziert ({len(s.placed)})"
        s.sound.play("click")
    def recalc_heroes(s):
        for hero in s.heroes:
            hero.dmg=hero.base_dmg+sum(v["dmg"] for v in s.equipped.values())
            hero.crit=hero.base_crit+sum(v["crit"] for v in s.equipped.values())
            hero.armor=sum(v["armor"] for v in s.equipped.values())
            new_max=hero.base_hp+sum(v["hp"] for v in s.equipped.values())
            hero.hp=min(new_max,hero.hp+max(0,new_max-hero.max_hp)); hero.max_hp=new_max
    def char_buttons(s):
        w,h=Window.width,Window.height; cx=w/2
        btns=[]
        for i,hero in enumerate(s.heroes): btns.append((f"hero_{i}",hero.name,cx-360+i*250,h-190,220,50))
        btns += [("hp+","Max-HP +15",cx-280,h-330,260,54),("hp-","Max-HP -15",cx+20,h-330,260,54),
                 ("dmg+","Schaden +3",cx-280,h-404,260,54),("dmg-","Schaden -3",cx+20,h-404,260,54),
                 ("crit+","Krit-Chance +4%",cx-140,h-478,280,54),("close","SCHLIESSEN",cx-140,64,280,50)]
        return btns
    def char_apply(s,action):
        h=s.heroes[s.ed_hero_i]; s.sound.play("click")
        if action.startswith("hero_"): s.ed_hero_i=int(action.split("_")[1]); return
        if action=="close": s.char_open=False; s.save_game(); return
        if action=="hp+": h.base_hp+=15
        elif action=="hp-": h.base_hp=max(60,h.base_hp-15)
        elif action=="dmg+": h.base_dmg+=3
        elif action=="dmg-": h.base_dmg=max(8,h.base_dmg-3)
        elif action=="crit+": h.base_crit=min(65,h.base_crit+4)
        s.recalc_heroes()
        if action=="hp+": h.hp=h.max_hp
        s.banner=f"{h.name}: HP {int(h.max_hp)}  DMG {h.dmg}  Krit {h.crit}%"
    def switch_hero(s):
        s.hero_i=(s.hero_i+1)%3; s.player=s.heroes[s.hero_i]
        s.followers=[h for h in s.heroes if h is not s.player]; s.banner=f"Du spielst: {s.player.name}"; s.sound.play("click")
    def skill(s):
        p=s.player
        if p.skill_cd>0: return
        p.skill_cd=p.skill_max; s.sound.play("skill")
        if p.name=="Magdalena":
            for h in s.heroes: h.hp=min(h.max_hp,h.hp+h.max_hp*.30)
            for e in list(s.enemies):
                if math.hypot(e.x-p.x,e.y-p.y)<245: e.slow_t=4.2; s.damage_enemy(e,int(p.dmg*1.45))
            s.banner="Fluch-Nova! Gruppe geheilt"
        elif p.name=="Onkel":
            for e in list(s.enemies):
                if math.hypot(e.x-p.x,e.y-p.y)<185:
                    dx,dy=e.x-p.x,e.y-p.y; d=max(1,math.hypot(dx,dy)); e.kx,e.ky=dx/d*290,dy/d*290
                    s.damage_enemy(e,int(p.dmg*2.15))
            s.banner="Runen-Wirbel!"
        else:
            for e in list(s.enemies):
                if math.hypot(e.x-p.x,e.y-p.y)<205: e.bleed_t=4.5; s.damage_enemy(e,int(p.dmg*1.95))
            s.banner="Blutjagd!"
    def damage_enemy(s,e,dmg):
        e.hp-=dmg; e.flash=.15; s.float_text(str(dmg),e.x,e.y-70,GOLD)
        if e.hp<=0 and e in s.enemies:
            s.enemies.remove(e); s.kills+=1; s.xp+=25; s.sound.play("enemy_die"); s.float_text("Besiegt!",e.x,e.y-100,GOLD)
            if random.random()<.45: s.drop_item(e.x,e.y)
            if s.xp>=s.xp_next:
                s.xp-=s.xp_next; s.xp_next=int(s.xp_next*1.28); s.level+=1; s.sound.play("level")
                for h in s.heroes: h.hp=h.max_hp
                s.banner=f"Stufe {s.level} erreicht! Gruppe geheilt!"
            if e.kind=="boss": s.portal_open=True; s.banner="Aschenkönig besiegt! Geh ins Portal am Burgtor!"
    def drop_item(s,x,y):
        slot=random.choice(["waffe","ruestung","amulett"])
        if slot=="waffe": item={"name":random.choice(["Eisenschwert","Blutklinge","Runensäbel","Monddolch","Königsbrecher"]),"slot":slot,"dmg":random.randint(3,9),"hp":0,"crit":random.randint(0,5),"armor":0}
        elif slot=="ruestung": item={"name":random.choice(["Kettenwams","Plattenrock","Nachtmantel","Goldlöwen-Harnisch"]),"slot":slot,"dmg":0,"hp":random.randint(18,40),"crit":0,"armor":random.randint(2,6)}
        else: item={"name":random.choice(["Aschen-Amulett","Runenstein","Blutsiegel","Leniland-Ring"]),"slot":slot,"dmg":random.randint(1,4),"hp":random.randint(8,20),"crit":random.randint(2,6),"armor":0}
        s.inventory.append(item); s.banner=f"Gefunden: {item['name']} (🎒 zum Anlegen)"; s.sound.play("pickup")
    def inv_rows(s):
        w,h=Window.width,Window.height; return [(w/2-260,h-190-i*52,520,46) for i in range(min(8,len(s.inventory)))]
    def equip(s,i):
        item=s.inventory[i]; s.equipped[item["slot"]]=item; s.sound.play("click")
        s.recalc_heroes()
        s.banner=f"Angelegt: {item['name']}"
    def update(s,dt):
        dt=min(dt,0.05); s.t+=dt; p=s.player
        if s.menu or s.inv_open or s.editor or s.char_open: s.draw(); return
        for h in s.heroes: h.skill_cd=max(0,h.skill_cd-dt)
        # Kivy y zeigt nach oben, Welt-y im Original nach unten -> umkehren
        p.x=max(50,min(WORLD_W-50,p.x+s.vec[0]*p.speed*dt))
        p.y=max(120,min(WORLD_H-50,p.y-s.vec[1]*p.speed*dt))
        if abs(s.vec[0])>0.1: p.face=1 if s.vec[0]>0 else -1
        if s.vec!=(0,0): p.walk+=dt*10
        for i,f in enumerate(s.followers):
            tx,ty=p.x+( -80 if i==0 else 80),p.y+70
            dx,dy=tx-f.x,ty-f.y; d=math.hypot(dx,dy)
            if d>25:
                step=min(d,f.speed*dt); f.x+=dx/d*step; f.y+=dy/d*step; f.walk+=dt*10
        # Kampf-Timer, Rolle (unverwundbar), Ausfallschritt
        s.atk_t=max(0,s.atk_t-dt); s.roll_cd=max(0,s.roll_cd-dt); s.combo_t-=dt
        if s.combo_t<=0: s.combo=0
        if s.buffered is not None and s.atk_t<=0.09:
            b=s.buffered; s.buffered=None; s.attack(b)
        if s.roll_t>0:
            s.roll_t-=dt; p.x+=s.roll_dir[0]*620*dt; p.y+=s.roll_dir[1]*620*dt
        p.x=max(50,min(WORLD_W-50,p.x+s.lunge[0]*dt)); p.y=max(120,min(WORLD_H-50,p.y+s.lunge[1]*dt))
        s.lunge=[v*max(0,1-dt*10) for v in s.lunge]
        for kind,ox,oy,ow,oh in s.placed:
            if kind in ("haus","turm","mauer","baum"):
                dx,dy=p.x-ox,p.y-oy
                if abs(dx)<ow/2+24 and abs(dy)<oh/2+24:
                    if abs(dx)/(ow/2+24)>abs(dy)/(oh/2+24): p.x=ox+(ow/2+24)*(1 if dx>=0 else -1)
                    else: p.y=oy+(oh/2+24)*(1 if dy>=0 else -1)
        s.spawn_t-=dt
        if s.spawn_t<=0 and len(s.enemies)<8: s.spawn_enemy(); s.spawn_t=6
        for e in s.enemies:
            e.flash=max(0,e.flash-dt); e.atk_cd-=dt
            e.x+=e.kx*dt; e.y+=e.ky*dt; e.kx*=max(0,1-dt*8); e.ky*=max(0,1-dt*8)
            e.slow_t=max(0,e.slow_t-dt)
            if e.bleed_t>0:
                e.bleed_t-=dt; e.bleed_tick-=dt
                if e.bleed_tick<=0: e.bleed_tick=.75; s.damage_enemy(e,6)
                if e not in s.enemies: continue
            dx,dy=p.x-e.x,p.y-e.y; dist=math.hypot(dx,dy)
            if 55<dist<620:
                sp=e.speed*(.45 if e.slow_t>0 else 1); e.x+=dx/dist*sp*dt; e.y+=dy/dist*sp*dt; e.walk+=dt*8
            elif dist<=62 and e.atk_cd<=0:
                e.atk_cd=1.1
                if s.roll_t<=0:
                    dmg=max(1,e.dmg-p.armor); p.hp-=dmg; s.shake=.18; s.sound.play("hurt"); s.float_text(f"-{dmg}",p.x,p.y-85,C(255,70,70))
                    if p.hp<=0: p.hp=p.max_hp; p.x,p.y=CASTLE_X,900; s.banner="Du erwachst vor der Burg..."
        s.floats=[[t,x,y-dt*45,life-dt,c] for t,x,y,life,c in s.floats if life>dt]
        for seal in s.seals:
            if not seal[2] and math.hypot(seal[0]-p.x,seal[1]-p.y)<75:
                seal[2]=True; s.seals_found+=1; s.sound.play("seal")
                s.banner=f"Runen-Siegel gefunden ({s.seals_found}/3)!"
                if s.seals_found>=3 and not s.portal_open:
                    s.portal_open=True; s.spawn_enemy(boss=True)
        for a in s.animals: a.update(dt,p)
        s.save_t-=dt
        if s.save_t<=0: s.save_t=15; s.save_game()
        if s.portal_open and not any(e.kind=="boss" for e in s.enemies) and math.hypot(p.x-CASTLE_X,p.y-(CASTLE_Y+300))<70:
            s.next_world()
        # Kamera mit Glaettung (Look-Ahead wie Original)
        tx=p.x+s.vec[0]*90; ty=p.y-s.vec[1]*60
        s.cam[0]+=(tx-s.cam[0])*min(1,dt*5); s.cam[1]+=(ty-s.cam[1])*min(1,dt*5)
        s.draw()
    def w2s(s,x,y):
        sc=min(Window.width/1280,Window.height/720)*1.15
        return (Window.width/2+(x-s.cam[0])*sc, Window.height/2-(y-s.cam[1])*sc, sc)
    def rect(s,x,y,w,h,col):
        sx,sy,sc=s.w2s(x,y); Color(*col); Rectangle(pos=(sx-w*sc/2,sy-h*sc/2),size=(w*sc,h*sc))
    def draw_hero(s,h):
        sx,sy,sc=s.w2s(h.x,h.y); bob=abs(math.sin(h.walk))*6*sc
        Color(0,0,0,.35); Ellipse(pos=(sx-24*sc,sy-34*sc),size=(48*sc,14*sc))
        if h.tex:
            Color(1,1,1,1)
            tc=(0,1,1,1,1,0,0,0) if h.face>=0 else (1,1,0,1,0,0,1,0)
            Rectangle(texture=h.tex,tex_coords=tc,pos=(sx-52*sc,sy-36*sc+bob),size=(104*sc,150*sc))
        else:
            Color(*h.col); Rectangle(pos=(sx-20*sc,sy-30*sc+bob),size=(40*sc,62*sc))
            Color(.92,.76,.62,1); Ellipse(pos=(sx-15*sc,sy+30*sc+bob),size=(30*sc,30*sc))
            Color(.15,.12,.18,1); Rectangle(pos=(sx-20*sc,sy+52*sc+bob),size=(40*sc,10*sc))
    def draw_enemy(s,e):
        sx,sy,sc=s.w2s(e.x,e.y); big=1.7 if e.kind=="boss" else 1.0; bob=abs(math.sin(e.walk))*5*sc
        Color(0,0,0,.35); Ellipse(pos=(sx-24*sc*big,sy-34*sc),size=(48*sc*big,14*sc))
        etex=s.enemy_tex.get(e.kind) if hasattr(s,"enemy_tex") else None
        if etex and e.kind!="boss":
            Color(1,.55,.55,1) if e.flash>0 else (Color(.72,.80,1,1) if e.kind=="ritter" else Color(1,1,1,1))
            Rectangle(texture=etex,pos=(sx-58*sc,sy-38*sc+bob),size=(116*sc,158*sc))
            w=92*sc; Color(0,0,0,.6); Rectangle(pos=(sx-w/2,sy+126*sc),size=(w,8*sc))
            Color(*BLOOD); Rectangle(pos=(sx-w/2,sy+126*sc),size=(w*max(0,e.hp/e.max_hp),8*sc)); return
        if e.kind=="boss" and s.boss_tex:
            Color(1,.55,.55,1) if e.flash>0 else Color(1,1,1,1)
            Rectangle(texture=s.boss_tex,pos=(sx-85*sc,sy-38*sc+bob),size=(170*sc,235*sc))
            w=150*sc; Color(0,0,0,.6); Rectangle(pos=(sx-w/2,sy+205*sc),size=(w,9*sc))
            Color(*BLOOD); Rectangle(pos=(sx-w/2,sy+205*sc),size=(w*max(0,e.hp/e.max_hp),9*sc)); return
        Color(1,1,1,1) if e.flash>0 else Color(*e.col)
        Rectangle(pos=(sx-20*sc*big,sy-30*sc+bob),size=(40*sc*big,62*sc*big))
        Ellipse(pos=(sx-15*sc*big,sy+30*sc*big+bob),size=(30*sc*big,30*sc*big))
        Color(.1,.05,.08,1)
        Ellipse(pos=(sx-9*sc*big,sy+42*sc*big+bob),size=(6*sc,6*sc)); Ellipse(pos=(sx+4*sc*big,sy+42*sc*big+bob),size=(6*sc,6*sc))
        # Lebensbalken
        w=64*sc*big; Color(0,0,0,.6); Rectangle(pos=(sx-w/2,sy+72*sc*big),size=(w,7*sc))
        Color(*BLOOD); Rectangle(pos=(sx-w/2,sy+72*sc*big),size=(w*max(0,e.hp/e.max_hp),7*sc))
    def draw_animal(s,a):
        sx,sy,sc=s.w2s(a.x,a.y); r,g,b,size=ANIMALS[a.kind]; flip=1 if a.vx>=0 else -1
        if a.is_bird: sy+=a.alt*sc*.55
        if not(-140<sx<Window.width+140 and -140<sy<Window.height+140): return
        if a.tex:
            base_left=a.kind in ("hirsch","schwan","wolf")
            want_left=a.vx<0
            tc=(1,1,0,1,0,0,1,0) if base_left!=want_left else (0,1,1,1,1,0,0,0)
            Color(1,1,1,1); Rectangle(texture=a.tex,tex_coords=tc,pos=(sx-size*sc,sy-size*.5*sc),size=(2*size*sc,1.5*size*sc)); return
        bob=abs(math.sin(a.phase))*4*sc
        Color(0,0,0,.3); Ellipse(pos=(sx-size*.7*sc,sy-size*.55*sc-(a.alt*sc*.55 if a.is_bird else 0)),size=(1.4*size*sc,10*sc))
        Color(*C(r,g,b)); Ellipse(pos=(sx-size*sc,sy-size*.45*sc+bob),size=(2*size*sc,size*.95*sc))  # Koerper
        Ellipse(pos=(sx+flip*size*.75*sc-size*.32*sc,sy+size*.15*sc+bob),size=(size*.64*sc,size*.64*sc))  # Kopf
        if a.kind=="hirsch": # Geweih
            Color(.45,.32,.2,1)
            for d in (-1,1): Line(points=[sx+flip*size*.8*sc,sy+size*.7*sc+bob,sx+(flip*size*.8+d*14)*sc,sy+(size*.7+30)*sc+bob],width=3)
        if a.kind=="rabe": # Fluegel
            flap=math.sin(a.phase)*22*sc; Color(*C(r,g,b))
            Triangle(points=[sx,sy,sx-52*sc,sy+18*sc+flap,sx-8*sc,sy-8*sc])
            Triangle(points=[sx,sy,sx+52*sc,sy+18*sc+flap,sx+8*sc,sy-8*sc])
        if not a.is_bird and not a.is_water: # Beine
            Color(*C(int(r*.75),int(g*.75),int(b*.75)))
            for dx in (-.55,.45): Rectangle(pos=(sx+dx*size*sc,sy-size*.85*sc),size=(7*sc,size*.5*sc))
        Color(.08,.06,.08,1); Ellipse(pos=(sx+flip*size*.92*sc,sy+size*.38*sc+bob),size=(5*sc,5*sc))  # Auge
    def draw_placed(s,o):
        kind,x,y,w,h=o; sx,sy,sc=s.w2s(x,y)
        if not(-260<sx<Window.width+260 and -260<sy<Window.height+260): return
        Color(0,0,0,.3); Ellipse(pos=(sx-w*.45*sc,sy-h*.55*sc),size=(w*.9*sc,16*sc))
        if kind=="haus" and s.haus_tex:
            Color(1,1,1,1); Rectangle(texture=s.haus_tex,pos=(sx-125*sc,sy-60*sc),size=(250*sc,225*sc)); return
        if kind=="mauer" and s.mauer_tex:
            Color(1,1,1,1); Rectangle(texture=s.mauer_tex,pos=(sx-110*sc,sy-30*sc),size=(220*sc,145*sc)); return
        if kind=="turm" and getattr(s,"turm_tex",None):
            Color(1,1,1,1); Rectangle(texture=s.turm_tex,pos=(sx-75*sc,sy-55*sc),size=(150*sc,285*sc)); return
        if kind=="baum" and s.tree_tex:
            Color(1,1,1,1); Rectangle(texture=s.tree_tex,pos=(sx-75*sc,sy-20*sc),size=(150*sc,175*sc)); return
        if kind=="baum":
            Color(.32,.22,.14,1); Rectangle(pos=(sx-8*sc,sy-14*sc),size=(16*sc,62*sc))
            Color(.10,.30,.15,1); Ellipse(pos=(sx-52*sc,sy+28*sc),size=(104*sc,92*sc))
        elif kind=="haus":
            Color(.78,.68,.54,1); Rectangle(pos=(sx-100*sc,sy-54*sc),size=(200*sc,108*sc))
            Color(.48,.20,.16,1); Triangle(points=[sx-115*sc,sy+54*sc,sx+115*sc,sy+54*sc,sx,sy+125*sc])
            Color(.25,.16,.10,1); Rectangle(pos=(sx-22*sc,sy-54*sc),size=(44*sc,72*sc))
            Color(*GOLD); Rectangle(pos=(sx-78*sc,sy+2*sc),size=(34*sc,34*sc)); Rectangle(pos=(sx+44*sc,sy+2*sc),size=(34*sc,34*sc))
        elif kind=="turm":
            Color(.42,.40,.46,1); Rectangle(pos=(sx-59*sc,sy-46*sc),size=(118*sc,170*sc))
            Color(*BLOOD); Triangle(points=[sx-72*sc,sy+124*sc,sx+72*sc,sy+124*sc,sx,sy+205*sc])
            Color(*GOLD); Rectangle(pos=(sx-14*sc,sy+55*sc),size=(28*sc,42*sc))
        elif kind=="mauer":
            Color(.48,.46,.50,1); Rectangle(pos=(sx-90*sc,sy-24*sc),size=(180*sc,72*sc))
            for dx in (-75,-25,25,75): Rectangle(pos=(sx+(dx-14)*sc,sy+48*sc),size=(28*sc,24*sc))
        elif kind=="feuer" and s.feuer_tex:
            flick=1+.05*math.sin(s.t*11+x); Color(1,.6,.15,.16); Ellipse(pos=(sx-95*sc,sy-55*sc),size=(190*sc,130*sc))
            Color(1,1,1,1); Rectangle(texture=s.feuer_tex,pos=(sx-70*sc,sy-42*sc),size=(140*sc,140*sc*flick))
        elif kind=="feuer":
            Color(.30,.20,.12,1); Rectangle(pos=(sx-34*sc,sy-10*sc),size=(68*sc,13*sc))
            flick=1+.18*math.sin(s.t*11+x)
            Color(1,.45,.10,.92); Ellipse(pos=(sx-22*sc,sy),size=(44*sc,62*sc*flick))
            Color(1,.82,.25,.95); Ellipse(pos=(sx-12*sc,sy+4*sc),size=(24*sc,40*sc*flick))
            Color(1,.6,.15,.16); Ellipse(pos=(sx-95*sc,sy-55*sc),size=(190*sc,130*sc))
    def draw(s):
        s.canvas.clear()
        with s.canvas:
            Color(*GRASS_C); Rectangle(pos=(0,0),size=Window.size)
            # Wiesen-Kacheln nur im sichtbaren Bereich (Culling)
            tile=170; sc=min(Window.width/1280,Window.height/720)*1.15
            vw,vh=Window.width/sc,Window.height/sc
            x0=int((s.cam[0]-vw/2)//tile); x1=int((s.cam[0]+vw/2)//tile)
            y0=int((s.cam[1]-vh/2)//tile); y1=int((s.cam[1]+vh/2)//tile)
            for gx in range(x0,x1+1):
                for gy in range(y0,y1+1):
                    if 0<=gx*tile<WORLD_W and 0<=gy*tile<WORLD_H:
                        (s.rect(gx*tile+tile/2,gy*tile+tile/2,tile+2,tile+2,GRASS_A if (gx+gy)%2 else GRASS_B) if not s.wiese_tex else None)
                        if s.wiese_tex:
                            sx,sy,sc2=s.w2s(gx*tile+tile/2,gy*tile+tile/2); Color(1,1,1,1) if (gx+gy)%2 else Color(.88,.92,.88,1)
                            Rectangle(texture=s.wiese_tex,pos=(sx-tile*sc2/2,sy-tile*sc2/2),size=(tile*sc2+2,tile*sc2+2))
            for x,y,found in s.seals:
                if not found:
                    sx,sy,sc2=s.w2s(x,y); pulse=1+.18*math.sin(s.t*4)
                    Color(*GOLD); Ellipse(pos=(sx-26*sc2*pulse,sy-26*sc2*pulse),size=(52*sc2*pulse,52*sc2*pulse))
                    Color(.15,.08,.2,1); Ellipse(pos=(sx-15*sc2,sy-15*sc2),size=(30*sc2,30*sc2))
            # Fluss + Weg zur Burg
            s.rect(WORLD_W/2,1750,WORLD_W,150,WATER)
            if s.fluss_tex:
                for fx in range(0,WORLD_W,620):
                    sx,sy,sc2=s.w2s(fx+310,1750); Color(1,1,1,1)
                    Rectangle(texture=s.fluss_tex,pos=(sx-330*sc2,sy-105*sc2),size=(660*sc2,210*sc2))
            s.rect(CASTLE_X,1250,150,1500,DIRT)
            for x,y,r in ROCKS: s.rect(x,y,r,r*.7,STONE)
            # Burghof 440x180 + Mauern, Tuerme, Tor
            s.rect(CASTLE_X,CASTLE_Y+210,440,180,STONE)
            if s.pflaster_tex:
                sx,sy,sc2=s.w2s(CASTLE_X,CASTLE_Y+210); Color(1,1,1,1)
                Rectangle(texture=s.pflaster_tex,pos=(sx-220*sc2,sy-90*sc2),size=(440*sc2,180*sc2))
            if s.castle_tex:
                sx,sy,sc2=s.w2s(CASTLE_X,CASTLE_Y); Color(1,1,1,1)
                Rectangle(texture=s.castle_tex,pos=(sx-360*sc2,sy-40*sc2),size=(720*sc2,430*sc2))
            else:
                s.rect(CASTLE_X,CASTLE_Y,720,300,C(52,48,58))
                for dx in (-330,330):
                    s.rect(CASTLE_X+dx,CASTLE_Y-40,130,430,C(66,60,72))
                    sx,sy,sc2=s.w2s(CASTLE_X+dx,CASTLE_Y-255); Color(*BLOOD)
                    Triangle(points=[sx-80*sc2,sy,sx+80*sc2,sy,sx,sy+110*sc2])
                s.rect(CASTLE_X,CASTLE_Y+95,150,190,C(24,18,16))       # Tor
                s.rect(CASTLE_X,CASTLE_Y-190,300,90,C(66,60,72))        # Bergfried
                sx,sy,sc2=s.w2s(CASTLE_X,CASTLE_Y-235); Color(*BLOOD)
                Triangle(points=[sx-170*sc2,sy,sx+170*sc2,sy,sx,sy+130*sc2])
                for dx in (-220,-110,110,220): s.rect(CASTLE_X+dx,CASTLE_Y-165,34,54,GOLD)  # Fenster
            # Baeume + Figuren nach y sortiert (Tiefe)
            objs=[(y,'tree',(x,y,r)) for x,y,r in TREES]+[(h.y,'hero',h) for h in s.followers+[s.player]]+[(e.y,'enemy',e) for e in s.enemies]+[(a.y,'animal',a) for a in s.animals]+[(o[2],'placed',o) for o in s.placed]
            for _,kind,o in sorted(objs,key=lambda z:z[0]):
                if kind=='hero': s.draw_hero(o)
                elif kind=='enemy': s.draw_enemy(o)
                elif kind=='animal': s.draw_animal(o)
                elif kind=='placed': s.draw_placed(o)
                else:
                    x,y,r=o; sx,sy,sc2=s.w2s(x,y)
                    if not(-120<sx<Window.width+120 and -160<sy<Window.height+160): continue
                    if s.tree_tex:
                        Color(1,1,1,1); Rectangle(texture=s.tree_tex,pos=(sx-r*sc2,sy-r*.4*sc2),size=(2*r*sc2,2.6*r*sc2))
                    else:
                        Color(.32,.22,.14,1); Rectangle(pos=(sx-7*sc2,sy-10*sc2),size=(14*sc2,55*sc2))
                        Color(.10,.28,.14,1); Ellipse(pos=(sx-r*sc2,sy+25*sc2),size=(2*r*sc2,1.7*r*sc2))
            if s.portal_open:
                sx,sy,sc2=s.w2s(CASTLE_X,CASTLE_Y+300)
                for i,col in enumerate([C(150,60,220),C(90,200,255),GOLD]):
                    Color(col[0],col[1],col[2],.75); Line(circle=(sx,sy,(58-i*14)*sc2),width=5)
            # Schwertbogen
            if s.atk_t>0:
                sx,sy,sc2=s.w2s(s.player.x,s.player.y); prog=1-s.atk_t/s.atk_dur
                Color(1,1,1,.75); Line(circle=(sx,sy,(120 if not s.heavy else 148)*sc2,
                    -70+prog*140 if s.player.face>0 else 250-prog*140,
                    -20+prog*140 if s.player.face>0 else 200-prog*140),width=4)
            # Schaden-Zahlen
            for txt,x,y,life,col in s.floats:
                lab=CoreLabel(text=txt,font_size=22,bold=True,color=col); lab.refresh()
                sx,sy,sc2=s.w2s(x,y); Color(1,1,1,min(1,life))
                Rectangle(texture=lab.texture,pos=(sx-lab.texture.width/2,sy),size=lab.texture.size)
            # HUD: Leben, Phiolen, Kills, XP
            Color(0,0,0,.55); Rectangle(pos=(16,Window.height-58),size=(300,42))
            Color(*BLOOD); Rectangle(pos=(24,Window.height-38),size=(220*max(0,s.player.hp/s.player.max_hp),16))
            lab=CoreLabel(text=f"{s.player.name} {int(s.player.hp)}/{int(s.player.max_hp)}  ✚{s.potions}  Kills {s.kills}  Lv{s.level}  Siegel {s.seals_found}/3",font_size=17,bold=True,color=(1,1,1,1)); lab.refresh()
            Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(24,Window.height-54),size=lab.texture.size)
            if s.banner:
                lab=CoreLabel(text=s.banner,font_size=24,bold=True,color=GOLD); lab.refresh()
                Rectangle(texture=lab.texture,pos=(Window.width/2-lab.texture.width/2,Window.height-110),size=lab.texture.size)
            if s.editor:
                Color(.08,.06,.12,.94); Rectangle(pos=(0,Window.height-74),size=(Window.width,74))
                for k,lbl,x,y,w,h in s.tool_buttons():
                    Color(.45,.32,.10,.95) if k==s.tool else Color(.16,.13,.22,.95)
                    Rectangle(pos=(x,y),size=(w,h)); Color(*GOLD); Line(rectangle=(x,y,w,h),width=1.5)
                    lab=CoreLabel(text=lbl,font_size=16,bold=True,color=(1,1,1,1)); lab.refresh()
                    Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(x+w/2-lab.texture.width/2,y+h/2-lab.texture.height/2),size=lab.texture.size)
            # Kampf-Buttons
            for name,icon,bx,by,r in ([] if s.editor else s.buttons()):
                Color(.12,.08,.14,.72); Ellipse(pos=(bx-r,by-r),size=(2*r,2*r))
                Color(*GOLD); Line(circle=(bx,by,r),width=2)
                lab=CoreLabel(text=icon,font_size=int(r*.9),bold=True,color=(1,1,1,1)); lab.refresh()
                Rectangle(texture=lab.texture,pos=(bx-lab.texture.width/2,by-lab.texture.height/2),size=lab.texture.size)
            if s.inv_open:
                Color(.05,.04,.09,.94); Rectangle(pos=(Window.width/2-300,70),size=(600,Window.height-140))
                Color(*GOLD); Line(rectangle=(Window.width/2-300,70,600,Window.height-140),width=2)
                lab=CoreLabel(text="INVENTAR - Gegenstand antippen = anlegen",font_size=22,bold=True,color=GOLD); lab.refresh()
                Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(Window.width/2-lab.texture.width/2,Window.height-125),size=lab.texture.size)
                if not s.inventory:
                    lab=CoreLabel(text="Noch leer. Besiege Gegner fuer Beute!",font_size=19,color=(1,1,1,1)); lab.refresh()
                    Rectangle(texture=lab.texture,pos=(Window.width/2-lab.texture.width/2,Window.height/2),size=lab.texture.size)
                for i,(x,y,w,h) in enumerate(s.inv_rows()):
                    it=s.inventory[i]; eq=s.equipped.get(it["slot"]) is it
                    Color(.25,.18,.08,.9) if eq else Color(.14,.12,.2,.9); Rectangle(pos=(x,y),size=(w,h))
                    txt=f"{'★ ' if eq else ''}{it['name']}  [{it['slot']}]  DMG+{it['dmg']} HP+{it['hp']} Krit+{it['crit']} Ruest+{it['armor']}"
                    lab=CoreLabel(text=txt,font_size=18,bold=eq,color=(1,1,1,1)); lab.refresh()
                    Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(x+14,y+12),size=lab.texture.size)
            if s.char_open:
                Color(.05,.04,.09,.96); Rectangle(pos=(0,0),size=Window.size)
                lab=CoreLabel(text="CHARAKTER-EDITOR",font_size=34,bold=True,color=GOLD); lab.refresh()
                Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(Window.width/2-lab.texture.width/2,Window.height-78),size=lab.texture.size)
                h=s.heroes[s.ed_hero_i]
                # Figur-Vorschau gross
                if h.tex:
                    Color(1,1,1,1); Rectangle(texture=h.tex,pos=(Window.width/2-320,Window.height-455),size=(140,200))
                else:
                    Color(*h.col); Rectangle(pos=(Window.width/2-300,Window.height-430),size=(90,150))
                    Color(.92,.76,.62,1); Ellipse(pos=(Window.width/2-282,Window.height-285),size=(54,54))
                lab=CoreLabel(text=f"{h.name} | HP: {int(h.hp)}/{int(h.max_hp)} | DMG: {h.dmg} | Krit: {h.crit}% | Ruestung: {h.armor}",font_size=22,bold=True,color=(1,1,1,1)); lab.refresh()
                Rectangle(texture=lab.texture,pos=(Window.width/2-170,Window.height-268),size=lab.texture.size)
                for action,lbl,x,y,w,hgt in s.char_buttons():
                    active=action==f"hero_{s.ed_hero_i}"
                    Color(.45,.32,.10,.95) if active else (Color(.45,.12,.14,.95) if action=="close" else Color(.16,.13,.22,.95))
                    Rectangle(pos=(x,y),size=(w,hgt)); Color(*GOLD); Line(rectangle=(x,y,w,hgt),width=2)
                    lab=CoreLabel(text=lbl,font_size=20,bold=True,color=(1,1,1,1)); lab.refresh()
                    Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(x+w/2-lab.texture.width/2,y+hgt/2-lab.texture.height/2),size=lab.texture.size)
            if s.menu:
                Color(.03,.03,.07,1); Rectangle(pos=(0,0),size=Window.size)
                if s.titel_tex:
                    side=min(Window.width,Window.height)*1.02; Color(1,1,1,1)
                    Rectangle(texture=s.titel_tex,pos=(Window.width/2-side/2,Window.height/2-side/2),size=(side,side))
                if s.logo_tex:
                    lw=min(Window.width*.72,760); Color(1,1,1,1)
                    Rectangle(texture=s.logo_tex,pos=(Window.width/2-lw/2,Window.height-118),size=(lw,lw*.24))
                lab=CoreLabel(text="▶  TIPPE ZUM STARTEN",font_size=30,bold=True,color=GOLD); lab.refresh()
                Color(0,0,0,.55); Rectangle(pos=(Window.width/2-lab.texture.width/2-18,26),size=(lab.texture.width+36,54))
                Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(Window.width/2-lab.texture.width/2,38),size=lab.texture.size)
            # Minimap
            mw,mh=170,120; mx,my=Window.width-mw-18,Window.height-mh-18
            Color(0,0,0,.55); Rectangle(pos=(mx,my),size=(mw,mh))
            Color(*GOLD); Ellipse(pos=(mx+mw*s.player.x/WORLD_W-4,my+mh*(1-s.player.y/WORLD_H)-4),size=(8,8))
            Color(1,1,1,.8); Rectangle(pos=(mx+mw*CASTLE_X/WORLD_W-7,my+mh*(1-CASTLE_Y/WORLD_H)-5),size=(14,10))
            # Joystick
            if s.joy:
                Color(1,1,1,.18); Ellipse(pos=(s.joy[1]-58,s.joy[2]-58),size=(116,116))
                Color(*GOLD); Ellipse(pos=(s.joy[1]+s.vec[0]*42-26,s.joy[2]+s.vec[1]*42-26),size=(52,52))
class BlutUndAscheApp(App):
    def build(s):
        root=FloatLayout(); s.game=Game(); root.add_widget(s.game)
        root.add_widget(Label(text="BLUT UND ASCHE  |  ★ Skill  ⇄ Held  🎒 Inventar  🛠 Editor  👤 Charakter\nQuest: 3 Siegel finden, Boss besiegen, Portal",
            pos_hint={"x":.02,"top":.99},size_hint=(.6,.12),halign="left",color=(.98,.87,.5,1)))
        return root
    def on_pause(s):
        try: s.game.save_game()
        except Exception: pass
        return True
if __name__=="__main__":
    Window.clearcolor=(.05,.04,.07,1); BlutUndAscheApp().run()
