from pathlib import Path
import re, shutil, hashlib, json, difflib, base64, subprocess, zipfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
BASE=HERE/'skins'
OUT=HERE/'dist'
ADDON=HERE/'addons/script.hades.osd' if (HERE/'addons/script.hades.osd').is_dir() else HERE/'script.hades.osd'
SPECS={
 'icu': ('skin.arctic.zephyr.icu','1.0.80+final','1.0.80+final.hades.2','arctic-icu.patch'),
 'martian': ('skin.arctic.zephyr.martian','4.1.13','4.1.13+hades.2','arctic-martian.patch'),
 'aeon': ('skin.aeonmq9.piers.mod','1.4.5','1.4.5+hades.2','aeon-mq9.patch')}
SUPPORT="Player.HasVideo + !VideoPlayer.HasMenu + [String.IsEqual(Window(Home).Property(hades.info.api),1) | !String.IsEmpty(Window(Home).Property(hades.play.state))]"
DV=SUPPORT+" + !String.IsEmpty(Player.Process(videodvoutputchoice))"
INFO_ICON='hades_native_info.png'
DV_ICON='hades_native_dv.png'

def icon(path, dv=False):
    im=Image.new('RGBA',(192,192));d=ImageDraw.Draw(im)
    d.rounded_rectangle((24,30,168,162),radius=18,outline='white',width=10)
    if dv:
        d.line([(48,66),(48,126),(76,126),(93,108),(93,84),(76,66),(48,66)],fill='white',width=10,joint='curve')
        d.line([(108,66),(128,126),(148,66)],fill='white',width=10,joint='curve')
    else:
        d.line([(60,62),(60,130)],fill='white',width=14)
        d.line([(132,62),(132,130)],fill='white',width=14)
        d.line([(60,96),(132,96)],fill='white',width=14)
    im.resize((96,96),Image.Resampling.LANCZOS).save(path)

def arctic_btn(i, dark, cid=28701, condition=''):
    return f'''                <!-- Hades: native player information, within the original OSD grouplist. -->
                <control type="button" id="{cid}">
                    <description>Hades player information</description>
                    <width>48</width>
                    <height>48</height>
                    <label/>
                    <font/>
                    <include>DefOSDUpDown</include>
                    <texturefocus colordiffuse="$VAR[ColorHighlight]">{INFO_ICON}</texturefocus>
                    <texturenofocus colordiffuse="{dark}">{INFO_ICON}</texturenofocus>
                    <onclick>Dialog.Close(videoosd)</onclick>
                    <onclick>ActivateWindow(hadesplayerinfo)</onclick>
                    <visible>{SUPPORT}{condition}</visible>
                </control>
'''

def arctic(src, key):
    # Work with exact include definitions and preserve original formatting/comments.
    for i in [1,2,3]:
        start=src.index(f'<include name="OSD{i}">')
        end=src.index(f'<include name="OSD{i+1}">',start) if i<3 else src.index('<include name="Seekbar1">',start)
        section=src[start:end]
        group_id='101' if i==3 else '100'
        gs=section.index(f'<control type="grouplist" id="{group_id}">')
        # Insert before the original subtitles button. First two widths shrink by 24 each
        # so the original subtitle anchor and overall row width stay unchanged.
        a=section[:gs];g=section[gs:]
        if i!=3:
            default=(216 if key=='icu' else 226) if i==1 else (140 if key=='icu' else 164)
            wide=200 if key=='icu' else 226
            for cid in ([1,2] if i==1 else [1,2,210,220]):
                pat=rf'(<control type="button" id="{cid}">)(.*?)(</control>)'
                def shrink(m):
                    body=m.group(2); width=(default if cid<200 else wide)-24
                    if '<width>' in body: body=re.sub(r'<width>[^<]+</width>',f'<width>{width}</width>',body,count=1)
                    else: body=body.replace('\n','\n                    <width>'+str(width)+'</width>\n',1)
                    return m.group(1)+body+m.group(3)
                g,n=re.subn(pat,shrink,g,count=1,flags=re.S);assert n==1,(i,cid)
        else:
            g=g.replace('<left>32</left>','<left>4</left>',1).replace('<width>640</width>','<width>696</width>',1).replace('<itemgap>11</itemgap>','<itemgap>4</itemgap>',1)
        color='Dark1' if i==1 or (i==3 and key=='icu') else '$VAR[OSDPanelWhite30]' if key=='icu' else '$VAR[OSDPanelWhite70]'
        # Same position in both mutually exclusive configurations. Distinct IDs for
        # short and wide layout keep focus traversal deterministic.
        if i==2:
            wide_condition='$EXP[VideoOSDWide]' if key=='icu' else '!$EXP[VideoOSDShort]'
            for target,cid,cond in [(3,28701,'$EXP[VideoOSDShort]'),(230,28702,wide_condition)]:
                pos=g.index(f'                <control type="button" id="{target}">')
                g=g[:pos]+arctic_btn(i,color,cid,' + '+cond)+g[pos:]
        else:
            pos=g.index('                <control type="button" id="3">')
            g=g[:pos]+arctic_btn(i,color)+g[pos:]
        src=src[:start]+a+g+src[end:]
    return src

def aeon(src):
    start=src.index('<control type="grouplist" id="1200">')
    end=src.index('</control>',start)
    group=src[start:end]
    group=group.replace('<width>3740</width>','<width>1208</width>',1).replace('<itemgap>70</itemgap>','<itemgap>35</itemgap>',1)
    def btn(cid,texture,action,visible):
        return f'''
                <!-- Hades: follows the original native OSD controls and their focus animations. -->
                <include content="osd_controls">
                    <param name="type" value="button" />
                    <param name="id" value="{cid}" />
                    <param name="onup" value="noop" />
                    <param name="ondown" value="Action(Close)" />
                    <param name="action" value="Dialog.Close(videoosd)" />
                    <param name="action2" value="{action}" />
                    <param name="size" value="120" />
                    <param name="texture" value="{texture}" />
                    <param name="fade" value="false" />
                    <param name="enable" value="true" />
                    <param name="visible" value="{visible}" />
                </include>
'''
    group=group.rstrip()+btn(28701,INFO_ICON,'ActivateWindow(hadesplayerinfo)',SUPPORT)+btn(28702,DV_ICON,'PlayerControl(HadesDVOutput)',DV)+'\t\t\t'
    return src[:start]+group+src[end:]

def variables(src):
    start=src.index('<variable name="osd_video_buttons_label">')
    pos=src.index('\n',start)+1
    return src[:pos]+'''        <value condition="Control.HasFocus(28701)">Hades</value>
        <value condition="Control.HasFocus(28702)">Hades - Dolby Vision</value>
'''+src[pos:]

def sha(b): return hashlib.sha256(b).hexdigest()

def changes(old,new):
    a=old.decode('utf-8').splitlines(keepends=True)
    b=new.decode('utf-8').splitlines(keepends=True)
    return [[i,j,''.join(b[k:l])] for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if tag!='equal']

def build():
    adapters={}
    for key,(aid,v,new,patch) in SPECS.items():
        root=BASE/key
        assert ET.parse(root/'addon.xml').getroot().get('version')==v
        files={}
        def change(path,fn):
            p=root/path; old=p.read_bytes()
            # Preserve newline style (including CRLF).
            s=old.decode('utf-8'); crlf='\r\n' in s
            result=fn(s.replace('\r\n','\n'))
            if crlf: result=result.replace('\n','\r\n')
            new=result.encode('utf-8')
            ET.fromstring(new)
            files[path]=(old,new)
        if key=='aeon':
            change('xml/VideoOSD.xml',aeon); change('xml/Variables.xml',variables)
        else: change('1080i/Includes_OSD.xml',lambda s:arctic(s,key))
        icon(root/'media'/INFO_ICON)
        if key=='aeon': icon(root/'media'/DV_ICON,True)
        adapter={'version':v,'files':{p:{'before':sha(a),'after':sha(b),'edits':changes(a,b)} for p,(a,b) in files.items()},'assets':{}}
        for name in [INFO_ICON]+([DV_ICON] if key=='aeon' else []):
            path='media/'+name;adapter['assets'][path]=base64.b64encode((root/path).read_bytes()).decode()
        adapters[aid]=adapter
        # Build Git patch against pristine upstream; binary icon included, no upstream media.
        temp=HERE/'baseline'/key
        temp.mkdir(parents=True,exist_ok=True)
        for p,(old,_) in files.items():
            dest=temp/p; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(old)
        shutil.copyfile(root/'addon.xml',temp/'addon.xml')
        subprocess.run(['git','init','-q',str(temp)],check=True)
        subprocess.run(['git','-C',str(temp),'add','.'],check=True)
        for p,(_,b) in files.items():
            (root/p).write_bytes(b); (temp/p).write_bytes(b)
        for p in adapter['assets']:
            (temp/p).parent.mkdir(exist_ok=True,parents=True); shutil.copyfile(root/p,temp/p)
        a=(root/'addon.xml').read_text(); a=a.replace('version="'+v+'"','version="'+new+'"',1); a=re.sub(r'(name="[^"]+)(" provider-name=)',r'\1 – Hades\2',a,count=1)
        (root/'addon.xml').write_text(a); (temp/'addon.xml').write_text(a)
        doc=f"# {aid} – Hades\n\nNative OSD integration for Hades 3.0.1. One Hades button opens the built-in player information; Aeon also shows the direct Dolby Vision button when a choice is available. The original OSD buttons, playback navigation and keymaps are retained. No service or separate custom panel. Source and licenses unchanged. Requires live testing on Hades.\n"
        (root/'HADES.md').write_text(doc);(temp/'HADES.md').write_text(doc)
        for p in [*adapter['assets'],'HADES.md']:
            subprocess.run(['git','-C',str(temp),'add','-N',p],check=True)
        diff=subprocess.check_output(['git','-C',str(temp),'diff','--binary','--no-ext-diff']);(HERE/'patches'/patch).write_bytes(diff)
        print(key, len(diff), list(files),new,flush=True)
    (ADDON/'resources').mkdir(parents=True,exist_ok=True)
    (ADDON/'resources'/'adapters.json').write_text(json.dumps(adapters,separators=(',',':'),ensure_ascii=False),encoding='utf-8')

if __name__=='__main__': build()
